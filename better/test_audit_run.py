import pytest

from audit_run import audit, grid, options


@pytest.mark.parametrize(
    "kind,count",
    [("capped", 20240), ("uncapped", 2200), ("svt", 1760), ("explore", 2640)],
)
def test_grid(kind, count):
    clips = {str(i): 81 for i in range(110)}
    expected = grid(kind, clips, "8,10+rtc=1")
    assert len(expected) == count
    settings = options()
    rows = [
        {
            "clip": c,
            "args": settings.get(v),
            "name": v,
            "buf": b,
            "rate": r,
            "n": 81,
            "tus": 81,
            "late": 0,
            "bytes": 1000,
            "vmaf": 80,
            "ssim": 12,
            "worst5": 60,
        }
        for c, v, b, r in expected
    ]
    audit(rows, expected, clips)
    for bad in (
        rows[:-1],
        rows + rows[:1],
        [dict(rows[0], n=69)],
        [dict(rows[0], vmaf=float("nan"))],
    ):
        with pytest.raises(ValueError):
            audit(bad, expected, clips)


def test_incomparable_offset_stops_scoring(monkeypatch):
    import runpy
    from pathlib import Path

    monkeypatch.setattr("sys.argv", ["judge.py"])
    save = runpy.run_path(str(Path(__file__).with_name("judge.py")))["save"]

    def curve(base):
        return [
            {"name": "test", "bytes": i * 10, "rate": i, "vmaf": base + i}
            for i in range(1, 5)
        ]

    ref = {f"k{i}/01": curve(50) for i in range(1, 4)}
    assert save(ref, ref, ref, "vmaf") == {"ai/01": 0}
    for changed in (curve(70), curve(50)[:3], [curve(50)[0]] * 4):
        with pytest.raises(ValueError, match="k2/01"):
            save(ref, {**ref, "k2/01": changed}, ref, "vmaf")


@pytest.mark.parametrize("bad", [{"late": 0.5}, {"bytes": True}, {"late": 82}])
def test_counts_are_physical(bad):
    row = {
        "clip": "a",
        "name": "z",
        "buf": 1,
        "rate": 400,
        "n": 81,
        "late": 0,
        "bytes": 90,
        "vmaf": 90,
        "ssim": 14,
        "worst5": 70,
    }
    audit([row], {("a", "z", 1, 400)}, {"a": 81})
    with pytest.raises(ValueError, match="invalid measurement"):
        audit([{**row, **bad}], {("a", "z", 1, 400)}, {"a": 81})


def test_incomplete_svt_output():
    row = {
        "clip": "a",
        "name": "svt p13",
        "buf": 1,
        "rate": 400,
        "n": 81,
        "tus": 80,
        "late": 0,
        "bytes": 90,
        "vmaf": 90,
        "ssim": 14,
        "worst5": 70,
    }
    with pytest.raises(ValueError, match="invalid measurement"):
        audit([row], {("a", "svt p13", 1, 400)}, {"a": 81})


def test_unavailable_metric_does_not_hide_other_measurements(monkeypatch):
    import runpy
    from pathlib import Path

    monkeypatch.setattr("sys.argv", ["judge.py"])
    judge = runpy.run_path(str(Path(__file__).with_name("judge.py")))

    def curve(base):
        return [
            {
                "name": "test",
                "bytes": i * 10,
                "rate": i,
                "vmaf": 50 + i,
                "ssim": base + i,
            }
            for i in range(1, 5)
        ]

    ref = {f"k{i}/01": curve(10) for i in range(1, 4)}
    other = {**ref, "k3/01": curve(20)}
    detail, passed = judge["quality_line"](ref, other, ref, "ssim")
    assert "unavailable" in detail and "k3/01" in detail and not passed
    detail, passed = judge["quality_line"](ref, other, ref, "vmaf")
    assert "0.0" in detail and not passed
    with pytest.raises(ValueError, match="four distinct"):
        judge["quality_line"](ref, {}, ref, "ssim")


def test_wrong_variant():
    row = {
        "clip": "a",
        "name": "b three",
        "args": "codec=av1",
        "buf": 1,
        "rate": 400,
        "n": 81,
        "late": 0,
        "bytes": 90,
        "vmaf": 90,
        "ssim": 14,
        "worst5": 70,
    }
    with pytest.raises(ValueError, match="encoder options"):
        audit([row], {("a", "b three", 1, 400)}, {"a": 81})


def test_partial_software_grid_cannot_be_ranked(tmp_path):
    import json

    from judge import checked_rows

    path = tmp_path / "partial.jsonl"
    row = {
        "clip": "a",
        "name": "svt p6",
        "buf": 1,
        "rate": 400,
        "n": 81,
        "tus": 81,
        "late": 0,
        "bytes": 90,
        "vmaf": 90,
        "ssim": 14,
        "worst5": 70,
    }
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="missing"):
        checked_rows(path, {"a": 81})


def test_resume_only_failed_job_and_reject_duplicate(tmp_path, capsys):
    from main_run import run

    output = tmp_path / "svt.jsonl"
    calls = []

    def encode(job):
        calls.append(job)
        clip, name, _, buf, rate = job
        if len(calls) == 1:
            return {"error": "interrupted"}
        return {
            "clip": clip,
            "name": name,
            "buf": buf,
            "rate": rate,
            "n": 81,
            "tus": 81,
            "late": 0,
            "bytes": 90,
            "vmaf": 90,
            "ssim": 14,
            "worst5": 70,
        }

    with pytest.raises(SystemExit, match="1 encodes failed"):
        run("svt", output, {"a": 81}, encode, "13+rtc=1")
    assert "RUN_DONE" not in capsys.readouterr().out
    run("svt", output, {"a": 81}, encode, "13+rtc=1")
    assert len(calls) == 9 and calls[-1] == calls[0]
    run("svt", output, {"a": 81}, encode, "6")
    assert len(output.read_text().splitlines()) == 16
    output.write_text(output.read_text() * 2)
    with pytest.raises(ValueError, match="duplicate"):
        run("svt", output, {"a": 81}, encode, "6")


def test_svt_uses_study_inputs_without_importing_pilot(monkeypatch):
    from unittest.mock import patch

    import svt
    from main_run import software

    with patch.object(svt.subprocess, "run") as call:
        call.return_value.returncode = 1
        call.return_value.stderr = "encoder unavailable"
        result = software(("k1/01", "svt p13 rtc=1", None, 1, 400))
    assert result == {"error": "encoder unavailable"}
    args = call.call_args.args[0]
    assert args[args.index("-i") + 1] == "rawt/k1/01.yuv"
    assert "rtc=1" in args[args.index("-svtav1-params") + 1]
    assert "raw/ai/01.yuv" in svt.cmd("ai/01", 13, 1, 400)
