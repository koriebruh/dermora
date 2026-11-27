"""Train + evaluate the acne lesion detector (YOLO, 1 class), saving every metric to results/<name>/.

    uv run python scripts/train_detect.py --name A_acne04_640 --data det_acne04 --imgsz 640
    uv run python scripts/train_detect.py --name B_merged_640 --data det_merged --imgsz 640
    uv run python scripts/train_detect.py --name smoke --data det_merged --epochs 1 --fraction 0.05

Both models are tested on the SAME image lists (data/det_merged/test_acne04.txt, test_osman.txt).

Saved in results/<name>/ (tracked in git, weights are not):
  metrics.json            everything below in one file
  val/ test_acne04/ test_osman/   Ultralytics plots: PR, F1, P, R curves, confusion matrix, samples
  curves_<split>.csv      confidence, precision, recall, F1 (re-plot without re-running)
  predictions_<split>.csv every predicted box at conf >= 0.001 (recompute any metric later)
  severity_confusion.csv  ACNE04 severity (Hayashi grade from lesion count) on test
  train_results.csv, args.yaml, build_report.json, env.json

Metrics:
  detection: mAP50, mAP50-95, P/R/F1 at the operating confidence (picked on val by max F1).
    ROC-AUC does not apply: every test image contains acne, so there are no negative images.
  severity (ACNE04 only): lesions counted at conf >= t, grade by Hayashi
    (0-5 mild, 6-20 moderate, 21-50 severe, >50 very severe; matches ACNE04 labels 100% on
    ground-truth counts). t is tuned on val by quadratic weighted kappa, never on test.
"""

import argparse
import csv
import json
import platform
import shutil
from pathlib import Path

import numpy as np
import torch
import ultralytics
from scipy.stats import spearmanr
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix, mean_absolute_error
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SEED = 0
TEST_LISTS = {"test_acne04": DATA / "det_merged" / "test_acne04.txt",
              "test_osman": DATA / "det_merged" / "test_osman.txt"}

# Augmentation is online (Ultralytics), no offline copies. Tuned for small red lesions:
HYP = dict(
    hsv_h=0.005,   # hue shift barely: redness is the lesion cue
    hsv_s=0.4, hsv_v=0.3,
    degrees=0.0, translate=0.1,
    scale=0.3,     # default 0.5 + mosaic would shrink the smallest lesions (~12 px at 640) to ~6 px
    fliplr=0.5, flipud=0.0,  # faces are upright
    mosaic=1.0, close_mosaic=15, mixup=0.0,
)


def hayashi(n):
    return 0 if n <= 5 else 1 if n <= 20 else 2 if n <= 50 else 3


def list_yaml(out_dir, list_file):
    y = out_dir / f"_{list_file.stem}.yaml"
    y.write_text(f"path: {DATA}\ntrain: {list_file}\nval: {list_file}\nnc: 1\nnames: ['acne']\n")
    return y


def evaluate(model, data_yaml, out_dir, tag, imgsz, conf_op=None):
    m = model.val(data=str(data_yaml), split="val", imgsz=imgsz, batch=8, conf=0.001, iou=0.6,
                  plots=True, project=str(out_dir), name=tag, exist_ok=True, verbose=False)
    b = m.box
    px, f1, p, r = np.asarray(b.px), np.asarray(b.f1_curve)[0], np.asarray(b.p_curve)[0], np.asarray(b.r_curve)[0]
    with open(out_dir / f"curves_{tag}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["confidence", "precision", "recall", "f1"])
        w.writerows(zip(px.round(4), p.round(4), r.round(4), f1.round(4)))
    if conf_op is None:
        conf_op = float(px[f1.argmax()])
    k = int(np.abs(px - conf_op).argmin())
    return {
        "images": int(np.asarray(m.nt_per_image).sum()), "boxes": int(np.asarray(m.nt_per_class).sum()), "mAP50": float(b.map50), "mAP50_95": float(b.map),
        "conf_op": round(conf_op, 4), "precision": float(p[k]), "recall": float(r[k]), "f1": float(f1[k]),
        "f1_max": float(f1.max()), "speed_ms": m.speed,
    }


def predict_all(model, images, out_csv, imgsz):
    counts = {}
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["image", "x1", "y1", "x2", "y2", "conf"])  # normalized xyxy
        for i in range(0, len(images), 16):
            for res in model.predict(images[i:i + 16], imgsz=imgsz, conf=0.001, iou=0.6, max_det=300,
                                     verbose=False):
                name = Path(res.path).name
                xyxy, conf = res.boxes.xyxyn.cpu().numpy(), res.boxes.conf.cpu().numpy()
                counts[name] = conf
                for bx, c in zip(xyxy, conf):
                    w.writerow([name, *bx.round(5), round(float(c), 5)])
    return counts


def severity(val_counts, test_counts):
    levels = {}
    for r in csv.DictReader(open(DATA / "acne04_yolo" / "levels.csv")):
        levels[f"acne04__{r['stem']}.jpg"] = (int(r["level"]), int(r["lesion_count"]))

    def grades(counts, t):
        keys = [k for k in counts if k in levels]
        n_pred = np.array([(counts[k] >= t).sum() for k in keys])
        y = np.array([levels[k][0] for k in keys])
        n_gt = np.array([levels[k][1] for k in keys])
        return y, np.array([hayashi(n) for n in n_pred]), n_pred, n_gt

    grid = np.round(np.arange(0.05, 0.91, 0.01), 2)
    scores = [cohen_kappa_score(*grades(val_counts, t)[:2], weights="quadratic") for t in grid]
    t = float(grid[int(np.argmax(scores))])
    y, yp, n_pred, n_gt = grades(test_counts, t)
    cm = confusion_matrix(y, yp, labels=[0, 1, 2, 3])
    return t, {
        "count_conf_threshold(val)": t, "val_qwk": float(max(scores)), "test_images": int(len(y)),
        "accuracy": float(accuracy_score(y, yp)), "qwk": float(cohen_kappa_score(y, yp, weights="quadratic")),
        "count_mae": float(mean_absolute_error(n_gt, n_pred)),
        "count_spearman": float(spearmanr(n_gt, n_pred).statistic),
        "per_level_accuracy": {str(i): float(cm[i, i] / cm[i].sum()) for i in range(4) if cm[i].sum()},
    }, cm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--data", required=True, choices=["det_acne04", "det_merged"])
    ap.add_argument("--model", default="yolo11s.pt")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--epochs", type=int, default=150)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--fraction", type=float, default=1.0)
    ap.add_argument("--cache", default="ram", help="ram | disk | none (ram needs ~2 GB at 640, ~5 GB at 1024)")
    a = ap.parse_args()

    out = ROOT / "results" / a.name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    data_yaml = DATA / a.data / "data.yaml"

    model = YOLO(a.model)
    model.train(data=str(data_yaml), imgsz=a.imgsz, epochs=a.epochs, batch=a.batch, fraction=a.fraction,
                patience=40, seed=SEED, deterministic=True, cache=False if a.cache == "none" else a.cache, workers=8, amp=True,
                project=str(ROOT / "runs" / "detect"), name=a.name, exist_ok=True, plots=True, **HYP)
    run = Path(model.trainer.save_dir)
    best = YOLO(run / "weights" / "best.pt")

    metrics = {"name": a.name, "data": a.data, "model": a.model, "imgsz": a.imgsz, "epochs_run": None,
               "weights": str((run / "weights" / "best.pt").relative_to(ROOT))}
    metrics["val"] = evaluate(best, data_yaml, out, "val", a.imgsz)
    conf_op = metrics["val"]["conf_op"]
    for tag, lst in TEST_LISTS.items():
        metrics[tag] = evaluate(best, list_yaml(out, lst), out, tag, a.imgsz, conf_op)

    val_imgs = sorted(str(p) for p in (DATA / a.data / "images" / "val").glob("acne04__*"))
    val_counts = predict_all(best, val_imgs, out / "predictions_val_acne04.csv", a.imgsz)
    test_counts = {}
    for tag, lst in TEST_LISTS.items():
        imgs = lst.read_text().split()
        test_counts.update(predict_all(best, imgs, out / f"predictions_{tag}.csv", a.imgsz))
    _, metrics["severity_test_acne04"], cm = severity(val_counts, test_counts)
    with open(out / "severity_confusion.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["true\\pred", "mild", "moderate", "severe", "very_severe"])
        for name, row in zip(["mild", "moderate", "severe", "very_severe"], cm):
            w.writerow([name, *row])

    for f in ("results.csv", "args.yaml", "results.png"):
        if (run / f).exists():
            shutil.copy(run / f, out / ("train_" + f if f != "args.yaml" else f))
    rows = list(csv.DictReader(open(run / "results.csv")))
    metrics["epochs_run"] = len(rows)
    shutil.copy(DATA / "build_report.json", out / "build_report.json")
    (out / "env.json").write_text(json.dumps({
        "seed": SEED, "ultralytics": ultralytics.__version__, "torch": torch.__version__,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "python": platform.python_version(), "hyp": HYP, "batch": a.batch, "fraction": a.fraction, "cache": a.cache,
    }, indent=2))
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
