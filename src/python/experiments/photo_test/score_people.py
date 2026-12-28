"""Count how complete the answers of a people test are, without showing any answer.

Usage, from src/python:
    python experiments/photo_test/score_people.py RUN_NAME

The action check is rough: it only looks for a word that fits the photo's label
(such as "cycl" or "bik" for cycling) in what the model wrote.
"""

import json
import re
import sys
from collections import Counter

from describe_people import DATA, FIELDS

ACTION_WORDS = {
    "calling": "phone|call",
    "clapping": "clap|applau",
    "cycling": "cycl|bik|riding",
    "dancing": "danc",
    "drinking": "drink|sip",
    "eating": "eat|bit(e|ing)",
    "fighting": "fight|box|spar|punch|martial|kick|wrestl|fenc",
    "hugging": "hug|embrac",
    "laughing": "laugh|smil",
    "listening_to_music": "listen|headphone|earphone|earbud|music",
    "running": "run|jog|sprint",
    "sitting": "sit|seated",
    "sleeping": "sleep|lying|nap",
    "texting": "text|phone",
    "using_laptop": "laptop|computer",
}


def names_action(answer):
    words = []
    for person in answer["people"] or []:
        words += [person.get("doing"), person.get("keywords")]
    return bool(re.search(ACTION_WORDS[answer["action"]], str(words).lower()))


def main():
    for path in sorted((DATA / "results" / sys.argv[1]).glob("*.json")):
        result = json.loads(path.read_text())
        answers = result["answers"]
        limit = result.get("max_tokens", 700)  # the first run did not save it
        people = [person for a in answers for person in a["people"] or []]
        broken = [a for a in answers if a["people"] is None]
        missing = Counter()
        for person in people:
            for field in FIELDS:
                value = str(person.get(field) or "").lower()
                missing[f"{field} empty"] += not value
                missing[f'{field} "not visible"'] += "not visible" in value
        counts = Counter(len(p.get("keywords") or []) for p in people)
        missed = [f"{a['action']} {a['file']}" for a in answers if not names_action(a)]

        print(path.stem)
        print(f"  action named: {len(answers) - len(missed)} of {len(answers)}")
        print(f"  not named: {', '.join(missed)}")
        cut = sum(a["tokens"] >= limit for a in broken)
        print(f"  broken: {len(broken)}, of which cut off at the token limit: {cut}")
        print(f"  people: {len(people)}, keywords each: {dict(sorted(counts.items()))}")
        print(f"  {dict(+missing)}")


if __name__ == "__main__":
    main()
