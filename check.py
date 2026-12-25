"""Encodes a random sample of saved results again and compares file size and VMAF. Run inside work/ or work/confirm/ after setup.sh, with raw/ filled: .venv/bin/python check.py [how many]"""
import json, os, random, sys
sys.path.insert(0, "."); from measure import *
files = ["../../confirm/confirm-quality.jsonl"] if os.path.basename(os.getcwd()) == "confirm" else ["../parts/parts.jsonl", "../match/match-quality.jsonl"]
rows = [json.loads(l) for f in files for l in open(f)]
rows = [r for r in rows if os.path.exists(f"raw/{r['clip']}.yuv")]; bad = 0; os.makedirs("tmp", exist_ok=True)
sample = random.Random(0).sample(rows, int(sys.argv[1]) if len(sys.argv) > 1 else 40)
for r in sample:
    y = f"raw/{r['clip']}.yuv"; e = encode(r["build"], y, r["setup"], r["buf"], r["rate"], "tmp/check.264", r.get("extra", "")); q = quality("tmp/check.264", y)
    if e["bytes"] != r["bytes"] or abs(q["vmaf"] - r["vmaf"]) > 1e-6: bad += 1; print("DIFFERENT", {k: r.get(k) for k in ("clip", "setup", "build", "extra", "buf", "rate", "bytes", "vmaf")}, e["bytes"], q["vmaf"])
print(f"{len(sample) - bad} of {len(sample)} saved results came out the same"); sys.exit(bad > 0)
