"""Digital checks of external perimeter paths at fixed bench stations.

The slicer offsets outer and inner loops in opposite directions. Undo that
offset with the declared bead width, rather than measuring a raw path span.
"""

from .intent import Fault

BEAD_MM = 0.45


def spans(path):
    return [round(max(coords) - min(coords), 3) for coords in zip(*path)]


def gauge(layers, program):
    family = program["family"]
    p = program["values_um"]
    z = 3 if family == "enclosure" else 4
    layer = next((item for item in layers if item["z_mm"] == z), None)
    if layer is None:
        raise Fault("gauge", "Missing bench station.")
    paths = layer["external_perimeters"]
    if len(paths) != (3 if family == "enclosure" else 2):
        raise Fault("gauge", "Unexpected perimeter count at the bench station.")
    result = {"z_mm": z, "bead_mm": BEAD_MM}
    if family == "clip":
        limits = sorted((min(x for x, y in path), max(x for x, y in path)) for path in paths)
        base = limits[1][1] - limits[0][0] + BEAD_MM
        opening = limits[1][0] - limits[0][1] - BEAD_MM
        mate = p["diameter"] / 1000
        result["centerlines_mm"] = [list(span) for span in limits]
        result["channel_mm"] = round(opening, 3)
    else:
        ordered = sorted(map(spans, paths))
        base = ordered[-1][0] + BEAD_MM
        opening = ordered[-2][0] - BEAD_MM
        result["path_spans_mm"] = ordered
        if family == "knob":
            mate = p["shaft"] / 1000
            result["socket_mm"] = [round(width - BEAD_MM, 3) for width in ordered[0]]
            if result["socket_mm"] != [round(opening, 3)] * 2:
                raise Fault("gauge", "Socket opening is not square.")
        elif family == "enclosure":
            mate = ordered[0][0] + BEAD_MM
            result["plug_mm"] = round(mate, 3)
            result["pocket_mm"] = round(opening, 3)
            if round(opening, 3) != (p["width"] - 2 * p["wall"]) / 1000:
                raise Fault("gauge", "Pocket width differs from the requested wall.")
        else:
            raise Fault("gauge", "Unsupported bench family.")
    result.update(
        base_mm=round(base, 3),
        opening_mm=round(opening, 3),
        mate_mm=round(mate, 3),
        clearance_mm=round((opening - mate) / 2, 3),
    )
    if result["base_mm"] != p["width"] / 1000 or result["clearance_mm"] != p["clearance"] / 1000:
        raise Fault("gauge", "Measured perimeter disagrees with the requested fit.")
    return result
