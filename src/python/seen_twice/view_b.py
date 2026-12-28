"""View B, live: show the camera, and on request ask for keywords about each person.

Standard library only. Camera, model and window come from outside, so tests fake them.
Images and answers stay in memory: nothing here writes a file or prints the keywords.
"""

import json
import time

# Exactly the question in experiments/test_same_time.py: A and B must get the same one.
QUESTION = """Give five single words that describe each person, from left to right.
Reply with JSON only, in this form:
{"people": [{"keywords": ["word", "word", "word", "word", "word"]}]}"""

NO_CAMERA = "The camera gives no image. Check the camera permission for this terminal."
START = "Space: ask   q: quit"


def describe(text):
    """Turn the answer into one line per person, keywords separated by commas."""
    start, end = text.find("{"), text.rfind("}")  # skips a Markdown code block
    try:
        people = json.loads(text[start : end + 1])["people"]
        lines = [", ".join(person["keywords"]) for person in people]
    except ValueError, KeyError, TypeError:
        return "No usable answer"
    return "\n".join(lines) if lines else "Nobody seen"


def run(camera, model, window):
    image = camera.read()
    if image is None:
        raise SystemExit(NO_CAMERA)
    message = START
    while True:
        key = window.show(image, message)
        if key == "quit":
            return
        if key == "ask":
            start = time.monotonic()
            text, _, _ = model.ask(image, QUESTION)
            seconds = time.monotonic() - start
            message = f"{describe(text)}\n({seconds:.1f} s)"
        newest = camera.read()  # an image array has no truth value: compare with None
        if newest is not None:
            image = newest
