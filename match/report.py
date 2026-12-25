"""For each batched version, finds the best baseline that costs at most 3% more CPU time in every timing run, then compares quality."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from measure import saving, interval
MID = (25, 30, 700, 1200)  # the bitrates that all three timing runs cover
KINDS, BUFS, METRICS = ("ai", "std"), (None, 1.0, 0.25), ("vmaf", "ssim", "psnr", "worst5")
load = lambda p: [json.loads(l) for l in open(p)]
def best_baseline(costs, target, gain):
    """costs: name -> CPU seconds per run. The best candidate that is never more than 3% dearer than target, or None."""
    ok = [x for x in costs if all(a <= 1.03 * y for a, y in zip(costs[x], target))]; return max(ok, key=lambda x: gain[x]) if ok else None
class Results:
    def __init__(s, root=H.parent):
        s.q = {}; s.cost = [{} for _ in range(3)]
        for r in load(root / "match/match-quality.jsonl") + [r for r in load(root / "parts/parts.jsonl") if r["setup"] != "zero"]: s.q.setdefault((r["clip"], r["buf"], r["setup"], r["build"], r["extra"] if "extra" in r else ""), []).append(r)
        for i in range(3):
            for r in load(root / f"match/match-time{i+1}.jsonl"):
                if r["rate"] in MID: k = (r["clip"].split("/")[0], r["buf"], r["setup"], r["build"], r["extra"]); s.cost[i][k] = s.cost[i].get(k, 0) + r["cpu"]
        s.extras = sorted({k[4] for k in s.q if k[2] == "zero"}); s.clips = {k: sorted({c for c, *_ in s.q if c.startswith(k)}) for k in KINDS}
    def cpu(s, kind, buf, v): return [c[(kind, buf, *v)] for c in s.cost]
    def savings(s, kind, buf, ref, new, m): return [v for c in s.clips[kind] if (v := saving([(r["bytes"], r[m]) for r in s.q[(c, buf, *ref)]], [(r["bytes"], r[m]) for r in s.q[(c, buf, *new)]])) is not None]
    def mean(s, kind, buf, v, m): return st.mean(r[m] for c in s.clips[kind] for r in s.q[(c, buf, *v)])
    def compare(s, kind, buf, new):
        z = ("zero", "resume"); t = s.cpu(kind, buf, new); costs = {x: s.cpu(kind, buf, (*z, x)) for x in s.extras}
        gain = {x: st.median(s.savings(kind, buf, (*z, ""), (*z, x), "vmaf")) for x in s.extras}; x = best_baseline(costs, t, gain)
        return dict(cpu=[a / b for a, b in zip(t, costs[""])], base=x, base_cpu=[a / b for a, b in zip(costs[x], costs[""])], worst=(s.mean(kind, buf, (*z, x), "worst5"), s.mean(kind, buf, new, "worst5")), **{m: s.savings(kind, buf, (*z, x), new, m) for m in METRICS})
def med(x): lo, hi = interval(x); return f"{st.median(x):5.1f} [{lo:.1f}, {hi:.1f}]"
if __name__ == "__main__":
    R = Results(); three = lambda x: "/".join(f"{a:.2f}" for a in x)
    for kind in KINDS:
        for buf in BUFS:
            print(f"\n== {kind} ({len(R.clips[kind])} clips), {'no cap' if buf is None else f'{buf} s buffer'}"); z = R.cpu(kind, buf, ("zero", "resume", ""))
            for x in sorted(R.extras, key=lambda x: R.cpu(kind, buf, ("zero", "resume", x))[0]):
                d = [st.median(R.savings(kind, buf, ("zero", "resume", ""), ("zero", "resume", x), m)) for m in ("vmaf", "ssim")]; print(f"  baseline {x or 'veryfast':25} CPU {three(a/b for a, b in zip(R.cpu(kind, buf, ('zero', 'resume', x)), z))}x VMAF {d[0]:5.1f}% SSIM {d[1]:5.1f}%")
            for v in [(s, b, "") for s in ("batch4", "batch12") for b in ("resume", "all")] + [("batch4", "all", "trellis=1")] + [("batch12", b, x) for x in ("trellis=1", "subme=3:trellis=1") for b in ("resume", "all")]:
                c = R.compare(kind, buf, v); print(f"{v[0]:7} {'batching only' if v[1] == 'resume' else 'all fixes':13} {v[2]:17} CPU {three(c['cpu'])}x vs {c['base'] or 'veryfast'} {three(c['base_cpu'])}x: VMAF {med(c['vmaf'])} worst clip {min(c['vmaf']):.1f} SSIM {med(c['ssim'])} PSNR {med(c['psnr'])} worst5% {med(c['worst5'])} | worst 5% of frames {c['worst'][0]:.2f} -> {c['worst'][1]:.2f}")
