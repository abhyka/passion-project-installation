"""Keep the clips and answers of view B during testing. Only used with --keep.

Standard library only: the function that writes the video file comes from outside.
"""

import json
from datetime import datetime


class Keeper:
    def __init__(self, parent, write_clip):
        self.write_clip = write_clip
        self.count = 0
        name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
        self.folder = parent / name
        self.folder.mkdir(parents=True)  # stops if it exists: nothing is overwritten

    def save(self, images, text, people, seconds):
        """Write the clip and one line about it. `people` is None for a bad answer."""
        self.count += 1
        clip = f"clip-{self.count:03}.mp4"
        self.write_clip(self.folder / clip, images)
        entry = {
            "clip": clip,
            "time": datetime.now().isoformat(timespec="seconds"),
            "seconds": round(seconds, 1),
            "usable": people is not None,
            "keywords": people or [],
            "answer": text,
        }
        with open(self.folder / "results.jsonl", "a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
