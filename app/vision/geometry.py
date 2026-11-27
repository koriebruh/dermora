"""Pure geometry helpers shared by training scripts and the app (no model imports).

crop() MUST be the same function used to build the classifier's training crops
(scripts/build_datasets.py imports it from here), otherwise inference crops differ from training.
"""

import numpy as np
from PIL import Image

# MediaPipe FaceMesh / FaceLandmarker landmark indices
L_EYE_OUT, R_EYE_OUT = 33, 263          # image-left eye outer corner, image-right eye outer corner
EYE_INNER = [133, 362]
BROWS = [70, 63, 105, 66, 107, 336, 296, 334, 293, 300]
NOSE_TIP, NOSE_BOTTOM = 1, 2
ALAR_L, ALAR_R = 129, 358               # nose wings
LOWER_LIP = 17
MOUTH_L, MOUTH_R = 61, 291
FOREHEAD_STRETCH = 1.7
HULL_GROW = 1.12
OUTER_GROW = 1.1        # lesions up to this much beyond the face oval (jawline, temples) still count
# Non-skin parts inside the face (contours of the MediaPipe mesh), grown around their centroid so
# lashes and the lip line are covered. Boxes centred here are not lesions. Brows are left to the
# skin-colour check: their thin hull would also swallow real lesions at the brow ends.
NON_SKIN = [  # (name, contour landmark indices, grow)
    ("mata", [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246], 1.35),
    ("mata", [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466], 1.35),
    ("bibir", [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185], 1.1),
]
SKIN_REF = [50, 280, 205, 425]     # cheeks (bangs often cover the forehead): where the skin colour is sampled


def crop(img: Image.Image, box, pad=1.5, min_px=32) -> Image.Image:
    """Square crop around a normalized (_, cx, cy, w, h) box, `pad` x the box's longer side."""
    W, H = img.size
    _, cx, cy, w, h = box
    side = max(max(w * W, h * H) * pad, min_px)
    x1, y1 = cx * W - side / 2, cy * H - side / 2
    return img.crop((int(x1), int(y1), int(x1 + side), int(y1 + side)))


def hayashi(n: int) -> int:
    """Hayashi et al. 2008 grade from a half-face lesion count: 0-5 mild, 6-20 moderate, 21-50 severe, >50 very severe."""
    return 0 if n <= 5 else 1 if n <= 20 else 2 if n <= 50 else 3


def convex_hull(pts: np.ndarray) -> np.ndarray:
    """Andrew's monotone chain; returns hull vertices in order."""
    p = sorted(map(tuple, pts))

    def half(seq):
        h = []
        for q in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h

    lower, upper = half(p), half(reversed(p))
    return np.array(lower[:-1] + upper[:-1])


def _inside(poly: np.ndarray, p: np.ndarray) -> bool:
    x, y = p
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


class FaceFrame:
    """Face-aligned coordinates from 468/478 normalized landmarks (x, y in 0..1 of the image).

    Points are de-rotated by the eye line (head roll), and expressed relative to the nose,
    so zone rules work for tilted heads. Pixel aspect ratio is respected via image size.
    """

    def __init__(self, landmarks, image_w: int, image_h: int):
        lm = np.asarray(landmarks, dtype=float)[:, :2] * [image_w, image_h]
        self.size = np.array([image_w, image_h], dtype=float)
        a, b = lm[L_EYE_OUT], lm[R_EYE_OUT]
        ang = np.arctan2(b[1] - a[1], b[0] - a[0])
        self.R = np.array([[np.cos(-ang), -np.sin(-ang)], [np.sin(-ang), np.cos(-ang)]])
        self.origin = lm[NOSE_TIP]
        self.lm = self._t(lm)
        self.brow_y = self.lm[BROWS, 1].mean()
        # Face region = convex hull of all mesh points (on side views the nose sticks out of the
        # outline). The mesh's top (landmark 10) sits mid-forehead, not at the hairline: points
        # above the brows are stretched upward so the whole forehead counts as face.
        pts = self.lm.copy()
        above = pts[:, 1] < self.brow_y
        pts[above, 1] = self.brow_y + (pts[above, 1] - self.brow_y) * FOREHEAD_STRETCH
        hull = convex_hull(pts)
        # MediaPipe's mesh stops short of the hairline, jaw edge and the cheek near the ear;
        # grow the hull a little around its centroid so lesions there still get a zone.
        c = hull.mean(0)
        self.oval = c + (hull - c) * HULL_GROW
        self.outer = c + (hull - c) * HULL_GROW * OUTER_GROW
        self.eye_y = self.lm[[L_EYE_OUT, R_EYE_OUT] + EYE_INNER, 1].mean()
        self.nose_bottom_y = self.lm[NOSE_BOTTOM, 1]
        self.nose_half_w = abs(self.lm[ALAR_R, 0] - self.lm[ALAR_L, 0]) / 2 * 1.25
        self.mouth_half_w = abs(self.lm[MOUTH_R, 0] - self.lm[MOUTH_L, 0]) / 2 * 1.15
        self.lip_y = self.lm[LOWER_LIP, 1]
        self.non_skin = []
        for name, idx, grow in NON_SKIN:
            poly = convex_hull(self.lm[idx])
            self.non_skin.append((name, poly.mean(0) + (poly - poly.mean(0)) * grow))
        self.face_w = np.ptp(self.lm[:, 0])
        self._lm_px = lm

    def _t(self, pts):
        return (np.asarray(pts, dtype=float) - self.origin) @ self.R.T

    def zone(self, x_norm: float, y_norm: float) -> str:
        """Zone of a normalized image point. 'left'/'right' are the SUBJECT's sides (image right = subject left)."""
        x, y = self._t([[x_norm * self.size[0], y_norm * self.size[1]]])[0]
        if not _inside(self.oval, np.array([x, y])):
            return "other"
        if y < self.brow_y or (abs(x) <= self.nose_half_w and y < self.eye_y):
            return "forehead"  # includes the glabella between the brows (T-zone)
        if abs(x) <= self.nose_half_w and y <= self.nose_bottom_y:
            return "nose"
        if y > self.lip_y or (y > self.nose_bottom_y and abs(x) <= self.mouth_half_w):
            return "chin"
        return "left_cheek" if x > 0 else "right_cheek"

    def excluded(self, x_norm: float, y_norm: float) -> str | None:
        """Why a point cannot be a lesion ("di luar wajah", "mata", "bibir"), or None if it may be face skin."""
        p = self._t([[x_norm * self.size[0], y_norm * self.size[1]]])[0]
        if not _inside(self.outer, p):
            return "di luar wajah"
        return next((name for name, poly in self.non_skin if _inside(poly, p)), None)

    def skin_reference(self, img: Image.Image) -> np.ndarray:
        """Median YCbCr of small patches on the cheeks (the user's own skin colour)."""
        r = max(2, int(self.face_w * 0.03))
        a = np.asarray(img.convert("YCbCr"), dtype=np.float32)
        patches = [a[max(0, int(y) - r):int(y) + r, max(0, int(x) - r):int(x) + r].reshape(-1, 3)
                   for x, y in self._lm_px[SKIN_REF]]
        return np.median(np.concatenate(patches), 0)

    def side(self, x_norm: float, y_norm: float) -> str:
        x, _ = self._t([[x_norm * self.size[0], y_norm * self.size[1]]])[0]
        return "left" if x > 0 else "right"

    def bbox(self, margin=0.12):
        """Face bounding box in normalized image coords (from the face hull, axis-aligned), with margin."""
        inv = self.oval @ self.R + self.origin
        x1, y1 = inv.min(0)
        x2, y2 = inv.max(0)
        mw, mh = (x2 - x1) * margin, (y2 - y1) * margin
        x1, y1, x2, y2 = x1 - mw, y1 - mh * 1.5, x2 + mw, y2 + mh  # extra room above for the forehead
        W, H = self.size
        return max(0, x1 / W), max(0, y1 / H), min(1, x2 / W), min(1, y2 / H)


def non_skin_fraction(img: Image.Image, box, ref: np.ndarray, pad: float = 2.0) -> float:
    """Share of pixels around a normalized x1,y1,x2,y2 box that do not look like the reference skin.

    The box is grown `pad` x so a dark blackhead (small, inside the box) is mostly surrounded by skin,
    while a box on hair, brows or background is mostly non-skin. Non-skin = much darker than the skin
    (hair, brows, nostrils) or clearly less red (hair, background); redder than the skin counts as
    skin, because inflamed lesions are red.
    ponytail: fixed colour heuristic, not a segmentation model; use a face-parsing model if it misfires.
    """
    W, H = img.size
    x1, y1, x2, y2 = box
    cx, cy, w, h = (x1 + x2) / 2 * W, (y1 + y2) / 2 * H, (x2 - x1) * W * pad, (y2 - y1) * H * pad
    a = np.asarray(img.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2) + 1, int(cy + h / 2) + 1))
                   .convert("YCbCr"), dtype=np.float32).reshape(-1, 3)
    if not len(a):
        return 1.0
    bad = (a[:, 0] < ref[0] * 0.55) | (a[:, 2] < ref[2] - 12)
    return float(bad.mean())


def suppress_contained(boxes: np.ndarray, confs: np.ndarray, thr: float | None = 0.7) -> np.ndarray:
    """Indices of boxes to keep after removing boxes mostly inside a higher-confidence box.

    Standard NMS (IoU) keeps a small box nested in a big one (low IoU), which double-counts a
    lesion. Here a box is dropped when intersection / area(smaller box) > thr.
    """
    if thr is None or len(boxes) == 0:
        return np.arange(len(boxes))
    order = np.argsort(-np.asarray(confs))
    b = np.asarray(boxes, dtype=float)
    area = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    keep = []
    for i in order:
        ok = True
        for j in keep:
            iw = max(0.0, min(b[i, 2], b[j, 2]) - max(b[i, 0], b[j, 0]))
            ih = max(0.0, min(b[i, 3], b[j, 3]) - max(b[i, 1], b[j, 1]))
            if iw * ih / max(1e-12, min(area[i], area[j])) > thr:
                ok = False
                break
        if ok:
            keep.append(i)
    return np.array(sorted(keep), dtype=int)
