"""NVENC's low-delay modes against the software baseline and batches of 12, at the same bitrates and buffers."""
import json, statistics as st, sys, pathlib
H = pathlib.Path(__file__).parent; sys.path.insert(0, str(H.parent)); from measure import saving, med, kind, per_source, KINDS
L = lambda p: [json.loads(l) for l in open(H.parent / p)]; mean = lambda C, get, f: st.mean(per_source({c: st.mean(f(r) for r in get(c)) for c in C}))  # clips from one film count once, as everywhere else
used, field = lambda r: 100 * r["bytes"] * 8 / (81 / 16) / 1000 / r["rate"], lambda q: lambda r: r[q]
def line_of(C, get): return f"used {mean(C, get, used):.0f}% VMAF {mean(C, get, field('vmaf')):.2f} SSIM {mean(C, get, field('ssim')):.2f} worst 5% {mean(C, get, field('worst5')):.2f}"
N, P = L("nvenc/nvenc.jsonl"), L("parts/parts.jsonl"); ni, pi = {}, {}
for r in N: ni.setdefault((r["clip"], r["buf"], r["mode"]), []).append(r)
for r in P: pi.setdefault((r["clip"], r["buf"], r["setup"], r["build"]), []).append(r)
for r in L("match/match-quality.jsonl"):
    if r["extra"] == "trellis=1" and (r["setup"], r["build"]) in (("batch12", "all"), ("zero", "resume")): pi.setdefault((r["clip"], r["buf"], r["setup"], r["build"] + " trellis"), []).append(r)
for k in KINDS:
    C = sorted({r["clip"] for r in N if kind(r["clip"]) == k})
    if not C: continue
    for buf in (1.0, 0.25):
        print(f"\n== {KINDS[k]} ({len(per_source(dict.fromkeys(C, 0)))} sources, {len(C)} clips), {buf} s buffer")
        for name, get in [("x264 zero delay", lambda c: pi[c, buf, "zero", "resume"]), ("x264 batches of 12, only batching", lambda c: pi[c, buf, "batch12", "resume"]), ("x264 batches of 12, all fixes", lambda c: pi[c, buf, "batch12", "all"]), ("x264 zero delay, trellis", lambda c: pi[c, buf, "zero", "resume trellis"]), ("x264 batches of 12, all, trellis", lambda c: pi[c, buf, "batch12", "all trellis"])]:
            print(f"{name:34} {line_of(C, get)}")
        for m in sorted({r["mode"] for r in N}):
            rs = [r for c in C for r in ni[c, buf, m]]; line = f"NVENC {m:28} {line_of(C, lambda c: ni[c, buf, m])} overflow {sum(r['late'] for r in rs)} | batches of 12 save against it:"
            for b in ("all", "all trellis"):
                for q in ("vmaf", "ssim", "worst5"):
                    v = per_source({c: saving([(r["bytes"], r[q]) for r in ni[c, buf, m]], [(r["bytes"], r[q]) for r in pi[c, buf, "batch12", b]]) for c in C}); line += f" {b} {q} {med(v)}"
            print(line)
