"""Slower baselines against batches at the same measured CPU time.
quality: encode and score every candidate baseline.  time N: timing run N, on pinned cores, versions interleaved. Timing uses the middle two bitrates. Run 1 was a pilot; the report uses runs 2, 3 and 4."""
import concurrent.futures as cf, glob, json, os, queue, random, sys, threading
sys.path.insert(0, "."); from measure import *
EXTRA = ["", "subme=3", "subme=4", "subme=5", "ref=2", "ref=3", "trellis=1", "weightp=2", "me=umh", "partitions=all", "subme=3:ref=2", "subme=3:trellis=1", "subme=4:ref=2", "subme=4:trellis=1", "subme=4:ref=2:trellis=1", "subme=5:ref=2:trellis=1",
         "ref=2:trellis=1", "subme=3:ref=2:trellis=1", "subme=3:ref=3:trellis=1", "trellis=2"]
BASES = [("zero", "resume", x) for x in EXTRA]; BATCHES = [(s, b, "") for s in ("batch4", "batch12") for b in ("resume", "all")] + [("batch12", "all", x) for x in ("firstp", "qcomp=0.8", "bframes=1")]  # the last three are the cheaper-first-frame ideas
clips = sorted(c[4:-4] for c in glob.glob("raw/*/*.yuv")); TUNED = [("batch12", b, x) for b in ("resume", "all") for x in ("trellis=1", "subme=3:trellis=1")] + [("batch4", "all", "trellis=1")]  # added after the baselines were seen, see RULE.md
POINTS = [(c, buf, r) for c in clips for buf in (None, 1.0, 0.25) for r in rates(buf)]
def score(a):
    (c, buf, r), (s, b, x) = a; o = f"tmp/m{threading.get_ident()}.264"; e = encode(b, f"raw/{c}.yuv", s, buf, r, o, x)
    return dict(clip=c, setup=s, build=b, extra=x, buf=buf, rate=r, **e, **quality(o, f"raw/{c}.yuv"))
def timed(p, cores, order):
    core = cores.get()
    try: return [dict(clip=p[0], buf=p[1], rate=p[2], setup=s, build=b, extra=x, cpu=encode(b, f"raw/{p[0]}.yuv", s, p[1], p[2], "/dev/null", x, core=core)["cpu"]) for s, b, x in order]
    finally: cores.put(core)
IDEAS = [("batch12", "all", f"trellis=1:{x}") for x in ("firstp", "qcomp=0.8", "bframes=1")]  # scored by first/run.py
ALL = BASES + BATCHES + TUNED + IDEAS
CLAIMS = [("zero", "resume", x) for x in ("", "trellis=1", "ref=2:trellis=1", "subme=3:trellis=1", "subme=3:ref=2:trellis=1", "subme=4:trellis=1", "subme=3:ref=3:trellis=1", "subme=4:ref=2:trellis=1")] + [("batch12", b, x) for b in ("resume", "all") for x in ("", "trellis=1")] + IDEAS  # what runs 2 to 4 time, see parts/RULE.md
CORES = (18, 20, 22)
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True)
    if sys.argv[1] == "quality":
        F = "match-quality.jsonl"; K = ("clip", "buf", "rate", "setup", "build", "extra"); done = {tuple(json.loads(l)[k] for k in K) for l in open(F)} if os.path.exists(F) else set()
        J = [(p, v) for p in POINTS for v in BASES + TUNED if (*p, *v) not in done]; print(len(J), "to do", flush=True)
        with cf.ThreadPoolExecutor(8) as ex, open(F, "a") as f:
            for r in ex.map(score, J): f.write(json.dumps(r) + "\n"); f.flush()
    else:
        n = int(sys.argv[2]); rnd = random.Random(n); pts = [p for p in POINTS if p[2] in rates(p[1])[1:3]]; rnd.shuffle(pts); cores = queue.Queue(); [cores.put(c) for c in CORES]
        with cf.ThreadPoolExecutor(len(CORES)) as ex, open(f"match-time{n}.jsonl", "w") as f:
            for rs in ex.map(lambda p: timed(p, cores, rnd.sample(CLAIMS, len(CLAIMS))), pts): [f.write(json.dumps(r) + "\n") for r in rs]
    print("MATCH_DONE", sys.argv[1:])
