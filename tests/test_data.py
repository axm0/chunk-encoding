"""The saved results are complete: a cut-off timing file would otherwise still give normal-looking tables."""
import json, pathlib, pytest
ROOT = pathlib.Path(__file__).parents[1]
def rows(p): return [json.loads(l) for l in open(ROOT / p)]
def keys(p): return [tuple(sorted((k, str(v)) for k, v in r.items() if k in ("clip", "buf", "rate", "setup", "build", "extra", "mode"))) for r in rows(p)]

@pytest.mark.parametrize("path,n", [("parts/parts.jsonl", 6732), ("match/match-quality.jsonl", 15300), ("match/neg.jsonl", 6732), ("first/first.jsonl", 3264), ("nvenc/nvenc.jsonl", 3264), ("confirm/confirm-quality.jsonl", 6192), ("ordinary/res.jsonl", 1632),
                                    ("aq/aq-confirm.jsonl", 1548), ("aq/aq-main.jsonl", 816), ("aq/aq-nvenc.jsonl", 816)])
def test_every_encode_is_there(path, n): assert len(rows(path)) == n
@pytest.mark.parametrize("path,n", [("match/match-time{}.jsonl", 4590), ("confirm/confirm-time{}.jsonl", 3096)])
def test_the_three_timing_runs_cover_the_same_encodes_once(path, n):
    runs = [keys(path.format(i)) for i in ((2, 3, 4) if "match" in path else (1, 2, 3))]
    assert [len(r) for r in runs] == [len(set(r)) for r in runs] == [n] * 3 and set(runs[0]) == set(runs[1]) == set(runs[2])

def test_report_and_readme_tables_match_the_data():
    from aq.report import unused, ON, NO, OPP
    from rules import short
    R = unused()
    lines = (ROOT / "REPORT.md").read_text().splitlines()
    overview = (ROOT / "README.md").read_text().splitlines()
    assert [s for s in overview if s.startswith("| AI |")] == [
        s for s in lines if s.startswith("| AI |") and " | off |" in s
    ]
    for kind, name in (("ai", "AI"), ("clean", "Clean")):
        for buf, b in ((None, "none"), (1.0, "1 s"), (0.25, "0.25 s")):
            for aq, ref, new in (("off", OPP, NO), ("on", ("zero", "resume", R.compare(kind, buf, ON)["base"]), ON)):
                worst = "not comparable" if buf is None else f"{R.mean(kind, buf, ref, 'worst5'):.2f} to {R.mean(kind, buf, new, 'worst5'):.2f}"
                assert f"| {name} | {b} | {aq} | {short(R.savings(kind, buf, ref, new, 'vmaf'))} | {short(R.savings(kind, buf, ref, new, 'ssim'))} | {worst} |" in lines
