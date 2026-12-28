# Seen Twice — Installation

The installation for the Seen Twice passion project. The dev-log website lives
in its own repository:
[passion-project-website](https://github.com/abhyka/passion-project-website)
([live site](https://seen-twice.vercel.app)).

## Stack

- **Python 3.15** in `src/python`: uv (packages), ruff (code checks), pytest (tests)
- **JavaScript** in `src/js`: Vite (dev server and build), ESLint (code checks),
  Vitest (tests)

Hardware is to be decided.

## Layout

```
├── src/python/
│   ├── experiments/live_view_b.py  # start here: view B with the real camera and model
│   ├── seen_twice/                 # the app: what happens, and in which order
│   ├── experiments/photo_test/     # compare models on photos
│   └── tests/                      # automatic tests, with a fake model
├── src/js/                         # the wall and screen, still a starter page
└── docs/                           # pitch, test results and other process material
```

## Setup

On a Mac with [Homebrew](https://brew.sh) and Node.js >= 22.23.4.

Python:

```bash
brew install uv
cd src/python
uv sync              # install Python packages into .venv
uv run pytest        # run the tests
uv run ruff check .  # check the code
```

JavaScript:

```bash
cd src/js
npm install
npm run dev          # start the local dev server
npm test             # run the tests
npm run lint         # check the code
```

## Checks

```bash
./check.sh           # everything: private files, Python and JavaScript
./check.sh python    # one part
```

GitHub runs the same file on every pull request. The vision models are too big for
GitHub's computers, so the automatic tests use a fake model. Tests with the real models
run on the Mac, see [Test](#test).

## Coding loop

One issue at a time, with three roles. Start it in Claude Code with `/issue NUMBER`.

1. The **test writer** turns the issue's "done when" lines into tests. Abh approves them.
2. The **coder** writes code until `./check.sh` passes. It can't edit the tests.
3. The **reviewer** is a separate Claude that comments on the pull request. Abh merges.

The rules are in `CLAUDE.md`, `REVIEW.md` and `.claude/`. The reviewer comments
once, when a pull request opens, and only gives advice. Its setup is in
`.github/workflows/claude-review.yml`.

## Planning with grill-me

Type `/grill-me` in Claude Code, followed by a plan or idea. Claude asks questions in
rounds, each with a suggested answer, until the plan is clear. It uses the `grilling` skill.

Both skills are by Matt Pocock ([mattpocock/skills](https://github.com/mattpocock/skills),
MIT licence, copy in `.claude/skills/`). `skills-lock.json` records the installed version.

## Vision models

The models run on the Mac itself, so no images are sent to the internet. There are
two ways to run them: [Ollama](https://ollama.com) and
[MLX](https://github.com/Blaizzy/mlx-vlm) (Apple chips only). Only MLX can read video here.

| Model | Name in Ollama | Name in MLX | Download |
| --- | --- | --- | --- |
| Qwen3.5 9B | `qwen3.5:9b-q4_K_M` | `mlx-community/Qwen3.5-9B-MLX-4bit` | about 6 GB each |
| Gemma 4 E4B | `gemma4:e4b-it-q4_K_M` | `mlx-community/gemma-4-e4b-it-4bit` | 5 to 7 GB each |

### Activate

```bash
brew install ollama
cd src/python && uv sync --group compare   # installs MLX and the Ollama package
```

Start Ollama in its own terminal and leave it open (Ctrl+C stops it):

```bash
ollama serve
```

Download a model for Ollama. MLX downloads its models by itself on first use.

```bash
ollama pull qwen3.5:9b-q4_K_M
```

With 16 GB of memory, load one model at a time and keep the Mac plugged in.

### Use

Ask about one image in Ollama:

```bash
ollama run qwen3.5:9b-q4_K_M --think=false "What is this person doing? ./photo.png"
ollama ps                       # which model is loaded
ollama stop qwen3.5:9b-q4_K_M   # free the memory
```

### Test

| Test | Command, from `src/python` |
| --- | --- |
| View B, live from the webcam | `uv run --group compare python experiments/live_view_b.py` |
| People in photos, all models | `bash experiments/photo_test/run_people_test.sh RUN_NAME` |
| Scores of a people test | `uv run --group compare python experiments/photo_test/score_people.py RUN_NAME` |

The people test needs the photos from [docs/datasets.md](docs/datasets.md) in `data/har/`.
The photo report is saved as `data/RUN_NAME.html`. The `data/` folder is not in git: never
commit photos or descriptions of people.

The live view B test opens the webcam. It watches for 4 seconds, asks the model for five
keywords about each person in that clip, and starts again, while the video keeps playing. `q`
closes the window. Run it in the macOS Terminal app, which asks for camera access the first
time; VS Code's terminal may not ask. Nothing is saved, unless you add `--keep`: then every clip
and its answer go to `data/live/`. Only use it when everyone in view has agreed, and delete the
folder when the tests are done.

### Try another model

1. Find a model that can read images, in the [Ollama library](https://ollama.com/search?c=vision)
   or at [mlx-community](https://huggingface.co/mlx-community). Choose a download below about
   7 GB for a Mac with 16 GB of memory.
2. Try it on one image with `ollama run NAME`, as above.
3. For the full test, add a `test_model ollama NAME` or `test_model mlx NAME` line to
   `experiments/photo_test/run_people_test.sh`.

Results of 25 December: [people](docs/view-b-test.md), [drawings](docs/model-comparison.md) and
[video](docs/video-test.md). The scripts of the last two were removed; each page says where to
find them.

## On site

Physical setup, wiring, calibration, start and stop steps. To be written.

## Releases

Versions are tagged `vMAJOR.MINOR.PATCH` (e.g. `v0.1.0` for the first working
prototype), each with a GitHub Release describing what changed.

## Large files

Keep big media (video, audio, project binaries) out of plain git. Install
[Git LFS](https://git-lfs.com) before committing them:

```bash
brew install git-lfs && git lfs install
git lfs track "*.mp4" "*.mov" "*.wav" "*.psd"
```
