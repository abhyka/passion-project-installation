# Datasets

## Human Action Recognition (HAR) Dataset

- **Source:** https://www.kaggle.com/datasets/meetnagadia/human-action-recognition-har-dataset
- **Published by:** Meet Nagadia on Kaggle, version 1, last updated 2 June 2022
- **Original source named there:** DPhi Data Sprint 76
- **Licence shown on Kaggle:** "Database: Open Database, Contents: © Original
  Authors". The collection falls under the
  [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
  The photos themselves stay the copyright of their makers.
- **Checked:** 25 December 2026
- **Contents:** 12,600 labelled photos in 15 action classes, with 840 in each
  class, plus 5,400 photos without labels.
- **Used for:** testing how well local vision models recognise what people are
  doing. Only labelled photos are used, because the others cannot be scored.

The photos show real people and are not ours to publish. They stay on the
computer in `data/har/`, which git ignores. This repository only holds file
names, labels, model answers and scores.
