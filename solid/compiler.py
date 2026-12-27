from .geometry import boundary, clip, grid
from .intent import resolve
from .mesh import audit


def compile_part(program):
    values = resolve(program)
    features = clip(values)
    mesh = boundary(*grid(features))
    report = audit(*mesh)
    report["gap_um"] = values["diameter"] + 2 * values["clearance"]
    return [mesh], report
