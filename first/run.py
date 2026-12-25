"""The three ideas for a cheaper first frame, next to batches of 12 without them. Appends to first.jsonl."""
import concurrent.futures as cf, glob, json, os, sys, threading
sys.path.insert(0, "."); from measure import *
def job(a):
    clip, x, buf, r = a; o = f"tmp/i{threading.get_ident()}.264"; e = encode("all", f"raw/{clip}.yuv", "batch12", buf, r, o, x); s = frame_sizes(o)
    starts = sum(s[i] for i in range(9, FRAMES, 12)) / len(range(9, FRAMES, 12))  # first coded frame of each later batch
    return dict(clip=clip, extra=x, buf=buf, rate=r, **e, late=buffer_misses(s, r, buf), first_frame=starts * 8 / (r * 1000 / FPS), **quality(o, f"raw/{clip}.yuv"))
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True); F = "first.jsonl"; K = ("clip", "extra", "buf", "rate"); done = {tuple(json.loads(l)[k] for k in K) for l in open(F)} if os.path.exists(F) else set()
    J = [(c[4:-4], x, b, r) for c in sorted(glob.glob("raw/*/*.yuv")) for t in ("", "trellis=1") for x in (t, *(":".join(filter(None, (t, y))) for y in ("firstp", "qcomp=0.8", "bframes=1"))) for b in (0.25, 1.0) for r in KBPS]; J = [j for j in J if j not in done]; print(len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(8) as ex, open(F, "a") as f:
        for r in ex.map(job, J): f.write(json.dumps(r) + "\n"); f.flush()
    print("FIRST_DONE")
