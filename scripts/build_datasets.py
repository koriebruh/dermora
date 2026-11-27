"""Build the cleaned, leak-free training sets from data/raw + data/acne04_yolo.

Needs: scripts/prepare_data.py (ACNE04 -> YOLO) and scripts/audit_data.py (near_dups.csv).

Outputs (images are symlinks, labels are rewritten):
  data/det_acne04/   YOLO, 1 class "acne", ACNE04 only            (baseline)
  data/det_merged/   YOLO, 1 class "acne", ACNE04 + osman          (combined)
      test lists:  test_acne04.txt, test_osman.txt  (evaluate both models on the same images)
  data/types/{train,val,test}/<class>/*.jpg   lesion crops for the acne-type classifier
      classes: blackhead, whitehead, papule, pustule, nodule
      from asmr boxes (face photos). tiswan14 is NOT used: ~215 real photos,
      Roboflow mosaic/rotation augments mix several lesion types in one image.
  data/build_report.json

Cleaning rules (see README "Pembersihan data"):
  - leak control: photos are grouped by original filename (Roboflow keeps it) and,
    for non-ACNE04 photos, by DINOv2 near-duplicate (cosine >= 0.93, visually checked).
    A group lives in exactly one split. ACNE04's official split wins; otherwise
    test > val > train, so a copy never sits in train while its twin is in test.
  - boxes: clamp to image, drop boxes under MIN_PX pixels, drop exact duplicates.
  - images without any box after cleaning are dropped (unlabeled acne != no acne).
  - excluded datasets: hafsa, imt, asmr 'dark spot' class (see README).

Run:  uv run python scripts/build_datasets.py
"""

import csv
import json
import os
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.vision.geometry import crop  # noqa: E402  (same crop at train and inference time)
from sources import ROOT, canon, items  # noqa: E402

DATA = ROOT / "data"
DUP_COS = 0.93
MIN_PX = 3
PRIORITY = {"test": 0, "val": 1, "train": 2}

TYPE_MAP = {  # source class -> our type class
    "blackheads": "blackhead",
    "whiteheads": "whitehead",
    "papules": "papule",
    "pustules": "pustule",
    "nodules": "nodule",
}


class UnionFind:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def clean_boxes(it, size):
    W, H = size
    out = set()
    for c, cx, cy, w, h in it.boxes:
        x1, y1 = max(0.0, cx - w / 2), max(0.0, cy - h / 2)
        x2, y2 = min(1.0, cx + w / 2), min(1.0, cy + h / 2)
        if (x2 - x1) * W < MIN_PX or (y2 - y1) * H < MIN_PX:
            continue
        out.add((c, round((x1 + x2) / 2, 6), round((y1 + y2) / 2, 6), round(x2 - x1, 6), round(y2 - y1, 6)))
    return sorted(out)


def assign_splits(all_items):
    """One split per photo group. Returns {path: split}."""
    uf = UnionFind()
    for it in all_items:
        uf.union(str(it.path), "name:" + it.source)
    for r in csv.DictReader(open(DATA / "audit" / "near_dups.csv")):
        a, b = r["path_a"], r["path_b"]
        if float(r["cosine"]) < DUP_COS:
            break  # file is sorted by cosine desc
        if canon(Path(a).name).startswith("levle") or canon(Path(b).name).startswith("levle"):
            continue  # ACNE04 lookalikes (same patient, same studio): rely on filenames only
        uf.union(str(ROOT / a), str(ROOT / b))

    groups = defaultdict(list)
    for it in all_items:
        groups[uf.find(str(it.path))].append(it)
    split_of = {}
    for members in groups.values():
        acne = [m.split for m in members if m.dataset == "acne04"]
        s = acne[0] if acne else min((m.split for m in members), key=PRIORITY.get)
        for m in members:
            split_of[str(m.path)] = s
    moved = Counter((m.dataset, m.split, split_of[str(m.path)]) for g in groups.values() for m in g
                    if m.split != split_of[str(m.path)])
    return split_of, {f"{d}:{a}->{b}": n for (d, a, b), n in moved.items()}


def write_yolo(name, entries, extra_tests=None):
    out = DATA / name
    shutil.rmtree(out, ignore_errors=True)
    counts = Counter()
    for it, split, boxes in entries:
        img_dir, lbl_dir = out / "images" / split, out / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)
        stem = f"{it.dataset}__{it.path.stem}"
        os.symlink(it.path.resolve(), img_dir / f"{stem}{it.path.suffix.lower()}")
        (lbl_dir / f"{stem}.txt").write_text("\n".join(f"0 {cx} {cy} {w} {h}" for _, cx, cy, w, h in boxes))
        counts[(it.dataset, split)] += 1
        counts[("boxes", split)] += len(boxes)
    for ds in extra_tests or []:
        files = sorted(str(p) for p in (out / "images" / "test").glob(f"{ds}__*"))
        (out / f"test_{ds}.txt").write_text("\n".join(files) + "\n")
    (out / "data.yaml").write_text(
        f"path: {out}\ntrain: images/train\nval: images/val\ntest: images/test\nnc: 1\nnames: ['acne']\n")
    return {f"{a}:{b}": n for (a, b), n in sorted(counts.items())}


def build_types(asmr_entries):
    out = DATA / "types"
    shutil.rmtree(out, ignore_errors=True)
    counts = Counter()
    # asmr: crop every typed box; photo split decided by assign_splits
    for it, split, boxes in asmr_entries:
        with Image.open(it.path) as im:
            im = im.convert("RGB")
            for k, b in enumerate(boxes):
                cls = TYPE_MAP.get(b[0])
                if not cls:
                    continue
                d = out / split / cls
                d.mkdir(parents=True, exist_ok=True)
                crop(im, b).save(d / f"asmr__{it.path.stem}__{k}.jpg", quality=95)
                counts[("asmr", split, cls)] += 1
    return {f"{a}:{b}:{c}": n for (a, b, c), n in sorted(counts.items())}


def split_ingredients(text):
    """Split an INCI list on commas that are not inside parentheses; lowercase, trim."""
    out, depth, cur = [], 0, []
    for ch in text:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth <= 0:
            out.append("".join(cur))
            cur, depth = [], 0
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [s.strip().strip(".").strip().lower() for s in out if s.strip().strip(".").strip()]


def build_products():
    """Sociolla + BeautyHaul catalog -> data/products/products.csv (face skincare with ingredient lists)."""
    import pandas as pd

    src = ROOT / "data" / "raw" / "sociolla-and-beautyhaul-skincare-products" / "products_cleaned.csv"
    p = pd.read_csv(src)
    rep = {"raw": len(p)}
    p = p[p["IngredientList"].notna() & (p["IngredientList"].str.strip().str.len() >= 3)
          & ~p["IngredientList"].str.contains("#NAME", na=False)]
    rep["with_ingredients"] = len(p)
    p = p[p["Main_Category"].isin(["Cleanser", "Treatment", "Moisturizer", "Suncare"])]
    rep["face_skincare"] = len(p)
    p = p.assign(ingredients=p["IngredientList"].map(lambda s: "|".join(split_ingredients(s))))
    p = p.drop_duplicates(subset=["Brand", "ingredients"])  # size/shade variants of one formula
    rep["after_dedup"] = len(p)
    out = pd.DataFrame({
        "brand": p["Brand"].str.strip(),
        "name": p["Product Name"].str.strip(),
        "category": p["Main_Category"],
        "subcategory": p["Subcategory"],
        "key_ingredients": p["Key_Ingredients"],
        "ingredients": p["ingredients"],
        "alcohol_free": p["alcohol_free"],
        "fragrance_free": p["fragrance_free"],
        "url": p["Product URL"],
        # the source packs several image URLs in one cell ("|" or ", " separated; Sociolla CDN URLs
        # themselves contain commas like "w=325,format=auto"), keep the first one
        "image_url": p["Image URLs"].fillna("").str.split(r"\s*[|,]\s*(?=https?://)", regex=True).str[0],
    })
    (DATA / "products").mkdir(exist_ok=True)
    out.to_csv(DATA / "products" / "products.csv", index=False)
    rep["by_category"] = out["category"].value_counts().to_dict()
    return rep


def main():
    used = {n: list(items(n)) for n in ("acne04", "osman", "asmr")}
    flat = [it for its in used.values() for it in its]
    split_of, moved = assign_splits(flat)

    report = {"moved_between_splits": moved, "dropped": Counter()}
    entries = defaultdict(list)
    seen = set()
    for name, its in used.items():
        for it in its:
            if not it.has_label:
                report["dropped"][f"{name}:no_label_file"] += 1
                continue
            with Image.open(it.path) as im:
                size = im.size
            boxes = clean_boxes(it, size)
            report["dropped"][f"{name}:boxes_removed"] += len(it.boxes) - len(boxes)
            if name == "asmr":
                boxes = [b for b in boxes if b[0] != "dark spot"]
            if not boxes:
                report["dropped"][f"{name}:image_without_boxes"] += 1
                continue
            split = split_of[str(it.path)]
            # val/test: one image per original photo. Roboflow augment copies (rotate/blur/
            # saturation) would weight that photo 3x and score on artificial distortions.
            if split != "train":
                key = (name, it.source)
                if key in seen:
                    report["dropped"][f"{name}:{split}_augmented_copy"] += 1
                    continue
                seen.add(key)
            entries[name].append((it, split, boxes))

    report["det_acne04"] = write_yolo("det_acne04", entries["acne04"], ["acne04"])
    report["det_merged"] = write_yolo("det_merged", entries["acne04"] + entries["osman"], ["acne04", "osman"])
    report["types"] = build_types(entries["asmr"])
    report["products"] = build_products()
    report["dropped"] = dict(report["dropped"])
    (DATA / "build_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
