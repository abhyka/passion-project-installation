"""Ask one local vision model about the test images and save its speed and answers.

Usage: compare_models.py {ollama,mlx} MODEL [--rounds 3]
"""

import argparse
import json
import statistics
import time
from pathlib import Path

HERE = Path(__file__).parent
MAX_TOKENS = 150
QUESTIONS = {
    "shapes": "How many red circles and blue squares are there? Use one sentence.",
    "text": "What text is written in this image? Reply with the text only.",
    "pose": "Describe this figure's pose, including both arms, in one sentence.",
    "table": "Describe this scene. What meal might it be, and where?",
    "red_figures": "What could this image mean? Give one interpretation.",
}


def image_path(image):
    """Accept the name of a generated test image, or the path of any other one."""
    if isinstance(image, Path):
        return str(image)
    return str(HERE / "images" / f"{image}.png")


class Ollama:
    def __init__(self, model):
        import ollama

        self.client, self.model = ollama, model

    def load(self):
        # keep_alive=0 unloads the model, so every round starts cold.
        self.client.generate(model=self.model, keep_alive=0)
        while any(m.model == self.model for m in self.client.ps().models):
            time.sleep(0.2)
        self.client.generate(model=self.model)

    def ask(self, name, question, max_tokens=MAX_TOKENS):
        reply = self.client.chat(
            model=self.model,
            messages=[
                {"role": "user", "content": question, "images": [image_path(name)]}
            ],
            think=False,
            options={"temperature": 0, "num_predict": max_tokens, "num_ctx": 4096},
        )
        tokens_per_second = reply.eval_count / (reply.eval_duration / 1e9)
        return reply.message.content.strip(), reply.eval_count, tokens_per_second

    def memory_gb(self):
        return (
            next(m.size for m in self.client.ps().models if m.model == self.model) / 1e9
        )


class Mlx:
    def __init__(self, model):
        self.name = model
        self.peak = 0

    def load(self):
        import gc

        import mlx.core as mx
        import mlx_vlm

        # Drop the previous round's model, so memory is not counted twice.
        self.model = self.processor = None
        gc.collect()
        mx.clear_cache()
        mx.reset_peak_memory()
        self.lib = mlx_vlm
        self.model, self.processor = mlx_vlm.load(self.name)

    def ask(self, name, question, max_tokens=MAX_TOKENS):
        from mlx_vlm.prompt_utils import apply_chat_template

        prompt = apply_chat_template(
            self.processor,
            self.model.config,
            question,
            num_images=1,
            enable_thinking=False,
        )
        reply = self.lib.generate(
            self.model,
            self.processor,
            prompt,
            image=image_path(name),
            max_tokens=max_tokens,
            temperature=0,
        )
        self.peak = max(self.peak, reply.peak_memory)
        return reply.text.strip(), reply.generation_tokens, reply.generation_tps

    def memory_gb(self):
        return self.peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=["ollama", "mlx"])
    parser.add_argument("model")
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    backend = {"ollama": Ollama, "mlx": Mlx}[args.backend](args.model)

    answers, load_times = [], []
    for round_number in range(1, args.rounds + 1):
        start = time.perf_counter()
        backend.load()
        load_times.append(time.perf_counter() - start)
        for name, question in QUESTIONS.items():
            start = time.perf_counter()
            text, tokens, speed = backend.ask(name, question)
            answers.append(
                {
                    "round": round_number,
                    "image": name,
                    "seconds": round(time.perf_counter() - start, 2),
                    "tokens": tokens,
                    "tokens_per_second": round(speed, 1),
                    "answer": text,
                }
            )

    result = {
        "backend": args.backend,
        "model": args.model,
        "median_load_seconds": round(statistics.median(load_times), 2),
        "median_answer_seconds": statistics.median(a["seconds"] for a in answers),
        "median_tokens_per_second": statistics.median(
            a["tokens_per_second"] for a in answers
        ),
        "memory_gb": round(backend.memory_gb(), 2),
        "answers": answers,
    }
    out = (
        HERE
        / "results"
        / f"{args.backend}-{args.model.split('/')[-1].replace(':', '-')}.json"
    )
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "answers"}, indent=2))


if __name__ == "__main__":
    main()
