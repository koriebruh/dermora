"""Measure the "not on skin" filter of the vision stage (hair, background, eyes, lips).

Input: data/skin_eval/*.json made by scripts/browser/face_assets.js (same MediaPipe landmarks and
segmentation mask as the web app). Two kinds of photos:
  * ACNE04 test photos with lesion labels  -> how many correctly detected lesions (IoU >= 0.3) the filter keeps
  * clear-skin faces with hair/background  -> detections per photo (all of them are false positives
    or, at best, tiny spots; most acne-free faces should get ~0)
Each photo is run three ways: no filter, landmarks + skin colour (no mask), landmarks + mask (web app).

    uv run python scripts/eval_skin_filter.py     -> results/skin_filter/metrics.json + per_image.csv
"""

import base64
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app.vision.pipeline as P  # noqa: E402

OUT = ROOT / "results" / "skin_filter"
LABELS = ROOT / "data" / "acne04_yolo" / "labels"


def iou(a, b):
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = iw * ih
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-12)


def gt_boxes(image: Path):
    lab = next(LABELS.glob(f"*/{image.stem}.txt"), None)
    if lab is None:
        return None
    return [[c - w / 2, y - h / 2, c + w / 2, y + h / 2] for _, c, y, w, h in (map(float, l.split()) for l in open(lab))]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    keep_on_skin = P._keep_on_skin
    rows = []
    for f in sorted((ROOT / "data" / "skin_eval").glob("*.json")):
        d = json.loads(f.read_text())
        if not d["landmarks"]:
            continue
        image = Path(d["image"])
        seg = np.asarray(Image.open(io.BytesIO(base64.b64decode(d["mask_png_b64"]))).convert("L"))
        gt = gt_boxes(image) if image.stem.startswith("levle") else None
        row = {"image": image.name, "kind": "acne04_labelled" if gt else "clear_skin", "gt": len(gt) if gt else 0}
        for mode in ("none", "colour", "mask"):
            P._keep_on_skin = keep_on_skin if mode != "none" else (lambda img, face, seg, b, c: (b, c, {}))
            v, _ = P.analyze_image(image.read_bytes(), d["landmarks"], seg if mode == "mask" else None)
            row[f"n_{mode}"] = v.total
            row[f"tp_{mode}"] = sum(any(iou(les.box, g) >= 0.3 for g in gt) for les in v.lesions) if gt else 0
            row[f"severity_{mode}"] = v.severity_label
            row[f"ignored_{mode}"] = v.model_info.get("ignored_non_skin", "")
        rows.append(row)
        print(row)
    P._keep_on_skin = keep_on_skin

    summary = {}
    for kind in ("acne04_labelled", "clear_skin"):
        rs = [r for r in rows if r["kind"] == kind]
        summary[kind] = {"images": len(rs), **{
            f"{k}_{m}": sum(r[f"{k}_{m}"] for r in rs) for k in ("n", "tp") for m in ("none", "colour", "mask")}}
        summary[kind]["images_with_detections"] = {m: sum(r[f"n_{m}"] > 0 for r in rs) for m in ("none", "colour", "mask")}
    (OUT / "metrics.json").write_text(json.dumps(summary, indent=2))
    with open(OUT / "per_image.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
