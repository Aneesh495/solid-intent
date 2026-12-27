from solid.intent import parse
from solid.repair import propose
from test_clip import CLIP


def test_repair_preserves_reference_and_lock():
    bad = parse(CLIP.replace("24", "10").replace(".3mm", "1mm").replace("wall", "lock wall"))
    repairs = propose(bad)
    assert [r["field"] for r in repairs] == ["clearance"]
    assert repairs[0]["program"]["values_um"]["width"] == 10000
    assert repairs[0]["program"]["values_um"]["diameter"] == 6000
    assert bad["values_um"]["clearance"] == 1000


def test_repair_unlocked():
    bad = parse(CLIP.replace("lock width 24", "width 9"))
    assert any(r["field"] == "width" and r["value"] == 10600 for r in propose(bad))
