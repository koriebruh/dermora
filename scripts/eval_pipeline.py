"""End-to-end evaluation of the two-stage pipeline: detector boxes -> crop -> type classifier.

Scored on the asmr TEST photos (unseen by both models; ACNE04-test copies + osman-test copies),
against asmr's typed boxes ('dark spot' excluded). Accuracy on ground-truth crops alone
(train_types.py) overstates the pipeline, because real crops come from predicted boxes.

    uv run python scripts/eval_pipeline.py --det results/B_merged_640 --cls results/T_effb0_160 --name E2E_B_T

Saved in results/<name>/:
  metrics.json   detection P/R/F1 vs typed boxes at IoU 0.5 and 0.3; type accuracy, macro-F1,
                 per-class report and confusion matrix on matched boxes
  matches.csv    every GT and predicted box with match, IoU, true and predicted type
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from torchvision import transforms as T
from ultralytics import YOLO

sys.path.insert(0, str(Path(__file__).parent))
from build_datasets import TYPE_MAP, crop  # noqa: E402
from sources import ROOT  # noqa: E402
from train_types import CLASSES, MEAN, STD  # noqa: E402


def iou_matrix(a, b):
    """a: (N,4) b: (M,4) xyxy -> (N,M)"""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = lambda z: (z[:, 2] - z[:, 0]) * (z[:, 3] - z[:, 1])  # noqa: E731
    return inter / (area(a)[:, None] + area(b)[None, :] - inter + 1e-9)


def greedy_match(iou, thr):
    pairs, used_p, used_g = [], set(), set()
    for g, p in sorted(zip(*np.nonzero(iou >= thr)), key=lambda gp: -iou[gp]):
        if g not in used_g and p not in used_p:
            pairs.append((g, p))
            used_g.add(g)
            used_p.add(p)
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--det", required=True, help="results/<detector run> (reads metrics.json)")
    ap.add_argument("--cls", required=True, help="results/<classifier run> (reads metrics.json)")
    ap.add_argument("--name", required=True)
    a = ap.parse_args()

    det_m = json.loads((ROOT / a.det / "metrics.json").read_text())
    cls_m = json.loads((ROOT / a.cls / "metrics.json").read_text())
    det = YOLO(ROOT / det_m["weights"])
    conf_op, imgsz = det_m["val"]["conf_op"], det_m["imgsz"]
    device = "cuda" if torch.cuda.is_available() else "cpu"
    clf = timm.create_model(cls_m["model"], pretrained=False, num_classes=len(CLASSES))
    clf.load_state_dict(torch.load(ROOT / cls_m["weights"], map_location=device, weights_only=True))
    clf.eval().to(device)
    tf = T.Compose([T.Resize((cls_m["imgsz"], cls_m["imgsz"])), T.ToTensor(), T.Normalize(MEAN, STD)])

    # asmr test photos = the photos build_datasets put in data/types/test
    stems = sorted({p.name.split("__")[1] for p in (ROOT / "data" / "types" / "test").glob("*/asmr__*.jpg")})
    root = ROOT / "data" / "raw" / "deeplearning-ensemble-for-automated-acne-detection"
    names = ["blackheads", "dark spot", "nodules", "papules", "pustules", "whiteheads"]
    imgs = {p.stem: p for p in root.glob("*/images/*")}

    out = ROOT / "results" / a.name
    out.mkdir(parents=True, exist_ok=True)
    rows, counts = [], {thr: {"tp": 0, "fp": 0, "fn": 0} for thr in (0.5, 0.3)}
    y_true, y_pred = [], []
    for stem in stems:
        img_path = imgs[stem]
        lbl = img_path.parent.parent / "labels" / f"{stem}.txt"
        im = Image.open(img_path).convert("RGB")
        gt, gt_cls = [], []
        for line in lbl.read_text().splitlines():
            c, cx, cy, w, h = line.split()
            t = TYPE_MAP.get(names[int(c)])
            if t:
                cx, cy, w, h = map(float, (cx, cy, w, h))
                gt.append([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])
                gt_cls.append(t)
        gt = np.array(gt).reshape(-1, 4)
        res = det.predict(str(img_path), imgsz=imgsz, conf=conf_op, iou=0.6, max_det=300, verbose=False)[0]
        pb = res.boxes.xyxyn.cpu().numpy()
        iou = iou_matrix(gt, pb)
        for thr in counts:
            m = greedy_match(iou, thr)
            counts[thr]["tp"] += len(m)
            counts[thr]["fp"] += len(pb) - len(m)
            counts[thr]["fn"] += len(gt) - len(m)
        if len(pb):
            crops = [crop(im, (None, (x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)) for x1, y1, x2, y2 in pb]
            with torch.no_grad():
                probs = clf(torch.stack([tf(c) for c in crops]).to(device)).float().softmax(1).cpu().numpy()
        else:
            probs = np.zeros((0, len(CLASSES)))
        matched = dict(greedy_match(iou, 0.5))
        for g in range(len(gt)):
            p = matched.get(g)
            pred = CLASSES[probs[p].argmax()] if p is not None else ""
            if p is not None:
                y_true.append(CLASSES.index(gt_cls[g]))
                y_pred.append(int(probs[p].argmax()))
            rows.append([stem, "gt", g, *gt[g].round(5), gt_cls[g], p if p is not None else "",
                         round(float(iou[g, p]), 3) if p is not None else "", pred])
        inv = {p: g for g, p in matched.items()}
        for p in range(len(pb)):
            if p not in inv:
                rows.append([stem, "pred_unmatched", p, *pb[p].round(5), "", "", "", CLASSES[probs[p].argmax()]])

    with open(out / "matches.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["image", "kind", "idx", "x1", "y1", "x2", "y2", "true_type", "matched_pred", "iou", "pred_type"])
        w.writerows(rows)

    det_metrics = {}
    for thr, c in counts.items():
        p = c["tp"] / max(1, c["tp"] + c["fp"])
        r = c["tp"] / max(1, c["tp"] + c["fn"])
        det_metrics[f"iou{thr}"] = {**c, "precision": p, "recall": r, "f1": 2 * p * r / max(1e-9, p + r)}
    yt, yp = np.array(y_true), np.array(y_pred)
    metrics = {
        "detector": a.det, "classifier": a.cls, "conf_op": conf_op, "images": len(stems),
        "detection_vs_typed_boxes": det_metrics,
        "type_on_matched_iou0.5": {
            "n": int(len(yt)),
            "accuracy": float(accuracy_score(yt, yp)) if len(yt) else None,
            "macro_f1": float(f1_score(yt, yp, average="macro", labels=range(len(CLASSES)))) if len(yt) else None,
            "per_class": classification_report(yt, yp, labels=range(len(CLASSES)), target_names=CLASSES,
                                               output_dict=True, zero_division=0) if len(yt) else None,
            "confusion": confusion_matrix(yt, yp, labels=range(len(CLASSES))).tolist() if len(yt) else None,
            "classes": CLASSES,
        },
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps({k: v for k, v in metrics.items() if k != "type_on_matched_iou0.5"}, indent=2))
    print({k: metrics["type_on_matched_iou0.5"][k] for k in ("n", "accuracy", "macro_f1")})


if __name__ == "__main__":
    main()
