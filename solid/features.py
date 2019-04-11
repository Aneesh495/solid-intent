"""Feature dependencies and mating checks in local and assembly frames."""

from .geometry import clip, enclosure, rack
from .workshop import box, bracket, socket
from .intent import Fault

BUILD = {
    "clip": clip,
    "rack": rack,
    "box": box,
    "organizer": box,
    "bracket": bracket,
    "knob": socket,
    "adapter": socket,
}


def features(family, p, machine):
    if family == "enclosure":
        return enclosure(p | {"_minimum": machine.minimum})
    return [BUILD[family](p)]


def graph(groups):
    nodes = []
    for part, group in enumerate(groups):
        parent = []
        for feature in group:
            name = f"{part}.{feature.name}"
            nodes.append(
                {
                    "id": name,
                    "after": parent,
                    "operation": "subtract" if feature.cut else "add",
                    "frame": "bed",
                    "start_um": list(feature.start),
                    "stop_um": list(feature.stop),
                }
            )
            parent = [name]
    return nodes


def focus_frames(groups, values):
    """Local editing frames remain attached to feature datums across revisions."""
    frames = []
    for i, group in enumerate(groups):
        origin = group[0].start
        for item in group:
            center = [a + b for a, b in zip(item.start, item.stop)]
            frames.append(
                {
                    "feature": f"{i}.{item.name}",
                    "part_origin_um": list(origin),
                    "center2_um": center,
                    "local_center2_um": [x - 2 * y for x, y in zip(center, origin)],
                    "axes": ["+X", "+Y", "+Z"],
                }
            )
    if "diameter" in values:
        for frame in frames:
            if frame["feature"].startswith("0.channel"):
                frame["seat_center2_um"] = [
                    frame["center2_um"][0],
                    values["depth"],
                    2 * values["wall"] + values["diameter"],
                ]
    return frames


def mate(groups, p, fit):
    """Check the inserted plug and tab independently of the print layout."""
    tray, lid = groups
    _, pocket, notch = tray
    cover, plug, tab = lid
    w, d, h, t = (p[k] for k in ("width", "depth", "height", "wall"))
    shift = cover.start[0]

    def inserted(f):
        a, b = f.start, f.stop
        return (a[0] - shift, d - b[1], h + t - b[2]), (b[0] - shift, d - a[1], h + t - a[2])

    low, high = inserted(plug)
    start, end = inserted(tab)
    c = p["clearance"]
    if (
        low[:2] != (pocket.start[0] + c, pocket.start[1] + c)
        or high[:2] != (pocket.stop[0] - c, pocket.stop[1] - c)
        or start[0] != notch.start[0] + c
        or end[0] != notch.stop[0] - c
        or end[1] != notch.stop[1] - c
        or start[1] != high[1]
        or end[1] <= pocket.stop[1]
        or start[2] != notch.start[2]
        or end[2] != h
        or low[2] < pocket.start[2]
        or high[2] != h
        or cover.stop[0] - shift != w
    ):
        raise Fault("assembly", "The lid cannot register in the tray.")
    return {
        **fit,
        "plug_um": [list(low), list(high)],
        "tab_um": [list(start), list(end)],
        "seat_z_um": h,
        "flip_axis": "X",
        "lid_translation_um": [-shift, d, h + t],
    }


def interfaces(family, p, groups, fit):
    if family == "enclosure":
        return mate(groups, p, fit)
    if fit is None:
        return None
    features = groups[0]
    axes = {"clip": "Y", "rack": "Y", "bracket": "Z", "adapter": "Z", "knob": "Z"}
    fit["mating_surfaces"] = []
    for f in features:
        if not f.cut:
            continue
        span = f.stop[0] - f.start[0]
        ref = {"clip": "diameter", "rack": "diameter", "bracket": "fastener"}.get(family, f.name)
        if span != p[ref] + 2 * p["clearance"]:
            raise Fault("interface", "The opening disagrees with its reference.", ref)
        fit["mating_surfaces"].append(
            {
                "feature": f.name,
                "reference": ref,
                "opening_um": span,
                "axis": "Y" if f.name == "upright_slot" else axes[family],
                "center2_um": [a + b for a, b in zip(f.start, f.stop)],
            }
        )
    if family == "rack":
        fit["channels"] = len(fit["mating_surfaces"])
        fit["pitch_um"] = p["pitch"]
    if family == "clip":
        fit["mouth_um"] = span - 2 * p.get("lip", 0)
        fit["snap_required"] = fit["mouth_um"] < p["diameter"]
    return fit
