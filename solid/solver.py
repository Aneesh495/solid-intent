"""One-coordinate feasible intervals with all other dimensions fixed.

Bounds are integer inequalities. A change to more than one variable must be
recompiled because the slices through the feasible set are not independent.
"""

from .intent import SLOTS
from math import cos, pi, ceil


def intervals(family, p, machine):
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    c = p.get("clearance", 0)
    limits = {name: [SLOTS[name].low, SLOTS[name].high] for name in p}

    def bound(name, lo=None, hi=None):
        if name not in limits:
            return
        low, high = limits[name]
        limits[name] = [
            max(lo, low) if lo is not None else low,
            min(hi, high) if hi is not None else high,
        ]

    bed_x, bed_y, bed_z = machine.bed
    bound("width", machine.minimum, (bed_x - 5000) // 2 if family == "enclosure" else bed_x)
    bound("depth", machine.minimum, bed_y)
    bound("height", hi=bed_z)
    bound("wall", machine.minimum)
    offset = p.get("offset", 0)
    if family == "clip":
        diameter = p["diameter"]
        gap = diameter + 2 * c
        lip = p.get("lip", 0)
        bound("width", gap + 2 * (t + offset))
        bound("offset", hi=(w - gap) // 2 - t)
        bound("clearance", hi=(w - diameter) // 2 - t - offset)
        bound("diameter", hi=w - 2 * (c + t + offset))
        bound("wall", hi=(w - gap) // 2 - offset)
        if lip:
            bound("height", 2 * t + diameter)
            bound("diameter", 2 * lip + 1 - 2 * c, h - 2 * t)
            bound("clearance", (2 * lip + 2 - diameter) // 2)
            bound("wall", hi=(h - diameter) // 2)
            bound("lip", machine.nozzle, min(machine.bridge, (gap - 1) // 2))
        else:
            bound("height", t + (diameter + 1) // 2)
            bound("diameter", hi=2 * (h - t))
            bound("wall", hi=h - (diameter + 1) // 2)
    if family == "rack":
        gap = p["diameter"] + 2 * c
        pitch = p["pitch"]
        bound("width", 2 * t + gap + pitch, 2 * t + gap + 6 * pitch - 1)
        bound("height", t + (p["diameter"] + 1) // 2)
        bound("pitch", max(gap + t, (w - 2 * t - gap) // 6 + 1), w - 2 * t - gap)
        bound(
            "wall",
            (w - gap - 6 * pitch) // 2 + 1,
            min((w - gap - pitch) // 2, pitch - gap, h - (p["diameter"] + 1) // 2),
        )
        low, high = w - 2 * t - 6 * pitch + 1, min(pitch - t, w - 2 * t - pitch)
        bound("diameter", low - 2 * c, min(high - 2 * c, 2 * (h - t)))
        bound("clearance", (low - p["diameter"] + 1) // 2, (high - p["diameter"]) // 2)
    if family == "enclosure":
        key = p["key"]
        bound("wall", 2 * max(machine.minimum, c + 1), min(key, h // 2, (min(w, d) - 2 * c) // 3))
        bound("width", max(3 * t + 2 * c, key + 2 * (t + c + offset)))
        bound("depth", 3 * t + 2 * c)
        bound("height", 2 * t)
        bound("key", t, w - 2 * (t + c + offset))
        bound("offset", hi=(w - key) // 2 - t - c)
        bound(
            "clearance", hi=min(t // 2 - 1, (w - key) // 2 - t - offset, (min(w, d) - 3 * t) // 2)
        )
    if family == "bracket":
        gap = p["fastener"] + 2 * c
        bound("width", gap + 2 * t)
        bound("depth", gap + 3 * t)
        bound("height", gap + 3 * t)
        span = min(w - 2 * t, d - 3 * t, h - 3 * t, machine.bridge)
        bound("fastener", hi=span - 2 * c)
        bound("clearance", hi=(span - p["fastener"]) // 2)
        bound("wall", hi=min((w - gap) // 2, (min(d, h) - gap) // 3))
    if family in ("adapter", "knob"):
        opening = max(p["shaft"], p.get("port", 0))
        for axis in ("width", "depth"):
            bound(axis, opening + 2 * (c + t))
        bound("height", 2 * t)
        bound("wall", hi=min(h // 2, (min(w, d) - opening) // 2 - c))
        bound("clearance", hi=(min(w, d) - opening) // 2 - t)
        bound("shaft", hi=min(w, d) - 2 * (c + t))
        if family == "adapter":
            bound("port", p["shaft"] - 2 * machine.bridge, min(w, d) - 2 * (c + t))
            bound("shaft", hi=p["port"] + 2 * machine.bridge)
    if family in ("box", "organizer"):
        bound("width", 2 * t + 1)
        bound("depth", 2 * t + 1)
        bound("height", t + 1)
        bound("wall", hi=min((min(w, d) - 1) // 2, h - 1))
        if family == "organizer":
            x = p["divider"]
            bound("divider", t + 1, w - 2 * t - 1)
            bound("width", x + 2 * t + 1)
            bound("wall", hi=min(x - 1, (w - x - 1) // 2))
        if p.get("radius"):
            r = p["radius"]
            # The chord shortens the radial wall and both contours are snapped.
            safe_wall = ceil((machine.minimum + 2) / cos(pi / 48))
            bound("wall", min(t, safe_wall))
            bound("width", 2 * r + 1)
            bound("depth", 2 * r + 1)
            bound("radius", t + machine.nozzle, (min(w, d) - 1) // 2)
            bound("wall", hi=r - machine.nozzle)
    return limits
