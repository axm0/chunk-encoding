"""show.py FILE.jsonl REF [NAMES]: percent bits saved against REF at equal VMAF, SSIM, worst 5%, and the difference in worst-5% VMAF at equal bits; median and mean over clips."""
import json, sys, statistics as st; sys.path[:0] = [".", ".."]; from m2 import *
KD = lambda c: 'AI clips, cut by 1 to 3' if c[:2] in ('s1', 's2', 's3') else 'AI clips, uncut' if c[:2] in ('ai', 's0') else 'uncompressed' if c[0] != 'n' else c
def by_clip(v):
    d = {}
    for c, x in v.items(): d.setdefault(c.split('/')[1] if c[:2] in ('s1', 's2', 's3') else source(c), []).append(x)
    return [st.mean(x) for x in d.values()]
F, ref = sys.argv[1], sys.argv[2]; D = {}; order = []
for l in open(F):
    d = json.loads(l); D.setdefault((d["buf"], KD(d["clip"]), d["name"]), {}).setdefault(d["clip"], []).append(d)
    if d["name"] not in order: order.append(d["name"])
pick = sys.argv[3].split(",") if len(sys.argv) > 3 else None
def at_equal_bits(a, b, q):
    f = [PchipInterpolator(*zip(*sorted((math.log(x["bytes"]), x[q]) for x in z))) for z in (a, b)]
    lo, hi = max(min(math.log(x["bytes"]) for x in z) for z in (a, b)), min(max(math.log(x["bytes"]) for x in z) for z in (a, b)); return (f[1].integrate(lo, hi) - f[0].integrate(lo, hi)) / (hi - lo) if hi > lo else None
for buf, k in sorted({(b, k) for b, k, _ in D}, reverse=True):
    R = D.get((buf, k, ref));
    if not R: continue
    print(f"\n== {k}, buffer {buf}, {len(R)} clips, against {ref}\n{'':26}  VMAF med/mean   SSIM med/mean  worst5 bits  | dVMAF dworst5 at equal bits | used% late ms/clip")
    for n in order:
        X = D.get((buf, k, n));
        if not X or (pick and not any(p in n for p in pick)): continue
        C = [c for c in X if c in R and len(X[c]) == len(R[c])]; out = f"{n:26}"
        if not C: continue
        for q in ("vmaf", "ssim", "worst5"):
            v = {c: saving([(r["bytes"], r[q]) for r in R[c]], [(r["bytes"], r[q]) for r in X[c]]) for c in C}; v = by_clip({c: x for c, x in v.items() if x is not None}); out += f" {st.median(v):6.1f} {st.mean(v):6.1f} " if v else "   none  "
        dv, dw = ([x for c in C if (x := at_equal_bits(R[c], X[c], q)) is not None] for q in ("vmaf", "worst5")); a = [r for c in C for r in X[c]]
        print(out + f" | {st.mean(dv):6.2f} {st.mean(dw):6.2f} | {st.mean(100*r['bytes']*8/(r.get('n',81)/16)/1000/r['rate'] for r in a) if buf else 0:5.0f} {sum(r['late'] for r in a):4d} {st.median(r['ms'] for r in a):5.0f}  n={len(C)}")
