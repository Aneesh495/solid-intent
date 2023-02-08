import argparse
import json
from pathlib import Path

from .intent import Fault, parse, revise
from .bundle import decode, read, publish, verify
from .session import evaluate, document
from .templates import TEMPLATES
from .oracle import delta
from .readback import load_stl
from .bundle import unpack


def load(path):
    return decode(read(path, 16384))


def build(args):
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
        names = {".zip": "design.zip", ".3mf": "model.3mf", ".stl": "model.stl"}
        if suffix not in names:
            raise Fault("format", "Choose an output ending in .zip, .3mf or .stl.")
        publish(args.out, files[names[suffix]])
    result.pop("mesh", None)
    return result


def compare(args):
    meshes = []
    for path in (args.before, args.after):
        data = read(path)
        checked = verify(data)
        if checked["program"]["family"] != "clip":
            raise Fault("compare", "Compare two cable clips.")
        meshes.append(load_stl(unpack(data)["model.stl"])[0])
    if not 0 < args.station < min(m.bounds[1, 1] for m in meshes):
        raise Fault("station", "Choose a Y station inside both clips.")
    return {"status": "verified", "delta": delta(*meshes, args.station * 1000)}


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
        elif args.command == "bench":
            from .bench import summarize
            from .bundle import encode

            result = summarize(read(args.csv, 500_000))
            if args.out:
                publish(args.out, encode(result))
        elif args.command == "verify":
            result = verify(read(args.bundle), load(args.expected) if args.expected else None)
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
