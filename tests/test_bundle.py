import pytest
from solid.bundle import pack, render, unpack, verify, encode, decode, publish
from solid.intent import parse, Fault
from test_clip import CLIP


def test_reproducible_bundle():
    program = parse(CLIP)
    files, _, _ = render(program)
    data = pack(files)
    from zipfile import ZipFile
    from io import BytesIO

    for archive in (data, files["model.3mf"]):
        with ZipFile(BytesIO(archive)) as z:
            assert all(entry.date_time == (1980, 1, 1, 0, 0, 0) for entry in z.infolist())
    assert verify(data, program)["status"] == "verified"
    assert unpack(data) == files
    with pytest.raises(Fault, match="reference"):
        verify(data, parse(CLIP.replace("24", "26")))


@pytest.mark.parametrize("name", ["width", "profile", "wall", "diameter"])
def test_rehashed(name):
    files, _, _ = render(parse(CLIP))
    program = decode(files["program.json"])
    if name == "profile":
        program["profile"] = "fine"
    else:
        program["values_um"][name] += 100
    with pytest.raises(Fault, match="disagree"):
        verify(pack(files | {"program.json": encode(program)}))


def test_duplicate_publication(tmp_path):
    path = tmp_path / "output.zip"
    publish(path, b"first")
    with pytest.raises(Fault, match="exists"):
        publish(path, b"second")
    assert path.read_bytes() == b"first"
    assert list(tmp_path.iterdir()) == [path]
