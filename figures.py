"""Draws figures/*.png from the raw results. Run: uv run python figures.py"""
import json, pathlib, statistics as st
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from measure import saving, interval
H = pathlib.Path(__file__).parent; OUT = H / "figures"; OUT.mkdir(exist_ok=True)
BLUE, ORANGE, AQUA, INK, SOFT, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "axes.edgecolor": GRID})
load = lambda p: [json.loads(l) for l in open(H / p)]
BUF = {None: "No cap", 1.0: "1 s buffer", 0.25: "0.25 s buffer"}; KIND = {"ai": "AI clips", "std": "Clean clips"}
def clean(ax, title):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_title(title, loc="left", fontsize=10, color=INK)
def index(rows, *k):
    d = {}
    for r in rows: d.setdefault(tuple(r[x] for x in k), []).append(r)
    return d
def savings(ref, new, clips, q): return [v for c in clips if (v := saving([(r["bytes"], r[q]) for r in ref(c)], [(r["bytes"], r[q]) for r in new(c)])) is not None]
def parts():
    ix = index(load("parts/parts.jsonl"), "clip", "setup", "build", "buf"); names = [("resume", "Batching only"), ("f1", "Batching + fix 1"), ("f2", "Batching + fix 2"), ("f3", "Batching + fix 3"), ("all", "Batching + all fixes")]
    fig, ax = plt.subplots(2, 3, figsize=(11, 5.2), sharex=True, sharey=True)
    for i, kind in enumerate(KIND):
        clips = sorted({k[0] for k in ix if k[0].startswith(kind)})
        for j, buf in enumerate(BUF):
            a = ax[i][j]; clean(a, f"{KIND[kind]}, {BUF[buf].lower()}")
            for y, (b, n) in enumerate(names):
                v = savings(lambda c: ix[c, "zero", "resume", buf], lambda c: ix[c, "batch12", b, buf], clips, "vmaf"); m = st.median(v); lo, hi = interval(v)
                a.barh(y, m, height=0.5, color=BLUE); a.plot([lo, hi], [y, y], color=INK, lw=1.2); a.text(hi + 0.8, y, f"{m:.1f}%", va="center", color=INK)
            a.set_yticks(range(5), [n for _, n in names])
    ax[0][0].invert_yaxis(); [a.set_xlabel("Median bits saved at equal VMAF, %") for a in ax[1]]
    fig.suptitle("Batches of 12 against zero delay: almost all of the gain comes from batching itself", x=0.01, ha="left", fontsize=12); fig.text(0.01, 0.005, "Black lines: 95% interval for the median, resampling clips. CPU time is not matched here.", color=SOFT, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.02, 1, 0.98)); fig.savefig(OUT / "parts.png", dpi=150); plt.close(fig)
if __name__ == "__main__": parts()
