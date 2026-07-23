import json, os
from collections import defaultdict

D = r'C:\Users\dbl1000\benchmarks\longmemeval'
files = ["scorecard_longmemeval_v4.json","scorecard_longmemeval_v5.json",
         "scorecard_longmemeval_redo_v6.json","scorecard_raw_arm.json","scorecard_round3.json"]

def summarize(f):
    path = os.path.join(D,f)
    if not os.path.exists(path):
        print(f"  (missing)"); return
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, dict):
        for k in ('run','protocol','total','correct','accuracy','abstained','prior_v5'):
            if k in d: print(f"  {k}: {d[k]}")
        if 'by_type' in d: print("  by_type:", json.dumps(d['by_type']))
        if 'misses' in d: print("  misses:", d['misses'])
    elif isinstance(d, list):
        ok = sum(1 for x in d if x.get('correct'))
        print(f"  rows={len(d)}  correct={ok}/{len(d)}")
        c = defaultdict(lambda:[0,0])
        for x in d:
            t = x.get('type') or x.get('question_type') or '?'
            c[t][1]+=1
            if x.get('correct'): c[t][0]+=1
        for t in sorted(c): print(f"    {t}: {c[t][0]}/{c[t][1]}")

for f in files:
    print("="*5, f, "="*5)
    summarize(f)
