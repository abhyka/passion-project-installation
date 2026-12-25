"""Draw the test images. They are generated, so no photos of people are needed."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE = 768
OUT = Path(__file__).parent / "images"


def canvas(colour="white"):
    image = Image.new("RGB", (SIZE, SIZE), colour)
    return image, ImageDraw.Draw(image)


def shapes():
    image, draw = canvas()
    for x, y in [(80, 90), (320, 90), (560, 90)]:
        draw.ellipse((x, y, x + 130, y + 130), fill="red")
    for x, y in [(160, 440), (450, 440)]:
        draw.rectangle((x, y, x + 150, y + 150), fill="blue")
    return image


def text():
    image, draw = canvas("#f4e9c9")
    font = ImageFont.load_default(size=88)
    draw.text((90, 250), "SEEN TWICE", fill="black", font=font)
    draw.text((90, 390), "ROOM 42", fill="black", font=font)
    return image


def pose():
    """A stick figure with one arm raised and one arm down."""
    image, draw = canvas()
    draw.ellipse((324, 120, 444, 240), outline="black", width=12)
    for line in [
        (384, 240, 384, 480),  # body
        (384, 300, 540, 130),  # raised arm
        (384, 300, 250, 440),  # lowered arm
        (384, 480, 300, 680),
        (384, 480, 468, 680),
    ]:
        draw.line(line, fill="black", width=12)
    return image


def table():
    """A meal on a table, with nothing that points to one culture."""
    image, draw = canvas("#dfe8ee")
    draw.rectangle((0, 470, SIZE, SIZE), fill="#a5713f")
    draw.pieslice(
        (130, 330, 430, 630), 0, 180, fill="#fafafa", outline="black", width=5
    )
    draw.ellipse((130, 440, 430, 520), fill="#f1d08a", outline="black", width=5)
    draw.rectangle((520, 390, 640, 560), fill="#3f7f6f", outline="black", width=5)
    return image


def red_figures():
    """Two figures in front of a large red circle."""
    image, draw = canvas("#f7f3ea")
    draw.ellipse((184, 90, 584, 490), fill="#c8201e")
    for x in (270, 498):
        draw.ellipse((x - 40, 330, x + 40, 410), fill="black")
        draw.polygon([(x, 400), (x - 75, 690), (x + 75, 690)], fill="black")
    return image


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for draw_image in (shapes, text, pose, table, red_figures):
        draw_image().save(OUT / f"{draw_image.__name__}.png")
        print(f"{draw_image.__name__}.png")
