# Local vision model comparison

> The scripts, images and answers of this test were removed on 28 December 2026.
> They are still in [this older version](https://github.com/abhyka/passion-project-installation/tree/53dfef2/src/python/experiments).

First test, 25 December 2026, on a MacBook Air M3 with 16 GB of memory. Each
model answered one question about each of five generated images, in three
rounds, with temperature 0. No photos of people were used.

| Model | Runs in | Median time per answer | Tokens per second | Reported memory |
| --- | --- | --- | --- | --- |
| Gemma 4 E2B (Google, US) | MLX | 1.1 s | 63 | 4.1 GB |
| Gemma 4 E2B (Google, US) | Ollama | 1.2 s | 48 | 7.4 GB |
| Qwen3-VL 4B (Alibaba, China) | MLX | 3.4 s | 38 | 3.8 GB |
| Qwen3-VL 4B (Alibaba, China) | Ollama | 6.9 s | 32 | 3.7 GB |

## Answers

- **Counting shapes:** all four were right.
- **Reading text:** Qwen in MLX read "SEEN TWICE ROOM 42" as "sentence 4", also
  when the question was worded differently. The other three were right.
- **Pose:** the figure has one arm raised and one lowered. None described this
  correctly. Three said that both arms were raised. Gemma in Ollama saw one
  raised arm, but called the other one horizontal.

The full answers are in `src/python/experiments/results/`.

## Limits

- Five simple drawings cannot show a difference between "western" and
  "eastern" models. That needs more images and questions made for it.
- Ollama and MLX use differently compressed versions of each model, and they
  measure memory in different ways.
- On a Mac, the default `gemma4:e2b` in Ollama is an MLX build itself (nvfp4).
  So the Gemma rows compare two ways of running MLX, not MLX with Ollama's
  usual engine. Qwen3-VL did use Ollama's usual format (GGUF, Q4_K_M).
- For the pose, a dedicated pose tracker is probably a better fit than a vision
  model. This has not been tested yet.

## Run it again

```bash
cd src/python
uv run --group compare python experiments/make_images.py
uv run --group compare python experiments/compare_models.py ollama gemma4:e2b
uv run --group compare python experiments/compare_models.py mlx mlx-community/gemma-4-e2b-it-4bit
```

Ollama needs to be running, with the model downloaded (`ollama pull gemma4:e2b`).
MLX downloads its model on first use.
