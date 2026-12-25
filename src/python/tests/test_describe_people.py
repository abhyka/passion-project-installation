import json

import describe_people
import pytest
import write_people_report
from describe_people import is_complete, read_people
from fake_model import FakeModel

PERSON = {
    "doing": "dancing",
    "clothing": "red coat",
    "hair": "short",
    "skin": "not visible",
    "keywords": ["one", "two", "three", "four", "five"],
}
GOOD_ANSWER = json.dumps({"people": [PERSON]})


def test_reads_people_from_json():
    assert read_people(GOOD_ANSWER) == [PERSON]


def test_reads_json_inside_a_code_block():
    assert read_people(f"```json\n{GOOD_ANSWER}\n```") == [PERSON]


def test_no_people_is_a_valid_answer():
    assert read_people('{"people": []}') == []


@pytest.mark.parametrize(
    "answer",
    [
        "",
        "I can't help with that.",
        GOOD_ANSWER[:-10],  # cut off at the token limit
        '{"persons": []}',
        '{"people": "nobody"}',
        '{"people": ["a dancer"]}',
    ],
)
def test_a_broken_answer_gives_none(answer):
    assert read_people(answer) is None


def test_five_keywords_and_every_field_is_complete():
    assert is_complete(PERSON)


@pytest.mark.parametrize(
    "change",
    [
        {"keywords": ["only", "four", "words", "here"]},
        {"keywords": ["this", "is", "one", "word", "too", "many"]},
        {"keywords": "a b c d e"},
        {"keywords": None},
        {"hair": ""},
    ],
)
def test_a_missing_field_or_wrong_number_of_keywords_is_incomplete(change):
    assert not is_complete(PERSON | change)


@pytest.fixture
def photos(tmp_path, monkeypatch):
    """A made-up photo list, so the test never touches the real photos."""
    monkeypatch.setattr(describe_people, "DATA", tmp_path)
    monkeypatch.setattr(write_people_report, "DATA", tmp_path)
    (tmp_path / "har").mkdir()
    rows = [f"{label}{n}.jpg,{label}" for label in ("dancing", "eating") for n in "123"]
    text = "\n".join(["filename,label", *rows])
    (tmp_path / "har" / "Training_set.csv").write_text(text)
    return tmp_path


def test_every_run_uses_the_same_photos(photos):
    first = describe_people.choose_photos(2)
    assert first == describe_people.choose_photos(2)
    assert [label for _, label in first] == ["dancing", "dancing", "eating", "eating"]


def test_a_run_with_a_fake_model_saves_its_answers(photos, monkeypatch):
    model = FakeModel("warm up", GOOD_ANSWER, "broken")
    monkeypatch.setattr(describe_people, "Ollama", lambda name: model)
    command = "describe_people.py ollama fake --run test --per-class 1"
    monkeypatch.setattr("sys.argv", command.split())

    describe_people.main()

    saved = json.loads((photos / "results/test/ollama-fake.json").read_text())
    assert saved["photos"] == 2
    assert saved["complete_people"] == 1
    assert saved["broken_answers"] == 1
    # Every photo gets exactly the same question.
    assert {question for _, question in model.questions[1:]} == {saved["question"]}
