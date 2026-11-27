from collections import Counter

import pytest

from app.expert.engine import combine, infer, load_kb
from app.schemas import CONCLUSIONS, Lesion, Questionnaire, VisionResult


def hayashi(n: int) -> int:
    return 0 if n <= 5 else 1 if n <= 20 else 2 if n <= 50 else 3


def vision(spec, warnings=(), face=True) -> VisionResult:
    """spec: list of (type, zone, det_conf, type_conf, count)."""
    lesions = []
    for t, z, d, c, k in spec:
        for _ in range(k):
            lesions.append(Lesion(id=len(lesions), box=(0, 0, 0.1, 0.1), det_conf=d, type=t, type_conf=c,
                                  type_probs={t: c}, zone=z))
    n = len(lesions)
    return VisionResult(image_width=640, image_height=640, face_detected=face, quality_warnings=list(warnings),
                        lesions=lesions, total=n, counts_by_type=dict(Counter(l.type for l in lesions)),
                        counts_by_zone=dict(Counter(l.zone for l in lesions)), severity_grade=hayashi(n))


def codes(res):
    return {c.code: c.cf for c in res.conclusions}


def check_wellformed(res):
    assert res.trace and res.fired_rules
    assert [c.cf for c in res.conclusions] == sorted((c.cf for c in res.conclusions), reverse=True)
    for r in res.fired_rules:
        assert r.result_cf == pytest.approx(r.premise_cf * r.rule_cf, abs=1e-3)
        assert r.description.startswith("JIKA") and " MAKA " in r.description
        assert set(r.premises) | {r.conclusion} <= set(res.fact_names)
    assert all(v > 0 for v in res.facts.values())


def test_kb_counts_and_codes():
    kb = load_kb()
    assert len(kb["facts"]) >= 20 and len(kb["rules"]) >= 25
    assert set(kb["conclusions"]) == set(CONCLUSIONS)


def test_cf_combination():
    assert combine(0.6, 0.5) == pytest.approx(0.8)
    assert combine(0.0, 0.7) == pytest.approx(0.7)
    assert combine(0.9, 0.9) < 1.0


def test_comedonal():
    v = vision([("blackhead", "nose", 0.8, 0.9, 8), ("whitehead", "forehead", 0.7, 0.8, 6)])
    res = infer(v, Questionnaire(skin_type="oily", texture="rough"))
    check_wellformed(res)
    c = codes(res)
    assert res.primary.code == "K01"
    assert "K09" in c and "K12" in c and "K02" not in c
    assert not res.refer_to_doctor


def test_forward_chaining_uses_intermediate_facts():
    v = vision([("papule", "left_cheek", 0.8, 0.85, 6), ("pustule", "right_cheek", 0.75, 0.8, 4)])
    res = infer(v, Questionnaire())
    check_wellformed(res)
    assert res.primary.code == "K02"
    by_id = {r.id: r for r in res.fired_rules}
    # H02 is produced in iteration 1 and consumed later (R13).
    assert by_id["R03"].conclusion == "H02" and "H02" in by_id["R13"].premises
    iters = {r.id: int(line.split()[1].rstrip(":")) for line in res.trace if line.startswith("Iterasi")
             for r in res.fired_rules if r.id in line.split("=")[1]}
    assert iters["R13"] > iters["R03"]
    assert any("digabung" in t for t in res.trace)


def test_nodular_refers():
    v = vision([("nodule", "left_cheek", 0.7, 0.8, 3), ("papule", "chin", 0.8, 0.8, 5)])
    res = infer(v, Questionnaire(pain=True, duration="gt_6m"))
    check_wellformed(res)
    c = codes(res)
    assert res.primary.code == "K03"
    assert c["K13"] > 0.8 and res.refer_to_doctor
    assert "K12" not in c and c["K10"] > c["K09"]  # nodules override the count-based grade


def test_painful_papules_do_not_refer():
    v = vision([("papule", "left_cheek", 0.8, 0.85, 6), ("pustule", "right_cheek", 0.75, 0.8, 4)])
    res = infer(v, Questionnaire(pain=True))
    assert not res.refer_to_doctor and "K12" in codes(res)


def test_fungal_suspected():
    v = vision([("whitehead", "forehead", 0.6, 0.6, 10), ("papule", "forehead", 0.6, 0.6, 4)])
    res = infer(v, Questionnaire(itchy=True, uniform_small_bumps=True, skin_type="oily"))
    check_wellformed(res)
    assert res.primary.code == "K04"
    assert "dugaan" in res.primary.description.lower()


def test_hormonal_pattern():
    v = vision([("papule", "chin", 0.8, 0.8, 6), ("pustule", "chin", 0.7, 0.8, 2), ("papule", "nose", 0.8, 0.8, 1)])
    res = infer(v, Questionnaire(menstrual_flare=True))
    check_wellformed(res)
    c = codes(res)
    assert c["K05"] > 0.6
    assert res.primary.code == "K02"


def test_no_lesions():
    res = infer(vision([]), Questionnaire())
    c = codes(res)
    assert res.primary is None
    assert set(c) == {"K08", "K12"}
    assert any("Tidak ada lesi" in t for t in res.trace)


def test_no_lesions_no_face_no_crash():
    res = infer(vision([], warnings=["gambar buram", "terlalu gelap"], face=False), Questionnaire(scars=True))
    c = codes(res)
    assert "K07" in c and res.refer_to_doctor


def test_blurry_image_lowers_cf():
    spec = [("blackhead", "nose", 0.8, 0.9, 3), ("whitehead", "forehead", 0.7, 0.8, 2)]
    sharp = infer(vision(spec), Questionnaire())
    blurry = infer(vision(spec, warnings=["gambar buram"]), Questionnaire())
    assert blurry.facts["F01"] < sharp.facts["F01"]
    assert codes(blurry)["K01"] < codes(sharp)["K01"]


def test_pregnancy_refers():
    res = infer(vision([("whitehead", "nose", 0.8, 0.8, 2)]), Questionnaire(pregnant_or_breastfeeding=True))
    assert res.refer_to_doctor


def test_severe_count():
    v = vision([("papule", "left_cheek", 0.7, 0.8, 20), ("pustule", "right_cheek", 0.7, 0.8, 15)])
    res = infer(v, Questionnaire())
    c = codes(res)
    assert "K10" in c and res.refer_to_doctor and "K12" not in c


def test_english_output_same_certainty():
    """lang=en changes only the text: same conclusions and CFs (the no-face warning is not penalized twice)."""
    from app import i18n
    spec = [("papule", "chin", .9, .8, 6), ("nodule", "forehead", .8, .8, 1)]
    q = Questionnaire(pain=True, scars=True)
    ida = infer(vision(spec, ["Wajah tidak terdeteksi: zona wajah tidak bisa ditentukan dan seluruh foto dianalisis."], face=False), q)
    token = i18n.set_lang("en")
    try:
        en = infer(vision(spec, ["Face not detected: facial zones cannot be determined, so the whole photo was analysed."], face=False), q)
    finally:
        i18n.reset(token)
    assert [(c.code, c.cf) for c in en.conclusions] == [(c.code, c.cf) for c in ida.conclusions]
    assert en.conclusions[0].name != ida.conclusions[0].name and "JIKA" not in " ".join(en.trace)
