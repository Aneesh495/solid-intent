import pytest

from solid.intent import parse, Fault, revise
from solid.language import corpus, evaluate_model


def test_split():
    data = corpus()
    train = {s for phrases in data["train"].values() for s in phrases}
    test = {s for phrases in data["test"].values() for s in phrases}
    assert not train & test
    assert evaluate_model()["test"] == len(test)


def test_material():
    text = "I need a cable organizer in PETG with width 40mm, pitch of 10mm"
    assert parse(text)["profile"] == "petg"
    with pytest.raises(Fault, match="conflicts"):
        parse(text, "pla")


def test_suggestion_is_not_an_implicit_order():
    with pytest.raises(Fault, match="clip"):
        parse("wire holder width 16mm")
    program = parse(
        "Make a cable clip with a locked base width of 24 mm, 12 mm deep and 8 mm tall, 2 mm walls, for a 6 mm cable and .3 mm clearance"
    )
    assert program["locked"] == ["width"]
    assert (
        revise(program, "change the clearance to .4 mm per side")["values_um"]["clearance"] == 400
    )
