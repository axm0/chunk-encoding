"""The same feed test with NVIDIA's decoder and with dav1d's default threads: frames shown after each batch, one packet fed at a time."""
import sys, av; from shown import packets, ENDS
for f in sys.argv[1:]:
    P = packets(f); base = {"ivf": "av1", "264": "h264", "265": "hevc"}[f.rsplit(".", 1)[1]]
    for name, low, thr in [(base + "_cuvid", 0, 1), (base + "_cuvid", 1, 1)] + ([("libdav1d", 0, 0), ("libdav1d", 1, 0), ("libdav1d", 0, 1)] if base == "av1" else [(base, 0, 1)]):
        try:
            c = av.CodecContext.create(name, "r"); c.thread_count = thr
            if low: c.flags |= 0x80000
            n = 0; r = []
            for i, (b, pts, g) in enumerate(P):
                p = av.Packet(b); p.pts = i; n += len(c.decode(p)); r.append(n)
            print(f, name, "low-delay flag" if low else "", "default threads" if not thr else "", [r[sum(1 for p in P if p[2] <= e) - 1] for e in ENDS], "tail", len(c.decode(None)))
        except Exception as e: print(f, name, "failed", str(e)[:100])
