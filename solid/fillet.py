"""Rounded bin with concentric inner and outer quarter circles."""

from math import cos, sin, pi

from shapely import Polygon, constrained_delaunay_triangles

from .intent import Fault


def outline(w, d, r, inset):
    pts = []
    for quadrant, (x, y) in enumerate(((w - r, d - r), (r, d - r), (r, r), (w - r, r))):
        for i in range(13):
            theta = (quadrant + i / 12) * pi / 2
            pts.append((round(x + (r - inset) * cos(theta)), round(y + (r - inset) * sin(theta))))
    return pts


def rounded_bin(values, profile):
    w, d, h, t, r = (values[k] for k in ("width", "depth", "height", "wall", "radius"))
    if r < t + profile.nozzle or 2 * r >= min(w, d):
        raise Fault(
            "radius",
            "Leave space for a rounded inner wall and straight sides.",
            "radius",
            "wall",
            "width",
            "depth",
        )
    outside = outline(w, d, r, 0)
    inside = outline(w, d, r, t)
    minimum = Polygon(outside).exterior.distance(Polygon(inside).exterior)
    if minimum < profile.minimum:
        raise Fault(
            "thin_wall",
            "The tessellated corner is below the minimum wall.",
            "radius",
            "wall",
            "profile",
        )
    vertices, faces = {}, []

    def point(xy, z):
        return vertices.setdefault((*xy, z), len(vertices))

    def cap(shape, z, up):
        for triangle in constrained_delaunay_triangles(shape).geoms:
            indices = [point((int(x), int(y)), z) for x, y in list(triangle.exterior.coords)[:3]]
            faces.append(tuple(indices if triangle.exterior.is_ccw == up else indices[::-1]))

    def sides(loop, bottom):
        for a, b in zip(loop, loop[1:] + loop[:1]):
            x, y = point(a, bottom), point(b, bottom)
            u, v = point(a, h), point(b, h)
            faces.extend([(x, y, v), (x, v, u)])

    cap(Polygon(outside), 0, False)
    cap(Polygon(inside), t, True)
    cap(Polygon(outside, [inside]), h, True)
    sides(outside, 0)
    sides(inside[::-1], t)
    return (list(vertices), faces), {
        "outside_um": list(map(list, outside)),
        "inside_um": list(map(list, inside)),
        "floor_um": t,
        "minimum_um": int(minimum),
        "segments_per_quarter": 12,
        "radius_um": r,
    }
