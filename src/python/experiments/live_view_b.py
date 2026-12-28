"""Live test of view B: webcam, Qwen3.5 and a window. The loop is in seen_twice/view_b.

It watches for 4 seconds, asks the model for five keywords about each person in that
clip, and starts again. The video keeps playing. q closes the window.
The keywords are shown only in the window, never in the terminal. Nothing is saved,
unless you add --keep: then every clip and its answer go to data/live/, which is not in
git. Only use --keep when everyone in view has agreed. Delete the folder afterwards.
Usage, from src/python, in the macOS Terminal app:
    uv run --group compare python experiments/live_view_b.py [--keep]
"""

import argparse
import sys
from pathlib import Path

import cv2
import mlx_vlm
import numpy as np
from mlx_vlm.prompt_utils import apply_chat_template

# Run as a script, Python only sees experiments/. seen_twice is one folder up.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seen_twice.keep import Keeper  # noqa: E402
from seen_twice.view_b import IMAGES_PER_SECOND, run  # noqa: E402

MODEL = "mlx-community/Qwen3.5-9B-MLX-4bit"
MAX_TOKENS = 300
LONG_SIDE = 448  # pixels: about 7 seconds per answer; 640 takes 10, 768 takes 13
LIVE = Path(__file__).resolve().parents[3] / "data" / "live"
TITLE = "Seen Twice: view B"
FONT = cv2.FONT_HERSHEY_SIMPLEX


class Camera:
    def __init__(self):
        self.capture = cv2.VideoCapture(0)

    def read(self):
        found, image = self.capture.read()
        return image if found else None


def make_video(images):
    """One RGB video in memory, as mlx-vlm reads it: images, colours, height, width."""
    height, width = images[0].shape[:2]
    scale = LONG_SIDE / max(height, width)
    size = round(width * scale), round(height * scale)
    small = [cv2.resize(i, size, interpolation=cv2.INTER_AREA) for i in images]
    # OpenCV gives blue-green-red; the model expects red-green-blue.
    small = [cv2.cvtColor(image, cv2.COLOR_BGR2RGB) for image in small]
    return np.stack(small).transpose(0, 3, 1, 2)


class Qwen:
    def load(self):
        self.model, self.processor = mlx_vlm.load(MODEL)

    def ask(self, images, question):
        prompt = apply_chat_template(
            self.processor,
            self.model.config,
            question,
            num_images=0,
            video=["clip"],  # only marks the place of the video in the prompt
            fps=IMAGES_PER_SECOND,
            enable_thinking=False,
        )
        reply = mlx_vlm.generate(
            self.model,
            self.processor,
            prompt,
            video=[make_video(images)],
            fps=IMAGES_PER_SECOND,
            max_tokens=MAX_TOKENS,
            temperature=0,
        )
        return reply.text.strip(), reply.generation_tokens, reply.generation_tps


class Window:
    def show(self, image, message):
        frame = image.copy()
        write(frame, message)
        cv2.imshow(TITLE, frame)
        key = cv2.waitKey(30) & 0xFF
        if key == ord("q") or cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) < 1:
            return "quit"
        return None


def write(frame, message):
    for number, line in enumerate(message.splitlines()):
        y = 30 + 30 * number
        cv2.putText(frame, line, (10, y), FONT, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(frame, line, (10, y), FONT, 0.7, (255, 255, 255), 1, cv2.LINE_AA)


def write_clip(path, images):
    height, width = images[0].shape[:2]
    code = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), code, IMAGES_PER_SECOND, (width, height))
    if not writer.isOpened():
        raise OSError("OpenCV can't write the clip")
    for image in images:
        writer.write(image)
    writer.release()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true", help="save clips and answers")
    keep = Keeper(LIVE, write_clip) if parser.parse_args().keep else None
    if keep:
        print(f"Saving clips in data/live/{keep.folder.name}")
    camera = Camera()
    try:
        run(camera, Qwen(), Window(), keep=keep)
    finally:
        camera.capture.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
