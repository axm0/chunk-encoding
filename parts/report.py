"""Reads parts.jsonl: what batching alone saves, what each planner fix adds, on AI clips, clean clips and the NTIA clips."""
import json, statistics as st, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); from measure import saving, med, kind, per_source, KINDS
R = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("parts.jsonl"))]; ix = {}
for r in R: ix.setdefault((r["clip"], r["setup"], r["build"], r["buf"]), []).append(r)
mean = st.mean; NAMES = {"resume": "batching only", "f1": "+ fix 1", "f2": "+ fix 2", "f3": "+ fix 3", "all": "+ all three"}
def curve(c, s, b, buf, q): return [(r["bytes"], r[q]) for r in ix[c, s, b, buf]]
if __name__ == "__main__":
    print(len(R), "encodes; most frames held after a batch:", max(r["held"] for r in R), "; overflows:", sum(r["under"] for r in R))
    for k in KINDS:
        C = sorted({r["clip"] for r in R if kind(r["clip"]) == k})
        if not C: continue
        for buf in (None, 1.0, 0.25):
            print(f"\n== {KINDS[k]} ({len(per_source(dict.fromkeys(C, 0)))} sources, {len(C)} clips), {'no cap' if buf is None else f'{buf} s buffer'}. Percent saved against zero delay, median [95%] (lowest to highest source); 'adds' is against batching only")
            for s, b in [("zero", "resume")] + [(s, b) for s in ("batch4", "batch12") for b in NAMES]:
                rs = [r for c in C for r in ix[c, s, b, buf]]; use = "" if buf is None else f"used {100*mean(r['bytes']*8/(81/16)/1000/r['rate'] for r in rs):.0f}% "
                base = f"{s:8}{NAMES[b] if s != 'zero' else 'baseline':14} {use}VMAF {mean(r['vmaf'] for r in rs):.2f} worst5% {mean(per_source({c: mean(r['worst5'] for r in ix[c, s, b, buf]) for c in C})):.2f}"
                if s != "zero":
                    d = {}
                    for q in ("vmaf", "ssim", "psnr", "worst5"): d[q] = per_source({c: saving(curve(c, "zero", "resume", buf, q), curve(c, s, b, buf, q)) for c in C})
                    base += f" | VMAF {med(d['vmaf'])} SSIM {med(d['ssim'])} PSNR {med(d['psnr'])} worst5% {med(d['worst5'])}"
                    if b != "resume":
                        a = per_source({c: saving(curve(c, s, "resume", buf, "vmaf"), curve(c, s, b, buf, "vmaf")) for c in C}); base += f" | adds {med(a)}"
                        if buf is None: base += f" same bytes: {all(x['bytes']==y['bytes'] for c in C for x, y in zip(sorted(ix[c,s,'resume',buf],key=lambda r:r['rate']), sorted(ix[c,s,b,buf],key=lambda r:r['rate'])))}"
                print(base)
