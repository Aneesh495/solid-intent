import pytest

from solid.mesh import audit
from solid.intent import Fault

TETRA = [(0, 0, 0), (1000, 0, 0), (0, 1000, 0), (0, 0, 1000)]
FACES = [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)]


def test_pinched_vertex():
    other = [tuple(-x for x in pt) for pt in TETRA[1:]]
    second = [tuple(0 if index == 0 else index + 3 for index in reversed(face)) for face in FACES]
    with pytest.raises(Fault, match="Disconnected vertex"):
        audit(TETRA + other, FACES + second)


def test_disconnected_shells():
    other = [(x + 2000, y, z) for x, y, z in TETRA]
    second = [tuple(i + 4 for i in f) for f in FACES]
    with pytest.raises(Fault, match="single connected shell"):
        audit(TETRA + other, FACES + second)


@pytest.mark.parametrize(
    "faces,code",
    [
        (FACES[:-1], "edge"),
        (FACES + FACES[:1], "edge"),
        ([f[::-1] for f in FACES], "orientation"),
        (FACES + [(1, 2, 7)], "mesh"),
    ],
)
def test_corrupt_boundaries(faces, code):
    with pytest.raises(Fault) as error:
        audit(TETRA, faces)
    assert error.value.code == code
