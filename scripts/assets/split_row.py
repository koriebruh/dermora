"""Split a one-row sheet (icons, characters) into separate files by the empty columns between items.

    uv run python scripts/assets/split_row.py data/ai_assets/raw-ikon-1.png app/static/img/ikon rumah,kaca-pembesar,botol --square 128
    uv run python scripts/assets/split_row.py data/ai_assets/raw-kategori.png app/static/img/konsep kat-a,kat-b --box 320
--square N: every item centred on a transparent N x N canvas (UI icons). --box N: fit inside N x N (illustrations).
Pieces closer than 14px (sparkles, handles) join their item; the N widest groups are kept, left to right.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from clean import clean  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("sheet"); p.add_argument("out"); p.add_argument("names")
p.add_argument("--square", type=int); p.add_argument("--box", type=int, default=320)
a = p.parse_args()
names = a.names.split(",")
im = clean(Image.open(a.sheet))
alpha = np.asarray(im)[:, :, 3] > 200
runs, start = [], None
for x, on in enumerate(list(alpha.any(0)) + [False]):
    if on and start is None:
        start = x
    if not on and start is not None:
        runs.append([start, x]); start = None
groups = []
for r in runs:
    if groups and r[0] - groups[-1][1] < 14:
        groups[-1][1] = r[1]
    else:
        groups.append(r)
groups = sorted(sorted(groups, key=lambda r: -(r[1] - r[0]))[:len(names)])
if len(groups) != len(names):
    # items touch each other: cut at the thinnest column near each equal-width boundary instead
    dens = alpha.sum(0).astype(float)
    xs = np.flatnonzero(dens > 0); x0, x1 = int(xs[0]), int(xs[-1]) + 1
    step = (x1 - x0) / len(names); win = int(step * 0.18)
    cuts = [x0]
    for k in range(1, len(names)):
        c = int(x0 + k * step); lo, hi = max(c - win, x0), min(c + win, x1)
        cuts.append(lo + int(np.argmin(dens[lo:hi])))
    cuts.append(x1)
    groups = [[cuts[i], cuts[i + 1]] for i in range(len(names))]
    print(f"note: items touch, cut at the thinnest columns {cuts[1:-1]}")
Path(a.out).mkdir(parents=True, exist_ok=True)
for (x0, x1), n in zip(groups, names):
    sub = im.crop((x0, 0, x1, im.height)); sub = sub.crop(sub.getbbox())
    if a.square:
        s = max(sub.size); sq = Image.new("RGBA", (s, s)); sq.paste(sub, ((s - sub.width) // 2, (s - sub.height) // 2))
        sub = sq.resize((a.square, a.square), Image.LANCZOS)
    else:
        sub.thumbnail((a.box, a.box))
    sub.save(Path(a.out) / f"{n}.webp", quality=90)
    print(n, sub.size)
