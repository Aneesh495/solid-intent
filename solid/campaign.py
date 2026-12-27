"""Frozen campaign and source-bound replay. Captures contain no physical observations."""

from collections import Counter
from importlib.resources import files
from importlib.metadata import version
from pathlib import Path
import re
import time
import platform

from .bundle import digest, encode, decode, read, publish, pack, unpack, verify, render
from .intent import parse, Fault, revise
from .language import evaluate_model
from .readback import load_stl
from .oracle import delta
from .templates import TEMPLATES


def source():
    root = files("solid")
    paths = [p for p in root.iterdir() if p.name.endswith(".py")]
    for directory in ("web", "data"):
        paths.extend(p for p in root.joinpath(directory).iterdir() if p.is_file())
    return {str(p.relative_to(root)): digest(p.read_bytes()) for p in sorted(paths)}


def cases():
    data = files("solid").joinpath("data", "cases.jsonl").read_bytes()
    rows = [decode(line) for line in data.splitlines()]
    if len(rows) != 238 or len({r["id"] for r in rows}) != len(rows):
        raise Fault("fixtures", "Unexpected test set.")
    return rows


def run_case(row):
    try:
        program = parse(row["text"], row["profile"])
        artifacts, _, report = render(program)
    except Fault as error:
        if error.code != row["expected"]:
            raise Fault(
                "campaign", f"{row['id']} expected {row['expected']}, got {error.code}: {error}"
            ) from error
        return {"id": row["id"], "outcome": error.code, "fields": error.fields}
    if row["expected"] != "verified" or encode(program) != encode(row["program"]):
        raise Fault("campaign", f"{row['id']} differs from the frozen intent.")
    bundle = pack(artifacts)
    verified = verify(bundle, row["program"])
    return {
        "id": row["id"],
        "outcome": "verified",
        "family": program["family"],
        "program": program,
        "sha256": verified["sha256"],
        "size_um": report["size_um"],
        "minimum_um": report["min_wall_um"],
        "warnings": report["warnings"],
        "readback": verified["readback"],
    }


SECOND_MEASUREMENT = "Change diameter to 6.2mm and clearance to .45mm per side"


def revision_demo(revision="Change clearance to .5mm per side", removed=2.4):
    original = parse(TEMPLATES["clip"])
    changed = revise(original, revision)
    before, after = [pack(render(p)[0]) for p in (original, changed)]
    meshes = [load_stl(unpack(item)["model.stl"])[0] for item in (before, after)]
    diff = delta(*meshes, 6000)
    if (
        changed["values_um"]["width"] != 24000
        or changed["locked"] != ["width"]
        or diff["removed_mm2"] != removed
        or diff["before_width_um"] != diff["after_width_um"]
    ):
        raise Fault("revision", "Locked base or section delta failed.")
    return {
        "prompt": TEMPLATES["clip"],
        "revision": revision,
        "before": verify(before, original),
        "after": verify(after, changed),
        "delta": diff,
    }


def controls():
    base = parse(TEMPLATES["clip"])
    original = render(base)[0]
    outcomes = {}
    for name in ("width", "diameter", "clearance", "wall", "profile", "offset", "report", "mesh"):
        changed = dict(original)
        doc = decode(changed["program.json"])
        if name == "report":
            report = decode(original["report.json"])
            report["profile"]["nozzle"] = 250
            changed["report.json"] = encode(report)
        elif name == "mesh":
            changed["model.stl"] = render(revise(base, "set clearance to .5mm"))[0]["model.stl"]
        else:
            if name == "profile":
                doc["profile"] = "fine"
            elif name == "offset":
                doc = revise(base, "set offset to 1mm")
            else:
                doc["values_um"][name] += 100
            changed["program.json"] = encode(doc)
        data = pack(changed)
        unpack(data)
        try:
            verify(data)
        except Fault as error:
            if error.code != "replay":
                raise
            outcomes[name] = error.code
        else:
            raise Fault("control", f"Accepted rehashed {name}.")
    return outcomes


def results(revision):
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise Fault("revision", "Supply a full Git SHA.")
    rows = [run_case(case) for case in cases()]
    extras = []
    for name, request in TEMPLATES.items():
        program = parse(request)
        files, _, report = render(program)
        bundle = pack(files)
        verify(bundle, program)
        extras.append(
            {
                "family": name,
                "sha256": digest(bundle),
                "wall_um": report["min_wall_um"],
                "sections": report["readback"],
                "program": program,
            }
        )
    counts = Counter(r["outcome"] for r in rows)
    if counts["verified"] != 168 or counts["measurement"] != 28 or sum(counts.values()) != 238:
        raise Fault("campaign", "Unexpected coverage.")
    return {
        "schema": 1,
        "revision": revision,
        "source": source(),
        "rows": rows,
        "template_roundtrips": extras,
        "counts": dict(counts),
        "profile": "synthetic",
        "physical": "open",
        "controls": controls(),
        "revision_demo": revision_demo(),
        "second_measurement": revision_demo(SECOND_MEASUREMENT, 3.0),
        "language": evaluate_model(),
    }


def summary(data):
    return {
        "status": "verified",
        "revision": data["revision"],
        "counts": data["counts"],
        "controls": len(data["controls"]),
        "physical": data["physical"],
        "language": data["language"]["results"],
    }


def capture(path, revision):
    start = time.perf_counter()
    data = results(revision)
    environment = {
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "versions": {
            name: version(name) for name in ("trimesh", "numpy", "lib3mf", "scipy", "shapely")
        },
    }
    evidence = {
        "results": data,
        "environment": environment,
        "duration_s": round(time.perf_counter() - start, 4),
        "sha256": digest(encode(data)),
    }
    publish(path, encode(evidence))
    return summary(data) | {"duration_s": evidence["duration_s"]}


def replay(path, revision):
    evidence = decode(read(Path(path), 4_000_000))
    if not isinstance(evidence, dict) or set(evidence) != {
        "results",
        "environment",
        "duration_s",
        "sha256",
    }:
        raise Fault("evidence", "Unexpected capture schema.")
    data = evidence["results"]
    env = evidence["environment"]
    if (
        not isinstance(env, dict)
        or set(env) != {"python", "system", "machine", "versions"}
        or type(evidence["duration_s"]) not in (int, float)
        or not 0 < evidence["duration_s"] < 3600
    ):
        raise Fault("evidence", "Invalid capture metadata.")
    if (
        not isinstance(data, dict)
        or evidence["sha256"] != digest(encode(data))
        or data.get("source") != source()
        or data.get("revision") != revision
    ):
        raise Fault("evidence", "Source or evidence hash mismatch.")
    if encode(data) != encode(results(revision)):
        raise Fault("evidence", "Recomputed results differ.")
    return summary(data)
