"""Reads the frame types of each clip's earlier compression from its pixels. P-frames come out a little sharper than the B-frames next to them.
Picks the most likely sequence of P-frames, 1 to 4 frames apart. Checked against the real frame types of six clips: 126 of 129 I- and P-frames found, 2 wrong (frame-types.txt). Run inside work/."""
import glob, json, numpy as np
W, H, N = 832, 480, 81; S = W * H * 3 // 2; ENDS = [8 + 12 * k for k in range(6)]
def sharp(y): return np.abs(4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:]).mean()
for d in ("raw/ai", "raw/std", "confirm/raw/ai", "confirm/raw/clean"):
    for f in sorted(glob.glob(d + "/*.yuv")):
        x = np.fromfile(f, np.uint8).reshape(N, S)[:, :W * H].reshape(N, H, W).astype(np.int16); s = np.array([sharp(y) for y in x]); r = np.full(N, np.nan)
        for i in range(2, N - 2): r[i] = s[i] / ((s[i - 2] + 2 * s[i - 1] + 2 * s[i + 1] + s[i + 2]) / 6)
        z = np.nan_to_num((r - np.nanmean(r)) / np.nanstd(r)); best = {0: (0, [0])}
        for i in range(1, N): best[i] = max((best[j][0] + (z[i] - 0.6 if i < N - 2 else 0) - (0 if i - j == 4 else 1.0), best[j][1] + [i]) for j in range(max(0, i - 4), i))
        P = set(best[N - 1][1]); p = [r[i] for i in range(2, N - 2) if i in P]; b = [r[i] for i in range(2, N - 2) if i not in P]
        print(json.dumps(dict(clip=f[:-4], types="I" + "".join("P" if i in P else "B" for i in range(1, N)), sharper=round(float(np.mean(p) - np.mean(b)), 4), score=round(best[N - 1][0], 1), mod4=[round(float(np.nanmean(r[k::4])), 4) for k in range(4)], batch_ends_on_p=[sum(e + k in P for e in ENDS) for k in range(4)])), flush=True)
