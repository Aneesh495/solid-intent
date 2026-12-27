import pytest
from solid.gauges import gauge
from solid.intent import Fault, parse
from solid.templates import TEMPLATES


def test_enclosure():
    # An offset print layout does not change the plug and pocket widths.
    paths = [[[0, 0], [39.55, 29.55]], [[5, 8], [41.45, 34.45]], [[100, 1], [134.95, 26.95]]]
    layers = [{"z_mm": 3, "external_perimeters": paths}]
    p = parse(TEMPLATES["enclosure"])
    result = gauge(layers, p)
    assert result["clearance_mm"] == 0.3
    assert result["plug_mm"] == 35.4
    paths[-1][1][0] += 0.2
    with pytest.raises(Fault, match="fit"):
        gauge(layers, p)


def test_knob():
    p = parse(TEMPLATES["knob"])
    layers = [
        {"z_mm": 4, "external_perimeters": [[[0, 0], [19.55, 19.55]], [[5, 5], [12.05, 12.05]]]}
    ]
    assert gauge(layers, p)["socket_mm"] == [6.6, 6.6]
    layers[0]["external_perimeters"][1][1][1] += 0.1
    with pytest.raises(Fault, match="square"):
        gauge(layers, p)
