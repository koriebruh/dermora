"""Geometry used by the vision stage: crop, Hayashi grading, face zones (from real MediaPipe landmarks)."""

import glob
import json

import pytest
from PIL import Image

from app.vision.geometry import FaceFrame, crop, hayashi, non_skin_fraction

FIXTURES = sorted(glob.glob("tests/fixtures/*.json"))


def test_hayashi_bounds():
    assert [hayashi(n) for n in (0, 5, 6, 20, 21, 50, 51)] == [0, 0, 1, 1, 2, 2, 3]


def test_crop_square_and_min_size():
    img = Image.new("RGB", (1000, 800))
    c = crop(img, (None, 0.5, 0.5, 0.01, 0.02))  # 10x16 px box -> 1.5x longer side = 24 -> min 32
    assert c.size == (32, 32)
    c = crop(img, (None, 0.5, 0.5, 0.1, 0.05))   # 100x40 px -> 150 px square
    assert c.size == (150, 150)


@pytest.mark.parametrize("path", FIXTURES)
def test_zones_on_real_landmarks(path):
    d = json.load(open(path))
    lm, W, H = d["landmarks"], d["width"], d["height"]
    f = FaceFrame(lm, W, H)
    at = lambda i, dy=0.0: f.zone(lm[i][0], lm[i][1] + dy)  # noqa: E731
    assert at(4) == "nose"            # nose tip area
    assert at(152, -0.01) == "chin"   # just above the chin point
    assert at(9) == "forehead"        # between the brows
    assert at(10) == "forehead"       # top of the mesh
    assert f.zone(0.0, 0.0) == "other"
    # cheeks: landmark 50 is on the image-left cheek (subject's right), 280 image-right (subject's left);
    # on side views one cheek is barely visible, so only check the visible one is a cheek.
    zones = {at(50), at(280)}
    assert zones & {"left_cheek", "right_cheek"}
    x1, y1, x2, y2 = f.bbox()
    assert 0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1


def test_suppress_contained_drops_nested_and_duplicate_boxes():
    import numpy as np

    from app.vision.geometry import suppress_contained
    boxes = np.array([[0, 0, .1, .1], [.02, .02, .06, .06], [.5, .5, .6, .6], [0, 0, .1, .1]])
    confs = np.array([.9, .5, .8, .4])
    assert list(suppress_contained(boxes, confs, 0.7)) == [0, 2]     # nested + exact duplicate removed
    assert list(suppress_contained(boxes, confs, None)) == [0, 1, 2, 3]


@pytest.mark.parametrize("path", FIXTURES)
def test_non_skin_regions_on_real_landmarks(path):
    d = json.load(open(path))
    lm = d["landmarks"]
    f = FaceFrame(lm, d["width"], d["height"])
    assert f.excluded(0.0, 0.0) == "di luar wajah"
    assert f.excluded(*lm[468]) == "mata" if len(lm) > 468 else f.excluded(*lm[159]) == "mata"  # iris centre
    assert f.excluded(*lm[13]) == "bibir"          # inner upper lip
    assert f.excluded(*lm[4]) is None              # nose tip is skin
    assert f.excluded(lm[9][0], lm[9][1]) is None  # between the brows: skin, lesions happen there


def test_non_skin_fraction_hair_vs_blackhead():
    import numpy as np
    skin = (200, 150, 130)
    ref = np.asarray(Image.new("RGB", (1, 1), skin).convert("YCbCr"), dtype=np.float32).reshape(3)
    img = Image.new("RGB", (200, 200), skin)
    img.paste((20, 15, 10), (0, 0, 200, 60))                # dark hair band on top
    img.paste((40, 30, 25), (98, 148, 102, 152))           # blackhead: tiny dark dot on skin
    assert non_skin_fraction(img, (0.45, 0.1, 0.55, 0.2), ref) > 0.9     # box in the hair
    assert non_skin_fraction(img, (0.48, 0.73, 0.52, 0.77), ref) < 0.3   # box on the blackhead


def test_seg_reason():
    import numpy as np

    from app.vision.pipeline import _seg_reason
    seg = np.full((100, 100), 3, np.uint8)
    seg[:30] = 1                                            # hair on top
    assert _seg_reason(seg, (0.4, 0.05, 0.5, 0.15)) == "rambut"
    assert _seg_reason(seg, (0.4, 0.5, 0.5, 0.6)) is None
    assert _seg_reason(seg, (0.4, 0.28, 0.5, 0.36)) is None  # rows 28-35: 2/8 hair, 75% skin -> kept
    assert _seg_reason(seg, (0.4, 0.27, 0.5, 0.35)) == "rambut"  # 3/8 hair -> under 70% skin
