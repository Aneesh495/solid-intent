"""Independent geometric requirements, evaluated on imported triangle sections.

This module does not import the feature builder, grid, mesh writer or solver.
Use micrometres internally and millimetres for area reports.
"""

from itertools import pairwise

import numpy as np
from shapely import box, polygonize, get_parts, LineString, GeometryCollection, Polygon

from .intent import Fault


def check_profile(program, report):
    """Independent acceptance limits for the three frozen manufacturing profiles."""
    assumed = {
        "pla": ("PLA", 400, 200, 100, 8000, [200000, 200000, 180000]),
        "fine": ("PLA", 250, 100, 60, 4000, [120000, 120000, 120000]),
        "petg": ("PETG", 600, 300, 180, 6000, [180000, 180000, 160000]),
    }
    material, nozzle, layer, error, bridge, bed = assumed[program["profile"]]
    profile = report["profile"]
    fields = ("material", "nozzle", "layer", "error", "bridge", "bed")
    if (
        tuple(profile[k] for k in fields) != assumed[program["profile"]]
        or profile["min_wall"] != 2 * nozzle
    ):
        raise Fault("assumptions", "Profile differs from the frozen limits.")
    p = program["values_um"]
    if report["min_wall_um"] < nozzle * 2 or any(a > b for a, b in zip(report["size_um"], bed)):
        raise Fault("assumptions", "Wall or bed requirement failed.")
    if "clearance" in p:
        spread = error * (2 if program["family"] == "enclosure" else 1)
        clearance = p["clearance"]
        if report["fit"]["interval_um"] != [clearance - spread, clearance + spread]:
            raise Fault("assumptions", "Incorrect tolerance interval.")
    if "fastener" in p and p["fastener"] + 2 * p["clearance"] > bridge:
        raise Fault("assumptions", "Bridge exceeds profile.")
    for part in report["parts"]:
        height = part["bounds_um"][1][2]
        if part["layer_analysis"]["sample_count"] != (height + layer - 1) // layer:
            raise Fault("assumptions", "Unexpected layer count.")


def expected_sections(program):
    p = program["values_um"]
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    family = program["family"]
    c = p.get("clearance", 0)
    outer = box(0, 0, w, d)
    pocket = box(t, t, w - t, d - t)
    if family == "clip":
        gap = p["diameter"] + 2 * c
        x = (w - gap) // 2 + p.get("offset", 0)
        lip = p.get("lip", 0)
        top = h - t if lip else h
        return [
            [
                (0, t, outer),
                (t, top, outer - box(x, 0, x + gap, d)),
                (top, h, outer - box(x + lip, 0, x + gap - lip, d)),
            ]
        ]
    if family == "rack":
        gap = p["diameter"] + 2 * c
        pitch = p["pitch"]
        starts = [x for x in range(t, w - t - gap + 1, pitch)]
        padding = (w - starts[-1] - gap - t) // 2
        shape = outer
        for x in starts:
            shape -= box(x + padding, 0, x + padding + gap, d)
        return [[(0, t, outer), (t, h, shape)]]
    if family == "organizer":
        x = p["divider"]
        pocket -= box(x, t, x + t, d - t)
    if family == "box" and p.get("radius"):
        r = p["radius"]
        outer = box(r, r, w - r, d - r).buffer(r, quad_segs=12)
        pocket = box(r, r, w - r, d - r).buffer(r - t, quad_segs=12)
    if family in ("box", "organizer"):
        return [[(0, t, outer), (t, h, outer - pocket)]]
    if family == "enclosure":
        key = p["key"]
        x = (w - key) // 2 + p.get("offset", 0)
        notch = box(x - c, d - t, x + key + c, d - t // 2)
        tray = [(0, t, outer), (t, h - t, outer - pocket), (h - t, h, outer - (pocket | notch))]
        start = w + 5000
        cover = box(start, 0, start + w, d)
        boss = box(start + t + c, t + c, start + w - t - c, d - t - c)
        tab = box(start + x, t // 2 + c, start + x + key, t + c)
        return [tray, [(0, t, cover), (t, 2 * t, boss | tab)]]
    if family == "bracket":
        gap = p["fastener"] + 2 * c
        x, y, z = (w - gap) // 2, (d + t - gap) // 2, (h + t - gap) // 2
        upright = box(0, 0, w, t)
        return [
            [
                (0, t, outer - box(x, y, x + gap, y + gap)),
                (t, z, upright),
                (z, z + gap, upright - box(x, 0, x + gap, t)),
                (z + gap, h, upright),
            ]
        ]
    if family in ("adapter", "knob"):

        def port(name):
            size = p[name] + 2 * c
            x, y = (w - size) // 2, (d - size) // 2
            return outer - box(x, y, x + size, y + size)

        if family == "knob":
            return [[(0, h - t, port("shaft")), (h - t, h, outer)]]
        return [[(0, h // 2, port("shaft")), (h // 2, h, port("port"))]]
    raise Fault("requirements", "Unsupported family.")


def section(mesh, station, axis=2):
    """Parity of nested rings from triangle intersections, in micrometres."""
    points = np.rint(mesh.vertices * 1000).astype(np.int64)
    triangles = points[mesh.faces]
    cross = triangles[:, :, axis] - station
    active = triangles[(cross.min(1) < 0) & (cross.max(1) > 0)]
    lines = []
    for tri in active:
        hits = []
        for i in range(3):
            a, b = tri[i - 1], tri[i]
            if (a[axis] < station) != (b[axis] < station):
                position = a + (b - a) * ((station - a[axis]) / (b[axis] - a[axis]))
                hits.append(np.delete(position, axis).round(5))
        if len(hits) != 2:
            raise Fault("section", "Station intersects a vertex.")
        lines.append(LineString(hits))
    shape = GeometryCollection()
    for piece in get_parts(polygonize(lines)):
        shape = shape.symmetric_difference(Polygon(piece.exterior))
    return shape


def check_geometry(program, parts):
    """Check every open slab, including unexpected breaks introduced by export."""
    specs = expected_sections(program)
    if len(parts) != len(specs):
        raise Fault("requirements", "Part count mismatch.")
    if program["family"] == "enclosure":
        check_assembly(program, parts)
    tested = 0
    for mesh, slabs in zip(parts, specs):
        heights = set(np.rint(mesh.vertices[:, 2] * 1000).astype(int).tolist())
        heights.update(z for lo, hi, _ in slabs for z in (lo, hi))
        for a, b in pairwise(sorted(heights)):
            mid = (a + b) / 2
            expected = next(
                (shape for lo, hi, shape in slabs if lo < mid < hi), GeometryCollection()
            )
            actual = section(mesh, mid)
            if program["values_um"].get("radius"):
                # Rounded vertices are snapped to the nearest micrometre.
                error = actual.hausdorff_distance(expected)
                if not np.isfinite(error) or error > 1:
                    raise Fault("requirements", "Fillet exceeds one micrometre of chord error.")
            elif actual.symmetric_difference(expected).area > 0.001:
                raise Fault("requirements", f"Unexpected section at Z={mid / 1000:g} mm.")
            tested += 1
    return tested


def check_assembly(program, parts):
    """Measure the registered lid from actual cross sections on either side of the seat."""
    from shapely.affinity import scale, translate

    p = program["values_um"]
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    tray, lid = parts
    walls = section(tray, h - t / 2)
    plug = section(lid, 1.5 * t)
    inserted = translate(scale(plug, xfact=1, yfact=-1, origin=(0, 0)), xoff=-w - 5000, yoff=d)
    if inserted.intersection(walls).area > 0.001:
        raise Fault("assembly", "The exported lid intersects the tray.")
    clearance = inserted.distance(walls)
    if abs(clearance - p["clearance"]) > 0.01:
        raise Fault("assembly", "The exported lid clearance differs from the request.")
    if inserted.bounds[3] <= d - t:
        raise Fault("assembly", "The tab does not enter the notch.")
    wrong = translate(scale(inserted, xfact=-1, yfact=-1, origin=(0, 0)), xoff=w, yoff=d)
    if wrong.intersection(walls).area <= 0:
        raise Fault("assembly", "The key admits the reversed lid.")


def delta(before, after, station):
    # A station coincident with a vertex uses the positive side of the plane.
    planes = {int(v) for mesh in (before, after) for v in np.rint(mesh.vertices[:, 1] * 1000)}
    if station in planes:
        station += 0.25
    a, b = (section(mesh, station, axis=1) for mesh in (before, after))
    return {
        "axis": "Y",
        "station_um": station,
        "before_area_mm2": round(a.area / 1e6, 6),
        "after_area_mm2": round(b.area / 1e6, 6),
        "added_mm2": round((b - a).area / 1e6, 6),
        "removed_mm2": round((a - b).area / 1e6, 6),
        "before_bounds_um": list(a.bounds),
        "after_bounds_um": list(b.bounds),
        "before_width_um": round(a.bounds[2] - a.bounds[0]),
        "after_width_um": round(b.bounds[2] - b.bounds[0]),
    }
