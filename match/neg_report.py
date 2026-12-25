"""The matched-CPU comparison again with VMAF NEG, among the seven baselines in neg.py. A diagnostic: it has no pass rule."""
import statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from match.report import Results, KINDS, BUFS, best_baseline, load, med
R = Results(); R.q = {}
for r in load(H / "neg.jsonl"): R.q.setdefault((r["clip"], r["buf"], r["setup"], r["build"], r["extra"]), []).append(r)
R.extras = sorted({k[4] for k in R.q if k[2] == "zero"}); z = ("zero", "resume")
for kind in KINDS:
    for buf in BUFS:
        gain = {x: st.median(R.savings(kind, buf, (*z, ""), (*z, x), "neg")) for x in R.extras}
        print(f"\n== {kind}, {'no cap' if buf is None else f'{buf} s buffer'}: trellis=1 alone saves the baseline {gain['trellis=1']:.1f}% at equal NEG")
        for v in [("batch12", b, x) for b in ("resume", "all") for x in ("", "trellis=1")]:
            x = best_baseline({y: R.cpu(kind, buf, (*z, y)) for y in R.extras}, R.cpu(kind, buf, v), gain)
            print(f"batches of 12, {'batching only' if v[1] == 'resume' else 'all fixes':13} {v[2]:9} vs {x or 'veryfast':22}: NEG {med(R.savings(kind, buf, (*z, x), v, 'neg'))} worst5% {med(R.savings(kind, buf, (*z, x), v, 'neg_worst5'))}")
