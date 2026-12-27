"""Versioned design assumptions. All lengths are micrometres."""

from dataclasses import dataclass, asdict

from .intent import Fault


@dataclass(frozen=True)
class Profile:
    material: str
    nozzle: int
    layer: int
    error: int
    bed: tuple[int, int, int]
    bridge: int

    @property
    def minimum(self):
        return 2 * self.nozzle

    def data(self):
        return {
            **asdict(self),
            "bed": list(self.bed),
            "version": 1,
            "min_wall": self.minimum,
            "error_model": "per printed surface, worst case",
        }


PROFILES = {
    "pla": Profile("PLA", 400, 200, 100, (200000, 200000, 180000), 8000),
    "petg": Profile("PETG", 600, 300, 180, (180000, 180000, 160000), 6000),
    "fine": Profile("PLA", 250, 100, 60, (120000, 120000, 120000), 4000),
}


def profile(name):
    if not isinstance(name, str) or name not in PROFILES:
        raise Fault("profile", "Use pla, petg or fine.", "profile")
    return PROFILES[name]


def assess(family, values, machine):
    t = values["wall"]
    if t < machine.minimum:
        raise Fault(
            "thin_wall",
            f"Two bead widths require {machine.minimum / 1000:g} mm.",
            "wall",
            "profile",
        )
    if t < machine.layer * 3:
        raise Fault("thin_floor", "Allow three layers for the floor.", "wall", "profile")
    warnings = []
    if min(values["width"], values["depth"]) < machine.minimum:
        raise Fault(
            "thin_fin", "The footprint needs at least two beads.", "width", "depth", "profile"
        )
    if family == "adapter" and values["shaft"] - values["port"] > 2 * machine.bridge:
        raise Fault(
            "overhang",
            "The unsupported shoulder exceeds the span limit.",
            "shaft",
            "port",
            "profile",
        )
    if family == "bracket":
        span = values["fastener"] + 2 * values["clearance"]
        if span > machine.bridge:
            raise Fault(
                "bridge",
                "The upright slot exceeds the assumed bridge span.",
                "fastener",
                "clearance",
                "profile",
            )
        warnings.append("The upright slot bridges open space. Use for light loads only.")
    if family == "adapter" and values["port"] < values["shaft"]:
        warnings.append("The narrower upper port leaves a covered shoulder. Check the support map.")
    if t % machine.layer:
        warnings.append("Floor thickness falls between layer heights.")
    if values.get("lip"):
        if values["lip"] < machine.nozzle:
            raise Fault("thin_fin", "Lip projects less than one bead.", "lip", "profile")
        if values["lip"] > machine.bridge:
            raise Fault("overhang", "Lip exceeds the assumed unsupported span.", "lip", "profile")
        warnings.append("Retention lips may need support. Snap strain and fatigue are untested.")
    fit = None
    if "clearance" in values:
        c = values["clearance"]
        error = machine.error * (2 if family == "enclosure" else 1)
        fit = {
            "per_side_um": c,
            "interval_um": [c - error, c + error],
            "assumes": "exact measured mate" if family != "enclosure" else "two printed surfaces",
        }
        if c <= error:
            warnings.append("The tolerance interval includes contact or interference.")
    return warnings, fit
