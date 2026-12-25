"""The three first-frame ideas against the best baseline that costs at most 3% more CPU time, and against plain batches of 12."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from measure import saving, interval
L = lambda p: [json.loads(l) for l in open(H.parent / p)]
F, Q, T = L("first/first.jsonl"), [r for r in L("match/match-quality.jsonl") if r["setup"] == "zero"], [L(f"match/match-time{i}.jsonl") for i in (1, 2, 3)]
fi, qi = {}, {}
for r in F: fi.setdefault((r["clip"], r["buf"], r["extra"]), []).append(r)
for r in Q: qi.setdefault((r["clip"], r["buf"], r["extra"]), []).append(r)
EX = sorted({r["extra"] for r in Q}); mean = st.mean
def med(x): lo, hi = interval(x); return f"{st.median(x):5.1f} [{lo:.1f}, {hi:.1f}]"
MID = (25, 30, 700, 1200)  # the bitrates that all three timing runs cover
def cpu(t, kind, buf, key): return sum(r["cpu"] for r in t if r["rate"] in MID and r["buf"] == buf and r["clip"].startswith(kind) and (r["setup"], r["build"], r["extra"]) == key)
def cmp(C, ref, new, q): return [v for c in C if (v := saving([(r["bytes"], r[q]) for r in ref(c)], [(r["bytes"], r[q]) for r in new(c)])) is not None]
for kind in ("ai", "std"):
    C = sorted({r["clip"] for r in F if r["clip"].startswith(kind)})
    if not C: continue
    for buf in (0.25, 1.0):
        print(f"\n== {kind} ({len(C)} clips), {buf} s buffer; plain baseline worst 5% {mean(r['worst5'] for c in C for r in qi[c, buf, '']):.2f}")
        for x in ("", "firstp", "qcomp=0.8", "bframes=1"):
            t = [cpu(r, kind, buf, ("batch12", "all", x)) for r in T]; xs = {e: [cpu(r, kind, buf, ("zero", "resume", e)) for r in T] for e in EX}
            ok = [e for e in EX if all(a / y - 1 <= 0.03 for a, y in zip(xs[e], t))]; rs = [r for c in C for r in fi[c, buf, x]]
            head = f"{x or 'batches of 12':14} CPU {'/'.join(f'{a/b:.2f}' for a, b in zip(t, xs['']))}x used {100*mean(r['bytes']*8/(81/16)/1000/r['rate'] for r in rs):.0f}% first frame {mean(r['first_frame'] for r in rs):.2f} frames' bits, overflow {sum(r['late'] for r in rs)}, worst 5% {mean(r['worst5'] for r in rs):.2f}"
            if not ok: print(head, "| no baseline within 3%"); continue
            e = max(ok, key=lambda e: st.median(cmp(C, lambda c: qi[c, buf, ""], lambda c: qi[c, buf, e], "vmaf")) if e else 0); ref = lambda c: qi[c, buf, e]; new = lambda c: fi[c, buf, x]
            print(f"{head} | vs {e or 'veryfast'}: worst 5% {mean(r['worst5'] for c in C for r in ref(c)):.2f}, VMAF {med(cmp(C, ref, new, 'vmaf'))} SSIM {med(cmp(C, ref, new, 'ssim'))} worst5% {med(cmp(C, ref, new, 'worst5'))}")
