"""Draw the app icon (assets/contour.ico and assets/icon.png) from the same
contour math the visualizer uses. Needs Pillow; only for regenerating the icon:

    py -m pip install pillow
    py tools/make_icon.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from visualizer import config                                   # noqa: E402
from visualizer.palettes import palette_colors                  # noqa: E402

SS = 4   # supersampling


def draw_icon(px, rings):
    big = px * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 0.22), fill=(*config.BACKGROUND, 255))

    # The same slow drift waves as the Topographic style, with the rings spread wider
    # so they stay distinct at small sizes. Inner rings are rounder, outer ones more lobed.
    th = np.linspace(0, 2 * np.pi, 360, endpoint=False)[None, :]
    k = np.arange(rings)[:, None]
    t = 4.0
    drift = sum(amp * np.sin(lobes * th + speed * t + k * twist * 3)
                for lobes, amp, speed, twist in config.TOPO_DRIFT)
    base = 0.10 + 0.25 * k / max(1, rings - 1)                # 0.10 .. 0.35 of the icon
    r = base * (1 + drift * (0.4 + 0.9 * k / max(1, rings - 1))) * big
    xs, ys = big / 2 + r * np.cos(th), big / 2 + r * np.sin(th)

    colors = palette_colors("neon", rings)
    width = max(SS, int(big / 64))
    for i in range(rings - 1, -1, -1):
        bright = 1.0 - 0.45 * i / max(1, rings - 1)
        c = tuple(int(v * bright) for v in colors[i])
        pts = list(zip(xs[i], ys[i])) + [(xs[i][0], ys[i][0])]
        d.line(pts, fill=(*c, 255), width=width * (2 if i == 0 else 1), joint="curve")
    return img.resize((px, px), Image.LANCZOS)


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    plan = {16: 3, 24: 4, 32: 4, 48: 6, 64: 7, 128: 9, 256: 11}   # fewer rings when small
    images = {px: draw_icon(px, rings) for px, rings in plan.items()}
    images[256].save(out / "icon.png")
    images[256].save(out / "contour.ico", sizes=[(p, p) for p in plan],
                     append_images=[images[p] for p in plan if p != 256])
    print("wrote", out / "contour.ico", "and", out / "icon.png")


if __name__ == "__main__":
    main()
