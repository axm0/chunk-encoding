"""The real run of RULE.md. main_run.py capped|uncapped|svt FILE.jsonl  - can continue where it stopped."""
import concurrent.futures as cf, json, os, subprocess, sys, threading, glob
from m2 import *
os.environ["LD_LIBRARY_PATH"] = "/usr/lib/wsl/lib"
P = lambda c: f"rawt/{c}.yuv"; CLIPS = sorted(p[5:-4] for d in ("k1", "k2", "k3", "tum", "clean") for p in glob.glob(f"rawt/{d}/*.yuv")); assert len(CLIPS) == 110, len(CLIPS)
V = [tuple(x.strip() for x in l.split("|")) for l in open("versions.txt")]
def nvenc(a):
    clip, name, args, buf, r = a; o = f"tmp/m{os.getpid()}-{threading.get_ident()}.ivf"
    p = subprocess.run(["./nvb.new", P(clip), o, *([f"rate={r}", f"buf={buf}"] if buf else ["rc=cq", f"q={r}"]), *args.split()], capture_output=True, text=True)
    if p.returncode: return dict(name=name, error=p.stderr[-200:])
    sz = [int(l.split()[3]) for l in open(o + ".log") if l[0] != "B"]; n = os.path.getsize(P(clip)) // (W * H * 3 // 2); assert len(sz) == n
    return dict(clip=clip, name=name, args=args, buf=buf, rate=r, n=n, bytes=sum(sz), late=buffer_misses(sz, r, buf) if buf else 0, ms=float(p.stdout.split()[2]), **quality(o, P(clip), n))
if __name__ == "__main__":
    kind_, F = sys.argv[1:3]; done = set()
    if os.path.exists(F): done = {(d["clip"], d["name"], d["buf"], d["rate"]) for d in map(json.loads, open(F))}
    if kind_ == "capped": J = [(c, n, a, b, r) for b in (1.0, 0.25) for n, a in V for c in CLIPS for r in KBPS]
    elif kind_ == "uncapped": J = [(c, n, a, 0, r) for n, a in V if n in ("z plain", "z first-20", "z first-40", "b three", "b one") for c in CLIPS for r in (80, 110, 140, 170)]
    f_ = nvenc
    if kind_ == "svt":
        import svt; svt.P = P; f_ = lambda a: svt.job((a[0], *a[2], a[3], a[4])); J = [(c, f"svt p{p} {e}".strip(), (p, e), b, r) for p, e in [x.partition("+")[::2] for x in sys.argv[3].split(",")] for c in CLIPS for b in (1.0, 0.25) for r in KBPS]
    J = [j for j in J if (j[0], j[1], j[3], j[4]) not in done]; print(len(J), "to do", flush=True); bad = {}
    with cf.ThreadPoolExecutor(6) as ex, open(F, "a") as f:
        for d in ex.map(f_, J):
            if "error" in d: bad[d.get("name", "svt")] = d["error"]; continue
            f.write(json.dumps(d) + "\n"); f.flush()
    for k, e in bad.items(): print("FAILED", k, e)
    print("RUN_DONE", kind_)
