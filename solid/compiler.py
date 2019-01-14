from .geometry import boundary, grid
from .features import features, graph, interfaces
from .intent import resolve, Fault, SLOTS
from .profile import profile, assess, PROFILES
from .mesh import audit
from .sections import analyze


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
        "build_direction": "+Z",
        "references": [name for name in sorted(values) if SLOTS[name].reference],
        "intervals_um": {name: [SLOTS[name].low, SLOTS[name].high] for name in sorted(values)},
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
        if part["orientations"]["Z"]["unsupported_um2"]:
            warnings.append("Unsupported undersides in the selected build direction.")
        parts.append(mesh)
        reports.append(part)
    info.update(
        {
            "parts": reports,
            "size_um": size,
            "min_wall_um": values["wall"] // 2 if family == "enclosure" else values["wall"],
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
