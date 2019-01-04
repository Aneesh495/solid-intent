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
    "clearance": Slot("Clearance on each side?", 0, 5000),
    "key": Slot("Width of the registration tab?", 1, 40000),
    "offset": Slot("Centerline shift to the right of center?", 0, 60000),
    "lip": Slot("Retention lip projection?", 0, 10000),
}
OUTSIDE = ("width", "depth", "height", "wall")
FAMILIES = {
    "clip": (*OUTSIDE, "diameter", "clearance"),
    "enclosure": (*OUTSIDE, "key", "clearance"),
}
OPTIONAL = {"clip": ("offset", "lip"), "enclosure": ("offset",)}
ALIASES = {
    "cable clip": "clip",
    "clip": "clip",
    "keyed enclosure": "enclosure",
    "enclosure": "enclosure",
}
UNITS = {"mm": 1000, "cm": 10000, "in": 25400}
NUMBER = r"(?:[0-9]{1,5}(?:\.[0-9]{1,6})?|\.[0-9]{1,6})"


def microns(number, unit, field):
    value = Decimal(number) * UNITS[unit]
    if value != int(value):
        raise Fault("precision", "Use whole micrometres.", field)
    return int(value)


def fields(text, family):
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


def parse(request):
    if not isinstance(request, str) or not 1 <= len(request) <= 1024 or not request.isascii():
        raise Fault("request", "Use 1 to 1024 ASCII characters.")
    text = re.sub(r"\s+", " ", request.strip().lower())
    text = re.sub(r"^(?:make|build|design|create) (?:a |an )?", "", text)
    for alias, family in ALIASES.items():
        if text == alias or text.startswith(alias + " "):
            tail = text[len(alias) :].strip().removeprefix("with ")
            values, units, locks = fields(tail, family)
            return {
                "version": 1,
                "family": family,
                "values_um": values,
                "input_units": units,
                "locked": sorted(locks),
            }
    raise Fault("family", "Choose a cable clip or keyed enclosure.")


def resolve(program):
    family = program["family"]
    values = program["values_um"]
    missing = [name for name in FAMILIES[family] if name not in values]
    if missing:
        raise Fault("measurement", " ".join(SLOTS[k].question for k in missing), *missing)
    for name, value in values.items():
        slot = SLOTS[name]
        if not slot.low <= value <= slot.high:
            raise Fault(
                "interval", f"{name} must be {slot.low / 1000:g} to {slot.high / 1000:g} mm.", name
            )
    return values
