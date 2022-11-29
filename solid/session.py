"""Shared entry point for the local editor and the command line."""

from .bundle import encode, pack, render, digest
from .intent import Fault, parse, revise, validate, FAMILIES, OPTIONAL, SLOTS
from .repair import propose


def evaluate(program, formats=("3mf", "stl")):
    validate(program)
    fields = FAMILIES[program["family"]]
    slots = [
        {
            "name": k,
            "question": SLOTS[k].question,
            "range_um": [SLOTS[k].low, SLOTS[k].high],
            "required": k in fields,
            "measured": SLOTS[k].reference,
        }
        for k in fields + OPTIONAL.get(program["family"], ())
    ]
    result = {"program": program, "slots": slots}
    try:
        files, meshes, report = render(program, formats)
    except Fault as error:
        return {**result, **error.data(), "repairs": propose(program)}, {}
    files["design.zip"] = pack(files)
    return {
        **result,
        "status": "verified",
        "mesh": [{"points": v, "faces": f} for v, f in meshes],
        "report": report,
        "sha256": {name: digest(data) for name, data in files.items()},
    }, files


def request(text, profile, base=None):
    if base is None:
        return parse(text, profile)
    program = revise(base, text) if text else validate(base)
    return {**program, "profile": profile}


def document(program):
    return encode(validate(program))
