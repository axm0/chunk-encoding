"""Do the AI clips favour batches because they were compressed with one B-frame pattern, IBBBP from frame 0? The project's own x264 comparison (AQ off on both sides, 1 s and no cap), with 0 to 3 frames cut from the start of each clip."""
import concurrent.futures as cf, json, threading, sys; sys.path.insert(0, "."); import measure as M
M.FRAMES = 69; V = [("zero", "resume", "subme=3:ref=2:trellis=1:aq-mode=0"), ("batch12", "all", "trellis=1:aq-mode=0")]
def job(a):
    c, (s, b, x), (buf, r) = a; o = f"tmp/x{threading.get_ident()}.264"; e = M.encode(b, f"rawx/{c}.yuv", s, buf, r, o, x)
    return dict(clip=c, name=s, buf=buf or 0, rate=r, n=69, late=0, ms=0, bytes=e["bytes"], **M.quality(o, f"rawx/{c}.yuv", 69))
C = [f"s{s}/{c}" for s in range(4) for c in ("01", "06", "11", "16", "21", "26")] + [f"c{s}/{c}" for s in (0, 2) for c in ("Johnny", "park_joy", "in_to_tree")]
with cf.ThreadPoolExecutor(6) as ex, open("x264shift.jsonl", "w") as f:
    for d in ex.map(job, [(c, v, (b, r)) for c in C for v in V for b in (1.0, None) for r in M.rates(b)]): f.write(json.dumps(d) + "\n")
