"""For each batched version, finds the best baseline that costs at most 3% more CPU time in every timing run, then compares quality."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from measure import saving, med, kind, per_source, KINDS
BUFS, METRICS = (None, 1.0, 0.25), ("vmaf", "ssim", "psnr", "worst5")
load = lambda p: [json.loads(l) for l in open(p)]
def best_baseline(costs, target, gain):
    """costs: name -> CPU seconds per run. The best candidate that is never more than 3% dearer than target, or None."""
    ok = [x for x in costs if all(a <= 1.03 * y for a, y in zip(costs[x], target))]; return max(ok, key=lambda x: gain[x]) if ok else None
class Results:
    def __init__(s, quality=("match/match-quality.jsonl", "parts/parts.jsonl"), times=tuple(f"match/match-time{i}.jsonl" for i in (2, 3, 4)), root=H.parent):
        s.q = {}; s.cost = [{} for _ in range(3)]
        for p in quality:
            for r in load(root / p):
                if not (p.startswith("parts") and r["setup"] == "zero"): s.q.setdefault((r["clip"], r["buf"], r["setup"], r["build"], r.get("extra", "")), []).append(r)
        for i, p in enumerate(times):
            for r in load(root / p): k = (kind(r["clip"]), r["buf"], r["setup"], r["build"], r["extra"]); s.cost[i][k] = s.cost[i].get(k, 0) + r["cpu"]
        s.extras = sorted({k[4] for k in s.q if k[2] == "zero"}); s.timed = [x for x in s.extras if all(any(k[2] == "zero" and k[4] == x for k in c) for c in s.cost)]  # candidates timed in every run
        s.clips = {k: v for k in KINDS if (v := sorted({c for c, *_ in s.q if kind(c) == k}))}
    def cpu(s, k, buf, v): return [c[(k, buf, *v)] for c in s.cost]
    def savings(s, k, buf, ref, new, m): return per_source({c: saving([(r["bytes"], r[m]) for r in s.q[(c, buf, *ref)]], [(r["bytes"], r[m]) for r in s.q[(c, buf, *new)]]) for c in s.clips[k]})
    def mean(s, k, buf, v, m): return st.mean(per_source({c: st.mean(r[m] for r in s.q[(c, buf, *v)]) for c in s.clips[k]}))
    def compare(s, k, buf, new):
        z = ("zero", "resume"); t = s.cpu(k, buf, new); costs = {x: s.cpu(k, buf, (*z, x)) for x in s.timed}
        gain = {x: st.median(s.savings(k, buf, (*z, ""), (*z, x), "vmaf")) for x in s.timed}; x = best_baseline(costs, t, gain)
        return dict(cpu=[a / b for a, b in zip(t, costs[""])], base=x, base_cpu=[a / b for a, b in zip(costs[x], costs[""])], worst=(s.mean(k, buf, (*z, x), "worst5"), s.mean(k, buf, new, "worst5")), **{m: s.savings(k, buf, (*z, x), new, m) for m in METRICS})
def table(R, versions):
    three = lambda x: "/".join(f"{a:.2f}" for a in x); z = ("zero", "resume")
    for k in R.clips:
        for buf in BUFS:
            print(f"\n== {KINDS[k]} ({len(per_source(dict.fromkeys(R.clips[k], 0)))} sources, {len(R.clips[k])} clips), {'no cap' if buf is None else f'{buf} s buffer'}. Bits saved, %: median [95%] (lowest to highest source)"); plain = R.cpu(k, buf, (*z, ""))
            for x in sorted(R.timed, key=lambda x: R.cpu(k, buf, (*z, x))[0]):
                d = [st.median(R.savings(k, buf, (*z, ""), (*z, x), m)) for m in ("vmaf", "ssim")]; print(f"  baseline {x or 'veryfast':25} CPU {three(a/b for a, b in zip(R.cpu(k, buf, (*z, x)), plain))}x VMAF {d[0]:5.1f}% SSIM {d[1]:5.1f}%")
            for v in versions:
                c = R.compare(k, buf, v); print(f"{v[0]:7} {'batching only' if v[1] == 'resume' else 'all fixes':13} {v[2]:17} CPU {three(c['cpu'])}x vs {c['base'] or 'veryfast'} {three(c['base_cpu'])}x: VMAF {med(c['vmaf'])} SSIM {med(c['ssim'])} PSNR {med(c['psnr'])} worst5% {med(c['worst5'])} | worst 5% of frames {c['worst'][0]:.2f} -> {c['worst'][1]:.2f}")
if __name__ == "__main__":
    table(Results(), [("batch12", b, x) for x in ("", "trellis=1") for b in ("resume", "all")])
