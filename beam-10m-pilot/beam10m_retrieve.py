"""BEAM-10M mechanical retrieval stage.

The 10M store cannot take concurrent o0.exe processes (store lock: extra
invocations exit rc=1 silently). This stage therefore runs ONE engine process
per context, strictly serially, with every question's keyword probes batched
on stdin — context loads once per process, commands are instant after.

Output: retrieval\<qid>.json  {question_id, question, tokens, hits_per_context,
retrieved} — memo-level pulls with +-1 neighbors, vote-ranked, capped.
"""
import json, subprocess, re, os, sys

BASE = r"C:\Users\dbl1000\benchmarks\beam-10m-pilot"
OVL = r"C:\inprogress\src\o0.exe"
HOME = r"C:\Users\dbl1000\benchmarks\beam10m_home"
BOT = "claude"
CONTEXTS = [f"beam10m_{i}" for i in range(10)]
MEMO_CAP = 1200
RETRIEVAL_CAP = int(os.environ.get("B10M_RETRIEVAL_CAP", 14000))
MAX_MEMOS_PER_CTX = int(os.environ.get("B10M_MEMOS_PER_CTX", 10))  # top literal hits pulled per context per question
ONLY_QIDS = [q for q in os.environ.get("B10M_ONLY", "").split(",") if q]

STOP = set("""a an the and or but if then else for of in on at to from by with about
as is are was were be been being do does did have has had i you he she it we they
me him her us them my your his its our their this that these those there here what
when where which who whom why how not no nor so than too very can will just would
should could may might must shall im ive id youre dont didnt cant wont isnt arent
also over under again more most other some such only own same s t don now say said
tell told make made want wanted like liked get got go went know knew think thought
really thing things time way day today yesterday recently mentioned talked
remember discussed during about what which""".split())

SYNONYMS = {
    "first": ["ago", "before", "earlier"],
    "last": ["ago", "latest", "recent"],
    "current": ["latest", "new", "updated"],
}

def run_ovl(lines):
    env = dict(os.environ, LOCALAPPDATA=HOME)
    p = subprocess.run([OVL], input="\n".join(lines) + "\n", encoding="utf-8",
                       errors="replace", capture_output=True, env=env,
                       timeout=1800)
    return p.stdout

def tokens_of(qtext):
    toks = re.findall(r"[a-z0-9]+", qtext.lower())
    base = [t for t in dict.fromkeys(toks) if len(t) >= 3 and t not in STOP]
    extra = [s for t in base for s in SYNONYMS.get(t, []) if s not in base]
    return list(dict.fromkeys(base + extra))[:20]

def main():
    blind = json.load(open(os.path.join(BASE, "questions_blind.json")))
    qids = sorted(ONLY_QIDS) if ONLY_QIDS else sorted(blind)
    qtoks = {q: tokens_of(blind[q]["question"]) for q in qids}
    outdir = os.path.join(BASE, "retrieval")
    os.makedirs(outdir, exist_ok=True)

    # PASS 1 — keyword probes: one serial process per context, all questions batched
    # hits[qid][ctx][topic] = set of memo indexes (literal hits only)
    hits = {q: {c: {} for c in CONTEXTS} for q in qids}
    for ctx in CONTEXTS:
        plan = [(q, t) for q in qids for t in qtoks[q]]
        out = run_ovl([f"memory.keywords {BOT}, {ctx}, {t}" for _, t in plan])
        blocks = [b for b in re.split(r"(?=OK:|ERROR:)", out) if b.strip()]
        blocks = [b for b in blocks if b.startswith(("OK:", "ERROR:"))]
        for (q, t), b in zip(plan, blocks):
            literal = b.split("semantic:")[0]      # literal hits only
            for m in re.finditer(r"(s\d{3})#(\d+)", literal):
                hits[q][ctx].setdefault(m.group(1), set()).add(int(m.group(2)))
        n = sum(len(v) for q in qids for v in hits[q][ctx].values())
        print(f"{ctx}: {len(blocks)} responses, {n} literal memo hits", flush=True)

    # PASS 2 — memo pulls: per context, top-voted memos (+-1 neighbors), all questions batched
    for ctx in CONTEXTS:
        pulls, plan = [], []
        for q in qids:
            flat = [(topic, i) for topic, idxs in hits[q][ctx].items() for i in idxs]
            flat.sort()
            keep = flat[:MAX_MEMOS_PER_CTX]
            withnb = sorted({(topic, i + d) for topic, i in keep for d in (-1, 0, 1) if i + d >= 1})
            for topic, i in withnb:
                plan.append((q, ctx, topic, i))
                pulls.append(f"memory.getmemo {BOT}, {ctx}, {topic}, {i}")
        if not pulls:
            continue
        out = run_ovl(pulls)
        blocks = [b for b in re.split(r"(?=OK:|ERROR:)", out) if b.strip()]
        blocks = [b for b in blocks if b.startswith(("OK:", "ERROR:"))]
        for (q, c, topic, i), b in zip(plan, blocks):
            if b.startswith("OK:"):
                body = re.sub(r"^OK:\s*memo \d+/\d+\s*(\[[a-z|]+\]\s*)?", "", b).strip()
                if body:
                    hits[q].setdefault("_pulled", []).append((c, topic, i, body[:MEMO_CAP]))
        print(f"{ctx}: pulled {len(plan)} memos", flush=True)

    # compose per-question retrieval files
    for q in qids:
        pulled = hits[q].get("_pulled", [])
        text, seen = "", set()
        cur = None
        for c, topic, i, body in pulled:
            if (c, topic, i) in seen:
                continue
            seen.add((c, topic, i))
            if (c, topic) != cur:
                text += f"\n=== {c} / {topic} ===\n"
                cur = (c, topic)
            text += f"  [{c}/{topic}#{i}] {body}\n"
            if len(text) > RETRIEVAL_CAP:
                break
        rec = {"question_id": q, "question": blind[q]["question"],
               "tokens": qtoks[q],
               "hit_map": {c: {t: sorted(v) for t, v in hits[q][c].items()}
                           for c in CONTEXTS if hits[q][c]},
               "retrieved": text[:RETRIEVAL_CAP + 2000]}
        with open(os.path.join(outdir, q + ".json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        print(f"{q}: {len(seen)} memos, {len(text)} chars", flush=True)

if __name__ == "__main__":
    main()
