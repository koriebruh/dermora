"""Download the two MediaPipe models the browser uses into app/static/models, so the site serves them
itself (fast, no third-party request). face.js falls back to Google's copy when they are missing.

    uv run python scripts/download_web_models.py
"""
import hashlib
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "static" / "models"
MODELS = {
    "face_landmarker.task": ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
                             "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"),
    "selfie_multiclass_256x256.tflite": ("https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite",
                                         "c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0"),
}
OUT.mkdir(parents=True, exist_ok=True)
for name, (url, sha) in MODELS.items():
    path = OUT / name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        print("downloading", name)
        urllib.request.urlretrieve(url, path)
    ok = hashlib.sha256(path.read_bytes()).hexdigest() == sha
    print(name, "ok" if ok else "CHECKSUM MISMATCH (the upstream file changed; check it and update the hash)")
