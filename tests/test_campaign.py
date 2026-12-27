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


def test_template_coverage():
    from solid.templates import TEMPLATES
    from solid.intent import FAMILIES, parse

    assert {parse(text)["family"] for text in TEMPLATES.values()} == set(FAMILIES)


def test_duplicate_json():
    with pytest.raises(Fault, match="Duplicate"):
        decode(b'{"width":2,"width":12}')
    assert decode(encode({"width": 12})) == {"width": 12}
