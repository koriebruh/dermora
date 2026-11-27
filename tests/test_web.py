import os

os.environ["ACNE_FAKE"] = "1"  # never load ML models in web tests

import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main
from app.schemas import AnalysisResponse

client = TestClient(main.app)
Q = json.dumps({"skin_type": "oily", "pain": True, "dark_marks": True})
LM = json.dumps([[0.5, 0.5]] * 478)


@pytest.fixture(autouse=True)
def reset_rate_limit():
    main._hits.clear()
    main.app.dependency_overrides.clear()


def jpeg(w=640, h=480, fmt="JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (200, 160, 140)).save(buf, fmt)
    return buf.getvalue()


def post(data=None, image=None, ctype="image/jpeg"):
    files = {"image": ("face.jpg", jpeg() if image is None else image, ctype)}
    return client.post("/api/analyze", files=files, data={"questionnaire": Q, "landmarks": LM} if data is None else data)


def test_pages():
    r = client.get("/")
    assert r.status_code == 200 and "Cara pakai" in r.text and "bukan diagnosis medis" in r.text
    r = client.get("/analisis")
    assert r.status_code == 200 and "Scan kamera" in r.text and "Upload foto" in r.text
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/static/js/analisis.js").status_code == 200


def test_analyze_happy_path_real_fake_generator():
    r = post()
    assert r.status_code == 200, r.text
    res = AnalysisResponse.model_validate(r.json())
    assert res.annotated_image.startswith("data:image/jpeg;base64,")
    assert res.vision.total == len(res.vision.lesions) == sum(res.vision.counts_by_type.values())
    assert res.vision.face_detected and res.expert.fired_rules and res.expert.primary
    assert "K06" in {c.code for c in res.expert.conclusions}  # dark_marks -> PIH


def test_analyze_without_landmarks_and_png_exif_path():
    r = post(data={"questionnaire": Q}, image=jpeg(fmt="PNG"), ctype="image/png")
    assert r.status_code == 200
    assert r.json()["vision"]["face_detected"] is False


def test_override_dependency_receives_jpeg():
    seen = {}

    def fake(img, pts, q, seg):
        seen["fmt"] = Image.open(io.BytesIO(img)).format
        return main.service.fake_analyze(img, pts, q)

    main.app.dependency_overrides[main.get_analyzer] = lambda: fake
    assert post(image=jpeg(fmt="PNG"), ctype="image/png").status_code == 200
    assert seen["fmt"] == "JPEG"


@pytest.mark.parametrize("kwargs,status", [
    ({"image": b"hello", "ctype": "text/plain"}, 415),
    ({"image": b"x" * (main.MAX_IMAGE_BYTES + 10)}, 413),
    ({"image": b"not an image at all"}, 400),
    ({"image": jpeg(200, 200)}, 400),
    ({"data": {"questionnaire": "{bad json"}}, 422),
    ({"data": {"questionnaire": json.dumps({"skin_type": "purple"})}}, 422),
    ({"data": {"questionnaire": Q, "landmarks": "[[0.1, 0.2]]"}}, 422),
    ({"data": {"questionnaire": Q, "landmarks": json.dumps([[0.5, "a"]] * 478)}}, 422),
    ({"data": {"questionnaire": Q, "landmarks": "nope"}}, 422),
])
def test_analyze_rejects(kwargs, status):
    r = post(**kwargs)
    assert r.status_code == status, r.text
    assert isinstance(r.json()["detail"], str)


def test_rate_limit():
    codes = [post(data={"questionnaire": "{}"}, image=b"x", ctype="text/plain").status_code for _ in range(main.RATE_LIMIT + 1)]
    assert codes[:-1] == [415] * main.RATE_LIMIT and codes[-1] == 429


def png_mask(w=320, h=240, value=3) -> bytes:
    buf = io.BytesIO()
    Image.new("L", (w, h), value).save(buf, "PNG")
    return buf.getvalue()


def post_seg(mask: bytes):
    files = {"image": ("face.jpg", jpeg(), "image/jpeg"), "segmentation": ("seg.png", mask, "image/png")}
    return client.post("/api/analyze", files=files, data={"questionnaire": Q, "landmarks": LM})


def test_segmentation_mask_reaches_analyzer():
    seen = {}

    def fake(img, pts, q, seg):
        seen["seg"] = seg
        return main.service.fake_analyze(img, pts, q)

    main.app.dependency_overrides[main.get_analyzer] = lambda: fake
    assert post_seg(png_mask()).status_code == 200
    assert seen["seg"].shape == (240, 320) and seen["seg"].max() == 3


@pytest.mark.parametrize("mask", [
    png_mask(value=9),          # class outside 0..5
    png_mask(240, 320),         # aspect ratio does not match the 640x480 photo
    jpeg(),                     # not a PNG
    b"garbage",
])
def test_segmentation_mask_rejected(mask):
    r = post_seg(mask)
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


# ---------- English (lang=en) ----------

def test_analyze_lang_en_returns_english_conclusions():
    from app.schemas import CONCLUSION_NAME_EN, CONCLUSIONS
    en = TestClient(main.app)  # own client: no lang cookie leaks into the other tests
    files = {"image": ("face.jpg", jpeg(), "image/jpeg")}
    r = en.post("/api/analyze", files=files, data={"questionnaire": Q, "landmarks": LM, "lang": "en"})
    assert r.status_code == 200, r.text
    names = {c["name"] for c in r.json()["expert"]["conclusions"]}
    assert names and names <= set(CONCLUSION_NAME_EN.values())
    assert "not a medical diagnosis" in r.json()["expert"]["disclaimer"]
    r = post()  # no lang -> Indonesian, as before
    assert {c["name"] for c in r.json()["expert"]["conclusions"]} <= {v[1] for v in CONCLUSIONS.values()}
    assert "bukan diagnosis medis" in r.json()["expert"]["disclaimer"]


def test_analyze_lang_en_reaches_expert_and_recommender():
    """The language is set in the worker thread that runs the real expert system + recommender."""
    from app.expert.engine import infer
    from app.recommend.recommender import recommend
    from app.schemas import Lesion, VisionResult

    def real(img, pts, q, seg):
        les = [Lesion(id=i, box=(.4, .4, .45, .45), det_conf=.8, type="papule", type_conf=.9, type_probs={"papule": .9},
                      zone="chin") for i in range(8)]
        v = VisionResult(image_width=640, image_height=480, face_detected=True, lesions=les, total=8,
                         severity_grade=1, severity_label="sedang")
        e = infer(v, q)
        return AnalysisResponse(vision=v, expert=e, recommendation=recommend(e, q), annotated_image="data:image/jpeg;base64,")

    main.app.dependency_overrides[main.get_analyzer] = lambda: real
    en = TestClient(main.app)
    files = {"image": ("face.jpg", jpeg(), "image/jpeg")}
    body = en.post("/api/analyze", files=files, data={"questionnaire": Q, "lang": "en"}).json()
    k02 = next(c for c in body["expert"]["conclusions"] if c["code"] == "K02")
    assert k02["name"] == "Papulopustular acne (inflammatory)" and k02["description"].startswith("Inflamed lesions")
    assert body["expert"]["fired_rules"][0]["description"].startswith("IF ")
    assert body["expert"]["trace"][0].startswith("Image quality factor")
    assert body["recommendation"]["routine"]["pagi"][0].startswith("Wash your face")
    assert body["recommendation"]["ingredients"][0]["reason"].endswith(".") and "Dipicu" not in json.dumps(body)
    body = post(data={"questionnaire": Q}).json()   # same analyzer, Indonesian
    assert body["expert"]["trace"][0].startswith("Faktor kualitas gambar")
    assert body["recommendation"]["routine"]["pagi"][0].startswith("Cuci muka")


def test_analisis_page_english():
    en = TestClient(main.app)
    r = en.get("/analisis?lang=en")
    assert r.status_code == 200
    assert "Camera scan" in r.text and "Upload photo" in r.text and "not a medical diagnosis" in r.text
    assert "Scan kamera" not in r.text and "Komedo hitam" not in r.text and "Blackhead" in r.text
