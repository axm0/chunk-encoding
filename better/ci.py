"""Median over sources with its 95% interval against a zero-delay opponent. ci.py FILE OPPONENT VERSION ... ; AI clips are the mean over cuts of 1, 2 and 3 frames; also without the cuts that line up (16 and 21 at one frame)."""
import json, sys; from m2 import *
D = {}
for l in open(sys.argv[1]): d = json.loads(l); D.setdefault((d["buf"], d["name"]), {}).setdefault(d["clip"], []).append(d)
def groups(C):
    ai = [c for c in C if c[:2] in ("s1", "s2", "s3")]; return {"AI, cut 1-3": ai, "AI, unaligned cuts only": [c for c in ai if c not in ("s1/16", "s1/21")], "uncompressed": [c for c in C if c.startswith("std")]}
for buf in sorted({b for b, _ in D}, reverse=True):
    for v in sys.argv[3:]:
        if (buf, v) not in D: continue
        for g, C in groups(D[buf, v]).items():
            out = f"buffer {buf:4} {v:14} {g:24}"
            for q in ("vmaf", "ssim", "worst5"):
                d = {}
                for c in C:
                    x = saving([(r["bytes"], r[q]) for r in D[buf, sys.argv[2]][c]], [(r["bytes"], r[q]) for r in D[buf, v][c]])
                    if x is not None: d.setdefault(c.split("/")[1] if c[0] == "s" and c[1].isdigit() else source(c), []).append(x)
                out += f" | {q} {med([st.mean(x) for x in d.values()])}"
            print(out)
