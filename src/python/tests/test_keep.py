"""Tests for keeping the clips and keywords during testing (#21).

Everything is fake, as in test_view_b.py, and goes in a temporary folder.
The issue gives no names for the JSON fields, so these tests look at the values.
An entry may be written in the background: `saved` waits for it, with a time limit.
"""

import builtins
import io
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import pytest
from test_view_b import (
    FIRST,
    LIMIT,
    SECOND,
    ClipModel,
    FakeCamera,
    FakeClock,
    FakeWindow,
    answer,
    play,
    shows,
)

from seen_twice.keep import Keeper

BAD = '{"people": [{"keywords": ["cut off'
SAVING = re.compile("saving|saved", re.IGNORECASE)


def write_clip(path, images):
    """Instead of a video: a file with the names of the images."""
    Path(path).write_text(json.dumps(list(images)))


def saved(keeper, rounds):
    """Wait for this many rounds. Gives each entry with the images in its clip."""
    deadline = time.monotonic() + LIMIT
    while True:
        try:
            lines = (keeper.folder / "results.jsonl").read_text().splitlines()
            entries = [json.loads(line) for line in lines]
            files = [file for file in keeper.folder.rglob("*") if file.is_file()]
            found = []
            for entry in entries:
                [clip] = [file for file in files if file.name in entry.values()]
                found.append((entry, json.loads(clip.read_text())))
            assert len(found) == rounds, f"{len(found)} entries"
            return found
        except (OSError, ValueError, AssertionError) as error:  # not (all) there yet
            if time.monotonic() > deadline:
                pytest.fail(f"no {rounds} rounds with a clip each: {error!r}")
            time.sleep(0.005)


def play_rounds(texts, *steps, **options):
    """Play a round for each answer. Gives the model and the window."""
    clock = FakeClock()
    model, window = ClipModel(clock, *texts), FakeWindow(*steps)
    play(FakeCamera(clock), model, window, clock=clock, **options)
    return model, window


def is_moment(value, start, end):
    """A date with a time, as ISO text or as seconds since 1970, in between these."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value).timestamp()
        except ValueError:
            return False
    # A minute early is fine, for a time without seconds.
    return isinstance(value, int | float) and start - 60 <= value <= end + 1


@pytest.mark.parametrize("options", [{}, {"keep": None}])
def test_without_keep_no_file_is_left_behind(options, tmp_path, monkeypatch):
    """Done when 1."""
    monkeypatch.chdir(tmp_path)
    written = []
    real_open = builtins.open

    def watching_open(file, mode="r", *args, **kwargs):
        if any(letter in mode for letter in "wax+"):
            written.append(file)
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", watching_open)
    monkeypatch.setattr(io, "open", watching_open)

    texts = [answer(FIRST), answer(SECOND)]
    play_rounds(texts, shows(FIRST), shows(SECOND), **options)

    assert written == []
    assert os.listdir(tmp_path) == []


def test_each_clip_is_saved_with_its_own_keywords(tmp_path):
    """Done when 2. The folder for all starts does not exist yet."""
    keeper = Keeper(tmp_path / "data" / "live", write_clip)
    texts = [answer(FIRST), answer(SECOND)]
    model, _ = play_rounds(texts, shows(FIRST), shows(SECOND), keep=keeper)

    rounds = saved(keeper, 2)
    asked = [images for images, _ in model.questions]
    assert asked[0] != asked[1]
    for words, images in zip([FIRST, SECOND], asked, strict=True):
        [clip] = [clip for entry, clip in rounds if words[0] in json.dumps(entry)]
        assert clip == images


def test_entry_has_the_file_time_full_answer_keywords_and_seconds(tmp_path):
    """Done when 3. `saved` finds the clip by the file name in the entry."""
    keeper = Keeper(tmp_path, write_clip)
    text = "Here you go:\n```json\n" + answer(FIRST, SECOND) + "\n```"
    clock = FakeClock()
    model = ClipModel(clock, text, waits=True)
    # The model needs 30 seconds.
    window = FakeWindow(model.busy, *["watch"] * 430, model.release, shows(FIRST))
    start = time.time()
    play(FakeCamera(clock), model, window, clock=clock, keep=keeper)
    [(entry, _)] = saved(keeper, 1)
    end = time.time()

    values = list(entry.values())
    assert text in values
    assert any(is_moment(value, start, end) for value in values), values

    rest = json.dumps([value for value in values if value != text])
    in_order = ".*".join(re.escape(word) for word in FIRST + SECOND)
    assert re.search(in_order, rest), rest

    # From the end of the 4 seconds, or from when the model got the images.
    most = model.finished_at[0] - 1000 - 4
    least = model.finished_at[0] - model.asked_at[0]
    numbers = [value for value in values if isinstance(value, int | float)]
    assert any(least - 1 <= number <= most + 1 for number in numbers), values


def test_bad_answer_is_saved_in_full_and_called_not_usable(tmp_path):
    """Done when 4. The good answer after it must not be called the same."""
    keeper = Keeper(tmp_path, write_clip)
    steps = [shows("No usable answer"), shows(FIRST)]
    play_rounds([BAD, answer(FIRST)], *steps, keep=keeper)

    entries = [entry for entry, _ in saved(keeper, 2)]
    [bad] = [entry for entry in entries if BAD in entry.values()]
    [good] = [entry for entry in entries if BAD not in entry.values()]

    def about_usable(entry):
        """What the entry says with the issue's word, as a field name or a value."""
        return {
            name: value
            for name, value in entry.items()
            if "usable" in f"{name} {value}".lower()
        }

    assert about_usable(bad)
    assert about_usable(bad) != about_usable(good)


def test_every_start_has_its_own_folder(tmp_path):
    """Done when 5. The second start comes right away, in the same second."""
    first = Keeper(tmp_path, write_clip)
    play_rounds([answer(FIRST)], shows(FIRST), keep=first)
    before = saved(first, 1)

    second = Keeper(tmp_path, write_clip)
    play_rounds([answer(SECOND)], shows(SECOND), keep=second)
    [(entry, _)] = saved(second, 1)

    assert first.folder != second.folder
    assert first.folder.parent == second.folder.parent == tmp_path
    assert SECOND[0] in json.dumps(entry)
    assert saved(first, 1) == before


def test_window_always_says_that_clips_are_being_saved(tmp_path):
    """Done when 6. Without a Keeper it would not be true, so it must not say it."""
    keeper = Keeper(tmp_path, write_clip)
    _, window = play_rounds([answer(FIRST)], shows(FIRST), "watch", keep=keeper)
    assert all(SAVING.search(message) for message in window.messages)

    _, window = play_rounds([answer(FIRST)], shows(FIRST), "watch")
    assert not any(SAVING.search(message) for message in window.messages)


def test_keywords_are_never_printed(tmp_path, capfd):
    """From "How to build it"."""
    keeper = Keeper(tmp_path, write_clip)
    play_rounds([answer(FIRST)], shows(FIRST), keep=keeper)
    saved(keeper, 1)
    printed = "".join(capfd.readouterr())
    assert not [word for word in FIRST if word in printed]
