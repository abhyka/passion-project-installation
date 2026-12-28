"""Tests for view B's live loop (issue #17), with a fake camera, model and window."""

import builtins
import io
import json
import os
import re

import pytest
from fake_model import FakeModel

from seen_twice.view_b import QUESTION, run

# Copied exactly from experiments/test_same_time.py, which needs mlx_vlm to import.
EXPECTED = """Give five single words that describe each person, from left to right.
Reply with JSON only, in this form:
{"people": [{"keywords": ["word", "word", "word", "word", "word"]}]}"""

FIRST = ["Zebra", "apple-pie", "MOON", "kite", "Ocean"]
SECOND = ["red", "blue", "green", "white", "black"]


def answer(*people):
    return json.dumps({"people": [{"keywords": words} for words in people]})


class FakeCamera:
    """Gives a new, different image on every read, or None when it has none."""

    def __init__(self, works=True):
        self.works = works
        self.latest = None
        self.count = 0

    def read(self):
        if not self.works:
            return None
        self.count += 1
        self.latest = f"image {self.count}"
        return self.latest


class FakeWindow:
    """Presses the given keys in turn, then closes. Remembers every message shown."""

    def __init__(self, *keys):
        self.keys = list(keys)
        self.messages = []

    def show(self, image, message):
        self.messages.append(message)
        return self.keys.pop(0) if self.keys else "quit"


class WatchedModel(FakeModel):
    """A FakeModel that also notes which image the camera gave last at each question."""

    def __init__(self, camera, *answers):
        super().__init__(*answers)
        self.camera = camera
        self.newest = []

    def ask(self, image, question, max_tokens=150):
        self.newest.append(self.camera.latest)
        return super().ask(image, question, max_tokens)


def shown_lines(window):
    return [line for message in window.messages for line in message.splitlines()]


def test_shows_the_five_keywords_unchanged_and_in_order():
    window = FakeWindow("ask")
    run(FakeCamera(), FakeModel(answer(FIRST)), window)
    assert any(", ".join(FIRST) in line for line in shown_lines(window))


def test_each_person_gets_their_own_line():
    window = FakeWindow("ask")
    run(FakeCamera(), FakeModel(answer(FIRST, SECOND)), window)
    message = window.messages[-1]
    lines = message.splitlines()
    first = [n for n, line in enumerate(lines) if ", ".join(FIRST) in line]
    second = [n for n, line in enumerate(lines) if ", ".join(SECOND) in line]
    assert first and second
    assert first[0] != second[0]


def test_no_people_says_nobody_seen():
    window = FakeWindow("ask")
    run(FakeCamera(), FakeModel('{"people": []}'), window)
    assert "Nobody seen" in window.messages[-1]


def test_broken_answer_says_no_usable_answer_and_keeps_running():
    window = FakeWindow("ask", None, "ask")
    model = FakeModel('{"people": [{"keywords": ["cut off', answer(FIRST))
    run(FakeCamera(), model, window)
    assert any("No usable answer" in message for message in window.messages)
    assert len(model.questions) == 2
    assert ", ".join(FIRST) in window.messages[-1]


def test_model_gets_no_image_until_asked():
    camera = FakeCamera()
    model = FakeModel()
    window = FakeWindow(None, None, None)
    run(camera, model, window)
    assert len(window.messages) == 4
    assert model.questions == []


def test_asking_twice_sends_the_same_question_with_the_newest_image():
    camera = FakeCamera()
    model = WatchedModel(camera, answer(FIRST), answer(SECOND))
    run(camera, model, FakeWindow("ask", None, None, "ask"))
    (image1, question1), (image2, question2) = model.questions
    assert question1 == question2 == EXPECTED
    assert [image1, image2] == model.newest
    assert image1 != image2


def test_question_is_the_same_as_in_the_same_time_test():
    assert QUESTION == EXPECTED


def test_answer_shows_how_many_seconds_it_took():
    window = FakeWindow("ask")
    run(FakeCamera(), FakeModel(answer(FIRST)), window)
    assert re.search(r"\d+(\.\d+)?\s*(s|sec|seconds?)\b", window.messages[-1])


def test_answer_in_a_json_code_block_shows_the_keywords():
    window = FakeWindow("ask")
    fenced = "```json\n" + answer(FIRST, SECOND) + "\n```"
    run(FakeCamera(), FakeModel(fenced), window)
    message = window.messages[-1]
    assert ", ".join(FIRST) in message
    assert ", ".join(SECOND) in message
    assert "No usable answer" not in message


def test_no_camera_image_stops_with_a_permission_message():
    model = FakeModel()
    window = FakeWindow("ask")
    with pytest.raises(SystemExit) as stop:
        run(FakeCamera(works=False), model, window)
    text = str(stop.value.code).lower()
    assert "camera" in text
    assert "permission" in text
    assert model.questions == []


def test_nothing_is_written_to_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    written = []
    real_open = builtins.open

    def watching_open(file, mode="r", *args, **kwargs):
        if any(letter in mode for letter in "wax+"):
            written.append(file)
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", watching_open)
    monkeypatch.setattr(io, "open", watching_open)

    run(FakeCamera(), FakeModel(answer(FIRST)), FakeWindow("ask"))

    assert written == []
    assert os.listdir(tmp_path) == []
