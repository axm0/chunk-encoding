"""Draws figures/*.png from the raw results. Run: uv run python figures.py"""
import json, pathlib, statistics as st
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from measure import saving, interval, kind as group, per_source
H = pathlib.Path(__file__).parent; OUT = H / "figures"; OUT.mkdir(exist_ok=True)
BLUE, ORANGE, AQUA, INK, SOFT, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "axes.edgecolor": GRID})
load = lambda p: [json.loads(l) for l in open(H / p)]
BUF = {None: "No cap", 1.0: "1 s buffer", 0.25: "0.25 s buffer"}; KIND = {"ai": "AI clips", "clean": "Clean clips"}
def clean(ax, title):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_title(title, loc="left", fontsize=10, color=INK)
def index(rows, *k):
    d = {}
    for r in rows: d.setdefault(tuple(r[x] for x in k), []).append(r)
    return d
def savings(ref, new, clips, q): return per_source({c: saving([(r["bytes"], r[q]) for r in ref(c)], [(r["bytes"], r[q]) for r in new(c)]) for c in clips})
def parts():
    ix = index(load("parts/parts.jsonl"), "clip", "setup", "build", "buf"); names = [("resume", "Batching only"), ("f1", "Batching + fix 1"), ("f2", "Batching + fix 2"), ("f3", "Batching + fix 3"), ("all", "Batching + all fixes")]
    fig, ax = plt.subplots(2, 3, figsize=(11, 5.2), sharex=True, sharey=True)
    for i, kind in enumerate(KIND):
        clips = sorted({k[0] for k in ix if group(k[0]) == kind})
        for j, buf in enumerate(BUF):
            a = ax[i][j]; clean(a, f"{KIND[kind]}, {BUF[buf].lower()}")
            for y, (b, n) in enumerate(names):
                v = savings(lambda c: ix[c, "zero", "resume", buf], lambda c: ix[c, "batch12", b, buf], clips, "vmaf"); m = st.median(v); lo, hi = interval(v)
                a.barh(y, m, height=0.5, color=BLUE); a.plot([lo, hi], [y, y], color=INK, lw=1.2); a.text(hi + 0.8, y, f"{m:.1f}%", va="center", color=INK)
            a.set_yticks(range(5), [n for _, n in names])
    ax[0][0].invert_yaxis(); [a.set_xlabel("Median bits saved at equal VMAF, %") for a in ax[1]]
    fig.suptitle("Batches of 12 against zero delay: most of the gain comes from batching itself", x=0.01, ha="left", fontsize=12); fig.text(0.01, 0.005, "Black lines: 95% interval for the median, resampling sources. CPU time is not matched here.", color=SOFT, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.02, 1, 0.98)); fig.savefig(OUT / "parts.png", dpi=150); plt.close(fig)
def matched(R, name, what):
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), sharex=True, sharey=True); rows = [(b, s, x) for b in BUF for s, x in (("batch12", "trellis=1"), ("batch12", ""))]
    for a, kind in zip(ax, KIND):
        clean(a, KIND[kind])
        for i, (buf, s, x) in enumerate(rows):
            c = R.compare(kind, buf, (s, "all", x)); y = i + 0.35 * (i // 2)
            for k, (m, col) in enumerate((("vmaf", BLUE), ("ssim", ORANGE))):
                v = st.median(c[m]); lo, hi = interval(c[m]); yy = y + (k - 0.5) * 0.36
                a.barh(yy, v, height=0.32, color=col, label={"vmaf": "Equal VMAF", "ssim": "Equal SSIM"}[m] if i == 0 else None); a.plot([lo, hi], [yy, yy], color=INK, lw=1.2); a.text(max(hi, v, 0) + 0.8, yy, f"{v:.1f}%", va="center", fontsize=9, color=INK, bbox=dict(facecolor="white", edgecolor="none", pad=1), zorder=5)
        a.axvline(0, color=SOFT, lw=1); a.axvline(5, color=SOFT, lw=1.5, ls=(0, (6, 4))); a.set_xlabel("Median bits saved, %"); a.set_yticks([i + 0.35 * (i // 2) for i in range(6)], [f"{BUF[b]}, {'trellis' if x else 'no trellis'} in batches" for b, _, x in rows])
    ax[0].invert_yaxis(); ax[0].set_xlim(right=39); fig.legend(*ax[1].get_legend_handles_labels(), frameon=False, loc="upper right", ncols=2, fontsize=9); fig.suptitle(f"Batches of 12 against the best zero-delay baseline at the same CPU time, {what}", x=0.01, ha="left", fontsize=12)
    fig.text(0.01, 0.005, "The baseline is the best one that costs at most 3% more CPU time, and may always use trellis. Dashed line: the 5% pass mark. Black lines: 95% interval for the median.", color=SOFT, fontsize=8.5); fig.tight_layout(rect=(0, 0.03, 1, 0.98)); fig.savefig(OUT / f"{name}-saving.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(9.5, 3), sharex=True, sharey=True)
    for a, kind in zip(ax, KIND):
        clean(a, KIND[kind])
        for y, buf in enumerate((1.0, 0.25)):
            b, n = R.compare(kind, buf, ("batch12", "all", "trellis=1"))["worst"]; a.plot([b, n], [y, y], color=GRID, lw=3, zorder=1)
            for v, col, l, dx in ((b, SOFT, "Baseline", 1), (n, BLUE, "Batches of 12", -1)): a.scatter(v, y, s=70, color=col, edgecolor="white", lw=1.5, zorder=2, label=l if y == 0 else None); a.annotate(f"{v:.2f}", (v, y), xytext=(0, 9), textcoords="offset points", ha="left" if v == max(b, n) else "right", fontsize=9)
        a.set_yticks((0, 1), ("1 s buffer", "0.25 s buffer")); a.set_ylim(1.5, -0.6); a.margins(x=0.16); a.set_xlabel("Mean VMAF of the worst 5% of frames")
    fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, loc="upper right", ncols=2, fontsize=9); fig.suptitle(f"Worst frames at the same target bitrates, trellis on both sides, {what}", x=0.01, ha="left", fontsize=11); fig.tight_layout(); fig.savefig(OUT / f"{name}-worst-frames.png", dpi=150); plt.close(fig)
def aq():
    """The first graph of the README: unused clips, the same AQ choice on both sides."""
    from aq.report import unused, ON, NO, OPP
    R = unused(); fig, ax = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True, sharey=True); rows = [(b, off) for b in (None, 1.0) for off in (True, False)]
    for a, kind in zip(ax, KIND):
        clean(a, KIND[kind])
        for i, (buf, off) in enumerate(rows):
            ref, new = (OPP, NO) if off else (("zero", "resume", R.compare(kind, buf, ON)["base"]), ON); y = i + 0.35 * (i // 2)
            for k, (m, col) in enumerate((("vmaf", BLUE), ("ssim", ORANGE))):
                d = R.savings(kind, buf, ref, new, m); v = st.median(d); lo, hi = interval(d); yy = y + (k - 0.5) * 0.36
                a.barh(yy, v, height=0.32, color=col, label={"vmaf": "Equal VMAF", "ssim": "Equal SSIM"}[m] if i == 0 else None); a.plot([lo, hi], [yy, yy], color=INK, lw=1.2); a.text(max(hi, v, 0) + 0.8, yy, f"{v:.1f}%", va="center", fontsize=9, color=INK, bbox=dict(facecolor="white", edgecolor="none", pad=1), zorder=5)
        a.axvline(0, color=SOFT, lw=1); a.set_xlabel("Median bits saved, %"); a.set_yticks([i + 0.35 * (i // 2) for i in range(4)], [f"{BUF[b]}, AQ {'off' if off else 'on (planned)'}" for b, off in rows])
    ax[0].invert_yaxis(); ax[0].set_xlim(right=39); fig.legend(*ax[1].get_legend_handles_labels(), frameon=False, loc="upper right", ncols=2, fontsize=9); fig.suptitle("Batches of 12 against one frame at a time, unused clips", x=0.01, ha="left", fontsize=12)
    fig.text(0.01, 0.005, "AQ: adaptive quantization, the same choice on both sides. CPU time is matched with AQ on and not yet measured with AQ off. Black lines: 95% interval for the median.", color=SOFT, fontsize=8.5); fig.tight_layout(rect=(0, 0.03, 1, 0.98)); fig.savefig(OUT / "aq-saving.png", dpi=150); plt.close(fig)
if __name__ == "__main__":
    from match.report import Results
    aq(); parts(); matched(Results(), "main", "main test, AQ on")
    if (H / "confirm/confirm-time3.jsonl").exists(): matched(Results(("confirm/confirm-quality.jsonl",), tuple(f"confirm/confirm-time{i}.jsonl" for i in (1, 2, 3))), "confirm", "unused clips, AQ on")
