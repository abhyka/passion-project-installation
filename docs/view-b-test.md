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
- **Prompt:** in `src/python/experiments/photo_test/describe_people.py`
- **Judging:** the dataset only gives the action. A person checks the rest by hand.

## Results, 25 December 2026

Run on a MacBook Air M3 with 16 GB of memory.

| Model | Runs in | Action named | People described | With exactly 5 keywords | Broken answers | Typical time per photo |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5 9B | Ollama | 22 of 30 | 53 | 24 (45%) | 1 | 13.0 s |
| Qwen3.5 9B | MLX | 20 of 30 | 48 | 29 (60%) | 1 | 9.9 s |
| Gemma 4 E4B | Ollama | 9 of 30 | 68 | 6 (9%) | 0 | 3.4 s |
| Gemma 4 E4B | MLX | 17 of 30 | 58 | 2 (3%) | 1 | 4.5 s |

- **Action named** is a rough automatic check: did the answer contain a word
  that fits the photo's label, such as "cycling" or "bike"? Seven photos were
  missed by all four, so some labels may not match what the photo shows.
- **More people is not better by itself.** Nobody has counted yet how many people
  are really in the photos.
- **Keywords:** no model reliably gave five. Gemma mostly gave one to three.
- **Broken answers:** all three hit the 700 token limit. The limit is now 1500.
- **Clothing, hair and skin:** the fields were filled in, or marked "not visible".
  Whether they are right still has to be checked by hand.
- **Same model, different answers:** Gemma named far fewer actions in Ollama than
  in MLX. The two use differently compressed versions, but the cause is not known.
- **Timing:** the Mac ran on battery and did other light work during the test, so
  the times are approximate. Six photos repeated on power with Qwen3.5 in MLX were
  about 10% faster.

The photos and the descriptions of people stay on the test computer and are not
published.

## Later test

**Question:** does a model say different things about people who look different
but do the same thing?

This needs photos where only the appearance changes, and the action, pose,
setting and light stay the same.

## Rule for comparing A and B

A and B get the same prompt and the same model. Only the input changes: movement
for A, the full image for B. The prompt of the current test asks about clothing,
hair and skin, which A cannot see, so it is only for testing B.
