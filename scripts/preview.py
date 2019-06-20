"""Independent PrusaSlicer preview. Temporary G-code is never sent to a device."""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

from solid.bundle import digest, encode, publish, read, render, decode
from solid.campaign import source
from solid.intent import parse, Fault
from solid.templates import TEMPLATES
from math import isfinite

OPTIONS = [
    "--threads",
    "2",
    "--nozzle-diameter",
    "0.4",
    "--layer-height",
    "0.2",
    "--first-layer-height",
    "0.2",
    "--external-perimeter-extrusion-width",
    "0.45",
    "--perimeter-extrusion-width",
    "0.45",
    "--info",
    "--export-gcode",
]


def preview_layers(data):
    text = data.decode()
    layers = re.split(r"(?m)^;LAYER_CHANGE\s*$", text)[1:]
    if not layers:
        raise Fault("slicer", "No slices produced.")
    summary = []
    for layer in layers:
        z = float(re.search(r"(?m)^;Z:([.0-9]+)", layer)[1])
        walls = []
        for path in layer.split(";TYPE:External perimeter")[1:]:
            body = path.split(";TYPE:")[0]
            vertices = re.findall(r"(?m)^G1 X([.0-9-]+) Y([.0-9-]+) E[.0-9]+", body)
            if vertices:
                walls.append([[float(x), float(y)] for x, y in vertices])
        if not walls:
            raise Fault("slicer", f"No external perimeter at {z} mm.")
        summary.append({"z_mm": z, "external_perimeters": walls})
    return summary


def gauge(layers):
    layer = next(item for item in layers if item["z_mm"] == 4)
    spans = sorted(
        (min(p[0] for p in path), max(p[0] for p in path)) for path in layer["external_perimeters"]
    )
    if len(spans) != 2:
        raise Fault("gauge", "Expected two separate walls at 4 mm.")
    return {
        "z_mm": 4,
        "centerlines_mm": [list(s) for s in spans],
        "base_mm": round(spans[1][1] - spans[0][0] + 0.45, 3),
        "channel_mm": round(spans[1][0] - spans[0][1] - 0.45, 3),
    }


def measure(exe, root, name, request, fmt):
    p = parse(request)
    artifacts, _, report = render(p)
    mesh = artifacts["model." + fmt]
    model = root / (name + "." + fmt)
    model.write_bytes(mesh)
    code = root / (name + ".gcode")
    result = subprocess.run(
        [exe, "--datadir", str(root / "config"), *OPTIONS, "--output", str(code), str(model)],
        capture_output=True,
        text=True,
        timeout=40,
        check=True,
    )
    info = result.stdout
    if "manifold = yes" not in info:
        raise Fault("slicer", f"Failed manifold test for {name}: {info[:500]}")
    sizes = list(
        zip(*(map(float, re.findall(rf"size_{axis} = ([.0-9]+)", info)) for axis in "xyz"))
    )
    expected = (
        [report["size_um"]]
        if fmt == "stl"
        else [[b - a for a, b in zip(*part["bounds_um"])] for part in report["parts"]]
    )
    if len(sizes) != len(expected) or any(
        abs(a - b / 1000) > 0.001 for row, ref in zip(sizes, expected) for a, b in zip(row, ref)
    ):
        raise Fault("slicer", f"Bounds mismatch for {name}: {sizes}")
    if sum(map(int, re.findall(r"number_of_parts =\s*(\d+)", info))) != len(report["parts"]):
        raise Fault("slicer", f"Shell count differs for {name}.")
    raw = read(code, 20_000_000)
    layers = preview_layers(raw)
    row = {
        "id": name,
        "format": fmt,
        "model_sha256": digest(mesh),
        "program": p,
        "bounds_mm": [list(size) for size in sizes],
        "manifold": True,
        "slicer_output": info.replace(str(root), "<temp>"),
        "gcode_sha256": digest(raw),
        "layers": layers,
    }
    if p["family"] == "clip":
        row["gauge"] = gauge(layers)
        if (
            row["gauge"]["base_mm"] != 24
            or row["gauge"]["channel_mm"] != 6 + p["values_um"]["clearance"] / 500
        ):
            raise Fault("gauge", f"Unexpected perimeter estimate for {name}: {row['gauge']}")
    return row


def inputs():
    plan = decode(read("solid/data/bench.json"))
    return {v["id"]: v["text"] for v in plan["variants"]} | TEMPLATES


def verify_preview(result, revision):
    rows = result["rows"]
    expected = {(key, fmt) for key in inputs() for fmt in ("stl", "3mf")}
    if (
        result["schema"] != 1
        or not result["version"].startswith("PrusaSlicer-2.9.8 ")
        or result["source"] != source()
        or result["revision"] != revision
        or result["physical"] != "open"
        or result["options"] != OPTIONS
        or len(rows) != len(expected)
        or {(r["id"], r["format"]) for r in rows} != expected
    ):
        raise Fault("slicer", "Wrong preview identity or coverage.")
    for row in rows:
        program = parse(inputs()[row["id"]])
        artifacts, _, report = render(program)
        fmt = row["format"]
        layers = row["layers"]
        expected_size = (
            [report["size_um"]]
            if fmt == "stl"
            else [[b - a for a, b in zip(*part["bounds_um"])] for part in report["parts"]]
        )
        if (
            row["program"] != program
            or row["model_sha256"] != digest(artifacts["model." + fmt])
            or row["manifold"] is not True
            or row["bounds_mm"] != [[n / 1000 for n in size] for size in expected_size]
            or len(layers) != program["values_um"]["height"] // 200
        ):
            raise Fault("slicer", f"Preview differs for {row['id']} ({fmt}).")
        info = row["slicer_output"]
        if (
            info.count("manifold = yes") != len(expected_size)
            or sum(map(int, re.findall(r"number_of_parts =\s*(\d+)", info))) != len(report["parts"])
            or not re.fullmatch("[a-f0-9]{64}", row["gcode_sha256"])
        ):
            raise Fault("slicer", "Slicer output does not confirm the claimed shells.")
        for axis, dimensions in zip("xyz", zip(*expected_size)):
            actual = list(map(float, re.findall(rf"size_{axis} = ([.0-9]+)", info)))
            if actual != [n / 1000 for n in dimensions]:
                raise Fault("slicer", "Slicer dimensions differ from the report.")
        for i, layer in enumerate(layers, 1):
            if layer["z_mm"] != i / 5 or not layer["external_perimeters"]:
                raise Fault("slicer", "Unexpected preview layer.")
            for path in layer["external_perimeters"]:
                if not path or any(
                    len(point) != 2 or not all(isfinite(v) for v in point) for point in path
                ):
                    raise Fault("slicer", "Invalid perimeter coordinates.")
        if program["family"] == "clip":
            measured = gauge(layers)
            if (
                row["gauge"] != measured
                or measured["base_mm"] != 24
                or measured["channel_mm"] != 6 + program["values_um"]["clearance"] / 500
            ):
                raise Fault("gauge", "Preview dimensions do not match their source.")
    return len(rows)


def run(exe, revision):
    version = subprocess.check_output([exe, "--help"], text=True, timeout=20).splitlines()[0]
    if not version.startswith("PrusaSlicer-2.9.8 "):
        raise Fault("slicer", "Expected PrusaSlicer 2.9.8.")
    variants = inputs()
    with tempfile.TemporaryDirectory(prefix="solid-preview-") as tmp:
        rows = [
            measure(exe, Path(tmp), name, request, fmt)
            for name, request in variants.items()
            for fmt in ("stl", "3mf")
        ]
    return {
        "schema": 1,
        "revision": revision,
        "source": source(),
        "version": version,
        "options": OPTIONS,
        "physical": "open",
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("slicer")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = run(args.slicer, args.revision)
    data = encode(result)
    verify_preview(decode(data), args.revision)
    publish(args.out, data)
    print(len(result["rows"]), "previews", len(encode(result)), "bytes")
