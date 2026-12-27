"""Operator-supplied measurements. Never infer a physical outcome from a mesh."""

import csv
from decimal import Decimal, InvalidOperation
from importlib.resources import files
from io import StringIO
from collections import defaultdict
from statistics import mean, variance

from .bundle import decode, digest
from .intent import Fault, parse


COLUMNS = (
    "id",
    "replicate",
    "station",
    "repeat",
    "base_mm",
    "opening_mm",
    "mate_mm",
    "wall_mm",
    "fit",
    "delamination",
    "wall_failure",
    "notes",
)
FIT = {"free", "snug", "interference", "failed", "untested"}


def plan():
    data = decode(files("solid").joinpath("data", "bench.json").read_bytes())
    return {
        variant["id"]: parse(variant["text"], variant["profile"]) for variant in data["variants"]
    }


def sheet():
    """Only prefill the experiment identifiers. All measurement cells start blank."""
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(COLUMNS)
    for name in plan():
        for station in range(1, 4):
            for repeat in range(1, 3):
                writer.writerow([name, "", station, repeat, *[""] * (len(COLUMNS) - 4)])
    return output.getvalue().encode()


def targets(program):
    values = program["values_um"]
    width, wall, clearance = (Decimal(values[key]) / 1000 for key in ("width", "wall", "clearance"))
    if program["family"] == "enclosure":
        opening = width - 2 * wall
        mate = opening - 2 * clearance
    else:
        mate = Decimal(values.get("diameter", values.get("shaft"))) / 1000
        opening = mate + 2 * clearance
    return {"base": width, "opening": opening, "mate": mate, "wall": wall, "clearance": clearance}


def millimetres(raw, column):
    try:
        value = Decimal(raw)
        if (
            not value.is_finite()
            or not 0 < value <= 200
            or value != value.quantize(Decimal(".001"))
        ):
            raise Fault(
                "reading", f"{column} must be positive millimetres with at most three decimals."
            )
        return value
    except InvalidOperation as exc:
        raise Fault("reading", f"Invalid {column}.") from exc


def observations(data):
    try:
        stream = StringIO(data.decode("utf-8-sig"), newline="")
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != list(COLUMNS):
            raise Fault("csv", "Expected the bench CSV columns in order.")
        groups = defaultdict(list)
        seen = set()
        variants = plan()
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values() or row["id"] not in variants:
                raise Fault("csv", f"Unexpected fields or unknown variant at line {line}.")
            if row["station"] not in {"1", "2", "3"} or row["repeat"] not in {"1", "2"}:
                raise Fault("reading", f"Use stations 1 to 3 and repeats 1 to 2 at line {line}.")
            if not row["replicate"] and not any(row[k] for k in COLUMNS[4:]):
                continue
            if not row["replicate"].strip() or len(row["replicate"]) > 40:
                raise Fault("reading", "Give a short print identifier.")
            key = tuple(row[k] for k in COLUMNS[:4])
            if key in seen:
                raise Fault("duplicate", f"Repeated reading at line {line}.")
            seen.add(key)
            if row["fit"] not in FIT or any(
                row[k] not in {"yes", "no", "unknown"} for k in ("delamination", "wall_failure")
            ):
                raise Fault("reading", f"Invalid fit or defect status at line {line}.")
            values = [row[k] for k in COLUMNS[4:8]]
            if all(values):
                base, opening, mate, wall = [millimetres(row[k], k) for k in COLUMNS[4:8]]
                row.update(
                    base=base, opening=opening, mate=mate, wall=wall, clearance=(opening - mate) / 2
                )
            elif (
                any(values) or row["fit"] not in ("failed", "untested") or not row["notes"].strip()
            ):
                raise Fault(
                    "reading",
                    f"Supply all four dimensions or document the failed reading at line {line}.",
                )
            groups[key[:2]].append(row)
        return groups
    except (UnicodeError, csv.Error) as exc:
        raise Fault("csv", "Expected UTF-8 comma-separated readings.") from exc


def stats(values):
    if not values:
        return None
    return {
        "n": len(values),
        "mean_mm": float(mean(values)),
        "sample_variance_mm2": float(variance(values)) if len(values) > 1 else None,
    }


def summarize(data):
    variants = plan()
    groups = observations(data)
    reports = []
    complete = set()
    print_means = defaultdict(list)
    for (name, replicate), rows in sorted(groups.items()):
        target = targets(variants[name])
        dimensions = [r for r in rows if "clearance" in r]
        measurements = {
            k: stats([r[k] for r in dimensions])
            for k in ("base", "opening", "mate", "wall", "clearance")
        }
        status = {k: sorted({r[k] for r in rows}) for k in ("fit", "delamination", "wall_failure")}
        if len(dimensions) == 6 and all(
            "unknown" not in s and "untested" not in s for s in status.values()
        ):
            complete.add(name)
            print_means[name].append(mean(r["clearance"] for r in dimensions))
        error = (
            {k: float(mean(r[k] for r in dimensions) - nominal) for k, nominal in target.items()}
            if dimensions
            else {}
        )
        reports.append(
            {
                "id": name,
                "replicate": replicate,
                "nominal_mm": {k: float(v) for k, v in target.items()},
                "missing_stations": [
                    [s, r]
                    for s in range(1, 4)
                    for r in range(1, 3)
                    if not any(int(row["station"]) == s and int(row["repeat"]) == r for row in rows)
                ],
                "readings": len(rows),
                "dimensions": measurements,
                "signed_error_mm": error,
                "observations": status,
            }
        )
    return {
        "status": "summarized",
        "provenance": "operator supplied",
        "plan_sha256": digest(files("solid").joinpath("data", "bench.json").read_bytes()),
        "clearance_across_prints": {k: stats(v) for k, v in sorted(print_means.items())},
        "sha256": digest(data),
        "variants_with_complete_readings": sorted(complete),
        "missing": sorted(variants.keys() - complete),
        "reports": reports,
    }
