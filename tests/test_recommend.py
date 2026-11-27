import pytest

from app.recommend.recommender import load_products, load_rules, matches, recommend
from app.schemas import CONCLUSIONS, Conclusion, ExpertResult, Questionnaire, Recommendation


def expert(refer=False, **cfs) -> ExpertResult:
    cs = [Conclusion(code=k, name=CONCLUSIONS[k][1], category=CONCLUSIONS[k][2], cf=v, percent=v * 100,
                     description="") for k, v in sorted(cfs.items(), key=lambda kv: -kv[1])]
    return ExpertResult(facts={}, fact_names={}, fired_rules=[], conclusions=cs, trace=[], refer_to_doctor=refer)


def raw_ingredients(rec: Recommendation) -> list[str]:
    """Ingredient lists of the returned products, looked up from the CSV (not from our own flags)."""
    by_url = dict(zip(load_products().url, load_products().ingredients))
    return [by_url[p.url] for ps in rec.products.values() for p in ps]


def names(rec: Recommendation) -> list[str]:
    return [i.name for i in rec.ingredients]


# ---------- term matching ----------

@pytest.mark.parametrize("ing_id, text, expected", [
    ("salicylic_acid", "water|salicylic acid|glycerin", True),
    ("salicylic_acid", "water|betaine salicylate", True),
    ("salicylic_acid", "water|ethylhexyl salicylate|homosalate", False),
    ("drying_alcohol", "water|alcohol|glycerin", True),
    ("drying_alcohol", "water|alcohol denat.|glycerin", True),
    ("drying_alcohol", "water|cetearyl alcohol|cetyl alcohol|stearyl alcohol", False),
    ("drying_alcohol", "water|benzyl alcohol|phenethyl alcohol", False),
    ("fragrance", "water|parfum", True),
    ("fragrance", "water|no fragrance. no paraben", False),
    ("retinoids_all", "water|hydroxypinacolone retinoate", True),
    ("retinoids_all", "water|retinyl palmitate", True),
    ("ceramide", "water|ceramide np|ceramides", True),
    ("niacinamide", "water|glycerin", False),
])
def test_term_matching(ing_id, text, expected):
    assert matches(ing_id, text) is expected


def test_position_inside_unsplit_blob():
    from app.recommend.recommender import find_position
    blob = "water glycerin butylene glycol propanediol dimethicone xanthan gum carbomer salicylic acid"
    assert find_position("salicylic_acid", "water|salicylic acid") == 1
    assert find_position("salicylic_acid", blob) > 1
    assert find_position("drying_alcohol", "water|glycerin|alcohol") == 2


def test_rules_are_consistent():
    rules = load_rules()
    for ing in rules["ingredients"].values():
        assert ing["source"] in rules["sources"]
        assert all(t == t.lower() for t in ing["match_terms"])
    for r in rules["rules"]:
        assert r["source"] in rules["sources"]
        ids = list(r.get("recommend", {})) + [a["id"] for a in r.get("avoid", [])] + r.get("remove", [])
        assert all(i in rules["ingredients"] for i in ids), r["id"]


# ---------- scenarios ----------

def test_comedonal_oily():
    rec = recommend(expert(K01=0.8, K08=0.7), Questionnaire(skin_type="oily", hydration="oily_shiny"))
    assert rec.ingredients[0].name.startswith("Salicylic Acid")
    assert any("Retinol" in n for n in names(rec))
    for cat in ("Cleanser", "Treatment", "Moisturizer", "Suncare"):
        assert rec.products[cat], cat
        assert len(rec.products[cat]) <= 3
    assert all(p.reason and p.matched_ingredients for ps in rec.products.values() for p in ps)
    assert rec.routine["pagi"][-1].startswith("Tabir surya")
    # Suncare picks must contain a UV filter
    assert all(matches("sunscreen", s) for s in raw_ingredients(
        Recommendation(ingredients=[], avoid=[], routine={}, products={"Suncare": rec.products["Suncare"]})))


def test_inflammatory_sensitive_avoid_fragrance():
    rec = recommend(expert(K02=0.75, K09=0.6), Questionnaire(sensitive=True, avoid_fragrance=True))
    assert "Benzoyl Peroxide (BPO)" in names(rec)
    assert any(p for ps in rec.products.values() for p in ps)
    for s in raw_ingredients(rec):
        assert "fragrance" not in s and "parfum" not in s and "perfume" not in s
    by_url = dict(zip(load_products().url, load_products().fragrance_free))
    assert all(by_url[p.url] != "False" for ps in rec.products.values() for p in ps)
    assert any("patch test" in n for n in rec.notes)


def test_avoid_alcohol_hard_filter():
    rec = recommend(expert(K01=0.6), Questionnaire(avoid_alcohol=True))
    assert not any(matches("drying_alcohol", s) for s in raw_ingredients(rec))


def test_pregnancy_no_retinoids():
    rec = recommend(expert(K01=0.9, K07=0.6), Questionnaire(pregnant_or_breastfeeding=True))
    assert not any("retin" in n.lower() or "adapalene" in n.lower() for n in names(rec))
    for s in raw_ingredients(rec):
        assert not matches("retinoids_all", s)
    assert any("Hamil" in n for n in rec.notes)
    by_url = dict(zip(load_products().url, load_products().ingredients))
    for cat in ("Treatment", "Moisturizer", "Suncare"):     # no leave-on salicylic acid
        assert not any(matches("salicylic_high", by_url[p.url]) for p in rec.products[cat])


def test_refer_to_doctor_flag_adds_note():
    rec = recommend(expert(refer=True, K01=0.6), Questionnaire())
    assert any("menyarankan konsultasi ke dokter kulit" in n for n in rec.notes)


def test_sensitive_drops_tea_tree():
    rec = recommend(expert(K02=0.8), Questionnaire(sensitive=True))
    assert not any(n.startswith("Tea Tree") for n in names(rec))


def test_fungal_suspicion():
    rec = recommend(expert(K04=0.7), Questionnaire(itchy=True, uniform_small_bumps=True))
    assert rec.ingredients[0].name.startswith("Antijamur")
    assert any(a.name.startswith("Minyak/ester") for a in rec.avoid)
    assert any("DUGAAN" in n for n in rec.notes)


def test_pih():
    rec = recommend(expert(K06=0.8, K02=0.4), Questionnaire(dark_marks=True))
    top3 = names(rec)[:3]
    assert any("Tabir surya" in n for n in top3)
    assert any(n in top3 for n in ("Niacinamide", "Azelaic Acid"))
    assert any("Vitamin C" in n for n in names(rec))


def test_nodular_refers_to_doctor():
    rec = recommend(expert(refer=True, K03=0.8, K10=0.7, K13=0.9), Questionnaire(pain=True))
    assert any("dokter kulit" in n for n in rec.notes)
    assert any("nodular" in n.lower() for n in rec.notes)


def test_weak_conclusion_ignored_and_empty_category_note():
    rec = recommend(expert(K04=0.1), Questionnaire())
    assert not any(n.startswith("Antijamur") for n in names(rec))   # CF below threshold
    # only sunscreen (Suncare-scored) is recommended -> other categories are empty with a note
    assert rec.products["Cleanser"] == []
    assert any("pembersih" in n for n in rec.notes)


def test_uncertain_severe_gets_retake_or_doctor_note():
    """Severe grade but no referral (e.g. blurry photo) must never be silent."""
    from app.recommend import recommend
    from app.schemas import Conclusion, ExpertResult, Questionnaire

    def concl(code, name, cat, cf):
        return Conclusion(code=code, name=name, category=cat, cf=cf, percent=cf * 100, description="")

    e = ExpertResult(facts={}, fact_names={}, fired_rules=[], trace=[], refer_to_doctor=False,
                     conclusions=[concl("K02", "inflamasi", "jenis", 0.6), concl("K10", "parah", "keparahan", 0.58)])
    notes = recommend(e, Questionnaire()).notes
    assert any("Hasil kurang pasti" in n for n in notes)
    e.refer_to_doctor = True
    assert not any("Hasil kurang pasti" in n for n in recommend(e, Questionnaire()).notes)
