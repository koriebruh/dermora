"""Convert ACNE04 (Hugging Face parquet, lesion bounding boxes) to YOLO format.

data/acne04_yolo/{images,labels}/{train,val,test} + data.yaml  (single class: acne)
train/test = ACNE04 official fold 0; val = 10% of train (seeded).
Images with a long side over MAX_SIDE are downscaled (most are 3112x3456): decoding the
full-size JPEG every epoch is the training bottleneck, and lesions stay >= 12 px at 640.
Labels are normalized, so resizing does not change them.
Also writes levels.csv (stem, severity level 0-3, lesion count) from the parquet 'level'
column; the 'levleX' filename prefix disagrees with it for 42 images, so it is not used.

Run:  uv run python scripts/prepare_data.py
"""

import io
import random
import shutil
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 42
VAL_FRACTION = 0.1
MAX_SIDE = 1600


def prepare_acne04():
    out = ROOT / "data" / "acne04_yolo"
    shutil.rmtree(out, ignore_errors=True)
    table = pq.read_table(RAW / "acne04")
    rows = table.to_pylist()

    # ACNE04 canonical split = fold 0 train/test. Carve val out of train.
    train_idx = [i for i, r in enumerate(rows) if r["split"] == "train"]
    random.Random(SEED).shuffle(train_idx)
    val_set = set(train_idx[: int(len(train_idx) * VAL_FRACTION)])

    counts = defaultdict(int)
    levels = ["stem,level,lesion_count,split"]
    for i, r in enumerate(rows):
        split = "test" if r["split"] == "test" else ("val" if i in val_set else "train")
        img_bytes = r["image"]["bytes"]
        im = Image.open(io.BytesIO(img_bytes))
        w, h = im.size
        stem = Path(r["file_name"]).stem

        img_dir = out / "images" / split
        lbl_dir = out / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)
        if max(w, h) > MAX_SIDE:
            im = im.convert("RGB")
            im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            im.save(img_dir / f"{stem}.jpg", quality=95)
        else:
            (img_dir / f"{stem}.jpg").write_bytes(img_bytes)
        levels.append(f"{stem},{r['level']},{r['num_lesions_annotated']},{split}")

        b = r["lesion_boxes"]
        lines = []
        for x1, y1, x2, y2 in zip(b["xmin"], b["ymin"], b["xmax"], b["ymax"]):
            x1, x2 = max(0, min(x1, x2)), min(w, max(x1, x2))
            y1, y2 = max(0, min(y1, y2)), min(h, max(y1, y2))
            if x2 <= x1 or y2 <= y1:
                continue
            cx, cy = (x1 + x2) / 2 / w, (y1 + y2) / 2 / h
            lines.append(f"0 {cx:.6f} {cy:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
        (lbl_dir / f"{stem}.txt").write_text("\n".join(lines))
        counts[split] += 1

    (out / "data.yaml").write_text(
        f"path: {out}\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "nc: 1\nnames: ['acne']\n"
    )
    (out / "levels.csv").write_text("\n".join(levels) + "\n")
    print("ACNE04 ->", out, dict(counts))


if __name__ == "__main__":
    prepare_acne04()
