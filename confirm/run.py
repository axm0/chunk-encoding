"""The frozen confirmation run on unused clips, with the code of the main test. quality, or: time N"""
import sys; sys.path.insert(0, "."); import match; from measure import *
import concurrent.futures as cf, queue, random
BASES = [("zero", "resume", x) for x in ("", "trellis=1", "ref=2:trellis=1", "subme=3:trellis=1", "subme=3:ref=2:trellis=1", "subme=4:trellis=1", "subme=3:ref=3:trellis=1", "subme=4:ref=2:trellis=1")]
ALL = BASES + [("batch12", b, x) for b in ("resume", "all") for x in ("", "trellis=1")]
if __name__ == "__main__":
    os.makedirs("tmp", exist_ok=True)
    if sys.argv[1] == "quality":
        F = "confirm-quality.jsonl"; J = [(p, v) for p in match.POINTS for v in ALL]; print(len(match.clips), "clips,", len(J), "to do", flush=True)
        with cf.ThreadPoolExecutor(8) as ex, open(F, "w") as f:
            for r in ex.map(match.score, J): f.write(json.dumps(r) + "\n"); f.flush()
    else:
        n = int(sys.argv[2]); rnd = random.Random(n); pts = [p for p in match.POINTS if p[2] in rates(p[1])[1:3]]; rnd.shuffle(pts); cores = queue.Queue(); [cores.put(c) for c in match.CORES]
        with cf.ThreadPoolExecutor(len(match.CORES)) as ex, open(f"confirm-time{n}.jsonl", "w") as f:
            for rs in ex.map(lambda p: match.timed(p, cores, rnd.sample(ALL, len(ALL))), pts): [f.write(json.dumps(r) + "\n") for r in rs]
    print("CONFIRM_DONE", sys.argv[1:])
