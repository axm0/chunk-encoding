"""Judges RULE.md from the saved results: judge.py capped.jsonl [svt.jsonl]"""
import json, sys; from m2 import *
D = {}
for p in sys.argv[1:]:
    for l in open(p): d = json.loads(l); D.setdefault((d["buf"], d["name"]), {}).setdefault(d["clip"], []).append(d)
unit = lambda c: "ai/" + c.split("/")[1] if c[0] == "k" else c
GROUPS = {"AI (3 cuts)": lambda c: c[0] == "k", "uncompressed, all 20": lambda c: c[0] != "k", "  7 new clips": lambda c: c.startswith("tum"), "  13 confirm clips": lambda c: c.startswith("clean")}
def units(v):
    d = {}
    for c, x in v.items():
        if x is not None: d.setdefault(unit(c), []).append(x)
    return {k: st.mean(x) for k, x in d.items()}
def save(R, X, C, q):
    # Never average just the favorable subset of offsets or sources.
    comparisons = {}
    for c in C:
        for side in (R, X):
            if c not in side or len(side[c]) != 4 or len({r["rate"] for r in side[c]}) != 4:
                raise ValueError(f"{c}: expected four distinct rate points per encoder")
        value = saving([(r["bytes"], r[q]) for r in R[c]], [(r["bytes"], r[q]) for r in X[c]])
        if value is None:
            raise ValueError(f"{c}: no shared {q} range for {R[c][0]['name']} and {X[c][0]['name']}")
        comparisons[c] = value
    return units(comparisons)
def mean(X, C, f): return st.mean(units({c: st.mean(f(r) for r in X[c]) for c in C}).values())
used = lambda r: 100 * r["bytes"] * 8 / (r["n"] / 16) / 1000 / r["rate"]
for buf in sorted({b for b, _ in D}, reverse=True):
    names = [n for b, n in D if b == buf]
    for g, f in GROUPS.items():
        C = sorted(c for c in D[buf, "z plain"] if f(c)); print(f"\n=== buffer {buf} s, {g}, {len(C)} files")
        opp = {}
        for fam in ("z ", "svt"):
            O = [n for n in names if n.startswith(fam)]
            if not O: continue
            sc = {n: st.median(save(D[buf, O[0]], D[buf, n], C, "vmaf").values()) for n in O}; opp[fam] = max(sc, key=sc.get); print("  ", fam, "ranking at equal VMAF:", ", ".join(f"{n} {v:.1f}" for n, v in sorted(sc.items(), key=lambda x: -x[1])[:6]))
        for v in ("b three", "b one", "b three no lookahead"):
            if (buf, v) not in D: continue
            for fam, o in opp.items():
                R, X = D[buf, o], D[buf, v]; line = f"{v:22} against {o:16}"; ok = True
                for q in ("vmaf", "ssim"):
                    s = save(R, X, C, q); x = list(s.values()); lo, hi = interval(x); ok &= st.median(x) >= 5 and lo > 0; w = min(s, key=s.get); line += f" | {q} {st.median(x):.1f} [{lo:.1f}, {hi:.1f}], worst {w} {s[w]:.1f}"
                a, b = mean(R, C, lambda r: r["worst5"]), mean(X, C, lambda r: r["worst5"]); ub, ua = mean(X, C, used) if buf else 0, mean(R, C, used) if buf else 0; ls = lambda Z: 100 * sum(r["late"] for c in C for r in Z[c]) / sum(r["n"] for c in C for r in Z[c])
                line += f" | worst frames {a:.2f} to {b:.2f} ({b-a:+.2f}) | bits used {ua:.1f} to {ub:.1f}% | late {ls(R):.2f} to {ls(X):.2f}%"
                print(line + (f" || average {'PASS' if ok else 'fail'}, worst {'PASS' if b >= a else 'level' if b >= a-.25 else 'fail'}, bits {'PASS' if ub <= ua*1.01 and ls(X) <= ls(R)+.2 else 'fail'}" if buf else ""))
