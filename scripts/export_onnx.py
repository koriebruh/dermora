"""Export the runs in app/vision/config.json to ONNX for the torch-free web runtime.

Writes app/models/detector.onnx, classifier.onnx and models.json (sizes, classes, normalisation,
thresholds), so app/vision needs no results/ or runs/ files. The .onnx files are gitignored:
the weights are trained on ACNE04 (academic use only).

    uv run python scripts/export_onnx.py
"""

import json
import shutil
import sys
from pathlib import Path

import timm
import torch
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.vision.pipeline import CLASSES  # noqa: E402

OUT = ROOT / "app" / "models"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ROOT / "app/vision/config.json").read_text())
    det_run, cls_run = ROOT / cfg["detector_run"], ROOT / cfg["classifier_run"]
    det_m = json.loads((det_run / "metrics.json").read_text())
    cls_m = json.loads((cls_run / "metrics.json").read_text())
    pp = (json.loads((det_run / "postprocess.json").read_text()) if (det_run / "postprocess.json").exists()
          else {"count_conf": det_m["severity_test_acne04"]["count_conf_threshold(val)"], "contain_thr": None})

    # dynamic H/W: YOLO.predict() on a .pt letterboxes to the minimum stride-32 rectangle (rect=True),
    # not a 640x640 square; a fixed 640x640 input changed the box count on 10 of the 29 parity images
    yolo = YOLO(ROOT / det_m["weights"])
    f = yolo.export(format="onnx", imgsz=det_m["imgsz"], simplify=True, opset=17, dynamic=True, nms=False,
                    batch=1, device="cpu")
    shutil.move(f, OUT / "detector.onnx")

    clf = timm.create_model(cls_m["model"], pretrained=False, num_classes=len(CLASSES))
    clf.load_state_dict(torch.load(ROOT / cls_m["weights"], map_location="cpu", weights_only=True))
    clf.eval()
    s = cls_m["imgsz"]
    torch.onnx.export(clf, torch.zeros(1, 3, s, s), OUT / "classifier.onnx", opset_version=17, dynamo=False,
                      input_names=["images"], output_names=["logits"],
                      dynamic_axes={"images": {0: "n"}, "logits": {0: "n"}})

    (OUT / "models.json").write_text(json.dumps({
        "detector": {"file": "detector.onnx", "run": cfg["detector_run"], "model": det_m["model"],
                     "imgsz": det_m["imgsz"], "stride": int(yolo.model.stride.max()),
                     "conf": float(pp["count_conf"]), "iou": 0.6, "max_det": 300, "contain": pp["contain_thr"]},
        "classifier": {"file": "classifier.onnx", "run": cfg["classifier_run"], "model": cls_m["model"],
                       "imgsz": s, "classes": CLASSES,
                       "mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]},
    }, indent=2) + "\n")
    for p in sorted(OUT.iterdir()):
        print(f"{p.relative_to(ROOT)}  {p.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
