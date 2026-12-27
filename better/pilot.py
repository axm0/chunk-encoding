"""Pilot runner. pilot.py FILE.jsonl CLIPS BUFS < lines of "name | nvb arguments". Encodes and scores what is missing. CLIPS and BUFS are comma lists."""
import concurrent.futures as cf, json, os, subprocess, sys, threading
sys.path.insert(0, "."); from measure import *
os.environ["LD_LIBRARY_PATH"] = "/usr/lib/wsl/lib"
P = lambda c: f"{'rawx' if c[0] == 's' and c[1].isdigit() else 'raw'}/{c}.yuv"
def job(a):
    clip, name, args, buf, r = a; ext = "ivf" if "codec=av1" in args else "265" if "codec=hevc" in args else "264"; o = f"tmp/{os.getpid()}-{threading.get_ident()}.{ext}"
    rc = [f"rc=cq", f"q={r}"] if buf == 0 else [f"rate={r}", f"buf={buf}"]
    p = subprocess.run(["./nvb.new", P(clip), o, *rc, *args.split()], capture_output=True, text=True)
    if p.returncode: return dict(clip=clip, name=name, args=args, buf=buf, rate=r, error=p.stderr[-300:])
    L = [l.split() for l in open(o + ".log")]; F = [l for l in L if l[0] != "B"]; sz = [int(l[3]) for l in F]
    q = quality(o, P(clip), len(F)); b = sum(sz)
    return dict(clip=clip, name=name, args=args, buf=buf, rate=r, bytes=b, late=buffer_misses(sz, r, buf) if buf else 0, n=len(F), ms=float(p.stdout.split()[2]), **q)
if __name__ == "__main__":
    F, clips, bufs = sys.argv[1], sys.argv[2].split(","), [float(x) for x in sys.argv[3].split(",")]; V = [tuple(x.strip() for x in l.split("|")) for l in sys.stdin if "|" in l]
    done = set()
    if os.path.exists(F):
        for l in open(F): d = json.loads(l); done.add((d["clip"], d["name"], d["buf"], d["rate"]))
    J = [(c, n, a, b, r) for n, a in V for c in clips for b in bufs for r in ((22, 27, 32, 37) if b == 0 and "av1" not in a else (80, 110, 140, 170) if b == 0 else KBPS) if (c, n, b, r) not in done]
    print(len(J), "to do", flush=True); bad = {}
    with cf.ThreadPoolExecutor(6) as ex, open(F, "a") as f:
        for d in ex.map(job, J):
            if "error" in d: bad[d["name"]] = d["error"]; continue
            f.write(json.dumps(d) + "\n"); f.flush()
    for k, e in bad.items(): print("FAILED", k, e)
