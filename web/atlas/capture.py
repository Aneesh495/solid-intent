"""Native verified, benign household examples only; no public CAD compiler."""

import base64
import hashlib
import json
from pathlib import Path
import sys

from solid.bundle import verify
from solid.session import evaluate, request
from solid.templates import TEMPLATES

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
REV = sys.argv[2]


def capture(key, label, program):
    result, files = evaluate(program)
    assert result["status"] == "verified", (key, result.get("message"))
    checked = verify(files["design.zip"])
    assert checked["program"]["family"] == program["family"]
    result["files"] = {
        name: base64.b64encode(data).decode("ascii") for name, data in files.items()
    }
    for name, data in files.items():
        assert result["sha256"][name] == hashlib.sha256(data).hexdigest()
    return {"key": key, "label": label, "result": result}


def main():
    original = request(TEMPLATES["clip"], "pla")
    changed = request("change clearance to .5mm", "pla", original)
    assert original["values_um"]["width"] == changed["values_um"]["width"] == 24000
    assert original["values_um"]["clearance"] == 300
    assert changed["values_um"]["clearance"] == 500
    presets = [
        capture("clip", "Cable clip · 0.3 mm clearance", original),
        capture("revision", "Cable clip · 0.5 mm clearance", changed),
        capture("organizer", "Two-compartment organizer", request(TEMPLATES["organizer"], "pla")),
        capture("box", "Rounded household bin", request(TEMPLATES["box"], "pla")),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    for file in ("index.html", "style.css", "app.js"):
        (OUT / file).write_bytes((ROOT / "web" / "atlas" / file).read_bytes())
    (OUT / "view.js").write_bytes((ROOT / "solid" / "web" / "view.js").read_bytes())
    (OUT / ".nojekyll").touch()
    (OUT / "evidence.json").write_text(
        json.dumps({"revision": REV, "presets": presets}, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print("Native Solid Intent: four household meshes, original verification and exact file hashes.")


if __name__ == "__main__":
    main()
