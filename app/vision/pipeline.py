"""Vision stage: image (+ optional browser face landmarks) -> VisionResult + annotated image.

Steps
1. Decode, check quality (brightness, sharpness, face resolution).
2. If landmarks are given: crop the face (+margin) so lesions get more pixels, like the
   face-filling ACNE04 training photos.
3. YOLO detector (1 class) -> lesion boxes, kept at the count threshold tuned on val for severity.
   Boxes that are not on skin are dropped: with landmarks, boxes outside the face outline or on the
   eyes or lips; with the browser's segmentation mask (MediaPipe selfie_multiclass: background, hair,
   body skin, face skin, clothes, others), boxes mostly not on skin (hair, background). Without a
   mask, a skin-colour check against the user's cheeks is the fallback for hair.
4. Each box -> square crop (same crop() as training) -> EfficientNet-B0 type classifier.
5. Zone per lesion from landmarks (forehead / nose / cheeks / chin).
6. Severity: Hayashi grade on the HALF-face count (grading is defined per half face and the
   ACNE04 training photos mostly show one side); with landmarks we take the busier half,
   without landmarks we use the total, as in ACNE04.
7. Annotated JPEG (data URL) with numbered boxes colored by type.

Models: ONNX files in app/models/ exported by scripts/export_onnx.py from the runs named in
app/vision/config.json; run on onnxruntime (CPU), load lazily once.
"""

import base64
import io
import threading
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from app import i18n
from app.schemas import Lesion, VisionResult
from app.vision.geometry import FaceFrame, crop, hayashi, non_skin_fraction, suppress_contained

CLASSES = ["blackhead", "whitehead", "papule", "pustule", "nodule"]  # must match scripts/train_types.py
TYPE_COLORS = {"blackhead": "#475569", "whitehead": "#0ea5e9", "papule": "#f97316",  # = app/static/js/result.js
               "pustule": "#eab308", "nodule": "#dc2626"}
SEVERITY_LABELS = ["ringan", "sedang", "parah", "sangat_parah"]
# Colour fallback (no mask): drop a box when more than this share of the pixels around it is not
# skin-coloured. 0.6 lost no labelled lesion on the ACNE04 fixtures (scripts/eval_skin_filter.py).
NON_SKIN_MAX = 0.6
SEG_SKIN = (2, 3)            # body skin, face skin
SEG_NAMES = {0: "latar", 1: "rambut", 4: "pakaian", 5: "aksesori"}
SEG_SKIN_MIN = 0.7           # with a mask: keep a box when >= 70% of it is skin (labelled lesions: >= 96%)
_lock = threading.Lock()


@lru_cache(maxsize=1)
def _models():
    """ONNX models + post-process settings exported by scripts/export_onnx.py into app/models/."""
    from app.vision.onnx_infer import Models

    net = Models()
    d, c = net.meta["detector"], net.meta["classifier"]
    assert c["classes"] == CLASSES, "app/models was exported with different classes"
    return {
        "net": net, "conf": d["conf"], "contain": d["contain"],
        "info": {"detector": f'{d["run"]} ({d["model"]}, imgsz {d["imgsz"]})',
                 "classifier": f'{c["run"]} ({c["model"]})',
                 "device": "cpu (onnxruntime)"},
    }


# Quality warnings per language (app.i18n.current()); "id" is the original wording, unchanged.
WARN = {
    "id": {"dark": "Foto terlalu gelap, hasil deteksi bisa kurang akurat.",
           "bright": "Foto terlalu terang/silau, hasil deteksi bisa kurang akurat.",
           "blur": "Foto tampak buram, jerawat kecil bisa tidak terdeteksi.",
           "small": "Resolusi wajah rendah, dekatkan kamera untuk hasil lebih baik.",
           "no_face": "Wajah tidak terdeteksi: zona wajah tidak bisa ditentukan dan seluruh foto dianalisis."},
    # "no_face" must start with "Face not detected" (app.expert.engine.NO_FACE_PREFIXES)
    "en": {"dark": "The photo is too dark; detection may be less accurate.",
           "bright": "The photo is too bright/glaring; detection may be less accurate.",
           "blur": "The photo looks blurry; small spots may be missed.",
           "small": "Low face resolution; move the camera closer for better results.",
           "no_face": "Face not detected: facial zones cannot be determined, so the whole photo was analysed."},
}


def _warn(key: str) -> str:
    return WARN["en" if i18n.current() == "en" else "id"][key]


INFO_EN = {"setengah wajah terpadat": "busiest half of the face", "seluruh foto": "whole photo",
           "segmentasi MediaPipe": "MediaPipe segmentation", "warna kulit": "skin colour", "tidak ada": "none"}


def _info(value: str) -> str:
    """model_info text value; English only in English mode (e2e and scenarios read the Indonesian values)."""
    return INFO_EN.get(value, value) if i18n.current() == "en" else value


def quality(img: Image.Image, face_box=None) -> list[str]:
    g = img.convert("L")
    if face_box:
        W, H = img.size
        g = g.crop((int(face_box[0] * W), int(face_box[1] * H), int(face_box[2] * W), int(face_box[3] * H)))
    short = min(g.size)
    small = g.resize((max(1, g.width * 512 // max(g.size)), max(1, g.height * 512 // max(g.size))))
    a = np.asarray(small, dtype=np.float32)
    warnings = []
    if a.mean() < 60:
        warnings.append(_warn("dark"))
    elif a.mean() > 220:
        warnings.append(_warn("bright"))
    lap = a[1:-1, 1:-1] * -4 + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    if lap.var() < 40:
        warnings.append(_warn("blur"))
    if short < 300:
        warnings.append(_warn("small"))
    return warnings


def _annotate(img: Image.Image, lesions: list[Lesion]) -> str:
    im = img.convert("RGB").copy()
    im.thumbnail((1600, 1600))
    W, H = im.size
    d = ImageDraw.Draw(im)
    lw = max(2, W // 400)
    try:
        font = ImageFont.load_default(size=max(12, W // 70))
    except TypeError:
        font = ImageFont.load_default()
    for les in lesions:
        x1, y1, x2, y2 = les.box
        c = TYPE_COLORS[les.type]
        d.rectangle([x1 * W, y1 * H, x2 * W, y2 * H], outline=c, width=lw)
        tx, ty = x1 * W, max(0, y1 * H - font.size - 2)
        label = str(les.id)
        tb = d.textbbox((tx, ty), label, font=font)
        d.rectangle(tb, fill=c)
        d.text((tx, ty), label, fill="#000000" if les.type == "pustule" else "#ffffff", font=font)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _seg_reason(seg: np.ndarray, b) -> str | None:
    """Reason to drop box b (normalized x1,y1,x2,y2) by the segmentation mask, or None if mostly skin."""
    h, w = seg.shape
    sub = seg[int(b[1] * h):max(int(b[1] * h) + 1, int(np.ceil(b[3] * h))),
              int(b[0] * w):max(int(b[0] * w) + 1, int(np.ceil(b[2] * w)))]
    counts = np.bincount(sub.ravel(), minlength=6)
    if counts[list(SEG_SKIN)].sum() >= SEG_SKIN_MIN * sub.size:
        return None
    counts[list(SEG_SKIN)] = 0
    return SEG_NAMES.get(int(counts.argmax()), "bukan kulit")


def _keep_on_skin(img, face: FaceFrame | None, seg: np.ndarray | None, boxes, confs):
    """Drop boxes that are not on face skin; returns kept boxes, confs and {reason: n dropped}."""
    ref = face.skin_reference(img) if face is not None and seg is None else None
    keep, ignored = [], {}
    for i, b in enumerate(boxes):
        why = face.excluded((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if face is not None else None
        if why is None and seg is not None:
            why = _seg_reason(seg, b)
        elif why is None and ref is not None and non_skin_fraction(img, b, ref) > NON_SKIN_MAX:
            why = "rambut/bukan kulit"
        if why:
            ignored[why] = ignored.get(why, 0) + 1
        else:
            keep.append(i)
    return boxes[keep], confs[keep], ignored


def analyze_image(image_bytes: bytes, landmarks: list[list[float]] | None = None,
                  seg: np.ndarray | None = None) -> tuple[VisionResult, str]:
    """seg: optional category mask (H', W') uint8 of the same photo, any resolution (see module doc)."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    W, H = img.size
    face = FaceFrame(landmarks, W, H) if landmarks else None
    face_box = face.bbox() if face else None
    warnings = quality(img, face_box)
    if not face:
        warnings.append(_warn("no_face"))

    m = _models()
    # detector input: the face crop when known
    ox, oy, sx, sy = 0.0, 0.0, 1.0, 1.0
    det_img = img
    if face_box:
        x1, y1, x2, y2 = face_box
        det_img = img.crop((int(x1 * W), int(y1 * H), int(x2 * W), int(y2 * H)))
        ox, oy, sx, sy = x1, y1, x2 - x1, y2 - y1

    with _lock:  # serialize model calls (onnxruntime already uses all cores)
        boxes, confs = m["net"].detect(det_img)
        keep = suppress_contained(boxes, confs, m["contain"])   # drop boxes nested in another box
        boxes, confs = boxes[keep], confs[keep]
        boxes = np.stack([boxes[:, 0] * sx + ox, boxes[:, 1] * sy + oy,
                          boxes[:, 2] * sx + ox, boxes[:, 3] * sy + oy], 1) if len(boxes) else boxes
        ignored = {}
        if (face or seg is not None) and len(boxes):
            boxes, confs, ignored = _keep_on_skin(img, face, seg, boxes, confs)
        probs = np.zeros((0, len(CLASSES)))
        if len(boxes):
            crops = [crop(img, (None, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]))
                     for b in boxes]
            probs = m["net"].classify(crops)

    lesions, sides = [], {"left": 0, "right": 0}
    for i, (b, c, p) in enumerate(zip(boxes, confs, probs), start=1):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        zone = face.zone(cx, cy) if face else "other"
        if face:
            sides[face.side(cx, cy)] += 1
        k = int(p.argmax())
        lesions.append(Lesion(id=i, box=tuple(float(v) for v in np.clip(b, 0, 1)), det_conf=float(c),
                              type=CLASSES[k], type_conf=float(p[k]),
                              type_probs={n: round(float(v), 4) for n, v in zip(CLASSES, p)}, zone=zone))

    total = len(lesions)
    half_count = max(sides.values()) if face else total
    grade = hayashi(half_count)
    counts_by_type = {t: sum(les.type == t for les in lesions) for t in CLASSES}
    counts_by_zone = {}
    for les in lesions:
        counts_by_zone[les.zone] = counts_by_zone.get(les.zone, 0) + 1
    vr = VisionResult(
        image_width=W, image_height=H, face_detected=face is not None, quality_warnings=warnings,
        lesions=lesions, total=total, counts_by_type=counts_by_type, counts_by_zone=counts_by_zone,
        severity_grade=grade, severity_label=SEVERITY_LABELS[grade],
        model_info={**m["info"], "conf_threshold": str(m["conf"]), "contain_threshold": str(m["contain"]),
                    "severity_count_basis": _info("setengah wajah terpadat" if face else "seluruh foto"),
                    "severity_count": str(half_count),
                    "skin_filter": _info("segmentasi MediaPipe" if seg is not None else ("warna kulit" if face else "tidak ada")),
                    "ignored_non_skin": ", ".join(f"{k} {n}" for k, n in ignored.items()) or "0"},
    )
    return vr, _annotate(img, lesions)
