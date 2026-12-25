"""The three first-frame ideas against the best baseline that costs at most 3% more CPU time, and next to plain batches of 12."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from match.report import Results, load; from measure import KINDS, kind, med, per_source
R = Results(); F = load(H / "first.jsonl"); IDEAS = {"": "none", "firstp": "first frame as P", "qcomp=0.8": "weaker MB-tree", "bframes=1": "shorter groups"}; IDEAS |= {":".join(filter(None, ("trellis=1", k))): v + ", trellis" for k, v in IDEAS.items()}
for r in F:
    if r["extra"] not in ("", "trellis=1"): R.q.setdefault((r["clip"], r["buf"], "batch12", "all", r["extra"]), []).append(r)
for k in R.clips:
    for buf in (0.25, 1.0):
        print(f"\n== {KINDS[k]}, {buf} s buffer")
        for x, n in IDEAS.items():
            c = R.compare(k, buf, ("batch12", "all", x)); rs = [r for r in F if kind(r["clip"]) == k and r["buf"] == buf and r["extra"] == x]
            print(f"{n:26} CPU {st.median(c['cpu']):.2f}x vs {c['base'] or 'veryfast'} {st.median(c['base_cpu']):.2f}x | first frame {st.mean(r['first_frame'] for r in rs):.2f} frames' bits, used {100*st.mean(r['bytes']*8/(81/16)/1000/r['rate'] for r in rs):.0f}%, late frames {sum(r['late'] for r in rs)} | worst 5% of frames {c['worst'][0]:.2f} -> {c['worst'][1]:.2f} | VMAF {med(c['vmaf'])} SSIM {med(c['ssim'])} worst5% {med(c['worst5'])}")
