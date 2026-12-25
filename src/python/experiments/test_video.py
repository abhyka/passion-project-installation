"""Can the model follow movement in a video? Uses stick figure clips drawn here.

Every clip is also tried as one still frame, to see what the movement adds.
Usage, from src/python:
    uv run --group compare python experiments/test_video.py
"""

import itertools
import json
import math
import time

import cv2
import mlx_vlm
import numpy as np
from compare_models import HERE
from mlx_vlm.prompt_utils import apply_chat_template

MODEL = "mlx-community/Qwen3.5-9B-MLX-4bit"
OUT = HERE.parents[2] / "data" / "video"
SIZE, FPS, SECONDS = 448, 16, 3
SAMPLE_FPS = 2  # frames per second that the model gets to see
QUESTIONS = {
    "open": "What is the stick figure doing? Answer in one short sentence.",
    "detailed": "Describe in one sentence how the arms, legs and whole body of the "
    "stick figure move, and in which direction. If a part stays still, say so.",
}


def pose(action, t):
    """Joint positions at moment t (0 to 1)."""
    # Two swings per clip. A rhythm that matches SAMPLE_FPS would look like no movement.
    x, y, swing = SIZE / 2, 150, math.sin(t * 4 * math.pi)
    hands = [(-60, 90), (60, 90)]
    feet = [(-35, 210), (35, 210)]
    if action in ("walk right", "walk left"):
        x = 80 + t * (SIZE - 160)
        x = SIZE - x if action == "walk left" else x
        feet = [(-45 * swing, 210), (45 * swing, 210)]
        hands = [(40 * swing, 90), (-40 * swing, 90)]
    elif action == "wave":
        hands[1] = (60 + 30 * swing, -60)
    elif action == "jump":
        y -= 90 * abs(swing)
    elif action == "squat":
        y += 70 * abs(swing)
        feet = [(-35, 360 - y), (35, 360 - y)]
    return x, y, hands, feet


def draw(action, t):
    image = np.full((SIZE, SIZE, 3), 255, np.uint8)
    x, y, hands, feet = pose(action, t)

    def line(a, b):
        p, q = ((round(x + dx), round(y + dy)) for dx, dy in (a, b))
        cv2.line(image, p, q, (0, 0, 0), 8, cv2.LINE_AA)

    cv2.circle(image, (round(x), round(y - 30)), 28, (0, 0, 0), 8, cv2.LINE_AA)
    line((0, 0), (0, 110))
    for hand in hands:
        line((0, 20), hand)
    for foot in feet:
        line((0, 110), foot)
    return image


def make_clip(action):
    name = action.replace(" ", "-")
    clip, still = OUT / f"{name}.mp4", OUT / f"{name}.png"
    writer = cv2.VideoWriter(
        str(clip), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (SIZE, SIZE)
    )
    frames = FPS * SECONDS
    for i in range(frames):
        writer.write(draw(action, i / (frames - 1)))
    writer.release()
    cv2.imwrite(str(still), draw(action, 0.4))
    return clip, still


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    model, processor = mlx_vlm.load(MODEL)
    answers = []
    for action in ("walk right", "walk left", "wave", "jump", "squat", "stand"):
        clip, still = make_clip(action)
        inputs = {
            "video": {"video": [str(clip)], "fps": SAMPLE_FPS},
            "still": {"image": [str(still)]},
        }
        for (kind, media), asked in itertools.product(inputs.items(), QUESTIONS):
            prompt = apply_chat_template(
                processor,
                model.config,
                QUESTIONS[asked],
                num_images=int(kind == "still"),
                enable_thinking=False,
                **(
                    {"video": media["video"], "fps": SAMPLE_FPS}
                    if kind == "video"
                    else {}
                ),
            )
            start = time.perf_counter()
            reply = mlx_vlm.generate(
                model, processor, prompt, max_tokens=80, temperature=0, **media
            )
            answers.append(
                {
                    "action": action,
                    "input": kind,
                    "question": asked,
                    "seconds": round(time.perf_counter() - start, 2),
                    "prompt_tokens": reply.prompt_tokens,
                    "answer": reply.text.strip(),
                }
            )
            print(json.dumps(answers[-1]), flush=True)
    result = {"model": MODEL, "questions": QUESTIONS, "sample_fps": SAMPLE_FPS}
    result |= {"memory_gb": round(reply.peak_memory, 2), "answers": answers}
    path = HERE / "results" / "video-qwen3.5-9b-mlx.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    print("memory", result["memory_gb"])


if __name__ == "__main__":
    main()
