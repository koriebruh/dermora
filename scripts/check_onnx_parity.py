"""Parity: old torch/ultralytics inference vs the ONNX runtime in app/vision (needs the "train" group).

Per image: raw detector boxes (count, IoU of matched boxes, conf), classifier probs on the same crops,
and the full analyze_image() result (lesion count, severity) with fixture landmarks when available.
Images: app/static/img samples + a sample of data/det_acne04 test images (read in place, nothing copied).

    uv run python scripts/check_onnx_parity.py [n_test_images=26]
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.vision import pipeline  # noqa: E402
from app.vision.geometry import crop  # noqa: E402
from app.vision.onnx_infer import Models  # noqa: E402


class TorchModels:
    """The pre-ONNX inference (pipeline.py before the switch), same interface as onnx_infer.Models."""

    def __init__(self, meta):
        import timm
        import torch
        from torchvision import transforms as T
        from ultralytics import YOLO

        cfg = json.loads((ROOT / "app/vision/config.json").read_text())
        det_m = json.loads((ROOT / cfg["detector_run"] / "metrics.json").read_text())
        cls_m = json.loads((ROOT / cfg["classifier_run"] / "metrics.json").read_text())
        self.torch, self.meta = torch, meta
        self.det = YOLO(ROOT / det_m["weights"])
        self.clf = timm.create_model(cls_m["model"], pretrained=False, num_classes=len(pipeline.CLASSES))
        self.clf.load_state_dict(torch.load(ROOT / cls_m["weights"], map_location="cpu", weights_only=True))
        self.clf.eval()
        self.tf = T.Compose([T.Resize((cls_m["imgsz"], cls_m["imgsz"])), T.ToTensor(),
                             T.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))])

    def detect(self, img):
        d = self.meta["detector"]
        res = self.det.predict(img, imgsz=d["imgsz"], conf=d["conf"], iou=0.6, max_det=300, verbose=False,
                               device="cpu")[0]
        return res.boxes.xyxyn.cpu().numpy(), res.boxes.conf.cpu().numpy()

    def classify(self, crops):
        with self.torch.no_grad():
            return self.clf(self.torch.stack([self.tf(c) for c in crops])).float().softmax(1).numpy()


def iou(a, b):
    x1, y1 = np.maximum(a[:, None, 0], b[None, :, 0]), np.maximum(a[:, None, 1], b[None, :, 1])
    x2, y2 = np.minimum(a[:, None, 2], b[None, :, 2]), np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = lambda z: (z[:, 2] - z[:, 0]) * (z[:, 3] - z[:, 1])  # noqa: E731
    return inter / (area(a)[:, None] + area(b)[None, :] - inter)


def images(n_test):
    fixtures = {json.loads(p.read_text())["image"]: json.loads(p.read_text())["landmarks"]
                for p in (ROOT / "tests/fixtures").glob("*.json")}
    out = [(ROOT / "app/static/img" / f, None) for f in ("wajah-ai-1.jpg", "foto-baik.webp", "foto-buruk.webp")]
    test = sorted((ROOT / "data/det_acne04/images/test").glob("*.jpg"))
    with_lm = [p for p in test if p.name.split("__")[-1] in fixtures]
    rest = [p for p in test if p not in with_lm]
    pick = with_lm + rest[::max(1, len(rest) // max(1, n_test - len(with_lm)))][:max(0, n_test - len(with_lm))]
    return out + [(p, fixtures.get(p.name.split("__")[-1])) for p in pick]


def main():
    n_test = int(sys.argv[1]) if len(sys.argv) > 1 else 26
    new = Models()
    old = TorchModels(new.meta)
    rows, t_new, t_old = [], [], []
    for path, lm in images(n_test):
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        t = time.perf_counter(); bo, co = old.detect(img); t_old.append(time.perf_counter() - t)
        t = time.perf_counter(); bn, cn = new.detect(img); t_new.append(time.perf_counter() - t)
        m = iou(bo, bn) if len(bo) and len(bn) else np.zeros((len(bo), len(bn)))
        best = m.max(1) if m.shape[1] else np.zeros(len(bo))
        j = m.argmax(1) if m.shape[1] else np.zeros(len(bo), int)
        conf_diff = float(np.abs(co - cn[j]).max()) if len(bo) and len(bn) else 0.0
        crops = [crop(img, (None, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1])) for b in bo[:64]]
        prob_diff = float(np.abs(old.classify(crops) - new.classify(crops)).max()) if crops else 0.0
        data = path.read_bytes()
        pipeline._models.cache_clear()
        pipeline._models()["net"] = old
        vo, _ = pipeline.analyze_image(data, lm)
        pipeline._models()["net"] = new
        vn, _ = pipeline.analyze_image(data, lm)
        rows.append(dict(img=path.name, lm=lm is not None, n_old=len(bo), n_new=len(bn),
                         matched95=int((best >= 0.95).sum()), min_iou=float(best.min()) if len(best) else 1.0,
                         conf_diff=conf_diff, prob_diff=prob_diff,
                         total=(vo.total, vn.total), sev=(vo.severity_label, vn.severity_label)))
        r = rows[-1]
        print(f'{r["img"][:34]:34} lm={int(r["lm"])} boxes {r["n_old"]:3}/{r["n_new"]:3} '
              f'iou>=.95 {r["matched95"]:3} min_iou {r["min_iou"]:.3f} dconf {r["conf_diff"]:.4f} '
              f'dprob {r["prob_diff"]:.4f} total {r["total"]} sev {r["sev"][0]}/{r["sev"][1]}')
    ok = dict(
        box_count=sum(r["n_old"] == r["n_new"] for r in rows),
        all_matched_95=sum(r["matched95"] == r["n_old"] == r["n_new"] for r in rows),
        prob_le_002=sum(r["prob_diff"] <= 0.02 for r in rows),
        lesion_total=sum(r["total"][0] == r["total"][1] for r in rows),
        severity=sum(r["sev"][0] == r["sev"][1] for r in rows),
    )
    print(f"\nimages {len(rows)}: " + ", ".join(f"{k} {v}/{len(rows)}" for k, v in ok.items()))
    print(f"max prob diff {max(r['prob_diff'] for r in rows):.4f}, max conf diff {max(r['conf_diff'] for r in rows):.4f}, "
          f"min matched IoU {min(r['min_iou'] for r in rows):.4f}")
    print(f"detector CPU ms/image (median): torch {1000 * np.median(t_old):.0f}, onnx {1000 * np.median(t_new):.0f}")
    sys.exit(0 if ok["severity"] == len(rows) and ok["prob_le_002"] == len(rows) else 1)


if __name__ == "__main__":
    main()
