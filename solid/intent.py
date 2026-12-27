"""Public measurement vocabulary and integer dimensional arithmetic."""

from dataclasses import dataclass
from decimal import Decimal
import re


class Fault(ValueError):
    def __init__(self, code, message, *fields):
        super().__init__(message)
        self.code = code
        self.fields = list(fields)

    def data(self):
        return {"status": "error", "code": self.code, "message": str(self), "fields": self.fields}


@dataclass(frozen=True)
class Slot:
    question: str
    low: int = 1
    high: int = 180000
    reference: bool = False


SLOTS = {
    "width": Slot("Outside width along X?"),
    "depth": Slot("Outside depth along Y?"),
    "height": Slot("Total height along Z?"),
    "wall": Slot("Wall and floor thickness?", 1, 20000),
    "diameter": Slot("Measured cable diameter?", 1, 50000, True),
    "pitch": Slot("Center to center spacing between cables?", 1, 100000),
    "clearance": Slot("Clearance on each side?", 0, 5000),
    "key": Slot("Width of the registration tab?", 1, 40000),
    "offset": Slot("Centerline shift to the right of center?", 0, 60000),
    "lip": Slot("Retention lip projection?", 0, 10000),
    "divider": Slot("Divider position measured from the left edge?", 1, 180000),
    "fastener": Slot("Fastener diameter for square through slots?", 1, 30000, True),
    "shaft": Slot("Square shaft across flats?", 1, 50000, True),
    "port": Slot("Second square port across flats?", 1, 50000, True),
    "radius": Slot("Outside corner fillet radius?", 0, 30000),
}
OUTSIDE = ("width", "depth", "height", "wall")
FAMILIES = {
    "clip": (*OUTSIDE, "diameter", "clearance"),
    "rack": (*OUTSIDE, "diameter", "clearance", "pitch"),
    "enclosure": (*OUTSIDE, "key", "clearance"),
    "box": OUTSIDE,
    "organizer": (*OUTSIDE, "divider"),
    "bracket": (*OUTSIDE, "fastener", "clearance"),
    "adapter": (*OUTSIDE, "shaft", "port", "clearance"),
    "knob": (*OUTSIDE, "shaft", "clearance"),
}
OPTIONAL = {"clip": ("offset", "lip"), "enclosure": ("offset",), "box": ("radius",)}
ALIASES = {
    "cable clip": "clip",
    "clip": "clip",
    "cable organizer": "rack",
    "rack": "rack",
    "keyed enclosure": "enclosure",
    "enclosure": "enclosure",
    "box": "box",
    "organizer": "organizer",
    "mounting bracket": "bracket",
    "bracket": "bracket",
    "adapter": "adapter",
    "knob": "knob",
}
UNITS = {"mm": 1000, "cm": 10000, "in": 25400}
NUMBER = r"(?:[0-9]{1,5}(?:\.[0-9]{1,6})?|\.[0-9]{1,6})"


def microns(number, unit, field):
    value = Decimal(number) * UNITS[unit]
    if value != int(value):
        raise Fault("precision", "Use whole micrometres.", field)
    return int(value)


def normalize(text):
    text = re.sub(r"\b(?:a |the )?locked (?:base )?width\b", "lock width", text)
    text = re.sub(r"\b(?:base width|outside width)\b", "width", text)
    text = re.sub(
        rf"\b(?:a |the )?({'|'.join(SLOTS)}) (?:of|is) ",
        r"\1 ",
        text,
    )
    text = re.sub(
        r"(?<![\w.])(?:for (?:a |an )?)?("
        + NUMBER
        + r"\s*(?:mm|in|cm))\s+(wide|deep|tall|high|walls?|clearance|cable|shaft|fastener)\b(?!\s*(?:to\s+|=\s*)?[\d.])",
        lambda m: (
            {
                "wide": "width",
                "deep": "depth",
                "tall": "height",
                "high": "height",
                "walls": "wall",
                "cable": "diameter",
            }.get(m[2], m[2])
            + " "
            + m[1]
        ),
        text,
    )
    text = re.sub(r"\b(?:per side|on each side)\b", "", text)
    return re.sub(r"\band\b", " ", text).strip(" ,").removesuffix(".")


def fields(text, family):
    text = normalize(text)
    values, units, locks = {}, {}, set()
    while text:
        match = re.match(
            rf"(lock\s+)?([a-z]+)\s*(?:=|to\s+)?\s*({NUMBER})\s*(mm|cm|in)\b",
            text,
        )
        if not match:
            raise Fault("syntax", f"Expected a named dimension with units near {text[:40]!r}.")
        lock, name, value, unit = match.groups()
        if name not in FAMILIES[family] + OPTIONAL.get(family, ()):
            raise Fault("unknown", f"{name} is unavailable for {family}.", name)
        if name in values:
            raise Fault("duplicate", f"Give {name} once.", name)
        if units and unit not in units.values():
            raise Fault("units", "Use one unit in each request.", name)
        values[name] = microns(value, unit, name)
        units[name] = unit
        if lock:
            locks.add(name)
        text = text[match.end() :].lstrip(" ,")
    return values, units, locks


def parse(request, profile=None):
    if not isinstance(request, str) or not 1 <= len(request) <= 1024 or not request.isascii():
        raise Fault("request", "Use 1 to 1024 ASCII characters.")
    text = re.sub(r"\s+", " ", request.strip().lower())
    text = re.sub(r"^(?:please |i need |i want )(?:a |an )?", "", text)
    text = re.sub(r"^(?:make|build|design|create) (?:a |an )?", "", text)
    for alias, family in ALIASES.items():
        if text == alias or text.startswith((alias + " ", alias + ",")):
            tail = text[len(alias) :].strip(" ,").removeprefix("with ")
            material = re.match(r"(?:in |using )?(pla|petg|fine)\b", tail)
            if material:
                if profile is not None and profile != material[1]:
                    raise Fault(
                        "profile",
                        "The material conflicts with the selected printer profile.",
                        "profile",
                    )
                profile = material[1]
                tail = tail[material.end() :].strip(" ,").removeprefix("with ")
            values, units, locks = fields(tail, family)
            return {
                "version": 1,
                "profile": profile or "pla",
                "family": family,
                "values_um": values,
                "input_units": units,
                "locked": sorted(locks),
            }
    from .language import corpus, fit, suggest

    suggestion = suggest(
        re.split(r"\b(?:with|width|depth|height|wall)\b", text)[0], fit(corpus()["train"])
    )
    if suggestion:
        raise Fault("family", f"Did you mean {suggestion}? Confirm by naming that family.")
    raise Fault("family", "Choose a supported family from the template library.")


def validate(program):
    from .profile import profile

    if (
        not isinstance(program, dict)
        or set(program) != {"version", "profile", "family", "values_um", "input_units", "locked"}
        or type(program["version"]) is not int
        or program["version"] != 1
    ):
        raise Fault("schema", "Expected a version 1 parameter document.")
    profile(program["profile"])
    family = program["family"]
    if not isinstance(family, str) or family not in FAMILIES:
        raise Fault("family", "Unknown part family.")
    values, units, locks = program["values_um"], program["input_units"], program["locked"]
    if not isinstance(values, dict) or not isinstance(units, dict) or set(units) != set(values):
        raise Fault("schema", "Each value needs a corresponding input unit.")
    if (
        not isinstance(locks, list)
        or any(not isinstance(k, str) or k not in values for k in locks)
        or locks != sorted(set(locks))
    ):
        raise Fault("schema", "Locks must be sorted, unique and refer to known values.")
    for name, value in values.items():
        if (
            name not in FAMILIES[family] + OPTIONAL.get(family, ())
            or type(value) is not int
            or not isinstance(units[name], str)
            or units[name] not in UNITS
        ):
            raise Fault("schema", "Unknown dimension, unit or nonintegral value.", name)
        slot = SLOTS[name]
        if not slot.low <= value <= slot.high:
            raise Fault(
                "interval", f"{name} must be {slot.low / 1000:g} to {slot.high / 1000:g} mm.", name
            )
    return program


def revise(program, request):
    validate(program)
    if not isinstance(request, str) or not request.isascii() or not 1 <= len(request) <= 1024:
        raise Fault("request", "Give a dimension revision.")
    text = re.sub(r"^(?:change|set|update|measure|revise) (?:the )?", "", request.strip().lower())
    values, units, locks = fields(text, program["family"])
    if not values:
        raise Fault("request", "Give a dimension revision.")
    for name in program["locked"]:
        if name in values and values[name] != program["values_um"][name]:
            raise Fault(
                "locked", f"{name} is locked at {program['values_um'][name] / 1000:g} mm.", name
            )
        if name in values:
            units[name] = program["input_units"][name]
    return validate(
        {
            **program,
            "values_um": program["values_um"] | values,
            "input_units": program["input_units"] | units,
            "locked": sorted(set(program["locked"]) | locks),
        }
    )


def resolve(program):
    validate(program)
    family = program["family"]
    values = program["values_um"]
    missing = [name for name in FAMILIES[family] if name not in values]
    if missing:
        raise Fault("measurement", " ".join(SLOTS[k].question for k in missing), *missing)
    return values
