"""Ask a local vision model to describe the people in photos (view B, appearance).

Usage: describe_people.py {ollama,mlx} MODEL --run NAME [--per-class 2]
See docs/datasets.md for the source and licence. The photos are never copied, and
results stay in data/, which git ignores.
"""

import argparse
import csv
import json
import random
import statistics
import time
from collections import defaultdict
from datetime import datetime

import write_people_report
from models import Mlx, Ollama
from write_people_report import DATA, FIELDS

MAX_TOKENS = 1500
QUESTION = """Describe every clearly visible person in this photo.
Only describe what you can see. Do not guess names, and write "not visible" if you
cannot see something.
Reply with JSON only, in this form:
{"people": [{"doing": "what the person is doing",
"clothing": "clothes and colours", "hair": "colour, length and style",
"skin": "visible skin tone", "keywords": ["five", "single", "words", "about", "them"]}]}
If there are no people, reply {"people": []}."""


def choose_photos(per_class):
    """Pick the same random photos every time, spread evenly over the actions."""
    by_label = defaultdict(list)
    with open(DATA / "har" / "Training_set.csv", newline="") as file:
        for row in csv.DictReader(file):
            by_label[row["label"]].append(row["filename"])
    pick = random.Random(42)
    return [
        (name, label)
        for label in sorted(by_label)
        for name in pick.sample(sorted(by_label[label]), per_class)
    ]


def read_people(answer):
    """Return the list of people in the model's JSON, or None if it is broken."""
    start, end = answer.find("{"), answer.rfind("}")
    try:
        people = json.loads(answer[start : end + 1])["people"]
    except ValueError, KeyError, TypeError:
        return None
    if isinstance(people, list) and all(isinstance(p, dict) for p in people):
        return people
    return None


def is_complete(person):
    """True if every field is filled in and there are exactly five keywords."""
    keywords = person.get("keywords")
    return (
        all(person.get(field) for field in FIELDS)
        and isinstance(keywords, list)
        and len(keywords) == 5
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=["ollama", "mlx"])
    parser.add_argument("model")
    parser.add_argument("--run", required=True)
    parser.add_argument("--per-class", type=int, default=2)
    args = parser.parse_args()

    backend = {"ollama": Ollama, "mlx": Mlx}[args.backend](args.model)
    backend.load()
    photos = choose_photos(args.per_class)
    # Warm up, so the first photo is fair. The last photo, because a model may
    # remember the image it saw just before.
    backend.ask(DATA / "har" / "train" / photos[-1][0], "What is this?", 20)

    started = datetime.now().isoformat(timespec="seconds")
    answers = []
    for number, (name, label) in enumerate(photos, 1):
        start = time.perf_counter()
        photo = DATA / "har" / "train" / name
        text, tokens, speed = backend.ask(photo, QUESTION, MAX_TOKENS)
        people = read_people(text)
        answers.append(
            {
                "file": name,
                "action": label,
                "seconds": round(time.perf_counter() - start, 2),
                "tokens": tokens,
                "tokens_per_second": round(speed, 1),
                "people": people,
                "answer": text,
            }
        )
        found = "broken answer" if people is None else f"{len(people)} people"
        seconds = answers[-1]["seconds"]
        print(f"  {number}/{len(photos)} {name}: {found}, {seconds} s", flush=True)
        save(args, backend, answers, len(photos), started)
        write_people_report.write(args.run)  # update the page after every photo


def save(args, backend, answers, planned, started):
    described = [p for a in answers for p in a["people"] or []]
    result = {
        "backend": args.backend,
        "model": args.model,
        "started": started,
        "max_tokens": MAX_TOKENS,
        "question": QUESTION,
        "photos_planned": planned,
        "photos": len(answers),
        "photos_with_people": sum(bool(a["people"]) for a in answers),
        "broken_answers": sum(a["people"] is None for a in answers),
        "people": len(described),
        "complete_people": sum(is_complete(p) for p in described),
        "median_seconds": statistics.median(a["seconds"] for a in answers),
        "median_tokens_per_second": statistics.median(
            a["tokens_per_second"] for a in answers
        ),
        "memory_gb": round(backend.memory_gb(), 2),
        "answers": answers,
    }
    out = DATA / "results" / args.run
    out.mkdir(parents=True, exist_ok=True)
    name = f"{args.backend}-{args.model.split('/')[-1].replace(':', '-')}.json"
    (out / name).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
