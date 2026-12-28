# Can Qwen3.5 read video, and look at A and B at the same time?

> The scripts, images and answers of this test were removed on 28 December 2026.
> They are still in [this older version](https://github.com/abhyka/passion-project-installation/tree/53dfef2/src/python/experiments).

Tested on 25 December 2026 with Qwen3.5 9B in MLX, on a MacBook Air M3 with
16 GB of memory. The model saw two frames per second. Ollama only accepts images.

**Times:** the A and B times below were measured on power, with the battery at 80%.
The Mac slows down when it works for a long time: the same 4 second clip took 9
seconds at first and 17 seconds three questions later. The cause is probably heat,
because this Mac has no fan, but that was not measured.

## Mixamo clip

A plain 3D figure without a face, hair or clothes, dancing. The clip is not in
this repository.

| Input | "What is happening here?" | Five keywords |
| --- | --- | --- |
| One frame | standing in a slightly bent posture | pink, robot, standing, flexed, digital |
| 4 seconds | dancing in a 3D animation | pink, human, robot, dancing, 3D |
| 14 seconds | dancing in a room | not finished |

- The model only saw the dance when it got video. One frame looked like standing.
- 4 seconds were enough. 14 seconds took much longer and gave the same answer.
- Even a plain figure has an appearance: three to four of the five keywords were
  about its colour or the 3D look, not the movement.

## Asking about the movement or the feeling

Same model, three ways of asking for five keywords (questions in
`src/python/experiments/ask_clip.py`).

| Clip | Plain question | What the movement expresses | Feeling and reason |
| --- | --- | --- | --- |
| Mixamo dance, 4 s | pink, human, robot, dancing, 3D | dancing, energetic, rhythmic, graceful, expressive | energetic, dynamic, confident, active, engaged |
| Stick figure, standing still | not asked | jumping, bouncing, rebounding, leaping, springing | tired, stiff, uncomfortable, strained, exhausted |

- Asking about movement removed the words about colour and 3D.
- The model also gave confident words for a figure that did not move at all. These
  words are the model's guesses, not facts about the person.

## Stick figure clips

Six clips of 3 seconds, drawn by `src/python/experiments/test_video.py`.

- **Direction:** right for walking left and walking right, but only when the
  question asked about movement.
- **Waving, jumping, squatting:** not recognised.
- **Standing still:** recognised with an open question. With a detailed question
  the model made up movement.

These figures were very simple. A real skeleton from motion tracking may do better.

## A and B at the same time

One loaded model can answer both in one go. Measured with five pairs of a stick
figure (A) and a photo (B), both as still images, with a short keyword prompt.

| | Typical time for A and B together |
| --- | --- |
| In turns | 10.5 s |
| Same time | 7.6 s |

The same time was faster for every pair, by 19 to 29%. Nine of the ten answers were
exactly the same as when taking turns. This still has to be tested with video.
