"""Every setup and build on every clip, with no cap, a 1 s buffer and a 0.25 s buffer. Appends to parts.jsonl, so it can continue."""
import concurrent.futures as cf, glob, json, os, sys, threading
sys.path.insert(0, "."); from measure import *
RUNS = [("zero", "resume")] + [(s, b) for s in ("batch4", "batch12") for b in ("resume", "f1", "f2", "f3", "all")]
def job(a):
    clip, s, b, buf, r = a; o = f"tmp/{threading.get_ident()}.264"; e = encode(b, f"raw/{clip}.yuv", s, buf, r, o); q = quality(o, f"raw/{clip}.yuv")
    return dict(clip=clip, setup=s, build=b, buf=buf, rate=r, **e, **q)
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True); K = ("clip", "setup", "build", "buf", "rate"); F = "parts.jsonl"
    done = {tuple(json.loads(l)[k] for k in K) for l in open(F)} if os.path.exists(F) else set()
    clips = sorted(c[4:-4] for c in glob.glob("raw/*/*.yuv")); J = [(c, s, b, buf, r) for c in clips for s, b in RUNS for buf in (None, 1.0, 0.25) for r in rates(buf)]; J = [j for j in J if j not in done]
    print(len(clips), "clips,", len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(8) as ex, open(F, "a") as f:
        for r in ex.map(job, J): f.write(json.dumps(r) + "\n"); f.flush()
    print("PARTS_DONE")
