import pytest

from solid.cli import main
from solid.templates import TEMPLATES
from solid.bundle import decode


@pytest.mark.parametrize("extension", [".stl", ".3mf", ".zip"])
def test_roundtrip(tmp_path, monkeypatch, extension, capsys):
    out = tmp_path / ("test" + extension)
    program = tmp_path / "program.json"

    def execute(*args):
        monkeypatch.setattr("sys.argv", ["solid", *map(str, args)])
        status = main()
        return status, decode(capsys.readouterr().out)

    code, response = execute("compile", TEMPLATES["clip"], "-o", out, "--program-out", program)
    assert code == 0 and response["status"] == "verified"
    code, response = execute("verify", out, "--expected", program)
    assert code == 0 and response["size_um"] == [24000, 12000, 8000]
    out.write_bytes(out.read_bytes()[:-4])
    assert execute("verify", out, "--expected", program)[0] == 2


def test_bad_path(tmp_path, monkeypatch):
    out = tmp_path / "invalid.txt"
    program = tmp_path / "program.json"
    monkeypatch.setattr(
        "sys.argv",
        ["solid", "compile", TEMPLATES["clip"], "-o", str(out), "--program-out", str(program)],
    )
    assert main() == 2
    assert not program.exists()


def test_compare_rejects_replaced_reference(tmp_path, monkeypatch, capsys):
    from solid.intent import parse
    from solid.bundle import render, pack

    paths = []
    for width in ("24", "25"):
        path = tmp_path / (width + ".zip")
        path.write_bytes(pack(render(parse(TEMPLATES["clip"].replace("24", width)))[0]))
        paths.append(str(path))
    monkeypatch.setattr("sys.argv", ["solid", "compare", *paths, "--station", "6"])
    assert main() == 2
    assert decode(capsys.readouterr().out)["code"] == "locked"
