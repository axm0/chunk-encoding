"""SVT-AV1 in its low-delay mode, one frame in and one frame out: the software opponent. svt.py quality FILE CLIPS BUFS PRESETS | svt.py speed CLIPS PRESETS THREADS ROUNDS"""

import concurrent.futures as cf
import json
import os
import random
import re
import statistics as st
import subprocess
import sys
import threading

from m2 import KBPS, H, W, buffer_misses, frame_sizes, quality


def pilot_path(clip):
    root = "rawx" if clip.startswith("s") and clip[1:2].isdigit() else "raw"
    return f"{root}/{clip}.yuv"


def cmd(clip, preset, buf, r, extra="", loops=0, lp=1, source=pilot_path):
    rc = (
        f"rc=2:tbr={r}:buf-sz={int(buf * 1000)}:buf-initial-sz={int(buf * 900)}:buf-optimal-sz={int(buf * 900)}"
        if buf
        else f"rc=0:crf={r}:aq-mode=0"
    )
    return [
        "./ffmpeg",
        "-hide_banner",
        "-v",
        "error" if not loops else "info",
        "-y",
        *(["-stream_loop", str(loops), "-benchmark"] if loops else []),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "yuv420p",
        "-s",
        f"{W}x{H}",
        "-r",
        "16",
        "-i",
        source(clip),
        "-c:v",
        "libsvtav1",
        "-preset",
        str(preset),
        "-g",
        "9999",
        *(["-b:v", f"{r}k"] if buf else []),
        "-svtav1-params",
        f"pred-struct=1:lookahead=0:scd=0:enable-tf=0:lp={lp}:{rc}"
        + (":" + extra if extra else ""),
        "-fps_mode",
        "passthrough",
    ]


def job(a, source=pilot_path):
    clip, preset, extra, buf, r = a
    o = f"tmp/s{os.getpid()}-{threading.get_ident()}.ivf"
    p = subprocess.run(
        cmd(clip, preset, buf, r, extra, source=source) + ["-f", "ivf", o],
        capture_output=True,
        text=True,
    )
    if p.returncode:
        return dict(error=p.stderr[-300:])
    sz = frame_sizes(o, "ivf")
    n = os.path.getsize(source(clip)) // (W * H * 3 // 2)
    return dict(
        clip=clip,
        name=f"svt p{preset} {extra}".strip(),
        buf=buf,
        rate=r,
        n=n,
        tus=len(sz),
        bytes=sum(sz),
        late=buffer_misses(sz, r, buf) if buf else 0,
        ms=0,
        **quality(o, source(clip), n),
    )


if __name__ == "__main__" and sys.argv[1] == "quality":
    F, clips, bufs, ps = (
        sys.argv[2],
        sys.argv[3].split(","),
        [float(x) for x in sys.argv[4].split(",")],
        [x.partition("+")[::2] for x in sys.argv[5].split(",")],
    )
    J = [
        (c, p, e, b, r)
        for p, e in ps
        for c in clips
        for b in bufs
        for r in (KBPS if b else (25, 35, 45, 55))
    ]
    print(len(J), "to do", flush=True)
    with cf.ThreadPoolExecutor(6) as ex, open(F, "a") as f:
        for d in ex.map(job, J):
            if "error" in d:
                print(d)
                continue
            f.write(json.dumps(d) + "\n")
            f.flush()
elif __name__ == "__main__":
    R = random.Random(1)
    T = {}
    J = [
        (c, p)
        for c in sys.argv[2].split(",")
        for p in sys.argv[3].split(",")
        for _ in range(int(sys.argv[5]))
    ]
    R.shuffle(J)
    for c, p in J:
        pre, _, e = p.partition("+")

        def rt(l):
            return float(
                re.search(
                    r"rtime=([\d.]+)",
                    subprocess.run(
                        cmd(c, pre, 1.0, 1200, e, l, sys.argv[4]) + ["-f", "null", "-"],
                        check=True,
                        capture_output=True,
                        text=True,
                    ).stderr,
                )[1]
            )

        T.setdefault(p, []).append(
            (rt(9) - rt(1)) / 8 * 1000
        )  # the difference leaves out start-up
    for p in T:
        print(
            f"svt {p:10} {st.median(T[p]):7.1f} ms per 81 frames = {st.median(T[p]) / 81 * 12:6.1f} ms per 12 frames, {sys.argv[4]} threads"
        )
