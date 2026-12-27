from .geometry import boundary, clip, grid, enclosure
from .intent import resolve
from .mesh import audit


def compile_part(program):
    values = resolve(program)
    if program["family"] == "enclosure":
        parts = [boundary(*grid(features)) for features in enclosure(values)]
        reports = [audit(*mesh) for mesh in parts]
        return parts, {"parts": reports, "separation_um": 5000}
    mesh = boundary(*grid(clip(values)))
    report = audit(*mesh)
    report["gap_um"] = values["diameter"] + 2 * values["clearance"]
    return [mesh], report
