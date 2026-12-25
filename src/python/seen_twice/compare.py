"""Compare what the model said about the same visitor in view A and view B."""

import json
from pathlib import Path


def only_in_b(keywords_a, keywords_b):
    """The words that only appear when the model also sees the appearance (B)."""
    return [word for word in keywords_a if word not in keywords_b]


def save_moment(folder, frame, keywords_a, keywords_b):
    """Save the difference between A and B, for the data visualisation."""
    folder = Path(folder)
    (folder / "visitor.jpg").write_bytes(frame)
    words = {"only_in_b": only_in_b(keywords_a, keywords_b)}
    (folder / "words.json").write_text(json.dumps(words))
