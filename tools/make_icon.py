"""Draw assets/icon.ico: a pastel flower with a tick in the middle."""
import math
import os

from PIL import Image, ImageDraw

SIZE = 256


def main() -> None:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    mid = SIZE / 2

    def circle(x, y, r, colour):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=colour)

    for i in range(5):
        angle = math.radians(i * 72 - 90)
        circle(mid + 66 * math.cos(angle), mid + 66 * math.sin(angle), 56, "#B8A9E8")
    circle(mid, mid, 58, "#FDF8F3")
    draw.line([(100, 130), (120, 152), (158, 106)], fill="#4A4458", width=18, joint="curve")
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "assets", "icon.ico")
    image.save(path, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


if __name__ == "__main__":
    main()
