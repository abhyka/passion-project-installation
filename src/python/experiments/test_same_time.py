"""Is it faster to ask about view A and view B at the same time, or in turns?

One model is loaded once. "Same time" gives it both images as one batch.
A is a stick figure, B is a photo from the HAR dataset. Both get the same prompt.
The answers about people are not printed or saved, only the times.
Usage, from src/python:
    uv run --group compare python experiments/test_same_time.py
"""

import functools
import json
import statistics
import time

import cv2
import mlx_vlm
from compare_models import HERE
from describe_people import DATA, choose_photos, read_people
from mlx_vlm.generate import ar
from mlx_vlm.prompt_utils import apply_chat_template
from PIL import Image, ImageOps
from test_video import MODEL, draw

SIZE = (448, 448)  # images in one batch need the same size
PAIRS = 5
MAX_TOKENS = 300
QUESTION = """Give five single words that describe each person, from left to right.
Reply with JSON only, in this form:
{"people": [{"keywords": ["word", "word", "word", "word", "word"]}]}"""


def main():
    out = DATA / "same-time"
    out.mkdir(parents=True, exist_ok=True)
    model, processor = mlx_vlm.load(MODEL)
    # batch_generate builds its own prompts and cannot turn thinking off by itself.
    no_thinking = functools.partial(apply_chat_template, enable_thinking=False)
    ar.apply_chat_template = no_thinking
    prompt = no_thinking(processor, model.config, QUESTION, num_images=1)

    def in_turns(paths):
        return [
            mlx_vlm.generate(
                model, processor, prompt, image=p, max_tokens=MAX_TOKENS, temperature=0
            ).text
            for p in paths
        ]

    def same_time(paths):
        return mlx_vlm.batch_generate(
            model,
            processor,
            images=paths,
            prompts=[QUESTION] * 2,
            max_tokens=MAX_TOKENS,
        ).texts  # picks the most likely word by default, like temperature 0

    a = str(out / "a.png")
    cv2.imwrite(a, draw("wave", 0.4))
    rows = []
    for number, (name, _) in enumerate(choose_photos(2)[::6][:PAIRS]):
        b = str(out / f"b{number}.png")
        photo = Image.open(DATA / "har" / "train" / name).convert("RGB")
        ImageOps.pad(photo, SIZE, color="white").save(b)
        if number == 0:
            in_turns([a])  # warm up
        ways = [("in turns", in_turns), ("same time", same_time)]
        row, texts = {}, {}
        for way, ask in ways if number % 2 else reversed(ways):
            start = time.perf_counter()
            texts[way] = ask([a, b])
            row[way] = round(time.perf_counter() - start, 2)
            row[f"{way} valid"] = sum(read_people(t) is not None for t in texts[way])
            row[f"{way} characters"] = [len(t) for t in texts[way]]
        row["same answers"] = [
            x.strip() == y.strip()
            for x, y in zip(texts["in turns"], texts["same time"], strict=True)
        ]
        rows.append(row)
        print(json.dumps(row), flush=True)
    result = {"model": MODEL, "question": QUESTION, "pairs": rows}
    for way in ("in turns", "same time"):
        result[f"median seconds {way}"] = statistics.median(r[way] for r in rows)
        print(way, result[f"median seconds {way}"])
    path = HERE / "results" / "same-time-qwen3.5-9b-mlx.json"
    path.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
