"""Speed with one encode at a time, card otherwise idle: ms for 81 frames and for a full batch of 12, versions in random order. speed.py ROUNDS CLIPS < variants"""

import os
import random
import statistics as st
import subprocess
import sys

os.environ["LD_LIBRARY_PATH"] = "/usr/lib/wsl/lib"
R = random.Random(1)
V = [tuple(x.strip() for x in l.split("|")) for l in sys.stdin if "|" in l]
T = {n: [] for n, _ in V}
B = {n: [] for n, _ in V}
jobs = [
    (n, a, c)
    for _ in range(int(sys.argv[1]))
    for c in sys.argv[2].split(",")
    for n, a in V
]
R.shuffle(jobs)
for n, a, c in jobs:
    first = (
        "" if "first=" in a else " first=9 n=12"
    )  # the zero-delay side also gets 12 frames at once here, so both are timed per batch
    p = subprocess.run(
        ["./nvb.new", f"raw/{c}.yuv", "tmp/sp", "rate=1200", *(a + first).split()],
        capture_output=True,
        text=True,
    )
    assert p.returncode == 0, p.stderr
    T[n].append(float(p.stdout.split()[2]))
    B[n] += [float(l.split()[2]) for l in open("tmp/sp.log") if l.startswith("B")][2:]
for n, _ in V:
    print(
        f"{n:22} 81 frames {st.median(T[n]):6.1f} ms (IQR {st.quantiles(T[n], n=4)[0]:.0f}-{st.quantiles(T[n], n=4)[2]:.0f}) = {81000 / st.median(T[n]):5.0f} fps | batch of 12 {st.median(B[n]):5.1f} ms, 95th {sorted(B[n])[int(0.95 * len(B[n]))]:5.1f}"
    )
