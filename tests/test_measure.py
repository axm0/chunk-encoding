import math, sys, pathlib, pytest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1])); import measure as m

CURVE = [(1000, 80.0), (2000, 88.0), (4000, 94.0), (8000, 97.0)]

def test_same_curve_saves_nothing(): assert m.saving(CURVE, CURVE) == pytest.approx(0, abs=1e-9)
def test_known_saving(): assert m.saving(CURVE, [(b * 0.8, q) for b, q in CURVE]) == pytest.approx(20)
def test_more_bits_is_negative(): assert m.saving(CURVE, [(b * 1.25, q) for b, q in CURVE]) == pytest.approx(-25)
def test_order_does_not_matter(): assert m.saving(CURVE[::-1], [(b * 0.8, q) for b, q in CURVE]) == pytest.approx(20)
def test_only_the_shared_quality_range_counts():
    # dropping an end point bends the fitted curve: with 4 points a side this method is only good to about 2 percentage points here
    assert m.saving(CURVE, [(b * 0.9, q) for b, q in CURVE[1:]]) == pytest.approx(10, abs=2)
def test_no_shared_range(): assert m.saving(CURVE, [(b, q + 50) for b, q in CURVE]) is None
def test_flat_curve(): assert m.saving(CURVE, [(b, 90.0) for b, _ in CURVE]) is None
def test_repeated_quality_is_not_an_error(): assert m.saving(CURVE + [(9000, 97.0)], CURVE) == pytest.approx(0, abs=1e-9)
def test_worst_is_mean_of_lowest(): assert m.worst(list(range(100))) == 2.0
def test_worst_of_81_frames_uses_4(): assert m.worst([0, 0, 0, 0] + [100] * 77) == 0 and m.worst([0] * 3 + [100] * 78) == 25
def test_worst_never_empty(): assert m.worst([7.0]) == 7.0
def test_interval_brackets_the_median():
    lo, hi = m.interval([1.0, 2, 3, 4, 5, 6, 7, 8, 9]); assert lo <= 5 <= hi and lo < hi
def test_interval_is_repeatable(): assert m.interval([3.0, 1, 2]) == m.interval([3.0, 1, 2])
def test_cap_options():
    o = m.options("batch12", 0.25, 700); assert o.endswith("bitrate=700:vbv-maxrate=700:vbv-bufsize=175") and "rc-lookahead=11" in o
def test_no_cap_has_no_bitrate(): assert "vbv" not in m.options("zero", None, 25) and "bitrate" not in m.options("zero", None, 25)
def test_baseline_never_looks_ahead(): assert "bframes=0:rc-lookahead=0" in m.options("zero", 1.0, 400, "subme=4") and "subme=4" in m.options("zero", 1.0, 400, "subme=4")
@pytest.mark.parametrize("name,first,n", [("batch4", 1, 4), ("batch12", 9, 12)])
def test_batches_cover_81_frames_exactly(name, first, n): assert m.SETUPS[name][1:] == (first, n) and (m.FRAMES - first) % n == 0
def test_lost_frames_are_refused(monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: type("R", (), dict(stdout="81 80 0 0.1", stderr="")))
    with pytest.raises(RuntimeError): m.encode("x", "c", "zero", None, 25, "/dev/null")
def test_overflows_are_counted(monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: type("R", (), dict(stdout="81 81 3 0.25", stderr="VBV underflow\nVBV underflow\n")))
    assert m.encode("x", "c", "zero", 1.0, 400, "/dev/null") == dict(bytes=0, held=3, cpu=0.25, under=2)
def test_buffer_holds_at_the_target_rate(): assert m.buffer_misses([5000] * 100, 640, 0.25) == 0          # 640 kbit/s at 16 fps is 5000 bytes a frame
def test_buffer_catches_one_huge_frame(): assert m.buffer_misses([5000] * 10 + [30000] + [5000] * 10, 640, 0.25) >= 1  # 240 kbit against a 160 kbit buffer
def test_buffer_catches_slow_overspend(): assert m.buffer_misses([6000] * 200, 640, 0.25) > 50
def test_unused_bits_do_not_pile_up(): assert m.buffer_misses([0] * 1000 + [21000], 640, 0.25) == 1
def test_firstp_is_passed_as_a_switch_not_an_x264_option(monkeypatch):
    seen = {}; monkeypatch.setattr(m.subprocess, "run", lambda cmd, **k: seen.update(cmd=cmd, env=k["env"]) or type("R", (), dict(stdout="81 81 0 0.1", stderr="")))
    m.encode("all", "c", "batch12", 0.25, 400, "/dev/null", "firstp:qcomp=0.8"); assert seen["env"]["FIRSTP"] == "1" and "qcomp=0.8" in " ".join(seen["cmd"]) and "firstp" not in " ".join(seen["cmd"])
    m.encode("all", "c", "batch12", 0.25, 400, "/dev/null"); assert "FIRSTP" not in seen["env"]
from match.report import best_baseline
def test_baseline_may_cost_3_percent_more_but_not_4(): assert best_baseline({"a": [1.03] * 3, "b": [1.04] * 3}, [1.0] * 3, {"a": 1, "b": 9}) == "a"
def test_baseline_must_fit_in_every_timing_run(): assert best_baseline({"a": [1.0, 1.0, 1.0], "b": [1.0, 1.0, 1.2]}, [1.0] * 3, {"a": 1, "b": 9}) == "a"
def test_a_cheaper_better_baseline_wins(): assert best_baseline({"near": [1.0] * 3, "cheap": [0.5] * 3}, [1.0] * 3, {"near": 1, "cheap": 9}) == "cheap"
def test_no_baseline_fits(): assert best_baseline({"a": [2.0] * 3}, [1.0] * 3, {"a": 1}) is None
from measure import kind, source, per_source
def test_groups(): assert [kind(c) for c in ("ai/07", "std/bunny400", "std/aspen", "clean/jockey")] == ["ai", "clean", "ntia", "clean"]
def test_clips_from_one_film_are_one_source(): assert source("std/bunny400") == source("std/bunny1200") != source("std/elephants400")
def test_numbered_clips_stay_apart(): assert source("ai/01") != source("ai/02") and source("std/vidyo1") != source("std/vidyo3")
def test_one_source_counts_once(): assert sorted(per_source({"std/bunny400": 1, "std/bunny800": 3, "std/ducks": 10, "std/sintel": None})) == [2, 10]
