import argparse
import json
from pathlib import Path

from .intent import Fault, parse, revise
from .bundle import decode, read, publish, verify, verify_mesh
from .session import evaluate, document
from .templates import TEMPLATES
from .oracle import delta
from .readback import load_stl, load_3mf
from .bundle import unpack


def load(path):
    return decode(read(path, 16384))


def build(args):
    names = {".zip": "design.zip", ".3mf": "model.3mf", ".stl": "model.stl"}
    if args.out and args.out.suffix.lower() not in names:
        raise Fault("format", "Choose an output ending in .zip, .3mf or .stl.")
    if args.program_out and args.program_out.suffix.lower() != ".json":
        raise Fault("format", "Use a .json parameter output.")
    if args.out and args.program_out and args.out.resolve() == args.program_out.resolve():
        raise Fault("output", "Choose distinct output paths.")
    if args.command == "revise":
        program = revise(load(args.program), args.request)
        if args.profile:
            program["profile"] = args.profile
    elif args.command == "export":
        program = load(args.program)
    else:
        program = parse(args.request, args.profile)
    result, files = evaluate(program)
    if args.program_out:
        publish(args.program_out, document(program))
    if files and args.out:
        suffix = args.out.suffix.lower()
        publish(args.out, files[names[suffix]])
    result.pop("mesh", None)
    return result


def compare(args):
    meshes = []
    programs = []
    for path in (args.before, args.after):
        data = read(path)
        checked = verify(data)
        if checked["program"]["family"] != "clip":
            raise Fault("compare", "Compare two cable clips.")
        programs.append(checked["program"])
        files = unpack(data)
        meshes.append(
            load_stl(files["model.stl"])[0]
            if "model.stl" in files
            else load_3mf(files["model.3mf"])[0]
        )
    if not 0 < args.station < min(m.bounds[1, 1] for m in meshes):
        raise Fault("station", "Choose a Y station inside both clips.")
    before, after = programs
    changes = {
        key: [before["values_um"].get(key), after["values_um"].get(key)]
        for key in sorted(before["values_um"].keys() | after["values_um"].keys())
        if before["values_um"].get(key) != after["values_um"].get(key)
    }
    if any(name in changes or name not in after["locked"] for name in before["locked"]):
        raise Fault(
            "locked", "The revision changed or removed a locked reference.", *before["locked"]
        )
    return {
        "status": "verified",
        "delta": delta(*meshes, args.station * 1000),
        "changes_um": changes,
        "locks_preserved": before["locked"],
    }


def main():
    cli = argparse.ArgumentParser(prog="solid")
    commands = cli.add_subparsers(dest="command", required=True)
    for action in ("compile", "export", "revise"):
        parser = commands.add_parser(action)
        if action != "compile":
            parser.add_argument("program", type=Path)
        if action != "export":
            parser.add_argument("request")
            parser.add_argument("--profile")
        parser.add_argument("-o", "--out", type=Path)
        parser.add_argument("--program-out", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("bundle", type=Path)
    check.add_argument("--expected", type=Path)
    diff = commands.add_parser("compare")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--station", type=float, required=True, help="Y station in mm")
    commands.add_parser("templates")
    bench = commands.add_parser("bench", help="Summarize operator-supplied caliper readings")
    bench.add_argument("csv", type=Path)
    bench.add_argument("-o", "--out", type=Path)
    worksheet = commands.add_parser("bench-sheet", help="Create a blank 12-variant worksheet")
    worksheet.add_argument("-o", "--out", required=True, type=Path)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=8765)
    campaign = commands.add_parser("acceptance")
    campaign.add_argument("--out", type=Path, required=True)
    campaign.add_argument("--revision", required=True)
    replay = commands.add_parser("replay")
    replay.add_argument("evidence", type=Path)
    replay.add_argument("--revision", required=True)
    args = cli.parse_args()
    try:
        if args.command in ("compile", "export", "revise"):
            result = build(args)
        elif args.command == "templates":
            result = {"status": "ok", "templates": TEMPLATES}
        elif args.command == "bench-sheet":
            from .bench import sheet, plan
            from .bundle import digest

            data = sheet()
            publish(args.out, data)
            result = {
                "status": "ready",
                "variants": len(plan()),
                "rows": len(data.splitlines()) - 1,
                "observations": 0,
                "sha256": digest(data),
            }
        elif args.command == "bench":
            from .bench import summarize
            from .bundle import encode

            result = summarize(read(args.csv, 500_000))
            if args.out:
                publish(args.out, encode(result))
        elif args.command == "verify":
            expected = load(args.expected) if args.expected else None
            suffix = args.bundle.suffix.lower()
            if suffix in (".3mf", ".stl"):
                if expected is None:
                    raise Fault(
                        "intent", "Use --expected with a parameter JSON for a standalone mesh."
                    )
                result = verify_mesh(read(args.bundle), suffix[1:], expected)
            else:
                result = verify(read(args.bundle), expected)
        elif args.command == "compare":
            result = compare(args)
        elif args.command == "serve":
            from .server import serve

            return serve(args.port)
        else:
            from .campaign import capture, replay

            result = (
                capture(args.out, args.revision)
                if args.command == "acceptance"
                else replay(args.evidence, args.revision)
            )
        print(json.dumps(result, allow_nan=False))
        return 2 if result["status"] == "error" else 0
    except Fault as error:
        print(json.dumps(error.data()))
        return 2
    except OSError as error:
        print(json.dumps(Fault("io", str(error)).data()))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
