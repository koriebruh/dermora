"""Registry + loaders for the raw acne detection datasets in data/raw/.

Every loader yields Item records with boxes in normalized YOLO form
(cls_name, cx, cy, w, h), so audit and build scripts treat all datasets alike.
"""

import csv
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS = [("train", "train"), ("val", "valid"), ("test", "test")]  # (ours, roboflow dir)


@dataclass
class Item:
    dataset: str
    split: str  # split in the original release
    path: Path
    boxes: list = field(default_factory=list)  # [(cls_name, cx, cy, w, h)]
    bad_lines: int = 0
    has_label: bool = True

    @property
    def source(self) -> str:
        return canon(self.path.name)


def canon(filename: str) -> str:
    """Original photo name: strip Roboflow '.rf.<hash>' + the '_jpg' it appends + extension.

    'levle1_100_jpg.rf.e46d...jpg' -> 'levle1_100'  (== ACNE04 'levle1_100.jpg')
    """
    b = re.sub(r"\.rf\.[0-9a-f]+.*$", "", filename)
    b = re.sub(r"_(jpe?g|png|JPE?G|PNG)$", "", b)
    return os.path.splitext(b)[0]


# name -> (root, class names, {our split: image dir relative to root})
YOLO_SETS = {
    "acne04": (ROOT / "data" / "acne04_yolo", ["acne"],
               {s: f"images/{s}" for s in ("train", "val", "test")}),
    "asmr": (RAW / "deeplearning-ensemble-for-automated-acne-detection",
             ["blackheads", "dark spot", "nodules", "papules", "pustules", "whiteheads"],
             {s: f"{d}/images" for s, d in SPLITS}),
    "hafsa": (RAW / "acne-wrinkles-and-eyebags-yolov8", ["Acne", "Eyebags", "Wrinkles"],
              {s: f"{d}/images" for s, d in SPLITS}),
    "osman": (RAW / "acne-dataset-in-yolov8-format" / "data-2", ["Acne"],
              {s: f"{d}/images" for s, d in SPLITS}),
}
CSV_SETS = {"imt": RAW / "acne-computer-vision"}  # Roboflow CSV export (xmin..ymax pixels)
ALL = list(YOLO_SETS) + list(CSV_SETS)


def _label_dir(img_dir: Path) -> Path:
    parts = list(img_dir.parts)
    parts[len(parts) - 1 - parts[::-1].index("images")] = "labels"
    return Path(*parts)


def _yolo(name):
    root, classes, splits = YOLO_SETS[name]
    for split, rel in splits.items():
        img_dir = root / rel
        lbl_dir = _label_dir(img_dir)
        for img in sorted(img_dir.iterdir()):
            if img.suffix.lower() not in IMG_EXT:
                continue
            it = Item(name, split, img)
            lbl = lbl_dir / f"{img.stem}.txt"
            if not lbl.exists():
                it.has_label = False
                yield it
                continue
            for line in lbl.read_text().splitlines():
                p = line.split()
                if not p:
                    continue
                try:
                    c = int(p[0])
                    cx, cy, w, h = map(float, p[1:5])
                    ok = len(p) == 5 and c < len(classes) and 0 <= cx <= 1 and 0 <= cy <= 1 and 0 < w <= 1 and 0 < h <= 1
                except (ValueError, IndexError):
                    ok = False
                if ok:
                    it.boxes.append((classes[c], cx, cy, w, h))
                else:
                    it.bad_lines += 1
            yield it


def _csv(name):
    root = CSV_SETS[name]
    for split, d in SPLITS:
        rows = {}
        with open(root / d / "_annotations.csv") as f:
            for r in csv.DictReader(f):
                W, H = float(r["width"]), float(r["height"])
                x1, y1, x2, y2 = (float(r[k]) for k in ("xmin", "ymin", "xmax", "ymax"))
                rows.setdefault(r["filename"], []).append(
                    (r["class"], (x1 + x2) / 2 / W, (y1 + y2) / 2 / H, (x2 - x1) / W, (y2 - y1) / H))
        for img in sorted((root / d).iterdir()):
            if img.suffix.lower() in IMG_EXT:
                it = Item(name, split, img)
                for b in rows.get(img.name, []):
                    if 0 < b[3] <= 1 and 0 < b[4] <= 1:
                        it.boxes.append(b)
                    else:
                        it.bad_lines += 1
                yield it


def items(name):
    return _yolo(name) if name in YOLO_SETS else _csv(name)
