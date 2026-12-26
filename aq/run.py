"""Adaptive quantization off. Run inside work/ (main-test clips) or work/confirm/ (unused clips): x264, or nvenc (main-test clips, needs an NVIDIA card)."""
import concurrent.futures as cf, glob, json, os, sys, threading
sys.path.insert(0, "."); from measure import *
SET = "confirm" if os.path.basename(os.getcwd()) == "confirm" else "main"; OFF = ":aq-mode=0"
V = [("zero", "resume", "trellis=1" + OFF), ("batch12", "all", "trellis=1" + OFF)] + ([("zero", "resume", "subme=3:ref=2:trellis=1" + OFF)] if SET == "confirm" else [])
def x264(a):
    c, buf, r, (s, b, x) = a; y = f"raw/{c}.yuv"; o = f"tmp/a{threading.get_ident()}.264"; e = encode(b, y, s, buf, r, o, x)
    return dict(clip=c, setup=s, build=b, extra=x, buf=buf, rate=r, **e, **quality(o, y))
def nvenc(a):
    c, buf, r, mode = a; y = f"raw/{c}.yuv"; o = f"tmp/a{threading.get_ident()}.264"
    subprocess.run(["flock", os.path.expanduser("~/gpu.lock"), "./ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS), "-i", y, "-c:v", "h264_nvenc", "-preset", "p7", "-tune", "ll", "-rc", "cbr", "-b:v", f"{r}k", "-maxrate", f"{r}k", "-bufsize", f"{int(r * buf)}k",
                    "-bf", "0", "-g", "9999", "-no-scenecut", "1", "-rc-lookahead", "0", "-zerolatency", "1", "-delay", "0", "-multipass", "fullres" if "2pass" in mode else "disabled", "-spatial-aq", "0", "-profile:v", "high", "-f", "h264", o], check=True, capture_output=True)
    return dict(clip=c, mode=mode, buf=buf, rate=r, bytes=os.path.getsize(o), late=buffer_misses(frame_sizes(o), r, buf), **quality(o, y))
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True); clips = sorted(c[4:-4] for c in glob.glob("raw/*/*.yuv")); job, name, vs = (nvenc, "nvenc", ("ll-p7-aq0", "ll-p7-2pass-aq0")) if sys.argv[1] == "nvenc" else (x264, SET, V)
    J = [(c, b, r, v) for c in clips for b in ((None, 1.0, 0.25) if name == "confirm" else (1.0, 0.25)) for r in rates(b) for v in vs]; print(len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(4) as ex, open(f"aq-{name}.jsonl", "w") as f:
        for r in ex.map(job, J): f.write(json.dumps(r) + "\n"); f.flush()
