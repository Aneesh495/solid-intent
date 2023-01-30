from .geometry import boundary, grid
from .features import features, graph, interfaces, focus_frames
from .intent import resolve, Fault, SLOTS
from .profile import profile, assess, PROFILES
from .mesh import audit
from .sections import analyze
from .fillet import rounded_bin
from shapely import Polygon
from .solver import intervals


def compile_part(program):
    values = resolve(program)
    machine = profile(program["profile"])
    warnings, fit = assess(program["family"], values, machine)
    family = program["family"]
    groups = features(family, values, machine)
    info = {
        "profile": machine.data(),
        "fit": interfaces(family, values, groups, fit),
        "warnings": warnings,
        "features": graph(groups),
        "focus_frames": focus_frames(groups, values),
        "build_direction": "+Z",
        "references": [name for name in sorted(values) if SLOTS[name].reference],
        "intervals_um": intervals(family, values, machine),
    }
    size = [values["width"], values["depth"], values["height"]]
    if family == "enclosure":
        size[0] = 2 * size[0] + 5000
    if any(s > b for s, b in zip(size, machine.bed)):
        raise Fault(
            "envelope", "Part exceeds the print envelope.", "width", "depth", "height", "profile"
        )
    parts, reports = [], []
    for group in groups:
        planes, cells = grid(group)
        mesh = boundary(planes, cells)
        part = audit(*mesh)
        part.update(analyze(planes, cells, part, machine))
        if values.get("radius"):
            mesh, outline = rounded_bin(values, machine)
            part.update(audit(*mesh))
            part["outline"] = outline
            info["features"].append(
                {
                    "id": "0.fillet",
                    "after": ["0.pocket"],
                    "frame": "bed",
                    "operation": "round",
                    "radius_um": values["radius"],
                }
            )
            part["min_run_um"] = outline["minimum_um"]
            part["layer_analysis"]["first_layer_um2"] = round(Polygon(outline["outside_um"]).area)
            del part["cells"]
            for step in part["layer_analysis"]["changes"]:
                del step["rectangles"]
            for axis in ("X", "Y"):
                part["orientations"][axis] = {"status": "unassessed for curved walls"}
        if part["orientations"]["Z"]["unsupported_um2"]:
            warnings.append("Unsupported undersides in the selected build direction.")
        parts.append(mesh)
        reports.append(part)
    info.update(
        {
            "parts": reports,
            "size_um": size,
            "min_wall_um": values["wall"] // 2
            if family == "enclosure"
            else min(values["wall"], reports[0]["min_run_um"]),
            "separation_um": 5000 if len(parts) > 1 else None,
        }
    )
    return parts, info


def substitutions(program):
    choices = {}
    for name in PROFILES:
        try:
            report = compile_part({**program, "profile": name})[1]
            choices[name] = {
                "status": "accepted",
                "warnings": report["warnings"],
                "fit": report["fit"],
            }
        except Fault as error:
            choices[name] = error.data()
    return choices
