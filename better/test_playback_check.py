import pytest
from playback_check import measure, audit


def example():
    return dict(
        mode="wc",
        name="one.ivf",
        events=[],
        arrive=[750 * i for i in range(27)],
        shown={str(i): 750 * ((i - 9) // 12 + 1) + 62.5 * ((i - 9) % 12) for i in range(9, 309)},
    )


def test_crossing_and_missing_are_separate():
    r = example()
    del r["shown"]["21"]
    r["shown"]["20"] = 1500
    samples, late, miss = measure(r)
    assert len(samples) == 299 and miss == 1 and sum(late) == late[-1] == 1


def test_overwritten_frames_are_invalid():
    r = example()
    r["shown"]["10"] = r["shown"]["9"]
    with pytest.raises(ValueError, match="duplicate"):
        measure(r)


def test_missing_control_is_invalid():
    with pytest.raises(ValueError, match="incomplete"):
        audit([example()])


def test_withholding_is_separate_from_delay_rule():
    from withheld_check import leads

    r = example()
    r["held"] = {}
    for k in (3, 8, 13, 18, 23):
        for j in range(k, len(r["arrive"])):
            r["arrive"][j] += 400
        r["held"][str(k)] = r["arrive"][k]
    with pytest.raises(ValueError, match="diagnostic"):
        measure(r)
    del r["shown"]["31"]
    r["shown"]["32"] = r["held"]["3"] + 10
    assert leads(r)[:2] == [None, -10]
    assert len(leads(r)) == 10


@pytest.mark.parametrize("field,index", [("shown", "11"), ("arrive", 2)])
def test_invalid_clock_reading(field, index):
    row = example()
    row[field][index] = float("nan")
    with pytest.raises(ValueError):
        measure(row)
