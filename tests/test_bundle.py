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


@pytest.mark.parametrize("constant", [b"NaN", b"Infinity", b"-Infinity"])
def test_bad_json(constant):
    with pytest.raises(Fault, match="Nonfinite"):
        decode(constant)


def test_concurrent_output(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    path = tmp_path / "output.zip"

    def write(number):
        try:
            publish(path, bytes([number]) * 1000)
        except Fault as error:
            assert error.code == "exists"
            return None
        return number

    with ThreadPoolExecutor(max_workers=4) as pool:
        accepted = [n for n in pool.map(write, range(8)) if n is not None]
    assert len(accepted) == 1
    assert path.read_bytes() == bytes(accepted) * 1000
    assert list(tmp_path.iterdir()) == [path]
