"""Picks, for each batch size and buffer, the best baseline whose measured CPU time is within 3% in every timing run, then compares quality."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path[:0] = [str(H.parent), str(H.parent / "parts")]; from measure import saving, interval
L = lambda p: [json.loads(l) for l in open(p)]
T = [L(H / f"match-time{i}.jsonl") for i in (1, 2, 3)]; QA = L(H / "match-quality.jsonl"); Q = [r for r in QA if r["setup"] == "zero"]; P = [r for r in L(H.parent / "parts/parts.jsonl") if r["setup"] != "zero"]
qi = {}; pi = {}
for r in Q: qi.setdefault((r["clip"], r["buf"], r["extra"]), []).append(r)
for r in P: pi.setdefault((r["clip"], r["buf"], r["setup"], r["build"], ""), []).append(r)
for r in QA:
    if r["setup"] != "zero": pi.setdefault((r["clip"], r["buf"], r["setup"], r["build"], r["extra"]), []).append(r)
def med(x): lo, hi = interval(x); return f"{st.median(x):5.1f} [{lo:.1f}, {hi:.1f}]"
MID = (25, 30, 700, 1200)  # the bitrates that all three timing runs cover
def cpu(run, buf, key, kind): return sum(r["cpu"] for r in run if r["rate"] in MID and r["buf"] == buf and r["clip"].startswith(kind) and (r["setup"], r["build"], r["extra"]) == key)
EX = sorted({r["extra"] for r in Q}); kinds = [k for k in ("ai", "std") if any(r["clip"].startswith(k) for r in Q)]
for kind in kinds:
    C = sorted({r["clip"] for r in Q if r["clip"].startswith(kind)})
    for buf in (None, 1.0, 0.25):
        z = [cpu(t, buf, ("zero", "resume", ""), kind) for t in T]
        print(f"\n== {kind} ({len(C)} clips), {'no cap' if buf is None else f'{buf} s buffer'}")
        xs = {x: [cpu(t, buf, ("zero", "resume", x), kind) for t in T] for x in EX}
        gain = {x: st.median([v for c in C if (v := saving([(r["bytes"], r["vmaf"]) for r in qi[c, buf, ""]], [(r["bytes"], r["vmaf"]) for r in qi[c, buf, x]])) is not None]) for x in EX}
        print("baselines, CPU x and VMAF saving: " + "; ".join(f"{x or 'veryfast'} {st.median(a/b for a, b in zip(xs[x], z)):.2f}x {gain[x]:.1f}%" for x in sorted(EX, key=lambda x: xs[x][0])))
        for bx in ("", "trellis=1", "subme=3:trellis=1"):
            for s, b in [(s, b) for s in ("batch4", "batch12") for b in ("resume", "all")]:
                if (C[0], buf, s, b, bx) not in pi: continue
                t = [cpu(r, buf, (s, b, bx), kind) for r in T]; ok = [x for x in EX if all(abs(a / y - 1) <= 0.03 for a, y in zip(xs[x], t))]; head = f"{s} {b:6} {bx:17} CPU " + "/".join(f"{a/y:.2f}" for a, y in zip(t, z)) + "x"
                if not ok: print(head, "no baseline within 3%; nearest", min(EX, key=lambda x: max(abs(a / y - 1) for a, y in zip(xs[x], t)))); continue
                x = max(ok, key=lambda x: gain[x]); d = {}
                for q in ("vmaf", "ssim", "psnr", "worst5"): d[q] = [v for c in C if (v := saving([(r["bytes"], r[q]) for r in qi[c, buf, x]], [(r["bytes"], r[q]) for r in pi[c, buf, s, b, bx]])) is not None]
                w = lambda D: st.mean(r["worst5"] for c in C for r in D(c))
                print(f"{head} vs {x or 'veryfast'} ({'/'.join(f'{100*(a/y-1):+.1f}%' for a, y in zip(xs[x], t))}): VMAF {med(d['vmaf'])} worst clip {min(d['vmaf']):.1f} SSIM {med(d['ssim'])} PSNR {med(d['psnr'])} worst5% {med(d['worst5'])} | worst 5% of frames {w(lambda c: qi[c, buf, x]):.2f} -> {w(lambda c: pi[c, buf, s, b, bx]):.2f}")
