"""Cuts 0 to 3 frames from the start of each clip, so that batches stop lining up with the clips' earlier compression. Rules: RULE.md, last part.
Run inside work/ (main-test clips) or work/confirm/ (unused clips), next to run.py saved as noreorder-run.py. Can continue where it stopped. Arguments: ai or clean, then opponents to leave out."""
import importlib, sys
sys.path.insert(0, "."); N = importlib.import_module("noreorder-run"); from measure import *
import concurrent.futures as cf, glob, json, os, threading
LENGTH = 69; N.measure.FRAMES = LENGTH; SIZE = W * H * 3 // 2; OFF = ":aq-mode=0"
def cut(c, k):
    """The clip without its first k frames, 69 frames long."""
    o = f"shifted/{k}/{c}.yuv"
    if not os.path.exists(o) or os.path.getsize(o) != LENGTH * SIZE:
        os.makedirs(os.path.dirname(o), exist_ok=True)
        with open(f"raw/{c}.yuv", "rb") as f: f.seek(k * SIZE); d = f.read(LENGTH * SIZE)
        assert len(d) == LENGTH * SIZE; open(o + ".part", "wb").write(d); os.replace(o + ".part", o)
    return o
def job(a):
    c, buf, r, k, (s, b, x) = a; y = f"shifted/{k}/{c}.yuv"; o = f"tmp/s{threading.get_ident()}.264"; e = N.measure.encode(b, y, s, buf, r, o, x); e.pop("cpu")
    return dict(clip=c, cut=k, setup=s, build=b, extra=x, buf=buf, rate=r, **e, **quality(o, y, LENGTH))
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True); group, skip = sys.argv[1], sys.argv[2:]
    if N.SET == "confirm": V = [v for v in N.AQ if v[0] in ("batch12", "zero")]
    else: V = N.AQ if group == "clean" else N.AQ + [("batch12", "all", N.T)] + N.NEW + N.BASES
    V = [v for v in V if not (v[0] == "zero" and (v[2] or "none") in skip)]; F = f"shift-{N.SET}-{group}.jsonl"; K = ("clip", "buf", "rate", "cut", "setup", "build", "extra")
    done = {tuple(json.loads(l)[k] for k in K) for l in open(F)} if os.path.exists(F) else set()
    C = [c for c in N.clips if kind(c) == group]; [cut(c, k) for c in C for k in range(4)]
    J = [(c, buf, r, k, v) for buf in (None, 1.0, 0.25) for c in C for r in rates(buf) for k in range(4) for v in V if (c, buf, r, k, *v) not in done]; print(len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(N.WORKERS) as ex, open(F, "a") as f:
        for r in ex.map(job, J): f.write(json.dumps(r) + "\n"); f.flush()
    print("SHIFT_DONE", N.SET, group)
