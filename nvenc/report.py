"""NVENC's low-delay modes against the software baseline and batches of 12, at the same bitrates and buffers."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from measure import saving, interval
L = lambda p: [json.loads(l) for l in open(H.parent / p)]; mean = st.mean
N, P = L("nvenc/nvenc.jsonl"), L("parts/parts.jsonl"); ni, pi = {}, {}
for r in N: ni.setdefault((r["clip"], r["buf"], r["mode"]), []).append(r)
for r in P: pi.setdefault((r["clip"], r["buf"], r["setup"], r["build"]), []).append(r)
for r in L("match/match-quality.jsonl"):
    if r["extra"] == "trellis=1" and (r["setup"], r["build"]) in (("batch12", "all"), ("zero", "resume")): pi.setdefault((r["clip"], r["buf"], r["setup"], r["build"] + " trellis"), []).append(r)
def med(x): lo, hi = interval(x); return f"{st.median(x):5.1f} [{lo:.1f}, {hi:.1f}]"
for kind in ("ai", "std"):
    C = sorted({r["clip"] for r in N if r["clip"].startswith(kind)})
    if not C: continue
    for buf in (1.0, 0.25):
        print(f"\n== {kind} ({len(C)} clips), {buf} s buffer")
        for name, get in [("x264 zero delay", lambda c: pi[c, buf, "zero", "resume"]), ("x264 batches of 12, only batching", lambda c: pi[c, buf, "batch12", "resume"]), ("x264 batches of 12, all fixes", lambda c: pi[c, buf, "batch12", "all"]), ("x264 zero delay, trellis", lambda c: pi[c, buf, "zero", "resume trellis"]), ("x264 batches of 12, all, trellis", lambda c: pi[c, buf, "batch12", "all trellis"])]:
            rs = [r for c in C for r in get(c)]; print(f"{name:34} used {100*mean(r['bytes']*8/(81/16)/1000/r['rate'] for r in rs):.0f}% VMAF {mean(r['vmaf'] for r in rs):.2f} SSIM {mean(r['ssim'] for r in rs):.2f} worst 5% {mean(r['worst5'] for r in rs):.2f}")
        for m in sorted({r["mode"] for r in N}):
            rs = [r for c in C for r in ni[c, buf, m]]; line = f"NVENC {m:28} used {100*mean(r['bytes']*8/(81/16)/1000/r['rate'] for r in rs):.0f}% VMAF {mean(r['vmaf'] for r in rs):.2f} SSIM {mean(r['ssim'] for r in rs):.2f} worst 5% {mean(r['worst5'] for r in rs):.2f} overflow {sum(r['late'] for r in rs)} | batches of 12 save against it:"
            for b in ("all", "all trellis"):
                for q in ("vmaf", "ssim", "worst5"):
                    v = [x for c in C if (x := saving([(r["bytes"], r[q]) for r in ni[c, buf, m]], [(r["bytes"], r[q]) for r in pi[c, buf, "batch12", b]])) is not None]; line += f" {b} {q} {med(v)}"
            print(line)
