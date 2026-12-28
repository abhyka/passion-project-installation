"""The two ways to run a local vision model: Ollama and MLX."""

import time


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

    def ask(self, image, question, max_tokens):
        reply = self.client.chat(
            model=self.model,
            messages=[{"role": "user", "content": question, "images": [str(image)]}],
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

    def ask(self, image, question, max_tokens):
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
            image=str(image),
            max_tokens=max_tokens,
            temperature=0,
        )
        self.peak = max(self.peak, reply.peak_memory)
        return reply.text.strip(), reply.generation_tokens, reply.generation_tps

    def memory_gb(self):
        return self.peak
