"""Same target bitrate (the project's worst-frame rule): mean VMAF, SSIM and worst 5%, bits used, late frames. target.py FILE [NAMES]"""
import json, sys, statistics as st; from m2 import *
g = lambda c: 'AI cut 1-3' if c[:2] in ('s1','s2','s3') else 'uncompressed'
D = {}
for l in open(sys.argv[1]):
    d = json.loads(l); D.setdefault((d["buf"], g(d["clip"])), {}).setdefault(d["name"], []).append(d)
for k in sorted(D, reverse=True):
    print("\n==", k)
    for n, R in D[k].items():
        if len(sys.argv) > 2 and not any(p in n for p in sys.argv[2].split(",")): continue
        src = lambda q: st.mean(per_source({c: st.mean(r[q] for r in R if r["clip"] == c) for c in {r["clip"] for r in R}}))
        by = {r: st.mean(x["worst5"] for x in R if x["rate"] == r) for r in sorted({x["rate"] for x in R})}
        print(f"{n:16} VMAF {src('vmaf'):.2f} SSIM {src('ssim'):.2f} worst5 {src('worst5'):.2f} worst {src('worst'):.2f} | late {sum(r['late'] for r in R)}/{sum(r.get('n',81) for r in R)} | worst5 by rate", " ".join(f"{v:.1f}" for v in by.values()))
