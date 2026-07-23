"""LoCoMo -> 0verload memory ingest (run_scratch_v1).

Reproduces the original pilot ingest exactly, from scratch, into a clean home:
  home    : C:\\Users\\dbl1000\\benchmarks\\locomo_home_v2   (via LOCALAPPDATA)
  context : loco_<sample_id>            (e.g. loco_conv-43)
  topic   : session_<n>_<datetime, non-alnum -> '-'>, store-truncated at 35 chars
  memo    : one per sentence, props=note, content "[<datetime>|<Speaker>] <sentence>"
  photos  : NOT ingested (matches original: BLIP captions absent from old store)
"""
import json, re, subprocess, sys, time, os

EXE = r"C:\inprogress\src\o0.exe"
HOME = r"C:\Users\dbl1000\benchmarks\locomo_home_v2"
DATA = r"C:\Users\dbl1000\benchmarks\locomo\data\locomo10.json"
LOG = r"C:\Users\dbl1000\benchmarks\locomo-pilot\run_scratch_v1\ingest.log"

env = dict(os.environ, LOCALAPPDATA=HOME)

def mangle(dt):
    return re.sub(r"[^A-Za-z0-9]", "-", dt)

def sentences(text):
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]

def addmemo(ctx, topic, content):
    cmd = [EXE, f"memory.addmemo claude, {ctx}, {topic}, , note, {content}"]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    ok = "OK:" in (r.stdout or "")
    if not ok:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"FAIL {ctx} {topic}: {content[:80]} :: {(r.stdout or '')[-200:]}{(r.stderr or '')[-200:]}\n")
    return ok

def main():
    data = json.load(open(DATA, encoding="utf-8"))
    total_ok = total_fail = 0
    t0 = time.time()
    for sample in data:
        sid = sample["sample_id"]
        ctx = f"loco_{sid}"
        conv = sample["conversation"]
        n = 1
        while f"session_{n}" in conv:
            dt = conv[f"session_{n}_date_time"]
            topic = f"session_{n}_{mangle(dt)}"[:35]
            for turn in conv[f"session_{n}"]:
                spk = turn["speaker"]
                for sent in sentences(turn.get("text", "")):
                    if addmemo(ctx, topic, f"[{dt}|{spk}] {sent}"):
                        total_ok += 1
                    else:
                        total_fail += 1
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"done {ctx} session_{n} ({time.time()-t0:.0f}s, ok={total_ok}, fail={total_fail})\n")
            n += 1
        print(f"{ctx} complete: sessions={n-1}, ok={total_ok}, fail={total_fail}", flush=True)
    print(f"INGEST COMPLETE ok={total_ok} fail={total_fail} in {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
