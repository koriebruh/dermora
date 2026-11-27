"""Torch-free inference (onnxruntime + numpy + Pillow) for the models exported by scripts/export_onnx.py.

Reproduces ultralytics YOLO.predict() on a .pt model (rect letterbox to the minimum stride rectangle,
cv2 INTER_LINEAR resize, pad 114, conf filter, NMS, scale_boxes) and the torchvision classifier
transform (PIL bilinear Resize, ToTensor, Normalize). Parity: scripts/check_onnx_parity.py.
"""

import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image

MODELS = Path(__file__).resolve().parents[1] / "models"


def _axis(n_out: int, n_in: int, clamp_f: bool):
    """cv2 INTER_LINEAR source indices and 11-bit fixed-point weights along one axis (no antialias).
    cv2 zeroes the weight at the edges for x only; for y it just clamps the rows."""
    s = ((np.arange(n_out) + 0.5) * (1.0 / (n_out / n_in)) - 0.5).astype(np.float32)
    i0 = np.floor(s).astype(np.int64)
    f = s - i0
    if clamp_f:
        f[i0 < 0], i0[i0 < 0] = 0, 0
        hi = i0 >= n_in - 1
        f[hi], i0[hi] = 0, n_in - 1
    w0, w1 = np.rint((1 - f) * 2048).astype(np.int64), np.rint(f * 2048).astype(np.int64)
    return np.clip(i0, 0, n_in - 1), np.clip(i0 + 1, 0, n_in - 1), w0, w1


def resize_linear(a: np.ndarray, w: int, h: int) -> np.ndarray:
    """Bit-exact cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR) for HxWx3 uint8 (what LetterBox uses)."""
    # Memory stays bounded by the OUTPUT size: only the needed rows/columns are gathered from the uint8 input
    # before widening, so a large upload (up to Image.MAX_IMAGE_PIXELS) is never copied as int64 whole.
    H, W = a.shape[:2]
    if (W, H) == (2 * w, 2 * h):  # cv2 switches exact 2x downscale to INTER_AREA (here W <= 2 * imgsz)
        q = [a[i::2, j::2].astype(np.int32) for i in (0, 1) for j in (0, 1)]
        return ((q[0] + q[1] + q[2] + q[3] + 2) >> 2).astype(np.uint8)
    y0, y1, b0, b1 = _axis(h, H, False)
    x0, x1, a0, a1 = _axis(w, W, True)
    a0, a1 = a0[None, :, None], a1[None, :, None]

    def rows(ys):  # horizontal pass on just the rows the vertical pass reads
        r = a[ys]
        return r[:, x0].astype(np.int64) * a0 + r[:, x1].astype(np.int64) * a1

    b0, b1 = b0[:, None, None], b1[:, None, None]
    out = (((b0 * (rows(y0) >> 4)) >> 16) + ((b1 * (rows(y1) >> 4)) >> 16) + 2) >> 2
    return out.clip(0, 255).astype(np.uint8)


def letterbox(a: np.ndarray, size: int, stride: int):
    """ultralytics LetterBox(size, auto=True, stride): returns padded image, (gain_x, gain_y), (pad_x, pad_y)."""
    h0, w0 = a.shape[:2]
    r = min(size / h0, size / w0)
    nw, nh = max(round(w0 * r), 1), max(round(h0 * r), 1)
    dw, dh = np.mod(size - nw, stride) / 2, np.mod(size - nh, stride) / 2
    top, bottom, left, right = round(dh - 0.1), round(dh + 0.1), round(dw - 0.1), round(dw + 0.1)
    if (w0, h0) != (nw, nh):
        a = resize_linear(a, nw, nh)
    out = np.full((nh + top + bottom, nw + left + right, 3), 114, np.uint8)
    out[top:top + nh, left:left + nw] = a
    return out, (nw / w0, nh / h0), (left, top)


def nms(boxes: np.ndarray, scores: np.ndarray, iou: float) -> np.ndarray:
    """Greedy NMS like torchvision.ops.nms: keep indices, highest score first; drops IoU > iou."""
    order = np.argsort(-scores, kind="stable")
    area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    keep = []
    while len(order):
        i, rest = order[0], order[1:]
        keep.append(i)
        xx1 = np.maximum(boxes[i, 0], boxes[rest, 0])
        yy1 = np.maximum(boxes[i, 1], boxes[rest, 1])
        xx2 = np.minimum(boxes[i, 2], boxes[rest, 2])
        yy2 = np.minimum(boxes[i, 3], boxes[rest, 3])
        inter = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        order = rest[inter / (area[i] + area[rest] - inter) <= iou]
    return np.array(keep, dtype=np.int64)


class Models:
    def __init__(self, root: Path = MODELS):
        self.meta = json.loads((root / "models.json").read_text())
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        mk = lambda f: ort.InferenceSession(str(root / f), opts, providers=["CPUExecutionProvider"])  # noqa: E731
        self.det = mk(self.meta["detector"]["file"])
        self.clf = mk(self.meta["classifier"]["file"])

    def detect(self, img: Image.Image) -> tuple[np.ndarray, np.ndarray]:
        """Normalized xyxy boxes (N, 4) and confidences (N,), like Results.boxes.xyxyn / .conf."""
        d = self.meta["detector"]
        a = np.asarray(img.convert("RGB"))
        h0, w0 = a.shape[:2]
        x, (gx, gy), (px, py) = letterbox(a, d["imgsz"], d["stride"])
        x = (x.transpose(2, 0, 1)[None].astype(np.float32) / 255.0)
        p = self.det.run(None, {self.det.get_inputs()[0].name: x})[0][0].T  # (anchors, 4 + nc)
        conf = p[:, 4:].max(1)
        p, conf = p[conf > d["conf"]], conf[conf > d["conf"]]
        if not len(p):
            return np.zeros((0, 4), np.float32), np.zeros(0, np.float32)
        cx, cy, w, h = p[:, 0], p[:, 1], p[:, 2] / 2, p[:, 3] / 2
        boxes = np.stack([cx - w, cy - h, cx + w, cy + h], 1)
        if len(boxes) > 30000:  # ultralytics max_nms
            top = np.argsort(-conf, kind="stable")[:30000]
            boxes, conf = boxes[top], conf[top]
        # single-class model: class-aware and agnostic NMS are the same
        keep = nms(boxes, conf, d["iou"])[:d["max_det"]]
        boxes, conf = boxes[keep], conf[keep]
        boxes = (boxes - [px, py, px, py]) / [gx, gy, gx, gy]
        boxes[:, [0, 2]] = boxes[:, [0, 2]].clip(0, w0) / w0
        boxes[:, [1, 3]] = boxes[:, [1, 3]].clip(0, h0) / h0
        return boxes.astype(np.float32), conf.astype(np.float32)

    def classify(self, crops: list[Image.Image]) -> np.ndarray:
        """Softmax probabilities (N, n_classes) for square PIL crops."""
        c = self.meta["classifier"]
        s = c["imgsz"]
        x = np.stack([np.asarray(im.convert("RGB").resize((s, s), Image.BILINEAR), np.float32) / 255.0
                      for im in crops])
        x = ((x - np.float32(c["mean"])) / np.float32(c["std"])).transpose(0, 3, 1, 2).astype(np.float32)
        z = self.clf.run(None, {self.clf.get_inputs()[0].name: x})[0]
        z = np.exp(z - z.max(1, keepdims=True))
        return z / z.sum(1, keepdims=True)
