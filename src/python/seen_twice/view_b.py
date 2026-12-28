"""View B, live: show the camera, and ask for keywords about each person, in rounds.

A round watches for 4 seconds, asks the model about that clip and shows the answer.

Standard library only. Camera, model and window come from outside, so tests fake them.
Images and answers stay in memory, unless `run` gets a Keeper. The keywords are never
printed.
"""

import json
import queue
import sys
import threading
import time

# Exactly the question in experiments/test_same_time.py: A and B must get the same one.
QUESTION = """Give five single words that describe each person, from left to right.
Reply with JSON only, in this form:
{"people": [{"keywords": ["word", "word", "word", "word", "word"]}]}"""

NO_CAMERA = "The camera gives no image. Check the camera permission for this terminal."
START = "q: quit"
SECONDS = 4  # how long a round watches
IMAGES_PER_SECOND = 2


def read_people(text):
    """Return a list of keywords per person, or None if the answer can't be read."""
    start, end = text.find("{"), text.rfind("}")  # skips a Markdown code block
    try:
        people = json.loads(text[start : end + 1])["people"]
        people = [person["keywords"] for person in people]
        describe(people)  # fails if the keywords are not text
    except ValueError, KeyError, TypeError:
        return None
    return people


def describe(people):
    """One line per person, keywords separated by commas."""
    if people is None:
        return "No usable answer"
    return "\n".join(", ".join(keywords) for keywords in people) or "Nobody seen"


def answer(model, images, clock, keep):
    start = clock()
    try:
        text, _, _ = model.ask(images, QUESTION)
    except Exception as error:  # the next round may work again
        print(f"The model stopped: {type(error).__name__}", file=sys.stderr)
        text = ""
    seconds = clock() - start
    people = read_people(text)
    if keep:
        keep.save(images, text, people, seconds)
    return f"{describe(people)}\n({seconds:.1f} s)"


def think(model, clips, answers, clock, keep):
    """Load the model and answer every clip, all in one thread: MLX needs that."""
    try:
        model.load()
        while True:
            answers.put(answer(model, clips.get(), clock, keep))
    except Exception as error:  # can't load or can't save: `run` stops with this error
        answers.put(error)


def run(camera, model, window, clock=time.monotonic, keep=None):
    image = camera.read()
    if image is None:
        raise SystemExit(NO_CAMERA)
    clips, answers = queue.Queue(), queue.Queue()
    # A daemon thread, so the program can end while the model is still busy.
    thread = threading.Thread(
        target=think, args=(model, clips, answers, clock, keep), daemon=True
    )
    thread.start()
    message, clip, start, thinking = START, [], clock(), False
    while True:
        if not answers.empty():
            message = answers.get()
            if isinstance(message, Exception):
                raise message
            clip, start, thinking = [], clock(), False
        newest = camera.read()  # an image array has no truth value: compare with None
        if newest is not None:
            image = newest
        if not thinking:
            passed = clock() - start
            if passed >= SECONDS and clip:
                clips.put(clip)
                thinking = True
            elif newest is not None and passed >= len(clip) / IMAGES_PER_SECOND:
                clip.append(newest)
        doing = "Thinking" if thinking else "Watching"
        if keep:
            doing += "\nSaving clips"
        if window.show(image, f"{message}\n{doing}") == "quit":
            return
