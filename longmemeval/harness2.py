"""LongMemEval harness v2 — raw batch ingest, engine-native cascade retrieval.

Differences from harness.py (the corrected-protocol rerun, 2026-07-21):
  - Drives the NEW binary (abstract-words subsystem + merged thesaurus data);
    the PATH `0verload` is the old engine and must not be used here.
  - Contexts lmr_<qid> (raw rerun) — lme_<qid> (haiku silos) and cur_<qid>
    (hand-curated) are historical, do not touch.
  - Ingest is a RAW DUMP ("dump the stuff down the engine's throat"): topic per
    session, memo per round, no curation. The engine's abstract lane absorbs
    vocabulary sloppiness that used to require curation.
  - Retrieval: memory.keywords per question token now returns BOTH lanes
    (literal + abstract); the topic#n vote regex catches both, so thematic
    bridges join session voting for free.
"""
import json, subprocess, sys, re, os, time

OVL = r"C:\inprogress\src\o0.exe"
BOT = "claude"
TOPK_SESSIONS = 6
MEMO_CAP = 1200
RETRIEVAL_CAP = 9000

def run_ovl(lines):
    p = subprocess.run([OVL], input="\n".join(lines) + "\n", encoding="utf-8",
                       errors="replace", capture_output=True, timeout=3600)
    return p.stdout

def clean(text, cap=MEMO_CAP):
    t = re.sub(r"\s+", " ", text or "").strip()
    return t[:cap]

def ctx_of(qid):
    return "lmr_" + re.sub(r"[^A-Za-z0-9_]", "_", qid)

def load(ds_path, ids_path):
    with open(ds_path, encoding="utf-8") as f:
        data = json.load(f)
    with open(ids_path, encoding="utf-8") as f:
        want = [l.strip() for l in f if l.strip()]
    byid = {q["question_id"]: q for q in data}
    return [byid[i] for i in want]

def memo_line(ctx, topic, content):
    return f"memory.addmemo {BOT}, {ctx}, {topic}, , note, {content}"

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

def sentences(text):
    """Programmatic sentence split — one memo per sentence (Daniel's doctrine),
    no inference anywhere in ingest."""
    out = []
    for s in SENT_SPLIT.split(text or ""):
        s = s.strip()
        if len(s) >= 3:
            out.append(s[:MEMO_CAP])
    return out

def ingest(questions):
    for n, q in enumerate(questions, 1):
        ctx = ctx_of(q["question_id"])
        lines = []
        for si, (sess, date) in enumerate(zip(q["haystack_sessions"],
                                              q["haystack_dates"])):
            topic = f"s{si:03d}_{date.split()[0] if isinstance(date, str) else date}"
            for turn in sess:
                role = "USER" if turn.get("role") == "user" else "ASSISTANT"
                for sent in sentences(clean(turn.get("content", ""), cap=100000)):
                    lines.append(memo_line(ctx, topic, f"{role}: {sent}"))
        t0 = time.time()
        out = run_ovl(lines)
        oks = out.count("OK:")
        print(f"[{n}/{len(questions)}] {ctx}: {oks}/{len(lines)} memos "
              f"in {time.time()-t0:.1f}s", flush=True)

STOP = set("""a an the and or but if then else for of in on at to from by with about
as is are was were be been being do does did have has had i you he she it we they
me him her us them my your his its our their this that these those there here what
when where which who whom why how not no nor so than too very can will just would
should could may might must shall im ive id youre dont didnt cant wont isnt arent
also over under again more most other some such only own same s t don now say said
tell told make made want wanted like liked get got go went know knew think thought
really thing things time way day today yesterday recently mentioned talked
remember discussed""".split())

SYNONYMS = {
    # question-vocab -> haystack-vocab bridges the thesaurus lanes don't cover
    "occupation": ["job", "role", "career", "profession", "work"],
    "profession": ["job", "role", "career", "occupation", "work"],
    "job": ["role", "career", "occupation", "position"],
    "device": ["gadget", "system", "setup"],
    "vehicle": ["car", "truck", "bike"],
    "pet": ["dog", "cat", "kitten", "puppy"],
    "hobby": ["hobbies", "activity", "interest"],
    "first": ["ago", "before", "earlier"],   # ordering questions ride on relative-time memos
    "last": ["ago", "latest", "recent"],
}

def question_tokens(qtext):
    safe = re.sub(r"[^A-Za-z0-9 ]", " ", qtext)
    out = run_ovl([f"memory.striptotokens {safe}"])
    toks = re.findall(r"[a-z0-9]+", out.split("OK:")[-1].lower()) if "OK:" in out \
           else re.findall(r"[a-z0-9]+", qtext.lower())
    base = [t for t in dict.fromkeys(toks) if len(t) >= 3 and t not in STOP]
    extra = [s for t in base for s in SYNONYMS.get(t, []) if s not in base]
    return list(dict.fromkeys(base + extra))[:24]

def retrieve(questions, outdir):
    """MEMO-LEVEL retrieval (fix for the raw-arm misses): keep the topic#n hits
    themselves and pull just those memos (+1 neighbor each side), instead of
    whole fat sessions — many distinct sessions' precise evidence fits in the
    same budget. Sessions ordered chronologically, dates in every header, so
    the answerer can run the dated-fact discipline."""
    MAX_SESSIONS = 12
    MAX_MEMOS_PER_SESSION = 6
    os.makedirs(outdir, exist_ok=True)
    for n, q in enumerate(questions, 1):
        ctx = ctx_of(q["question_id"])
        toks = question_tokens(q["question"])
        out = run_ovl([f"memory.keywords {BOT}, {ctx}, {t}" for t in toks])
        votes, memo_hits = {}, {}
        for m in re.finditer(r"(s\d{3}_[0-9/\-]+)#(\d+)", out):
            t, i = m.group(1), int(m.group(2))
            votes[t] = votes.get(t, 0) + 1
            memo_hits.setdefault(t, set()).add(i)
        top = sorted(votes, key=lambda k: -votes[k])[:MAX_SESSIONS]
        pulls, plan = [], []
        for topic in sorted(top, key=lambda k: -votes[k]):   # vote order: best first
            want = sorted(memo_hits[topic])[:MAX_MEMOS_PER_SESSION]
            withnb = sorted({i + d for i in want for d in (-1, 0, 1) if i + d >= 1})
            plan.append((topic, withnb))
            for i in withnb:
                pulls.append(f"memory.getmemo {BOT}, {ctx}, {topic}, {i}")
        out2 = run_ovl(pulls)
        bodies = re.split(r"(?=OK:|ERROR:)", out2)
        bodies = [b for b in bodies if b.strip()]
        segs, bi = {}, 0
        for topic, idxs in plan:
            seg = ""
            for i in idxs:
                if bi >= len(bodies):
                    break
                b = bodies[bi]; bi += 1
                if b.startswith("OK:"):
                    body = re.sub(r"^OK:\s*(\[[a-z|]+\]\s*)?", "", b).strip()
                    if body:
                        seg += f"  [{topic}#{i}] {body}\n"
            if seg:
                segs[topic] = seg
            # budget check in VOTE order so truncation drops the weakest, not the latest
            if sum(len(s) for s in segs.values()) > RETRIEVAL_CAP:
                break
        text, used = "", []
        for topic in sorted(segs):                            # present chronologically
            used.append(topic)
            text += f"\n=== session {topic} (votes {votes[topic]}) ===\n{segs[topic]}"
        rec = {"question_id": q["question_id"], "question_type": q["question_type"],
               "question": q["question"], "question_date": q.get("question_date"),
               "tokens": toks, "sessions_hit": used,
               "n_candidates": len(votes), "retrieved": text[:RETRIEVAL_CAP + 3000]}
        with open(os.path.join(outdir, q["question_id"] + ".json"), "w",
                  encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        print(f"[{n}/{len(questions)}] {ctx}: {len(toks)} toks, "
              f"{len(votes)} candidates, kept {len(used)} sessions", flush=True)

if __name__ == "__main__":
    mode, ds, ids = sys.argv[1], sys.argv[2], sys.argv[3]
    qs = load(ds, ids)
    if mode == "ingest":
        ingest(qs)
    elif mode == "retrieve":
        retrieve(qs, sys.argv[4])
