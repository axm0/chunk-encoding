"""The confirmation run: the same comparison as match/report.py, on the unused clips, against the frozen list of baselines."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); from match.report import Results, table, BUFS; from measure import KINDS, med
R = Results(("confirm/confirm-quality.jsonl",), tuple(f"confirm/confirm-time{i}.jsonl" for i in (1, 2, 3)))
table(R, [("batch12", b, x) for x in ("", "trellis=1") for b in ("resume", "all")])
print("\nWhat the planner fixes add to batching only, % of bits at equal VMAF")
for k in R.clips:
    for buf in BUFS:
        for x in ("", "trellis=1"): print(f"{KINDS[k]}, {buf or 'no cap'}, {x or 'plain'}: {med(R.savings(k, buf, ('batch12', 'resume', x), ('batch12', 'all', x), 'vmaf'))}")
