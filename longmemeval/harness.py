"""LongMemEval harness for 0verload reverse-cache memory.

Pipeline per question:
  ingest   — context lme_<qid>; topic per session  s<NNN>_<date>; memo per round
             ("USER: ... || ASSISTANT: ...").  Keywords auto-extracted by the store.
  retrieve — question -> striptotokens (the store's own tokenizer) -> memory.keywords
             per token -> vote per session topic -> retrieve top-K sessions.
  answer/judge — done by the calling agent from the retrieval files this writes.

Usage:
  python harness.py ingest   <dataset.json> <ids.txt>          # build contexts
  python harness.py retrieve <dataset.json> <ids.txt> <outdir> # write retrieval files
"""
import json, subprocess, sys, re, os, time

OVL = "0verload"
BOT = "claude"
TOPK_SESSIONS = 6
MEMO_CAP = 1200          # chars per turn inside a memo
RETRIEVAL_CAP = 9000     # chars of session text handed to the answering agent

def run_ovl(lines):
    """Pipe a batch of grammar lines through one 0verload process; return stdout."""
    p = subprocess.run([OVL], input="\n".join(lines) + "\n", encoding="utf-8",
                       errors="replace", capture_output=True, timeout=1800)
    return p.stdout

def clean(text, cap=MEMO_CAP):
    """One-line, grammar-safe memo text."""
    t = re.sub(r"\s+", " ", text or "").strip()
    return t[:cap]

def ctx_of(qid):
    return "lme_" + re.sub(r"[^A-Za-z0-9_]", "_", qid)

def load(ds_path, ids_path):
    with open(ds_path, encoding="utf-8") as f:
        data = json.load(f)
    with open(ids_path, encoding="utf-8") as f:
        want = [l.strip() for l in f if l.strip()]
    byid = {q["question_id"]: q for q in data}
    return [byid[i] for i in want]

def ingest(questions):
    for n, q in enumerate(questions, 1):
        ctx = ctx_of(q["question_id"])
        lines = []
        for si, (sess, date) in enumerate(zip(q["haystack_sessions"],
                                              q["haystack_dates"])):
            topic = f"s{si:03d}_{date.split()[0] if isinstance(date, str) else date}"
            user_txt = None
            for turn in sess:
                role, content = turn.get("role"), clean(turn.get("content", ""))
                if not content:
                    continue
                if role == "user":
                    if user_txt is not None:      # user turn with no assistant reply
                        lines.append(memo_line(ctx, topic, f"USER: {user_txt}"))
                    user_txt = content
                else:
                    memo = (f"USER: {user_txt} || ASSISTANT: {content}"
                            if user_txt else f"ASSISTANT: {content}")
                    lines.append(memo_line(ctx, topic, memo))
                    user_txt = None
            if user_txt is not None:
                lines.append(memo_line(ctx, topic, f"USER: {user_txt}"))
        t0 = time.time()
        out = run_ovl(lines)
        oks = out.count("OK:")
        print(f"[{n}/{len(questions)}] {ctx}: {oks}/{len(lines)} memos "
              f"in {time.time()-t0:.1f}s", flush=True)

def memo_line(ctx, topic, content):
    return f"memory.addmemo {BOT}, {ctx}, {topic}, , note, {content}"

STOP = set("""a an the and or but if then else for of in on at to from by with about
as is are was were be been being do does did have has had i you he she it we they
me him her us them my your his its our their this that these those there here what
when where which who whom why how not no nor so than too very can will just would
should could may might must shall im ive id youre dont didnt cant wont isnt arent
also over under again more most other some such only own same s t don now say said
tell told make made want wanted like liked get got go went know knew think thought
really thing things time way day today yesterday recently mentioned talked
remember discussed""".split())

def question_tokens(qtext):
    safe = re.sub(r"[^A-Za-z0-9 ]", " ", qtext)
    out = run_ovl([f"memory.striptotokens {safe}"])
    toks = re.findall(r"[a-z0-9]+", out.split("OK:")[-1].lower()) if "OK:" in out \
           else re.findall(r"[a-z0-9]+", qtext.lower())
    return [t for t in dict.fromkeys(toks) if len(t) >= 3 and t not in STOP][:24]

def retrieve(questions, outdir):
    os.makedirs(outdir, exist_ok=True)
    for n, q in enumerate(questions, 1):
        ctx = ctx_of(q["question_id"])
        toks = question_tokens(q["question"])
        out = run_ovl([f"memory.keywords {BOT}, {ctx}, {t}" for t in toks])
        votes = {}                                   # topic -> hit count
        for m in re.finditer(r"(s\d{3}_[0-9/\-]+)#\d+", out):
            votes[m.group(1)] = votes.get(m.group(1), 0) + 1
        top = sorted(votes, key=lambda k: -votes[k])[:TOPK_SESSIONS]
        text, used = "", []
        for topic in top:
            body = run_ovl([f"memory.retrieve {BOT}, {ctx}, {topic}"])
            body = body.split("OK:", 1)[-1].strip() if "OK:" in body else ""
            if body:
                used.append(topic)
                text += f"\n=== session {topic} (votes {votes[topic]}) ===\n{body}\n"
            if len(text) > RETRIEVAL_CAP:
                break
        rec = {"question_id": q["question_id"], "question_type": q["question_type"],
               "question": q["question"], "question_date": q.get("question_date"),
               "tokens": toks, "sessions_hit": used,
               "n_candidates": len(votes), "retrieved": text[:RETRIEVAL_CAP + 2000]}
        path = os.path.join(outdir, q["question_id"] + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        golds = os.path.join(outdir, "..", "golds.json")
        g = json.load(open(golds, encoding="utf-8")) if os.path.exists(golds) else {}
        g[q["question_id"]] = {"answer": q["answer"],
                               "answer_session_ids": q.get("answer_session_ids"),
                               "type": q["question_type"]}
        with open(golds, "w", encoding="utf-8") as f:
            json.dump(g, f, ensure_ascii=False, indent=1)
        print(f"[{n}/{len(questions)}] {ctx}: {len(toks)} toks, "
              f"{len(votes)} candidate sessions, kept {len(used)}", flush=True)

if __name__ == "__main__":
    mode, ds, ids = sys.argv[1], sys.argv[2], sys.argv[3]
    qs = load(ds, ids)
    if mode == "ingest":
        ingest(qs)
    elif mode == "retrieve":
        retrieve(qs, sys.argv[4])
