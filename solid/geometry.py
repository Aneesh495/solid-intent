"""Exact rectilinear CSG with a conforming boundary triangulation."""

from dataclasses import dataclass
from itertools import product

from .intent import Fault

Point = tuple[int, int, int]


@dataclass(frozen=True)
class Feature:
    name: str
    start: Point
    stop: Point
    cut: bool = False


def clip(p):
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    gap = p["diameter"] + 2 * p["clearance"]
    if w < gap + 2 * t:
        raise Fault(
            "fit",
            f"Width must allow {gap / 1000:g} mm plus two walls.",
            "width",
            "diameter",
            "clearance",
            "wall",
        )
    if h < t + (p["diameter"] + 1) // 2:
        raise Fault(
            "seat", "The side walls must reach the cable centerline.", "height", "diameter", "wall"
        )
    left = (w - gap) // 2 + p.get("offset", 0)
    if left + gap + t > w:
        raise Fault(
            "datum",
            "The shifted channel cuts through the right wall.",
            "offset",
            "width",
            "diameter",
            "clearance",
            "wall",
        )
    features = [
        Feature("base", (0, 0, 0), (w, d, h)),
        Feature("channel", (left, 0, t), (left + gap, d, h), True),
    ]
    lip = p.get("lip", 0)
    if lip:
        if 2 * lip >= gap or h < 2 * t + p["diameter"]:
            raise Fault(
                "retention",
                "Leave an opening and room below the lips for the cable.",
                "lip",
                "height",
                "diameter",
                "wall",
                "clearance",
            )
        features.extend(
            [
                Feature("left_lip", (left, 0, h - t), (left + lip, d, h)),
                Feature("right_lip", (left + gap - lip, 0, h - t), (left + gap, d, h)),
            ]
        )
    return features


def rack(p):
    """Fit a centered array of identical seats at an explicit pitch."""
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    gap = p["diameter"] + 2 * p["clearance"]
    pitch = p["pitch"]
    if pitch < gap + t:
        raise Fault(
            "pitch",
            "Allow a full wall between neighboring seats.",
            "diameter",
            "clearance",
            "wall",
            "pitch",
        )
    count = 1 + (w - 2 * t - gap) // pitch
    if not 2 <= count <= 6:
        raise Fault(
            "channels",
            "The requested pitch and width must admit two to six channels.",
            "pitch",
            "width",
            "diameter",
            "clearance",
            "wall",
        )
    if h < t + (p["diameter"] + 1) // 2:
        raise Fault(
            "seat", "The side walls must reach the cable centerline.", "height", "diameter", "wall"
        )
    left = (w - gap - (count - 1) * pitch) // 2
    features = [Feature("base", (0, 0, 0), (w, d, h))]
    for index in range(count):
        x = left + index * pitch
        features.append(Feature(f"channel_{index + 1}", (x, 0, t), (x + gap, d, h), True))
    return features


def enclosure(p):
    """The lid prints flat beside the tray. Its plug is mirrored in Y on assembly."""
    w, d, h, t, key, c = (p[k] for k in ("width", "depth", "height", "wall", "key", "clearance"))
    start = (w - key) // 2 + p.get("offset", 0)
    if min(w, d) < 3 * t + 2 * c or h < 2 * t:
        raise Fault(
            "pocket",
            "Leave space for the plug and two walls.",
            "width",
            "depth",
            "height",
            "wall",
            "clearance",
        )
    if key < t or start < t + c or start + key > w - t - c:
        raise Fault(
            "key",
            "Keep the key inside the pocket with room for clearance.",
            "key",
            "offset",
            "clearance",
            "width",
            "wall",
        )
    if t // 2 < p["_minimum"]:
        raise Fault(
            "thin_key", "The key recess leaves less than two beads of wall.", "wall", "profile"
        )
    tray = [
        Feature("body", (0, 0, 0), (w, d, h)),
        Feature("pocket", (t, t, t), (w - t, d - t, h), True),
        Feature("notch", (start - c, d - t, h - t), (start + key + c, d - t // 2, h), True),
    ]
    # Tab leaves clearance at the end of the notch. Its remaining projection
    # must reach into the cut wall to enforce the keyed orientation.
    if c >= t // 2:
        raise Fault(
            "registration", "Clearance must be less than half the wall.", "clearance", "wall"
        )
    x = w + 5000
    lid = [
        Feature("cover", (x, 0, 0), (x + w, d, t)),
        Feature("plug", (x + t + c, t + c, t), (x + w - t - c, d - t - c, 2 * t)),
        Feature("tab", (x + start, t // 2 + c, t), (x + start + key, t + c, 2 * t)),
    ]
    return tray, lid


def grid(features):
    planes = [
        sorted({point[axis] for f in features for point in (f.start, f.stop)}) for axis in range(3)
    ]
    cells = set()
    for f in features:
        ranges = [
            range(coords.index(a), coords.index(b)) for coords, a, b in zip(planes, f.start, f.stop)
        ]
        if not all(ranges):
            raise Fault("feature", f"Empty feature {f.name}.")
        if f.cut:
            cells.difference_update(product(*ranges))
        else:
            cells.update(product(*ranges))
    return planes, cells


def boundary(planes, cells):
    vertices, triangles = {}, []
    for cell in sorted(cells):
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for direction in (-1, 1):
                neighbor = list(cell)
                neighbor[axis] += direction
                if tuple(neighbor) in cells:
                    continue
                corners = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    index = list(cell)
                    index[axis] += direction > 0
                    index[u] += du
                    index[v] += dv
                    point = tuple(coords[i] for coords, i in zip(planes, index))
                    corners.append(vertices.setdefault(point, len(vertices)))
                a, b, c, d = corners if direction > 0 else corners[::-1]
                triangles.extend(((a, b, c), (a, c, d)))
    return list(vertices), triangles
