import pytest
from score_people import names_action


def answer(action, doing, keywords=()):
    person = {"doing": doing, "keywords": list(keywords)}
    return {"action": action, "people": [person]}


@pytest.mark.parametrize(
    ("action", "doing"),
    [
        ("cycling", "riding a bike"),
        ("sleeping", "lying on a sofa"),
        ("using_laptop", "typing on a laptop"),
    ],
)
def test_finds_a_word_that_fits_the_action(action, doing):
    assert names_action(answer(action, doing))


def test_also_looks_in_the_keywords():
    assert names_action(answer("dancing", "moving", ["dancer"]))


def test_another_action_does_not_count():
    assert not names_action(answer("dancing", "standing still"))


def test_a_broken_answer_does_not_count():
    assert not names_action({"action": "dancing", "people": None})
