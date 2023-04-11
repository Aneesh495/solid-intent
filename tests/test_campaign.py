from collections import Counter

import pytest

from solid.campaign import cases, run_case, controls, revision_demo
from solid.intent import Fault
from solid.bundle import encode, decode


def test_frozen_dimensions():
    rows = cases()
    counts = Counter(r["expected"] for r in rows)
    assert counts["verified"] == 168
    assert counts["measurement"] == 28
    for row in rows:
        if row["expected"] != "verified":
            assert run_case(row)["outcome"] == row["expected"]


def test_pinned_input():
    example = cases()[0]
    example["program"]["values_um"]["width"] += 1
    with pytest.raises(Fault, match="frozen"):
        run_case(example)


def test_negative_controls():
    assert len(controls()) == 8
    assert revision_demo()["delta"]["removed_mm2"] == 2.4


def test_second_measurement():
    from solid.campaign import SECOND_MEASUREMENT

    result = revision_demo(SECOND_MEASUREMENT, 3.0)
    assert result["after"]["program"]["values_um"]["diameter"] == 6200
    assert result["after"]["program"]["values_um"]["clearance"] == 450
    assert result["delta"]["after_width_um"] == 24000


def test_template_coverage():
    from solid.templates import TEMPLATES
    from solid.intent import FAMILIES, parse

    assert {parse(text)["family"] for text in TEMPLATES.values()} == set(FAMILIES)


def test_duplicate_json():
    with pytest.raises(Fault, match="Duplicate"):
        decode(b'{"width":2,"width":12}')
    assert decode(encode({"width": 12})) == {"width": 12}


def test_rehashed_capture(tmp_path, monkeypatch):
    from solid import campaign
    from solid.bundle import digest
    from subprocess import check_output

    revision = check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    path = tmp_path / "report.json"

    def workload(sha):
        return {
            "source": campaign.source(),
            "revision": sha,
            "rows": [campaign.run_case(cases()[0])],
        }

    monkeypatch.setattr(campaign, "results", workload)
    data = workload(revision)
    data["rows"][0]["size_um"][0] += 100
    capture = {
        "results": data,
        "sha256": digest(encode(data)),
        "duration_s": 1,
        "environment": {
            "python": "fixture",
            "system": "fixture",
            "machine": "fixture",
            "versions": {},
        },
    }
    path.write_bytes(encode(capture))
    with pytest.raises(Fault, match="Recomputed"):
        campaign.replay(path, revision)
