from .geometry import boundary, clip, grid, enclosure
from .workshop import box, bracket, socket
from .intent import resolve, Fault
from .profile import profile, assess
from .mesh import audit


def compile_part(program):
    values = resolve(program)
    machine = profile(program["profile"])
    warnings, fit = assess(program["family"], values, machine)
    info = {"profile": machine.data(), "fit": fit, "warnings": warnings}
    size = [values["width"], values["depth"], values["height"]]
    if program["family"] == "enclosure":
        size[0] = 2 * size[0] + 5000
    if any(s > b for s, b in zip(size, machine.bed)):
        raise Fault(
            "envelope", "Part exceeds the print envelope.", "width", "depth", "height", "profile"
        )
    if program["family"] == "enclosure":
        parts = [
            boundary(*grid(features))
            for features in enclosure(values | {"_minimum": machine.minimum})
        ]
        reports = [audit(*mesh) for mesh in parts]
        return parts, {**info, "parts": reports, "separation_um": 5000}
    build = {
        "clip": clip,
        "box": box,
        "organizer": box,
        "bracket": bracket,
        "knob": socket,
        "adapter": socket,
    }
    mesh = boundary(*grid(build[program["family"]](values)))
    report = audit(*mesh)
    if program["family"] == "clip":
        report["gap_um"] = values["diameter"] + 2 * values["clearance"]
    return [mesh], {**info, **report}
