"""Judges the pass rules in */RULE.md on the final data, and checks whether the timing runs agree. Run: uv run python rules.py
The rules for ordinary x264 use are judged by hand from ordinary/report.py."""
import statistics as st
from match.report import BUFS, Results, load
from measure import interval, med, per_source
import pathlib

ROOT = pathlib.Path(__file__).parent
Z, ONLY, ALL = ("zero", "resume"), ("batch12", "resume"), ("batch12", "all")
T = "trellis=1"
GROUPS = ("ai", "clean")  # the four NTIA clips are shown in the reports but judged nowhere
IDEAS = {"first frame as P": f"{T}:firstp", "weaker MB-tree": f"{T}:qcomp=0.8", "shorter groups": f"{T}:bframes=1"}
CONFIRM = dict(quality=("confirm/confirm-quality.jsonl",), times=tuple(f"confirm/confirm-time{i}.jsonl" for i in (1, 2, 3)))

def name(k, buf): return f"{k:5} {'no cap' if buf is None else f'{buf} s':6}"
def say(ok): return "PASS" if ok else "fail"
def gain(v, bar): return st.median(v) >= bar and interval(v)[0] > 0
def average(c): return gain(c["vmaf"], 5) and gain(c["ssim"], 5)
def drop(c): return c["worst"][0] - c["worst"][1]
def short(v): return med(v).split(" (")[0]
def adds(R, k, buf, x): return R.savings(k, buf, (*ONLY, x), (*ALL, x), "vmaf")

def same_bytes(R):
    size = lambda c, v, x: sorted((r["rate"], r["bytes"]) for r in R.q[(c, None, *v, x)])
    return all(size(c, ONLY, x) == size(c, ALL, x) for k in GROUPS for c in R.clips[k] for x in ("", T))

def parts():
    print("\nparts/RULE.md, rule 1. A part gets credit for at least 1% at equal VMAF with the interval above zero")
    q = {}
    for r in load(ROOT / "parts/parts.jsonl"): q.setdefault((r["clip"], r["buf"], r["setup"], r["build"], ""), []).append(r)
    P = Results(); P.q = q
    for k in GROUPS:
        for buf in BUFS:
            v = {"batching": P.savings(k, buf, (*Z, ""), (*ONLY, ""), "vmaf")}
            if buf: v |= {n: P.savings(k, buf, (*ONLY, ""), ("batch12", b, ""), "vmaf") for n, b in (("fix 1", "f1"), ("fix 2", "f2"), ("fix 3", "f3"), ("all three", "all"))}
            print(" ", name(k, buf), "; ".join(f"{n} {short(x)} {say(gain(x, 1))}" for n, x in v.items()))

def matched(R, x, title):
    print(f"\n{title}")
    out = {}
    for k in GROUPS:
        for buf in BUFS:
            c = R.compare(k, buf, (*ALL, x)); out[k, buf] = average(c), buf is None or drop(c) <= 0.5
            worst = "bitrates differ" if buf is None else f"worst frames {-drop(c):+.2f} {say(drop(c) <= 0.5)}"
            print(" ", name(k, buf), f"VMAF {short(c['vmaf'])}, SSIM {short(c['ssim'])}: average {say(average(c))}; {worst}")
    return out

def within(R, k, buf, v):
    """The first form of the rule: baselines that cost within 3% of v, either way, in all three runs."""
    return [x for x in R.timed if all(abs(a / b - 1) <= 0.03 for a, b in zip(R.cpu(k, buf, (*Z, x)), R.cpu(k, buf, v)))]

def fixes(R, title):
    print(f"\n{title}\n  no cap: same bytes {say(same_bytes(R))}")
    out = {}
    for k in GROUPS:
        for buf in BUFS[1:]: v = adds(R, k, buf, T); out[k, buf] = gain(v, 1); print(" ", name(k, buf), f"the fixes add {short(v)} {say(out[k, buf])}")
    return out

def first(R):
    print("\nfirst/RULE.md. At 0.25 s: worst frames at most 0.5 lower, at least 5% saved, on AI and clean clips")
    for n, x in IDEAS.items():
        for k in GROUPS:
            c = R.compare(k, 0.25, (*ALL, x)); print(f"  {n:17} {k:5} worst frames {-drop(c):+.2f} {say(drop(c) <= 0.5)}; VMAF {short(c['vmaf'])}, SSIM {short(c['ssim'])}: average {say(average(c))}")

def nvenc(R):
    print("\nnvenc/RULE.md. At least 5% against the best NVENC mode at equal VMAF and SSIM, worst frames at most 1 lower")
    rows = load(ROOT / "nvenc/nvenc.jsonl"); modes = sorted({r["mode"] for r in rows}); by = {(r["clip"], r["buf"], r["rate"], r["mode"]): r for r in rows}
    for r in rows: R.q.setdefault((r["clip"], r["buf"], "nvenc", r["mode"], ""), []).append(r)
    twin = [all(by[(*k, f"ull-{m[3:]}")][f] == r[f] for f in ("bytes", "vmaf", "ssim", "worst5")) for (*k, m), r in by.items() if m.startswith("ll-")]
    print(f"  tune ull and ll gave the same size and quality in {sum(twin)} of {len(twin)} pairs, so there are four different modes")
    for k in GROUPS:
        for buf in BUFS[1:]:
            v = {m: {q: R.savings(k, buf, ("nvenc", m, ""), (*ALL, T), q) for q in ("vmaf", "ssim", "worst5")} for m in modes if m.startswith("ll-")}
            plain = {m: st.median(R.savings(k, buf, (*Z, ""), ("nvenc", m, ""), "vmaf")) for m in v}
            # "best" can be read in two ways: the mode batches save least against, or the mode that saves most against plain x264
            for how, m in (("hardest for batches", min(v, key=lambda m: st.median(v[m]["vmaf"]))), ("best against x264", max(plain, key=plain.get))):
                d = R.mean(k, buf, ("nvenc", m, ""), "worst5") - R.mean(k, buf, (*ALL, T), "worst5"); late = sum(r["late"] for c in R.clips[k] for r in R.q[(c, buf, "nvenc", m, "")])
                ok = gain(v[m]["vmaf"], 5) and gain(v[m]["ssim"], 5)
                print(" ", name(k, buf), f"{how:19} {m[3:]:8} VMAF {short(v[m]['vmaf'])}, SSIM {short(v[m]['ssim'])}: average {say(ok)}; worst frames {-d:+.2f} {say(d <= 1)}; NVENC frames that miss the buffer {late}")

def timing(R, title, ideas=False):
    """How far the CPU ratios of the three runs lie apart, and what happens when one run is left out."""
    keep = R.cost; spread = []
    for k in GROUPS:
        for buf in BUFS:
            plain = R.cpu(k, buf, (*Z, ""))
            for v in {key[2:] for c in keep for key in c if key[:2] == (k, buf)} - {(*Z, "")}: r = [a / b for a, b in zip(R.cpu(k, buf, v), plain)]; spread.append(100 * (max(r) / min(r) - 1))
    print(f"\n{title}: CPU time relative to plain veryfast, largest run against smallest: median {st.median(spread):.1f}% apart, at most {max(spread):.1f}%. CPU seconds per run {[round(sum(c.values())) for c in keep]}")
    versions = [(k, buf, (*ALL, x)) for k in GROUPS for buf in BUFS for x in (T, "")] + [(k, 0.25, (*ALL, x)) for k in GROUPS for x in IDEAS.values() if ideas]
    judge = lambda c, buf: (average(c), buf is None or drop(c) <= 0.5)
    full = {v: R.compare(*v) for v in versions}; changed = 0
    for out in range(3):
        R.cost = [c for i, c in enumerate(keep) if i != out]
        for v in versions:
            c = R.compare(*v); changed += judge(c, v[1]) != judge(full[v], v[1])
            if c["base"] != full[v]["base"]: print(f"  without run {out + 1} of 3, {name(*v[:2])} {v[2][2] or 'no trellis':9}: opponent {full[v]['base']} -> {c['base']}, VMAF {short(full[v]['vmaf'])} -> {short(c['vmaf'])}")
    R.cost = keep; print(f"  passes or fails that change when any one run is left out: {changed} of {3 * len(versions)}")

if __name__ == "__main__":
    M, C = Results(), Results(**CONFIRM)
    for r in load(ROOT / "first/first.jsonl"):
        if r["extra"] in IDEAS.values(): M.q.setdefault((r["clip"], r["buf"], *ALL, r["extra"]), []).append(r)
    parts()
    matched(M, "", "parts/RULE.md, rules 2 to 4. No trellis in the batches, opponent at most 3% dearer")
    for k in GROUPS:
        for buf in BUFS: print("   as first written, within 3% either way:", name(k, buf), "; ".join(f"{x} {short(M.savings(k, buf, (*Z, x), (*ALL, ''), 'vmaf'))}" for x in within(M, k, buf, (*ALL, ""))) or "no such baseline")
    m = matched(M, T, "parts/RULE.md, added rule. Trellis on both sides")
    print("  Read to the letter, the worst-frame rule here has no exception for 'no cap'. There the batched files are smaller, so their worst frames are lower:", ", ".join(f"{k} {-drop(M.compare(k, None, (*ALL, T))):+.2f}" for k in GROUPS))
    c = matched(C, T, "confirm/RULE.md, rules 1 and 2. Unused clips")
    fm = fixes(M, "Planner fixes, main test, trellis on both sides"); fc = fixes(C, "confirm/RULE.md, rule 3. Planner fixes, unused clips")
    print("\nMain test and unused clips agree?")
    for k in GROUPS:
        for buf in BUFS: print(" ", name(k, buf), "average", *(("agree," if m[k, buf][0] == c[k, buf][0] else "DISAGREE,"), say(m[k, buf][0]), "/", say(c[k, buf][0])), *(() if buf is None else ("| worst frames", "agree," if m[k, buf][1] == c[k, buf][1] else "DISAGREE,", say(m[k, buf][1]), "/", say(c[k, buf][1]), "| fixes", "agree," if fm[k, buf] == fc[k, buf] else "DISAGREE,", say(fm[k, buf]), "/", say(fc[k, buf]))))
    first(M); nvenc(M)
    timing(M, "Main test", ideas=True); timing(C, "Unused clips")
