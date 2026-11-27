"""Clean one generated illustration: drop ChatGPT's soft dark halo, trim, resize, save webp.

    uv run python scripts/assets/clean.py data/ai_assets/raw-x.png app/static/img/konsep/x.webp 720 720
A light preview on the cream page colour is written next to the raw file (<raw>_preview.jpg) to eyeball it.
An image without alpha (a flat background) gets its corner colour keyed out.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def clean(im: Image.Image) -> Image.Image:
    a = np.asarray(im.convert("RGBA")).copy()
    if a[:, :, 3].min() == 255:                      # no transparency: key out the corner colour
        corner = np.median(np.concatenate([a[:20, :20, :3].reshape(-1, 3), a[-20:, -20:, :3].reshape(-1, 3)]), 0)
        a[:, :, 3] = np.where(np.abs(a[:, :, :3].astype(int) - corner).sum(2) < 30, 0, 255).astype(np.uint8)
    keep = (a[:, :, 3] > 200).astype(np.uint8) * 255  # the halo is semi-transparent dark pixels
    a[:, :, 3] = np.minimum(a[:, :, 3], np.asarray(Image.fromarray(keep).filter(ImageFilter.GaussianBlur(0.8))))
    out = Image.fromarray(a)
    return out.crop(out.getbbox())


if __name__ == "__main__":
    src, dst, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    im = clean(Image.open(src)); im.thumbnail((w, h)); im.save(dst, quality=90)
    bg = Image.new("RGBA", im.size, (255, 248, 241, 255)); bg.alpha_composite(im)
    bg.convert("RGB").save(str(Path(src).with_suffix("")) + "_preview.jpg")
    print(dst, im.size)
