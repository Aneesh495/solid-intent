"""Rectangular workshop parts. All cuts are expressed in the bed frame."""

from .geometry import Feature
from .intent import Fault


def box(p):
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    if min(w, d) <= 2 * t or h <= t:
        raise Fault(
            "pocket",
            "The box needs an open pocket above the floor.",
            "width",
            "depth",
            "height",
            "wall",
        )
    features = [Feature("body", (0, 0, 0), (w, d, h))]
    x = p.get("divider")
    if x is None:
        features.append(Feature("pocket", (t, t, t), (w - t, d - t, h), True))
    else:
        if x <= t or x + 2 * t >= w:
            raise Fault(
                "divider", "Leave a pocket on each side of the divider.", "divider", "wall", "width"
            )
        features.extend(
            [
                Feature("left_pocket", (t, t, t), (x, d - t, h), True),
                Feature("right_pocket", (x + t, t, t), (w - t, d - t, h), True),
            ]
        )
    return features


def bracket(p):
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    slot = p["fastener"] + 2 * p["clearance"]
    if w < slot + 2 * t or min(d, h) < slot + 3 * t:
        raise Fault(
            "slots",
            "Keep one wall of material around both slots.",
            "width",
            "depth",
            "height",
            "wall",
            "fastener",
            "clearance",
        )
    x, y, z = (w - slot) // 2, (d + t - slot) // 2, (h + t - slot) // 2
    return [
        Feature("foot", (0, 0, 0), (w, d, t)),
        Feature("upright", (0, 0, t), (w, t, h)),
        Feature("foot_slot", (x, y, 0), (x + slot, y + slot, t), True),
        Feature("upright_slot", (x, 0, z), (x + slot, t, z + slot), True),
    ]


def socket(p):
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    features = [Feature("body", (0, 0, 0), (w, d, h))]
    if h < 2 * t:
        raise Fault(
            "socket", "Allow a wall above the socket and room for the shaft.", "height", "wall"
        )
    mid = h // 2 if "port" in p else h - t
    ports = [("shaft", 0, mid)]
    if "port" in p:
        ports.append(("port", mid, h))
    for name, low, high in ports:
        opening = p[name] + 2 * p["clearance"]
        if min(w, d) < opening + 2 * t:
            raise Fault(
                "socket",
                "Leave a full wall on all sides of the socket.",
                "width",
                "depth",
                "wall",
                name,
                "clearance",
            )
        x, y = (w - opening) // 2, (d - opening) // 2
        features.append(Feature(name, (x, y, low), (x + opening, y + opening, high), True))
    return features
