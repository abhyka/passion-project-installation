# Seen Twice — Installation

The installation for the Seen Twice passion project. The dev-log website lives
in its own repository:
[passion-project-website](https://github.com/abhyka/passion-project-website)
([live site](https://seen-twice.vercel.app)).

## Stack

To be decided. Once chosen, document here the software, hardware and versions
the piece runs on.

## Layout

```
├── src/      # code and text files: scripts, shaders, externalised modules
├── assets/   # media the piece uses (track with Git LFS)
└── docs/     # pitch, research, sketches and other process material
```

## Setup

How to install and run the piece on a fresh machine. To be written.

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
