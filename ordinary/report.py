"""Reads res.jsonl and prints the ordinary-x264 table and whether each build meets RULE.md."""
import json, statistics as st, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); from measure import saving, interval
R = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("res.jsonl"))]
LONG = ("big_buck_bunny_720p24", "elephants_dream_720p24"); m = lambda x: st.mean(x) if x else float("nan")
ix = {(r["clip"], r["preset"], r["threads"], r["mode"], r["rate"], r["build"]): r for r in R}
# CPU time is only shown for B: stock and B ran under the same conditions, the other two did not (see RULE.md)
def group(name, preset, threads, modes, clips):
    for b in ("A", "B", "AB"):
        P = [(ix[(*k[:5], "stock")], r) for k, r in ix.items() if k[5] == b and k[1] == preset and k[2] == threads and k[3] in modes and (k[0] in LONG) == (clips == "long")]
        if not P: continue
        cl = sorted({s["clip"] for s, _ in P}); sv = {}
        for q in ("vmaf", "ssim", "psnr", "worst5"):
            sv[q] = []
            for c in cl:
                v = [saving([(s["kbps"], s[q]) for s, r in P if s["clip"] == c and s["mode"] == mo], [(r["kbps"], r[q]) for s, r in P if s["clip"] == c and s["mode"] == mo]) for mo in modes]
                v = [x for x in v if x is not None]; sv[q] += [m(v)] if v else []
        lo, hi = interval(sv["vmaf"]); miss = lambda i: m([abs(p[i]["kbps"] / p[i]["rate"] - 1) * 100 for p in P])
        cbr = modes[0].startswith("cbr")
        print(f"{name:22} {preset:8} {b:2} n={len(P):3} save VMAF {st.median(sv['vmaf']):5.2f}% [{lo:.2f},{hi:.2f}] worst clip {min(sv['vmaf']):5.2f}  SSIM {st.median(sv['ssim']):5.2f}  PSNR {st.median(sv['psnr']):5.2f}  worst5 {st.median(sv['worst5']):5.2f} |"
              + (f" miss {miss(0):.2f}->{miss(1):.2f}% |" if cbr else "") + f" same target: kbps {m([100*(r['kbps']/s['kbps']-1) for s,r in P]):+.2f}% VMAF {m([r['vmaf']-s['vmaf'] for s,r in P]):+.3f} worst5 {m([r['worst5']-s['worst5'] for s,r in P]):+.3f} worst {m([r['worst']-s['worst'] for s,r in P]):+.3f} | overflow {sum(s['under'] for s,_ in P)}->{sum(r['under'] for _,r in P)}" + (f" CPU {100*(sum(r['cpu'] for _,r in P)/sum(s['cpu'] for s,_ in P)-1):+.1f}%" if b == "B" else ""))
print(len(R), "encodes")
for p in ("medium", "veryfast"):
    group("short, capped CBR", p, 1, ("cbr0.5", "cbr1", "cbr2"), "short"); group("short, CRF 23 capped", p, 1, ("crf23cap",), "short"); group("short, 4 threads", p, 4, ("cbr1",), "short"); group("long", p, 1, ("cbr1", "cbr2"), "long"); group("long, 4 threads", p, 4, ("cbr1",), "long")
