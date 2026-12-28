"""Live test of view B: webcam, Qwen3.5 and a window. The loop is in seen_twice/view_b.

Space asks the model for five keywords about each person, q closes the window.
Images and answers stay in memory. The keywords are shown only in the window.
Usage, from src/python, in the macOS Terminal app:
    uv run --group compare python experiments/live_view_b.py
"""

import sys
from pathlib import Path

import cv2
import mlx_vlm
from mlx_vlm.prompt_utils import apply_chat_template
from PIL import Image

# Run as a script, Python only sees experiments/. seen_twice is one folder up.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seen_twice.view_b import NO_CAMERA, run  # noqa: E402

MODEL = "mlx-community/Qwen3.5-9B-MLX-4bit"
MAX_TOKENS = 300
TITLE = "Seen Twice: view B"
FONT = cv2.FONT_HERSHEY_SIMPLEX


class Camera:
    def __init__(self):
        self.capture = cv2.VideoCapture(0)

    def read(self):
        found, image = self.capture.read()
        return image if found else None


class Qwen:
    def __init__(self):
        self.model, self.processor = mlx_vlm.load(MODEL)

    def ask(self, image, question):
        prompt = apply_chat_template(
            self.processor,
            self.model.config,
            question,
            num_images=1,
            enable_thinking=False,
        )
        # OpenCV gives blue-green-red; the model expects red-green-blue.
        picture = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        reply = mlx_vlm.generate(
            self.model,
            self.processor,
            prompt,
            image=picture,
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
        if key == ord(" "):
            # The picture stands still while the model answers.
            write(frame, "\n" * (message.count("\n") + 1) + "Asking...")
            cv2.imshow(TITLE, frame)
            cv2.waitKey(1)
            return "ask"
        return None


def write(frame, message):
    for number, line in enumerate(message.splitlines()):
        y = 30 + 30 * number
        cv2.putText(frame, line, (10, y), FONT, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(frame, line, (10, y), FONT, 0.7, (255, 255, 255), 1, cv2.LINE_AA)


def main():
    camera = Camera()
    try:
        if camera.read() is None:  # before the slow model load
            raise SystemExit(NO_CAMERA)
        run(camera, Qwen(), Window())
    finally:
        camera.capture.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
