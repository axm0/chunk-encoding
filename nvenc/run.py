"""NVENC H.264 in its low-delay modes at the same bitrates and buffers. The graphics card is locked for each short encode; no speeds are recorded because the card is shared."""
import concurrent.futures as cf, glob, json, os, sys, threading
sys.path.insert(0, "."); from measure import *
LOCK = os.path.expanduser("~/gpu.lock")
MODES = {f"{t}-{p}{'-2pass' if mp else ''}": ["-preset", p, "-tune", t, "-multipass", "fullres" if mp else "disabled"] for t in ("ull", "ll") for p in ("p4", "p7") for mp in (0, 1)}
def job(a):
    clip, mode, buf, r = a; o = f"tmp/n{threading.get_ident()}.264"; y = f"raw/{clip}.yuv"
    subprocess.run(["flock", LOCK, "./ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS), "-i", y, "-c:v", "h264_nvenc", *MODES[mode], "-rc", "cbr", "-b:v", f"{r}k", "-maxrate", f"{r}k", "-bufsize", f"{int(r*buf)}k",
                    "-bf", "0", "-g", "9999", "-no-scenecut", "1", "-rc-lookahead", "0", "-zerolatency", "1", "-delay", "0", "-spatial-aq", "1", "-profile:v", "high", "-f", "h264", o], check=True, capture_output=True)
    s = frame_sizes(o); return dict(clip=clip, mode=mode, buf=buf, rate=r, bytes=os.path.getsize(o), late=buffer_misses(s, r, buf), **quality(o, y))
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True); F = "nvenc.jsonl"; K = ("clip", "mode", "buf", "rate"); done = {tuple(json.loads(l)[k] for k in K) for l in open(F)} if os.path.exists(F) else set()
    J = [(c[4:-4], m, b, r) for c in sorted(glob.glob("raw/*/*.yuv")) for m in MODES for b in (1.0, 0.25) for r in KBPS]; J = [j for j in J if j not in done]; print(len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(6) as ex, open(F, "a") as f:
        for r in ex.map(job, J): f.write(json.dumps(r) + "\n"); f.flush()
    print("NVENC_DONE")
