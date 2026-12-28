"""Tests for view B's live loop (#17 and #19).

The camera, the model, the window and the clock are all fake.

The fake clock moves a little with every camera image, so 4 seconds pass in no time.
The model answers in the background, so a test never counts on how fast that goes:
the fake window waits for something to happen, and every wait has a time limit.
"""

import builtins
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from fake_model import FakeModel

from seen_twice.view_b import QUESTION, run

# Copied exactly from experiments/test_same_time.py, which needs mlx_vlm to import.
EXPECTED = """Give five single words that describe each person, from left to right.
Reply with JSON only, in this form:
{"people": [{"keywords": ["word", "word", "word", "word", "word"]}]}"""

FIRST = ["Zebra", "apple-pie", "MOON", "kite", "Ocean"]
SECOND = ["red", "blue", "green", "white", "black"]
SECONDS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:s|sec|seconds?)\b")

START = 1000.0  # what the fake clock says at the start
STEP = 0.07  # fake seconds between two images, so they don't fall on half seconds
PART = ["watch"] * 40  # 2.8 fake seconds: safely inside one round of 4

LIMIT = 4  # the most real seconds that one test may wait
timeouts = []  # tests that ran out of time; after five, the others fail at once


def answer(*people):
    return json.dumps({"people": [{"keywords": words} for words in people]})


def shows(text):
    """A step for FakeWindow: wait until the window shows this text."""
    if isinstance(text, list):
        text = ", ".join(text)
    return lambda message: text in message


class FakeClock:
    """Stands still, except that every camera image moves it one step."""

    def __init__(self):
        self.now = START
        self.running = True

    def __call__(self):
        return self.now

    def tick(self):
        if self.running:
            self.now += STEP

    def go(self, message=None):
        self.running = True
        return True


class FakeCamera:
    """Gives a new, different image on every read, or None when it has none."""

    def __init__(self, clock, works=True):
        self.clock = clock
        self.works = works
        self.images = []
        self.times = {}

    def read(self):
        if not self.works:
            return None
        self.clock.tick()
        image = f"image {len(self.images) + 1}"
        self.images.append(image)
        self.times[image] = self.clock.now
        return image


class FakeWindow:
    """Follows the given steps, one per image, then closes. Remembers every message.

    A step is "quit", "watch" to press nothing and remember what is shown, or a
    function that gets the message: the window presses nothing until that function
    returns True, then goes on with the next step.
    """

    def __init__(self, *steps):
        self.steps = list(steps)
        self.messages = []
        self.watched = []
        self.deadline = time.monotonic() + LIMIT

    def show(self, image, message):
        assert time.monotonic() < self.deadline, f"still waiting, showing: {message}"
        self.messages.append(message)
        while self.steps and callable(self.steps[0]):
            if not self.steps[0](message):
                time.sleep(0.001)  # gives the model's thread a turn
                return None
            self.steps.pop(0)
        step = self.steps.pop(0) if self.steps else "quit"
        if step == "watch":
            self.watched.append((image, message))
            return None
        return step


class ClipModel(FakeModel):
    """A FakeModel that gets a list of images and remembers when.

    With `waits`, every answer waits for a `release`. An answer that is an error is
    raised. `busy` and `release` are steps for FakeWindow.
    """

    def __init__(self, clock, *answers, waits=False):
        super().__init__(*answers)
        self.clock = clock
        self.waits = waits
        self.released = threading.Semaphore(0)
        self.running = False
        self.overlapped = False
        self.asked_at = []
        self.finished_at = []

    def ask(self, images, question, max_tokens=150):
        self.overlapped = self.overlapped or self.running
        self.asked_at.append(self.clock.now)
        self.running = True
        try:
            reply = super().ask(list(images), question, max_tokens)
            if self.waits:
                assert self.released.acquire(timeout=LIMIT), "never released"
            if isinstance(reply[0], Exception):
                raise reply[0]
            return reply
        finally:
            self.finished_at.append(self.clock.now)
            self.running = False

    def busy(self, message):
        return self.running

    def release(self, message=None):
        """Let the model answer. The clock stops, so no fake time passes meanwhile."""
        self.clock.running = False
        self.released.release()
        return True


@pytest.fixture(autouse=True)
def threads_never_keep_pytest_open(monkeypatch):
    """Make every thread a daemon, so a forgotten one can't stop pytest from ending.

    test_program_ends_after_quit_while_the_model_is_busy checks this for real, in a
    Python of its own without this fixture.
    """
    real_start = threading.Thread.start

    def start(thread):
        thread.daemon = True
        real_start(thread)

    monkeypatch.setattr(threading.Thread, "start", start)


def play(camera, model, window, **options):
    """Do `run`, but give up when it does not end. Errors come out as usual."""
    assert len(timeouts) < 5, "not tried: five earlier tests ran out of time"
    errors = []

    def target():
        try:
            run(camera, model, window, **options)
        except BaseException as error:  # SystemExit too
            errors.append(error)

    began = time.monotonic()
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(LIMIT + 1)
    if time.monotonic() - began >= LIMIT:
        timeouts.append(began)
    assert not thread.is_alive(), "run did not end"
    if errors:
        raise errors[0]


def play_answer(text, *steps):
    """Play one round with this answer, and give the last message on the window."""
    clock = FakeClock()
    window = FakeWindow(*steps)
    play(FakeCamera(clock), ClipModel(clock, text), window, clock=clock)
    return window.messages[-1]


def check_clip(images, camera):
    """The images are 4 seconds of video, 2 per second, oldest first."""
    times = [camera.times[image] for image in images]
    assert len(times) in (8, 9)  # 9 when both the start and the end count
    gaps = [later - earlier for earlier, later in zip(times, times[1:], strict=False)]
    assert gaps == pytest.approx([0.5] * len(gaps), abs=STEP + 0.001)
    assert times[-1] - times[0] <= 4 + STEP + 0.001


# Issue #17, what stays


def test_shows_the_five_keywords_unchanged_and_in_order():
    message = play_answer(answer(FIRST), shows("Zebra"))
    assert ", ".join(FIRST) in message


def test_each_person_gets_their_own_line():
    lines = play_answer(answer(FIRST, SECOND), shows("Zebra")).splitlines()
    first = [n for n, line in enumerate(lines) if ", ".join(FIRST) in line]
    second = [n for n, line in enumerate(lines) if ", ".join(SECOND) in line]
    assert first and second
    assert first[0] != second[0]


def test_no_people_says_nobody_seen():
    message = play_answer('{"people": []}', shows("Nobody seen"))
    assert "No usable answer" not in message


def test_broken_answer_says_no_usable_answer_and_keeps_running():
    clock = FakeClock()
    model = ClipModel(clock, '{"people": [{"keywords": ["cut off', answer(FIRST))
    window = FakeWindow(shows("No usable answer"), shows(FIRST))
    play(FakeCamera(clock), model, window, clock=clock)
    assert len(model.questions) == 2


def test_every_round_asks_the_same_question():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST), answer(SECOND))
    window = FakeWindow(shows(FIRST), shows(SECOND))
    play(FakeCamera(clock), model, window, clock=clock)
    assert [question for _, question in model.questions] == [EXPECTED, EXPECTED]


def test_question_is_the_same_as_in_the_same_time_test():
    assert QUESTION == EXPECTED


def test_answer_in_a_json_code_block_shows_the_keywords():
    fenced = "```json\n" + answer(FIRST, SECOND) + "\n```"
    message = play_answer(fenced, shows("Zebra"))
    assert ", ".join(FIRST) in message
    assert ", ".join(SECOND) in message


def test_no_camera_image_stops_with_a_permission_message():
    """Also the one test without a fake clock: `clock` may be left out."""
    clock = FakeClock()
    model = ClipModel(clock)
    with pytest.raises(SystemExit) as stop:
        play(FakeCamera(clock, works=False), model, FakeWindow())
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

    play_answer(answer(FIRST), shows(FIRST))

    assert written == []
    assert os.listdir(tmp_path) == []


# Issue #19, in the order of its "done when" lines


def test_asks_by_itself_after_4_seconds():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST))
    play(FakeCamera(clock), model, FakeWindow(shows(FIRST)), clock=clock)
    assert len(model.questions) == 1
    assert model.asked_at[0] >= START + 4 - 0.001


def test_model_gets_a_clip_of_4_seconds_with_2_images_per_second():
    clock = FakeClock()
    camera = FakeCamera(clock)
    model = ClipModel(clock, answer(FIRST))
    play(camera, model, FakeWindow(shows(FIRST)), clock=clock)
    [(images, _)] = model.questions
    check_clip(images, camera)


def test_video_keeps_playing_while_the_model_is_busy():
    clock = FakeClock()
    camera = FakeCamera(clock)
    model = ClipModel(clock, answer(FIRST), waits=True)
    window = FakeWindow(model.busy, *["watch"] * 20, model.release)
    play(camera, model, window, clock=clock)
    places = [camera.images.index(image) for image, _ in window.watched]
    assert len(places) == 20
    assert places == sorted(set(places))  # each image is newer than the last


def test_says_watching_during_the_4_seconds_and_thinking_while_busy():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST), answer(SECOND), waits=True)
    one_round = [shows("Watching"), *PART, model.busy, shows("Thinking"), *PART]
    window = FakeWindow(
        *(*one_round, model.release, shows(FIRST), clock.go),
        *(*one_round, model.release),
    )
    play(FakeCamera(clock), model, window, clock=clock)

    said = [
        ("Watching" in message, "Thinking" in message) for _, message in window.watched
    ]
    watching, thinking = [(True, False)] * 40, [(False, True)] * 40
    assert said == watching + thinking + watching + thinking


def test_answer_appears_by_itself_with_the_seconds_the_model_needed():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST), waits=True)
    window = FakeWindow(model.busy, *["watch"] * 430, model.release, shows(FIRST))
    play(FakeCamera(clock), model, window, clock=clock)  # the model needs 30 seconds
    # The model was asked after the 4 seconds, and at the latest when it got the images.
    most = model.finished_at[0] - START - 4
    least = model.finished_at[0] - model.asked_at[0]
    assert least > 30
    shown = [float(number) for number in SECONDS.findall(window.messages[-1])]
    assert any(least - 1 <= number <= most + 1 for number in shown), shown


def test_old_keywords_stay_until_the_new_answer_replaces_them():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST), answer(SECOND), waits=True)
    window = FakeWindow(
        *(model.busy, model.release, shows(FIRST), clock.go),
        *(model.busy, *PART, model.release, shows(SECOND)),
    )
    play(FakeCamera(clock), model, window, clock=clock)
    has_first = [", ".join(FIRST) in message for message in window.messages]
    since = has_first.index(True)
    assert len(has_first) - since > 80  # a whole round of watching, and then thinking
    assert all(has_first[since:-1])
    assert not has_first[-1]


def test_next_round_watches_4_new_seconds_after_the_answer():
    clock = FakeClock()
    camera = FakeCamera(clock)
    model = ClipModel(clock, answer(FIRST), answer(SECOND), waits=True)
    before = []

    def remember(message):
        before.extend(camera.images)
        return True

    window = FakeWindow(
        *(model.busy, *["watch"] * 100, remember, model.release),
        *(shows(FIRST), clock.go, model.busy, model.release, shows(SECOND)),
    )
    play(camera, model, window, clock=clock)
    images, _ = model.questions[1]
    assert not set(images) & set(before)
    check_clip(images, camera)
    assert model.asked_at[1] >= model.finished_at[0] + 4 - 0.001


def test_no_second_question_while_the_model_is_busy():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST), answer(SECOND), waits=True)
    # 14 seconds of thinking. A question that was kept for later would come right
    # after the answer, during the last PART.
    window = FakeWindow(
        model.busy, *["watch"] * 200, model.release, shows(FIRST), clock.go, *PART
    )
    play(FakeCamera(clock), model, window, clock=clock)
    assert len(window.watched) == 240
    assert len(model.questions) == 1
    assert not model.overlapped


def test_quit_does_not_wait_for_the_answer():
    clock = FakeClock()
    model = ClipModel(clock, answer(FIRST), waits=True)
    try:
        window = FakeWindow(model.busy, "watch", "quit")
        play(FakeCamera(clock), model, window, clock=clock)
        assert len(model.questions) == 1
        assert model.finished_at == []
    finally:
        model.release()


def test_program_ends_after_quit_while_the_model_is_busy():
    """A forgotten background thread can keep Python alive after `run` returns."""
    program = """
import test_view_b as t
t.LIMIT = 60
clock = t.FakeClock()
model = t.ClipModel(clock, t.answer(t.FIRST), waits=True)
window = t.FakeWindow(model.busy, "watch", "quit")
t.run(t.FakeCamera(clock), model, window, clock=clock)
print("closed", flush=True)
"""
    tests = Path(__file__).resolve().parent
    paths = os.pathsep.join([str(tests), str(tests.parent)])
    try:
        done = subprocess.run(
            [sys.executable, "-c", program],
            env={**os.environ, "PYTHONPATH": paths},
            capture_output=True,
            text=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired as late:
        pytest.fail(f"the program was still running after 10 s, output: {late.stdout}")
    assert done.returncode == 0, done.stderr
    assert "closed" in done.stdout


def test_failing_model_says_no_usable_answer_and_the_next_round_starts():
    clock = FakeClock()
    camera = FakeCamera(clock)
    model = ClipModel(clock, RuntimeError("the model stopped"), answer(FIRST))
    window = FakeWindow(shows("No usable answer"), shows(FIRST))
    play(camera, model, window, clock=clock)
    (failed, _), (images, _) = model.questions
    assert not set(images) & set(failed)
    check_clip(images, camera)
