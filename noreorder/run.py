"""Batches without the two-frame wait. Run inside work/ (main-test clips) or work/confirm/ (unused clips).
quality: encode and score the new versions, can continue where it stopped.  time N: timing run N on pinned cores, versions interleaved, middle two bitrates."""
import concurrent.futures as cf, glob, json, os, queue, random, sys, threading, time
sys.path.insert(0, "."); import measure; from measure import *
measure.SETUPS["batch12-nopyramid"] = (COMMON + "bframes=3:b-pyramid=none:rc-lookahead=11:mbtree=1:b-adapt=1", 9, 12)
measure.SETUPS["batch12-nob"] = (COMMON + "bframes=0:rc-lookahead=11:mbtree=1", 9, 12)
T = "trellis=1"; CORES = (18, 20, 22); WORKERS = 3
NEW = [("batch12-nob", "all", T), ("batch12-nopyramid", "all", T), ("batch12-nob", "resume", T)]
BASES = [("zero", "resume", x) for x in ("", T, "ref=2:trellis=1", "subme=3:trellis=1", "subme=3:ref=2:trellis=1", "subme=4:trellis=1", "subme=3:ref=3:trellis=1", "subme=4:ref=2:trellis=1")]
AQ = [(s, "all", T + ":aq-mode=0") for s in ("batch12", "batch12-nopyramid", "batch12-nob")] + [("zero", "resume", x + ":aq-mode=0") for x in (T, "ref=2:trellis=1", "subme=3:ref=2:trellis=1")]  # the second comparison, see RULE.md
TIMED = BASES + [("batch12", "all", T)] + NEW + AQ
SET = "confirm" if os.path.basename(os.getcwd()) == "confirm" else "main"
clips = sorted(c[4:-4] for c in glob.glob("raw/*/*.yuv")); POINTS = [(c, buf, r) for c in clips for buf in (None, 1.0, 0.25) for r in rates(buf)]
def clocked(*a, **k):
    """An encode with its start and end time."""
    t = time.time(); e = encode(*a, **k); return dict(e, start=round(t, 2), end=round(time.time(), 2))
def score(a):
    (c, buf, r), (s, b, x) = a; o = f"tmp/w{threading.get_ident()}.264"; e = clocked(b, f"raw/{c}.yuv", s, buf, r, o, x)
    return dict(clip=c, setup=s, build=b, extra=x, buf=buf, rate=r, **e, **quality(o, f"raw/{c}.yuv"))
def timed(p, cores, order):
    core = cores.get()
    try: return [dict(clip=p[0], buf=p[1], rate=p[2], setup=s, build=b, extra=x, core=core, **{k: v for k, v in clocked(b, f"raw/{p[0]}.yuv", s, p[1], p[2], "/dev/null", x, core=core).items() if k in ("cpu", "start", "end")}) for s, b, x in order]
    finally: cores.put(core)
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True)
    if sys.argv[1] == "quality":
        F = f"noreorder-{SET}-quality.jsonl"; K = ("clip", "buf", "rate", "setup", "build", "extra"); done = {tuple(json.loads(l)[k] for k in K) for l in open(F)} if os.path.exists(F) else set()
        J = [(p, v) for p in POINTS for v in NEW + AQ if (*p, *v) not in done]; print(len(J), "to do", flush=True)
        with cf.ThreadPoolExecutor(WORKERS) as ex, open(F, "a") as f:
            for r in ex.map(score, J): f.write(json.dumps(r) + "\n"); f.flush()
    else:
        n = int(sys.argv[2]); rnd = random.Random(100 + n); pts = [p for p in POINTS if p[2] in rates(p[1])[1:3]]; rnd.shuffle(pts); cores = queue.Queue(); [cores.put(c) for c in CORES]
        with cf.ThreadPoolExecutor(len(CORES)) as ex, open(f"noreorder-{SET}-time{n}.jsonl", "w") as f:
            for rs in ex.map(lambda p: timed(p, cores, rnd.sample(TIMED, len(TIMED))), pts): [f.write(json.dumps(r) + "\n") for r in rs]
    print("NOREORDER_DONE", SET, sys.argv[1:])
