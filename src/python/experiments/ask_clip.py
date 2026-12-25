"""Ask a model in MLX the same questions about one or more video clips or images.

Usage, from src/python:
    uv run --group compare python experiments/ask_clip.py FILE [FILE ...]
        [--model mlx-community/NAME] [--save OUTPUT.json]
"""

import argparse
import json
import time
from pathlib import Path

import mlx_vlm
from mlx_vlm.prompt_utils import apply_chat_template
from test_same_time import QUESTION as KEYWORDS
from test_video import MODEL, SAMPLE_FPS

AS_JSON = """
Reply with JSON only, in this form:
{"people": [{"keywords": ["word", "word", "word", "word", "word"]}]}"""

QUESTIONS = {
    "open": "What is happening here? Answer in one full sentence.",
    "keywords": KEYWORDS,
    "movement": "Look at how each person moves. Give five single words for what the "
    "movement expresses." + AS_JSON,
    "feeling": "Look at how each person moves. What might they be feeling, and why might "
    "they move like this? Give five single words for each person." + AS_JSON,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()

    model, processor = mlx_vlm.load(args.model)
    answers = []
    for path in args.files:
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
    if args.save:
        result = {"model": args.model, "sample_fps": SAMPLE_FPS, "questions": QUESTIONS}
        args.save.write_text(json.dumps(result | {"answers": answers}, indent=2) + "\n")


if __name__ == "__main__":
    main()
