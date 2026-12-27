"""Bounded proposals. A proposal is a separately compiled, uncommitted document."""

from .compiler import compile_part
from .intent import Fault, SLOTS, validate
from .profile import profile


def propose(program):
    validate(program)
    try:
        compile_part(program)
        return []
    except Fault as fault:
        conflict = fault.fields
    p = program["values_um"]
    if not all(k in p for k in ("width", "depth", "wall", "height")):
        return []
    w, d, t, h = (p[k] for k in ("width", "depth", "wall", "height"))
    machine = profile(program["profile"])
    minimum = machine.minimum * (2 if program["family"] == "enclosure" else 1)
    c = p.get("clearance", 0)
    candidates = {
        "wall": minimum,
        "offset": 0,
        "lip": 0,
        "clearance": 0,
        "width": 2 * t + machine.nozzle,
        "depth": 2 * t + machine.nozzle,
        "height": 2 * t,
        "divider": (w - t) // 2,
        "radius": 0,
    }
    if "diameter" in p:
        gap = p["diameter"] + 2 * c
        candidates["width"] = gap + 2 * (t + p.get("offset", 0))
        candidates["height"] = (
            2 * t + p["diameter"] if p.get("lip") else t + (p["diameter"] + 1) // 2
        )
    if "key" in p:
        candidates["width"] = max(3 * t + 2 * c, p["key"] + 2 * (t + c + p.get("offset", 0)))
        candidates["depth"] = 3 * t + 2 * c
        candidates["key"] = t
    if "fastener" in p:
        span = p["fastener"] + 2 * c
        candidates.update(width=span + 2 * t, depth=span + 3 * t, height=span + 3 * t)
    if "shaft" in p:
        size = max(p["shaft"], p.get("port", 0)) + 2 * (t + c)
        candidates.update(width=size, depth=size)
    if "profile" in conflict and program["profile"] != "fine":
        candidates["profile"] = "fine"
    repairs = []
    for name, value in candidates.items():
        if name not in conflict or name in program["locked"]:
            continue
        if name == "profile":
            trial = program | {"profile": value}
        elif name in p and not SLOTS[name].reference and value != p[name]:
            trial = program | {
                "values_um": p | {name: value},
                "input_units": program["input_units"] | {name: "mm"},
            }
        else:
            continue
        try:
            _, report = compile_part(trial)
        except Fault:
            continue
        repairs.append(
            {"field": name, "value": value, "program": trial, "warnings": report["warnings"]}
        )
    return repairs
