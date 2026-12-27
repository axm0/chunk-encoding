from audit_run import audit, grid
import pytest


@pytest.mark.parametrize("kind,count", [("capped",20240), ("uncapped",2200), ("svt",1760)])
def test_grid(kind, count):
    clips = {str(i):81 for i in range(110)}
    expected = grid(kind, clips, "8,10+rtc=1")
    assert len(expected) == count
    rows = [dict(clip=c,name=v,buf=b,rate=r,n=81,late=0,bytes=1000,vmaf=80,ssim=12,worst5=60)
            for c,v,b,r in expected]
    audit(rows, expected, clips)
    for bad in (rows[:-1], rows + rows[:1], [dict(rows[0], n=69)], [dict(rows[0], vmaf=float("nan"))]):
        with pytest.raises(ValueError):
            audit(bad, expected, clips)


def test_incomparable_offset_stops_scoring(monkeypatch):
    import runpy
    from pathlib import Path
    monkeypatch.setattr("sys.argv", ["judge.py"])
    save = runpy.run_path(str(Path(__file__).with_name("judge.py")))["save"]
    def curve(base):
        return [dict(name="test", bytes=i * 10, rate=i, vmaf=base+i) for i in range(1,5)]
    ref = {f"k{i}/01":curve(50) for i in range(1,4)}
    assert save(ref, ref, ref, "vmaf") == {"ai/01":0}
    for changed in (curve(70), curve(50)[:3], [curve(50)[0]]*4):
        with pytest.raises(ValueError, match="k2/01"):
            save(ref, {**ref, "k2/01":changed}, ref, "vmaf")


@pytest.mark.parametrize("bad", [dict(late=0.5), dict(bytes=True), dict(late=82)])
def test_counts_are_physical(bad):
    row = dict(clip="a", name="z", buf=1, rate=400, n=81, late=0, bytes=90,
               vmaf=90, ssim=14, worst5=70)
    audit([row], {("a", "z", 1, 400)}, {"a": 81})
    with pytest.raises(ValueError, match="invalid measurement"):
        audit([{**row, **bad}], {("a", "z", 1, 400)}, {"a": 81})
