"""Bounded, deterministic handoff and atomic publication of a verified design."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZIP_STORED, BadZipFile, ZipInfo

from .compiler import compile_part, substitutions
from .formats import three_mf
from .intent import Fault, validate
from .mesh import stl
from .oracle import check_geometry, check_profile
from .readback import load_3mf, load_stl, inspect

LIMIT = 2_000_000
FORMATS = {"3mf": (three_mf, load_3mf), "stl": (stl, load_stl)}


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return (
        json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"
    ).encode()


def decode(data):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise Fault("json", "Duplicate field.")
            result[name] = value
        return result

    try:

        def reject_constant(token):
            raise Fault("json", f"Nonfinite JSON number {token}.")

        return json.loads(data, object_pairs_hook=unique, parse_constant=reject_constant)
    except (UnicodeError, ValueError, RecursionError) as exc:
        if isinstance(exc, Fault):
            raise
        raise Fault("json", "Expected bounded UTF-8 JSON.") from exc


def read(path, limit=LIMIT):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Fault("size", "File exceeds the size limit.")
    return data


def publish(path, data):
    path = Path(path)
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".solid-") as tmp:
        staged = Path(tmp) / "complete"
        with staged.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(staged, path)
        except FileExistsError as exc:
            raise Fault("exists", f"{path.name} already exists. Choose a new path.") from exc


def render(program, formats=("3mf", "stl")):
    if not formats or not set(formats) <= FORMATS.keys():
        raise Fault("format", "Choose 3mf, stl or both.")
    meshes, report = compile_part(program)
    check_profile(program, report)
    report["substitutions"] = substitutions(program)
    files = {"program.json": encode(program)}
    report["readback"] = {}
    for fmt in sorted(formats):
        writer, reader = FORMATS[fmt]
        data = writer(meshes)
        imported = reader(data)
        report["readback"][fmt] = {
            "shells": inspect(imported, report),
            "sections": check_geometry(program, imported),
        }
        files["model." + fmt] = data
    files["report.json"] = encode(report)
    return files, meshes, report


def pack(files):
    manifest = {"version": 1, "sha256": {name: digest(data) for name, data in files.items()}}
    archive = BytesIO()
    with ZipFile(archive, "w", compression=ZIP_STORED) as out:
        for name, data in sorted((files | {"manifest.json": encode(manifest)}).items()):
            out.writestr(ZipInfo(name), data)
    return archive.getvalue()


def unpack(data):
    if len(data) > LIMIT:
        raise Fault("size", "Bundle too large.")
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if (
                not 4 <= len(entries) <= 5
                or len(set(archive.namelist())) != len(entries)
                or any(f.compress_type != ZIP_STORED or f.file_size > LIMIT for f in entries)
                or sum(f.file_size for f in entries) > LIMIT
            ):
                raise Fault("archive", "Invalid bundle layout.")
            files = {f.filename: archive.read(f) for f in entries}
    except (
        BadZipFile,
        RuntimeError,
        OSError,
        ValueError,
        NotImplementedError,
        OverflowError,
    ) as exc:
        if isinstance(exc, Fault):
            raise
        raise Fault("archive", "Could not read bundle.") from exc
    names = set(files)
    if not {"report.json", "program.json", "manifest.json"} <= names or not names <= {
        "report.json",
        "program.json",
        "manifest.json",
        "model.3mf",
        "model.stl",
    }:
        raise Fault("archive", "Unexpected bundle contents.")
    manifest = files.pop("manifest.json")
    if manifest != encode(
        {"version": 1, "sha256": {name: digest(value) for name, value in files.items()}}
    ):
        raise Fault("checksum", "Manifest does not match the contents.")
    return files


def verify_mesh(data, fmt, expected):
    program = validate(expected)
    regenerated, _, report = render(program, (fmt,))
    if data != regenerated["model." + fmt]:
        raise Fault("replay", "The mesh differs from the expected design.")
    return {
        "status": "verified",
        "program": program,
        "sha256": digest(data),
        "size_um": report["size_um"],
        "readback": report["readback"],
    }


def verify(data, expected=None):
    files = unpack(data)
    program = validate(decode(files["program.json"]))
    if expected is not None and encode(program) != encode(validate(expected)):
        raise Fault("intent", "Document differs from the supplied reference.")
    formats = [fmt for fmt in FORMATS if "model." + fmt in files]
    regenerated, _, report = render(program, formats)
    if regenerated != files:
        raise Fault("replay", "The program, report and exported geometry disagree.")
    return {
        "status": "verified",
        "sha256": digest(data),
        "program": program,
        "size_um": report["size_um"],
        "readback": report["readback"],
    }
