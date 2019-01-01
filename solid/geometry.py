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
    left = (w - gap) // 2
    return [
        Feature("base", (0, 0, 0), (w, d, h)),
        Feature("channel", (left, 0, t), (left + gap, d, h), True),
    ]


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
