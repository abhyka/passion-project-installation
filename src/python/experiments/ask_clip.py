"""Ask Qwen3.5 the same questions about one or more video clips or images.

Usage, from src/python:
    uv run --group compare python experiments/ask_clip.py OUTPUT.json CLIP [CLIP ...]
"""

import json
import sys
import time
from pathlib import Path

import mlx_vlm
from mlx_vlm.prompt_utils import apply_chat_template
from test_same_time import QUESTION as KEYWORDS
from test_video import MODEL, SAMPLE_FPS

QUESTIONS = {
    "open": "What is happening here? Answer in one full sentence.",
    "keywords": KEYWORDS,
}


def main():
    out, *paths = map(Path, sys.argv[1:])
    model, processor = mlx_vlm.load(MODEL)
    answers = []
    for path in paths:
        video = path.suffix in (".mp4", ".mov")
        media = (
            {"video": [str(path)], "fps": SAMPLE_FPS} if video else {"image": str(path)}
        )
        template = media if video else {"num_images": 1}
        for name, question in QUESTIONS.items():
            prompt = apply_chat_template(
                processor, model.config, question, enable_thinking=False, **template
            )
            start = time.perf_counter()
            reply = mlx_vlm.generate(
                model, processor, prompt, max_tokens=200, temperature=0, **media
            )
            answers.append(
                {
                    "clip": path.name,
                    "question": name,
                    "seconds": round(time.perf_counter() - start, 2),
                    "prompt_tokens": reply.prompt_tokens,
                    "answer": reply.text.strip(),
                }
            )
            print(json.dumps(answers[-1]), flush=True)
    result = {"model": MODEL, "sample_fps": SAMPLE_FPS, "questions": QUESTIONS}
    out.write_text(json.dumps(result | {"answers": answers}, indent=2) + "\n")


if __name__ == "__main__":
    main()
