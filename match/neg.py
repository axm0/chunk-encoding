"""Diagnostic, added after seeing that VMAF and SSIM disagree about trellis: the main versions again with VMAF NEG, which ignores gains that come from sharpening."""
import concurrent.futures as cf, glob, json, os, sys, threading
sys.path.insert(0, "."); from measure import *
V = [("zero", "resume", x) for x in ("", "trellis=1", "subme=3:trellis=1", "subme=4:trellis=1", "subme=4:ref=2:trellis=1", "subme=4", "subme=3:ref=2")] + [("batch12", b, x) for b in ("resume", "all") for x in ("", "trellis=1")]
def job(a):
    c, buf, r, (s, b, x) = a; o = f"tmp/g{threading.get_ident()}.264"; y = f"raw/{c}.yuv"; e = encode(b, y, s, buf, r, o, x); t = "settb=1/50,setpts=N"
    subprocess.run(["./ffmpeg", "-v", "error", "-threads", "1", "-i", o, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-i", y, "-filter_complex_threads", "1", "-lavfi", f"[0:v]{t}[a];[1:v]{t}[b];[a][b]libvmaf=model=version=vmaf_v0.6.1neg:log_fmt=json:log_path={o}.json:n_threads=1", "-f", "null", "-"], check=True, capture_output=True)
    v = [z["metrics"]["vmaf"] for z in json.load(open(o + ".json"))["frames"]]; os.remove(o + ".json"); assert len(v) == FRAMES
    return dict(clip=c, buf=buf, rate=r, setup=s, build=b, extra=x, bytes=e["bytes"], neg=st.mean(v), neg_worst5=worst(v))
if __name__ == "__main__":
    J = [(c[4:-4], buf, r, v) for c in sorted(glob.glob("raw/*/*.yuv")) for buf in (None, 1.0, 0.25) for r in rates(buf) for v in V]; print(len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(8) as ex, open("neg.jsonl", "w") as f:
        for r in ex.map(job, J): f.write(json.dumps(r) + "\n"); f.flush()
    print("NEG_DONE")
