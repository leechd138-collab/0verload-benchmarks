import json, glob, os, re, subprocess, sys, unicodedata, collections

BASE = r"C:\Users\dbl1000\benchmarks\beam-pilot"
CTX = "beam1m_c1"
VALID = {"procedure","history","preference","note","example","foundation","protocol",
         "usage","decision","constraint","reference","state","lesson","warning","design","todo"}

def ascii_clean(s):
    s = unicodedata.normalize("NFKD", s)
    s = s.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s).strip()

files = sorted(glob.glob(os.path.join(BASE, "memos", "chunk_*.jsonl")))
print(f"memo files: {len(files)}")
cmds, bad, topics = [], 0, collections.Counter()
for fp in files:
    with open(fp, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                m = json.loads(line)
                t = re.sub(r"[^a-z0-9-]", "-", str(m["t"]).lower().strip())
                t = re.sub(r"-+", "-", t).strip("-")
                c = ascii_clean(str(m["c"]))
                p = "|".join([x for x in str(m.get("p","note")).split("|") if x in VALID]) or "note"
                if not t or not c:
                    bad += 1
                    continue
            except Exception:
                bad += 1
                continue
            topics[t] += 1
            cmds.append(f"memory.addmemo claude, {CTX}, {t}, , {p}, {c}")
print(f"memos: {len(cmds)}  malformed skipped: {bad}  topics: {len(topics)}")
print("top topics:", topics.most_common(15))

cmdfile = os.path.join(BASE, "replay_commands.txt")
with open(cmdfile, "w", encoding="ascii") as f:
    f.write("\n".join(cmds))

if "--dry" in sys.argv:
    sys.exit(0)
with open(cmdfile) as f:
    r = subprocess.run(["0verload"], stdin=f, capture_output=True, text=True)
ok = r.stdout.count("OK:")
print(f"replayed: {ok}/{len(cmds)} OK")
err = [l for l in r.stdout.splitlines() if not l.startswith("OK:") and l.strip()]
print("non-OK lines:", len(err))
for l in err[:10]:
    print(" ", l[:160])
