import argparse
import json
from pathlib import Path

from .compiler import compile_part
from .intent import Fault, parse
from .mesh import stl


def main():
    cli = argparse.ArgumentParser(prog="solid")
    cli.add_argument("request")
    cli.add_argument("-o", type=Path)
    args = cli.parse_args()
    try:
        program = parse(args.request)
        parts, report = compile_part(program)
        if args.o:
            with args.o.open("xb") as output:
                output.write(stl(parts))
        print(json.dumps({"program": program, "report": report}))
    except Fault as error:
        print(json.dumps(error.data()))
        return 2
