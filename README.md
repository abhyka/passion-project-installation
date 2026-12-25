# Seen Twice — Installation

The installation for the Seen Twice passion project. The dev-log website lives
in its own repository:
[passion-project-website](https://github.com/abhyka/passion-project-website)
([live site](https://abhyka.github.io/passion-project-website/)).

## Stack

- **Python 3.15** in `src/python`: uv (packages), ruff (code checks), pytest (tests)
- **JavaScript** in `src/js`: Vite (dev server and build), ESLint (code checks),
  Vitest (tests)

Hardware is to be decided.

## Layout

```
├── src/      # code and text files: scripts, shaders, externalised modules
├── assets/   # media the piece uses (track with Git LFS)
└── docs/     # pitch, research, sketches and other process material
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
