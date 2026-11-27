"""Tune the counting post-process on VAL from saved predictions (no GPU, no re-inference).

For a detector run, grid-search (containment threshold, count confidence) by quadratic weighted
kappa of the Hayashi severity grade on ACNE04 val, then report the chosen setting on test once.
Writes results/<run>/postprocess.json, which the app (app/vision/pipeline.py) uses.

    uv run python scripts/tune_postprocess.py results/B_merged_640
"""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.vision.geometry import hayashi, suppress_contained  # noqa: E402

CONTAIN = [None, 0.8, 0.7, 0.6, 0.5]
CONF = np.round(np.arange(0.05, 0.61, 0.01), 2)


def load(path):
    d = defaultdict(list)
    for r in csv.DictReader(open(path)):
        d[r["image"]].append([float(r[k]) for k in ("x1", "y1", "x2", "y2", "conf")])
    return {k: np.array(v) for k, v in d.items()}


def counts(preds, keys, t, thr):
    out = []
    for k in keys:
        p = preds.get(k, np.zeros((0, 5)))
        p = p[p[:, 4] >= t]
        out.append(len(suppress_contained(p[:, :4], p[:, 4], thr)))
    return np.array(out)


def main(run_dir):
    run = ROOT / run_dir
    levels = {f"acne04__{r['stem']}.jpg": (int(r["level"]), int(r["lesion_count"]), r["split"])
              for r in csv.DictReader(open(ROOT / "data" / "acne04_yolo" / "levels.csv"))}
    val = load(run / "predictions_val_acne04.csv")
    test = load(run / "predictions_test_acne04.csv")
    vk = sorted(k for k in levels if levels[k][2] == "val")
    tk = sorted(k for k in levels if levels[k][2] == "test")
    yv = np.array([levels[k][0] for k in vk])

    grid = []
    for thr in CONTAIN:
        for t in CONF:
            pred = [hayashi(n) for n in counts(val, vk, t, thr)]
            grid.append((cohen_kappa_score(yv, pred, weights="quadratic"), thr is not None, thr or 0, float(t)))
    best = max(grid)  # highest val QWK; ties -> prefer containment on
    val_qwk, _, thr, t = best
    thr = thr or None

    yt = np.array([levels[k][0] for k in tk])
    nt = counts(test, tk, t, thr)
    ng = np.array([levels[k][1] for k in tk])
    pt = np.array([hayashi(n) for n in nt])
    out = {
        "contain_thr": thr, "count_conf": t, "val_qwk": round(float(val_qwk), 4),
        "test": {"images": len(tk), "accuracy": float(accuracy_score(yt, pt)),
                 "qwk": float(cohen_kappa_score(yt, pt, weights="quadratic")),
                 "count_mae": float(np.abs(nt - ng).mean()),
                 "count_spearman": float(spearmanr(ng, nt).statistic),
                 "confusion": confusion_matrix(yt, pt, labels=[0, 1, 2, 3]).tolist()},
        "note": "Chosen on ACNE04 val by QWK; test reported once. NMS IoU 0.6 inside YOLO.",
    }
    (run / "postprocess.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
