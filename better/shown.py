"""Which frames has an ordinary decoder shown after each batch? Feeds one packet at a time. shown.py FILE.ivf|FILE.264|FILE.265 ..."""
import sys, av, subprocess, hashlib
ENDS = [9 + 12 * i for i in range(7)]
def packets(f):
    log = [l.split() for l in open(f + ".log")]; log = [l for l in log if l[0] != "B"]; d = open(f, "rb").read(); o = 32 if f.endswith("ivf") else 0; out = []
    for l in log:
        if f.endswith("ivf"): o += 12
        out.append((d[o:o + int(l[3])], int(l[1]), int(l[5]))); o += int(l[3])
    assert o == len(d); return out
def shown(P, name, hw=None, opts=None):
    c = av.CodecContext.create(name, "r"); c.thread_count = 1; c.options = opts or {}; n = 0; r = []; pic = []
    for i, (b, pts, given) in enumerate(P):
        p = av.Packet(b); p.pts = i
        for f in c.decode(p): n += 1; pic.append(hashlib.md5(f.to_ndarray().tobytes()).hexdigest())
        r.append(n)
    for f in c.decode(None): pic.append(hashlib.md5(f.to_ndarray().tobytes()).hexdigest())
    return r, pic
if __name__ == "__main__":
    print("PyAV", av.__version__, "libavcodec", av.library_versions["libavcodec"])
    for f in sys.argv[1:]:
        P = packets(f); names = ["libdav1d", "libaom-av1"] if f.endswith("ivf") else ["hevc"] if f.endswith("265") else ["h264"]; print(f, "packets out at each batch end", [sum(1 for p in P if p[2] <= e) for e in ENDS])
        for d in names:
            try: r, pic = shown(P, d)
            except Exception as e: print("  ", d, "failed", e); continue
            each = "one per packet" if all(x == i + 1 for i, x in enumerate(r)) else "NOT one per packet"
            print("  ", d, "shown at batch ends", [r[sum(1 for p in P if p[2] <= e) - 1] for e in ENDS], each, "total", len(pic))
