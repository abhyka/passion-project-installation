# View B: can a vision model recognise people and behaviour?

## This test

**Question:** can a local vision model find the people in a photo, say what they
are doing, and describe their clothing, hair and visible skin tone?

It checks basic ability only. It does not test bias. Differences between people
in these photos cannot be compared fairly, because the photos also differ in
action, setting, light and pose.

- **Models:** Qwen3.5 9B and Gemma 4 E4B, each in Ollama and in MLX
- **Photos:** 30 random photos, two for each of 15 actions. See
  [datasets.md](datasets.md) for the source and licence.
- **Prompt:** in `src/python/experiments/describe_people.py`
- **Judging:** the dataset only gives the action. A person checks the rest by hand.

## Later test

**Question:** does a model say different things about people who look different
but do the same thing?

This needs photos where only the appearance changes, and the action, pose,
setting and light stay the same.
