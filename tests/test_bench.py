"""Synthetic parser tests only. These numbers are not print observations."""

import pytest
from solid.bench import COLUMNS, summarize
from solid.intent import Fault


def fixture():
    lines = [",".join(COLUMNS)]
    for station in (1, 2, 3):
        for repeat in (1, 2):
            opening = "6.5" if repeat == 1 else "6.7"
            lines.append(f"clip-300,trial,{station},{repeat},24,{opening},6,2,snug,no,no,example")
    return ("\n".join(lines) + "\n").encode()


def test_observation_stats():
    report = summarize(fixture())
    assert report["variants_with_complete_readings"] == ["clip-300"]
    assert len(report["missing"]) == 11
    assert report["reports"][0]["dimensions"]["clearance"] == {
        "mean_mm": 0.3,
        "n": 6,
        "sample_variance_mm2": 0.003,
    }


def test_failed_readings():
    data = fixture().splitlines()[0] + b"\nclip-300,trial,1,1,,,,,failed,yes,yes,broken\n"
    report = summarize(data)
    assert not report["variants_with_complete_readings"]
    assert report["reports"][0]["dimensions"]["clearance"] is None


def test_operator_command(tmp_path, monkeypatch):
    from solid.cli import main
    from solid.bundle import decode

    csv = tmp_path / "readings.csv"
    out = tmp_path / "summary.json"
    csv.write_bytes(fixture())
    monkeypatch.setattr("sys.argv", ["solid", "bench", str(csv), "-o", str(out)])
    assert main() == 0
    assert decode(out.read_bytes()) == summarize(fixture())
    assert main() == 2


@pytest.mark.parametrize(
    "old,new",
    [
        (b"6.5", b"NaN"),
        (b"6.7", b"-1"),
        (b"trial,1,2", b"trial,1,1"),
        (b"snug", b"unknown"),
        (b"clip-300", b"missing"),
    ],
)
def test_rejection(old, new):
    with pytest.raises(Fault):
        summarize(fixture().replace(old, new))
