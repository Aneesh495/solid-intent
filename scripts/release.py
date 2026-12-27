"""Build a preview from the checked-out revision, then audit the installed wheel."""

import argparse
from pathlib import Path
from shutil import copyfile
from subprocess import check_output, run
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

from solid.bundle import digest, read, encode, decode, verify, publish
from solid.campaign import capture, replay, source, SECOND_MEASUREMENT
from solid.bench import sheet
from solid.intent import Fault, parse
from solid.session import evaluate
from solid.templates import TEMPLATES
from preview import inputs, verify_preview

VERSION = "v0.1.0-preview.2"
WHEEL = "solid_intent-0.1.0rc2-py3-none-any.whl"


def models():
    collection = {}
    for name, request in inputs().items():
        program = parse(request)
        result, artifacts = evaluate(program)
        if result["status"] != "verified":
            raise Fault("release", f"Cannot build {name}.")
        collection[name + ".zip"] = artifacts["design.zip"]
    return collection


def build(directory, revision):
    if check_output(["git", "rev-parse", "HEAD"], text=True).strip() != revision:
        raise Fault("release", "Source revision mismatch.")
    if check_output(["git", "status", "--porcelain", "--untracked-files=no"]):
        raise Fault("release", "Tracked source is dirty.")
    directory.mkdir(parents=True, exist_ok=False)
    run(["uv", "build", "--wheel", "--out-dir", str(directory)], check=True)
    capture(directory / "campaign.json", revision)
    replay(directory / "campaign.json", revision)
    with ZipFile(directory / "models.zip", "x") as archive:
        for name, data in models().items():
            archive.writestr(ZipInfo(name), data)
    copyfile("docs/bench.md", directory / "bench.md")
    copyfile("solid/data/bench.json", directory / "bench.json")
    publish(directory / "readings.csv", sheet())
    copyfile("LICENSE", directory / "LICENSE")
    publish(
        directory / "source.json",
        encode(
            {
                "revision": revision,
                "source": source(),
                "version": VERSION,
                "lock_sha256": digest(read("uv.lock")),
                "tree": check_output(["git", "rev-parse", "HEAD^{tree}"], text=True).strip(),
            }
        ),
    )
    print("Built", directory)


def manifest(directory):
    files = [p for p in sorted(directory.iterdir()) if p.is_file() and p.name != "SHA256SUMS"]
    return "".join(f"{digest(read(path, 12_000_000))}  {path.name}\n" for path in files).encode()


def check(directory, revision):
    if read(directory / "SHA256SUMS") != manifest(directory):
        raise Fault("release", "Manifest mismatch.")
    meta = decode(read(directory / "source.json"))
    if check_output(["git", "rev-parse", "HEAD"], text=True).strip() != revision:
        raise Fault("release", "Use a checkout of the exact release revision.")
    expected = {
        "revision": revision,
        "source": source(),
        "version": VERSION,
        "lock_sha256": digest(read("uv.lock")),
        "tree": check_output(["git", "rev-parse", "HEAD^{tree}"], text=True).strip(),
    }
    if meta != expected:
        raise Fault("release", "Source mismatch.")
    required = {
        WHEEL,
        "bench.json",
        "bench.md",
        "readings.csv",
        "LICENSE",
        "models.zip",
        "campaign.json",
        "editor.png",
        "source.json",
        "slicer.json",
        "SHA256SUMS",
        "timings.json",
    }
    if {p.name for p in directory.iterdir()} != required:
        raise Fault("release", "Unexpected asset inventory.")
    for name, original in (
        ("bench.md", "docs/bench.md"),
        ("bench.json", "solid/data/bench.json"),
        ("LICENSE", "LICENSE"),
    ):
        if read(directory / name) != read(original):
            raise Fault("release", f"Stale release file {name}.")
    if read(directory / "readings.csv") != sheet():
        raise Fault("release", "The bench worksheet differs from the empty plan.")
    if not read(directory / "editor.png").startswith(b"\x89PNG\r\n\x1a\n"):
        raise Fault("release", "Missing editor capture.")
    with ZipFile(directory / WHEEL) as archive:
        if {name for name in archive.namelist() if name.startswith("solid/")} != {
            "solid/" + name for name in source()
        }:
            raise Fault("release", "Unexpected wheel content.")
        for path, sha in source().items():
            if digest(archive.read("solid/" + path)) != sha:
                raise Fault("release", f"Incorrect wheel resource {path}.")
    with ZipFile(directory / "models.zip") as archive:
        expected = models()
        if sorted(archive.namelist()) != sorted(expected):
            raise Fault("release", "Model set differs.")
        for name, data in expected.items():
            if archive.read(name) != data:
                raise Fault("release", f"Wrong model {name}.")
            verify(data)
    replay(directory / "campaign.json", revision)
    perf = decode(read(directory / "timings.json"))
    campaign = decode(read(directory / "campaign.json"))["results"]
    if (
        perf["revision"] != revision
        or perf["result_sha256"] != digest(encode(campaign["rows"]))
        or perf["requests"] != len(campaign["rows"])
        or perf["repetitions"] != 3
        or sum(len(entry["raw"]) for entry in perf["timings_ms"].values())
        != len(campaign["rows"]) * 3
    ):
        raise Fault("release", "The performance run differs from the acceptance workload.")
    previews = verify_preview(decode(read(directory / "slicer.json")), revision)
    print(
        "Verified",
        revision,
        len(expected),
        "model bundles,",
        previews,
        "previews and campaign replay",
    )


def smoke(directory):
    with TemporaryDirectory(prefix="solid-install-") as tmp:
        app = Path(tmp) / "venv"
        run(["uv", "venv", "--python", "3.13.11", str(app)], check=True, cwd=tmp)
        run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                str(app / "bin/python"),
                str(directory / WHEEL),
                "--no-cache",
                "--system-certs",
            ],
            check=True,
            cwd=tmp,
        )
        cli = str(app / "bin/solid")
        output = Path(tmp) / "sample.zip"
        status = decode(
            check_output([cli, "compile", TEMPLATES["clip"], "-o", str(output)], cwd=tmp)
        )
        if status["status"] != "verified":
            raise Fault("release", "Installed compiler failed.")
        run([cli, "verify", str(output)], check=True, cwd=tmp, capture_output=True)
        design = Path(tmp) / "design.json"
        revised = Path(tmp) / "revised.zip"
        run(
            [cli, "compile", TEMPLATES["clip"], "--program-out", str(design)],
            cwd=tmp,
            check=True,
            capture_output=True,
        )
        run(
            [cli, "revise", str(design), "change clearance to .5mm", "-o", str(revised)],
            cwd=tmp,
            check=True,
            capture_output=True,
        )
        comparison = decode(
            check_output([cli, "compare", str(output), str(revised), "--station", "6"], cwd=tmp)
        )
        if comparison["delta"]["removed_mm2"] != 2.4 or comparison["locks_preserved"] != ["width"]:
            raise Fault("release", "Installed section comparison disagrees.")
        second = Path(tmp) / "second.zip"
        run(
            [cli, "revise", str(design), SECOND_MEASUREMENT, "-o", str(second)],
            cwd=tmp,
            check=True,
            capture_output=True,
        )
        with ZipFile(directory / "models.zip") as archive:
            if second.read_bytes() != archive.read("clip-remeasured.zip"):
                raise Fault(
                    "release", "The installed CLI did not reproduce the second measurement."
                )
        summary = decode(check_output([cli, "bench", str(directory / "readings.csv")], cwd=tmp))
        if summary["reports"] or len(summary["missing"]) != 12:
            raise Fault("release", "The blank worksheet must have zero observations.")
        failed = run([cli, "compile", "clip"], cwd=tmp, capture_output=True)
        if failed.returncode != 2 or decode(failed.stdout)["code"] != "measurement":
            raise Fault("release", "Installed CLI did not ask for measurements.")
        run(
            [
                str(app / "bin/python"),
                "-c",
                "from solid.server import dispatch; from solid.templates import TEMPLATES; "
                "d=dispatch(dict(text=TEMPLATES['rack'],profile='pla',program=None)); "
                "assert d['report']['fit']['channels']==4 and 'design.zip' in d['files']",
            ],
            check=True,
            cwd=tmp,
        )
        print("Isolated wheel passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("revision")
    parser.add_argument(
        "--action", choices=["build", "smoke", "manifest", "verify"], default="build"
    )
    args = parser.parse_args()
    path = args.directory.resolve()
    if args.action == "build":
        build(path, args.revision)
    elif args.action == "smoke":
        smoke(path)
    elif args.action == "manifest":
        publish(path / "SHA256SUMS", manifest(path))
    else:
        check(path, args.revision)
