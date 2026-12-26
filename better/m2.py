"""Shared measuring code: encode in batches, compare with the source, and turn rate/quality points into bits saved."""
import json, math, os, re, statistics as st, subprocess
import numpy as np
from scipy.interpolate import PchipInterpolator

W, H, FPS, FRAMES = 832, 480, 16, 81
COMMON = "sliced-threads=0:sync-lookahead=0:keyint=infinite:scenecut=0:force-cfr=1:"
ZERO = COMMON + "bframes=0:rc-lookahead=0:mbtree=0"
# name: x264 options, frames in the first batch, frames in each later batch (0 = no batches)
SETUPS = {"zero": (ZERO, 0, 0),
          "batch4": (COMMON + "bframes=2:rc-lookahead=3:mbtree=1:b-adapt=1", 1, 4),
          "batch12": (COMMON + "bframes=3:rc-lookahead=11:mbtree=1:b-adapt=1", 9, 12)}
CRFS, KBPS = (20, 25, 30, 35), (400, 700, 1200, 2000)

def options(setup, buf, rate, extra=""):
    """x264 options for a setup. buf is the buffer in seconds; None means no cap, and rate is then a CRF."""
    o = SETUPS[setup][0] + (":" + extra if extra else "")
    return o if buf is None else f"{o}:bitrate={rate}:vbv-maxrate={rate}:vbv-bufsize={int(rate * buf)}"

def rates(buf): return CRFS if buf is None else KBPS

def encode(build, clip, setup, buf, rate, out, extra="", preset="veryfast", core=None):
    """Returns size in bytes, most frames held back after a batch, CPU seconds and buffer overflows."""
    _, first, n = SETUPS[setup]; parts = [x for x in extra.split(":") if x]; env = dict(os.environ)
    if "firstp" in parts: parts.remove("firstp"); extra = ":".join(parts); env["FIRSTP"] = "1"  # ours, not an x264 option
    cmd = [f"./enc-{build}", clip, W, H, preset, rate if buf is None else 25, options(setup, buf, rate, extra), first, n, out]
    r = subprocess.run((["taskset", "-c", str(core)] if core is not None else []) + list(map(str, cmd)), check=True, capture_output=True, text=True, env=env)
    given, got, held, cpu = r.stdout.split()
    if int(given) != FRAMES or got != given: raise RuntimeError(f"{given} frames in, {got} out: {cmd}")
    return dict(bytes=os.path.getsize(out) if out != "/dev/null" else 0, held=int(held), cpu=float(cpu), under=r.stderr.count("underflow"))

def field(path, key): return [float(l.split(key)[1].split()[0]) for l in open(path)]

def worst(v, share=0.05):
    """Mean of the worst share of frames, at least one frame."""
    n = max(1, round(len(v) * share)); return sum(sorted(v)[:n]) / n

def quality(stream, clip, frames=FRAMES):
    """VMAF, SSIM (dB) and PSNR (dB) against the source, and the worst frames' VMAF. Refuses a wrong frame count."""
    t = "settb=1/50,setpts=N,split=3"
    subprocess.run(["./ffmpeg", "-v", "error", "-threads", "1", "-i", stream, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-i", clip, "-filter_complex_threads", "1", "-lavfi",
                    f"[0:v]{t}[a][b][e];[1:v]{t}[c][d][f];[a][c]libvmaf=log_fmt=json:log_path={stream}.json:n_threads=1;[b][d]ssim=stats_file={stream}.ssim;[e][f]psnr=stats_file={stream}.psnr", "-f", "null", "-"], check=True, capture_output=True)
    v = [x["metrics"]["vmaf"] for x in json.load(open(stream + ".json"))["frames"]]
    s, p = field(stream + ".ssim", "All:"), field(stream + ".psnr", "mse_avg:")
    for e in (".json", ".ssim", ".psnr"): os.remove(stream + e)
    if not len(v) == len(s) == len(p) == frames: raise RuntimeError(f"compared {len(v)}, {len(s)}, {len(p)} frames, not {frames}")
    return dict(vmaf=st.mean(v), ssim=-10 * math.log10(1 - st.mean(s)), psnr=10 * math.log10(255 ** 2 / st.mean(p)), worst5=worst(v), worst=min(v))

def saving(ref, new):
    """Percent fewer bits for the same quality. Each side is a list of (bytes, quality). None if the qualities don't overlap."""
    f, ends = [], []
    for z in (ref, new):
        z = sorted((q, math.log(b)) for b, q in z); keep = [z[0]]
        for q, b in z[1:]:
            if q > keep[-1][0] + 1e-9: keep.append((q, b))
        if len(keep) < 2: return None
        f.append(PchipInterpolator(*zip(*keep))); ends.append((keep[0][0], keep[-1][0]))
    lo, hi = max(e[0] for e in ends), min(e[1] for e in ends)
    if hi <= lo: return None
    return -(math.exp((f[1].integrate(lo, hi) - f[0].integrate(lo, hi)) / (hi - lo)) - 1) * 100

NTIA = ("aspen", "red_kayak", "west_wind_easy", "touchdown_pass")  # compressed frame by frame when they were recorded
KINDS = {"ai": "AI clips", "clean": "clean clips", "ntia": "NTIA clips, recorded with compression"}

def kind(clip):
    """Which group a clip such as ai/07 or std/bunny400 belongs to."""
    a, b = clip.split("/"); return "ai" if a == "ai" else "ntia" if b in NTIA else "clean"

def source(clip):
    """Clips cut from one film are one source: std/bunny400 and std/bunny800 are both std/bunny."""
    return re.sub(r"(bunny|elephants)\d+$", r"\1", clip)

def per_source(values):
    """One number per source, the mean of its clips. values maps clip to a number, or to None if there is none."""
    d = {}
    for c, v in values.items():
        if v is not None: d.setdefault(source(c), []).append(v)
    return [st.mean(v) for v in d.values()]

def med(x):
    """Median over sources, its 95% interval, and the range between sources."""
    lo, hi = interval(x); return f"{st.median(x):.1f} [{lo:.1f}, {hi:.1f}] ({min(x):.1f} to {max(x):.1f})"

def interval(x, seed=0):
    """95% interval for the median over sources, by resampling sources."""
    m = np.median(np.random.default_rng(seed).choice(x, (10000, len(x))), axis=1); return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

def frame_sizes(stream, ext="h264"):
    """Bytes of each frame in coding order, read from the finished stream."""
    out = subprocess.run(["./ffprobe", "-v", "error", "-f", ext, "-show_entries", "packet=size", "-of", "csv=p=0", stream], check=True, capture_output=True, text=True).stdout
    return [int(x.strip(",")) for x in out.split()]

def buffer_misses(sizes, kbps, seconds, fps=FPS, start=0.9):
    """Independent check of the cap: frames that arrive too late when the receiver's buffer starts 90% full (x264's default)."""
    size = kbps * 1000 * seconds; fill = size * start; late = 0
    for b in sizes:
        fill -= b * 8
        if fill < -1: late += 1; fill = 0
        fill = min(size, fill + kbps * 1000 / fps)
    return late
