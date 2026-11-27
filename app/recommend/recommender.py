"""Rule-based ingredient advice + product matching.

recommend(ExpertResult, Questionnaire) -> Recommendation

Knowledge lives in ingredient_rules.json (rules + cited sources); this file only executes it.
Products come from Postgres when env DATABASE_URL is set (app/db), otherwise from
data/products/products.csv; loaded once and cached.
Output language follows app.i18n.current(): "*_en" fields of the rules and the TXT strings below.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

from app import db, i18n
from app.schemas import (ExpertResult, IngredientAdvice, ProductLink, ProductMatch, Questionnaire,
                         Recommendation, conclusion_name, product_id)

RULES_PATH = Path(__file__).with_name("ingredient_rules.json")
PRODUCTS_PATH = Path(__file__).resolve().parents[2] / "data" / "products" / "products.csv"
CATEGORIES = ["Cleanser", "Treatment", "Moisturizer", "Suncare"]
MIN_CF = 0.2                 # conclusions weaker than this are ignored
SOFT_AVOID_PENALTY = 0.5     # per matched soft-avoid ingredient
CATEGORY_ID = {"Cleanser": "pembersih", "Treatment": "perawatan/serum", "Moisturizer": "pelembap",
               "Suncare": "tabir surya"}
CATEGORY_EN = {"Cleanser": "cleanser", "Treatment": "treatment/serum", "Moisturizer": "moisturiser",
               "Suncare": "sunscreen"}

# User-facing text per language; "id" is the original wording and must stay byte-for-byte the same.
TXT = {
    "id": {
        "answer": "jawaban kuesioner", "basic": "perawatan dasar", "triggered": " Dipicu oleh: {t}.",
        "preg_bha": "Saat hamil: hanya dalam pembersih yang dibilas, konsultasikan ke dokter.",
        "hard": "Dikecualikan dari rekomendasi produk.", "soft": "Produk yang mengandungnya diturunkan peringkatnya.",
        "refer": "Sistem pakar menyarankan konsultasi ke dokter kulit; produk bebas hanya pendukung.",
        "retake": "Hasil kurang pasti: jerawat terdeteksi parah, tetapi kualitas foto menurunkan keyakinan "
                  "sistem. Foto ulang dengan cahaya cukup dan wajah tampak jelas; bila hasilnya tetap parah, "
                  "konsultasikan ke dokter kulit.",
        "empty": "Tidak ditemukan produk {cat} yang cocok dengan kriteria di database.",
        "no_frag": "bebas pewangi", "no_alc": "bebas alkohol",
        "reason": "Mengandung {all} (bahan utama yang direkomendasikan: {top}, urutan ke-{pos} di daftar komposisi).",
        "am_clean": "Cuci muka dengan pembersih yang lembut (sekali, jangan digosok keras).",
        "pm_clean": "Bersihkan wajah (bila memakai tabir surya/makeup, bersihkan dua tahap).",
        "antifungal": "2-3x seminggu: pakai sabun/sampo antijamur di area yang terkena, diamkan 3-5 menit, lalu bilas.",
        "bpo": "Oleskan tipis benzoyl peroxide di area berjerawat (jangan bersamaan dengan retinoid).",
        "serum": "Serum {x}.", "vit_c": "vitamin C",
        "night": "Bahan aktif ({x}): pakai satu jenis per malam, mulai 2-3x seminggu, "
                 "tambah bahan berikutnya setelah 2-4 minggu bila kulit tidak iritasi.",
        "am_moist": "Pelembap (tekstur gel/lotion untuk kulit berminyak, krim untuk kulit kering).",
        "pm_moist": "Pelembap untuk menjaga skin barrier, terutama saat memakai bahan aktif.",
        "spf": "Tabir surya SPF 30+ spektrum luas sebagai langkah terakhir; ulangi tiap 2-3 jam bila di luar ruangan.",
    },
    "en": {
        "answer": "questionnaire answer", "basic": "basic care", "triggered": " Triggered by: {t}.",
        "preg_bha": "During pregnancy: only in rinse-off cleansers; talk to your doctor.",
        "hard": "Excluded from product recommendations.", "soft": "Products containing it are ranked lower.",
        "refer": "The expert system advises seeing a dermatologist; over-the-counter products are only supportive.",
        "retake": "Uncertain result: severe acne was detected, but the photo quality lowered the system's "
                  "confidence. Retake the photo in good light with your face clearly visible; if the result is still "
                  "severe, see a dermatologist.",
        "empty": "No matching {cat} product was found in the database.",
        "no_frag": "fragrance-free", "no_alc": "alcohol-free",
        "reason": "Contains {all} (main recommended ingredient: {top}, at position {pos} in the ingredient list).",
        "am_clean": "Wash your face with a gentle cleanser (once, do not scrub hard).",
        "pm_clean": "Cleanse your face (double-cleanse if you wore sunscreen/makeup).",
        "antifungal": "2-3 times a week: use an antifungal wash/shampoo on the affected area, leave it on for 3-5 minutes, then rinse.",
        "bpo": "Apply a thin layer of benzoyl peroxide to the acne areas (not at the same time as a retinoid).",
        "serum": "{x} serum.", "vit_c": "vitamin C",
        "night": "Active ingredient ({x}): use one per night, start 2-3 times a week, "
                 "add the next one after 2-4 weeks if your skin is not irritated.",
        "am_moist": "Moisturiser (gel/lotion texture for oily skin, cream for dry skin).",
        "pm_moist": "Moisturiser to protect the skin barrier, especially while using active ingredients.",
        "spf": "Broad-spectrum SPF 30+ sunscreen as the last step; reapply every 2-3 hours when outdoors.",
    },
}


def _en() -> bool:
    return i18n.current() == "en"


def _txt() -> dict:
    return TXT["en" if _en() else "id"]


def _loc(d: dict, key: str, default=""):
    """d[key + "_en"] in English (when present), else d[key]."""
    return d.get(key + "_en", d.get(key, default)) if _en() else d.get(key, default)


# ---------- knowledge ----------

@lru_cache(maxsize=1)
def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _pattern(ing_id: str) -> re.Pattern:
    ing = load_rules()["ingredients"][ing_id]
    alt = "|".join(re.escape(t) for t in sorted(ing["match_terms"], key=len, reverse=True))
    if ing.get("match_mode") == "prefix":       # INCI item must start with the term
        return re.compile(rf"(?:^|\|)\s*(?:{alt})(?![a-z0-9])")
    return re.compile(rf"(?<![a-z0-9])(?:{alt})(?![a-z0-9])")


def find_position(ing_id: str, ingredients: str) -> int | None:
    """Index (0-based) of the first INCI item matching the ingredient, or None.

    `ingredients` is the lowercase "|"-joined INCI list from products.csv.
    """
    for ex in load_rules()["ingredients"][ing_id].get("exclude_terms", []):
        ingredients = ingredients.replace(ex, " " * len(ex))   # keep positions
    m = _pattern(ing_id).search(ingredients)
    if m is None:
        return None
    pos = ingredients.count("|", 0, m.end())          # a match holds at most a leading "|"
    # ~12% of products have the whole INCI list in one unsplit item; estimate depth from the offset (~25 chars/item)
    return pos + max(0, m.start() - ingredients.rfind("|", 0, m.end()) - 1) // 25


def matches(ing_id: str, ingredients: str) -> bool:
    return find_position(ing_id, ingredients) is not None


# ---------- products ----------

_SIZE = re.compile(r"\b\d+[.,]?\d*\s?(ml|gr|g|gram|pcs)\b|free gift|twinpack|\(.*?\)|[^a-z0-9 ]")


@lru_cache(maxsize=1)
def load_products() -> pd.DataFrame:
    if db.enabled():
        df = db.get_products()
    else:
        df = pd.read_csv(PRODUCTS_PATH, dtype=str, keep_default_na=False)
        df["product_id"] = [product_id(b, n) for b, n in zip(df.brand, df.name)]
        df["buyable"] = df.url.str.contains("sociolla.com|beautyhaul.com", regex=True)
    # Only products a user in Indonesia can actually buy: a product-level link to an Indonesian
    # retailer/marketplace. Skinsort rows (brand sold in ID, product not necessarily) need one.
    df = df[(df.ingredients.str.strip() != "") & df.buyable.astype(bool)].reset_index(drop=True)
    df["dedup_key"] = (df.brand.str.lower() + " " + df.name.str.lower().str.replace(_SIZE, " ", regex=True)
                       ).str.split().str.join(" ")
    return df


@lru_cache(maxsize=None)
def _positions(ing_id: str) -> tuple:
    """Per product (row order of load_products): position of the ingredient or None. Cached per ingredient."""
    return tuple(find_position(ing_id, s) for s in load_products().ingredients)


def _csv_links(url: str) -> list[ProductLink]:
    """Without the database the catalog's own retailer page is the only link."""
    shop = next((m for m in ("sociolla", "beautyhaul") if f"{m}.com" in url), None)
    if not shop:
        return []
    return [ProductLink(marketplace=shop, store_name="BeautyHaul" if shop == "beautyhaul" else "Sociolla",
                        store_badge="Official site", url=url)]


def _position_bonus(pos: int) -> float:
    return 1.0 / (1.0 + pos / 10.0)        # 1st item 1.0, 11th 0.5, 31st 0.25


# ---------- inference over rules ----------

def _cf_combine(a: float, b: float) -> float:
    return a + b * (1 - a)


def _answer_matches(cond: dict, q: Questionnaire) -> bool:
    return all(getattr(q, k) in v for k, v in cond.items())


def _fire(expert: ExpertResult, q: Questionnaire):
    """Yield (rule, trigger_cf, trigger_label) for every rule whose IF part holds."""
    cfs = {c.code: c.cf for c in expert.conclusions}
    for rule in load_rules()["rules"]:
        if "if_conclusion" in rule:
            cf = cfs.get(rule["if_conclusion"], 0.0)
            if cf >= MIN_CF:
                yield rule, cf, f"{conclusion_name(rule['if_conclusion'])} ({cf * 100:.0f}%)"
        elif "if_answer" in rule and _answer_matches(rule["if_answer"], q):
            yield rule, 1.0, _txt()["answer"]
        elif rule.get("always"):
            yield rule, 1.0, _txt()["basic"]


def _advice(ing_id: str, priority: int, triggers: list[str], extra_caution: str = "") -> IngredientAdvice:
    rules = load_rules()
    ing = rules["ingredients"][ing_id]
    reason = _loc(ing, "reason") + (_txt()["triggered"].format(t=", ".join(dict.fromkeys(triggers))) if triggers else "")
    caution = " ".join(x for x in (_loc(ing, "caution"), extra_caution) if x)
    source = rules.get("sources_en", {}).get(ing["source"]) if _en() else None
    return IngredientAdvice(name=_loc(ing, "name"), match_terms=ing["match_terms"], reason=reason,
                            source=source or rules["sources"][ing["source"]], priority=priority, caution=caution)


# ---------- main ----------

def recommend(expert: ExpertResult, q: Questionnaire, top_k: int = 3) -> Recommendation:
    weights: dict[str, float] = {}
    triggers: dict[str, list[str]] = {}
    avoid: dict[str, dict] = {}        # ing_id -> {"hard": bool, "categories": list|None, "triggers": [...]}
    removed: set[str] = set()
    notes: list[str] = []
    T = _txt()

    for rule, cf, label in _fire(expert, q):
        for ing_id, w in rule.get("recommend", {}).items():
            weights[ing_id] = _cf_combine(weights.get(ing_id, 0.0), cf * w)
            triggers.setdefault(ing_id, []).append(label)
        for a in rule.get("avoid", []):
            cur = avoid.setdefault(a["id"], {"hard": False, "categories": a.get("categories"), "triggers": []})
            cur["hard"] |= a["hard"]
            cur["triggers"].append(label)
        removed.update(rule.get("remove", []))
        notes.extend(n for n in _loc(rule, "notes", []) if n not in notes)

    # an unscoped avoid also removes the ingredient from the recommendations
    removed |= {i for i, a in avoid.items() if not a["categories"]}
    weights = {i: w for i, w in weights.items() if i not in removed}

    ranked = sorted(weights, key=weights.get, reverse=True)
    pregnant = q.pregnant_or_breastfeeding
    ingredients = [_advice(i, p, triggers[i],
                           T["preg_bha"]
                           if pregnant and i == "salicylic_acid" else "")
                   for p, i in enumerate(ranked, 1)]
    avoid_out = [_advice(i, p, avoid[i]["triggers"],
                         T["hard"] if avoid[i]["hard"] else T["soft"])
                 for p, i in enumerate(avoid, 1)]

    if expert.refer_to_doctor and not any(c.code == "K13" and c.cf >= MIN_CF for c in expert.conclusions):
        notes.insert(0, T["refer"])
    # Severe grade but the referral CF stayed under the threshold (e.g. blurry photo / no face lowers
    # every visual fact): never stay silent on a severe finding, ask for a retake or a doctor.
    sev = max((c for c in expert.conclusions if c.category == "keparahan"), key=lambda c: c.cf, default=None)
    if sev and sev.code in ("K10", "K11") and not expert.refer_to_doctor:
        notes.insert(0, T["retake"])

    products = {c: _match_products(c, weights, avoid, q, top_k) for c in CATEGORIES}
    if db.enabled():
        links = db.get_links([p.product_id for ps in products.values() for p in ps])
        for p in (p for ps in products.values() for p in ps):
            p.links = links.get(p.product_id) or p.links
    for c, items in products.items():
        if not items:
            notes.append(T["empty"].format(cat=(CATEGORY_EN if _en() else CATEGORY_ID)[c]))

    return Recommendation(ingredients=ingredients, avoid=avoid_out, products=products,
                          routine=_routine(weights, products), notes=notes)


def _match_products(category: str, weights: dict[str, float], avoid: dict[str, dict],
                    q: Questionnaire, top_k: int) -> list[ProductMatch]:
    df = load_products()
    ings = load_rules()["ingredients"]
    ing_names = {i: _loc(ings[i], "name") for i in weights}
    T = _txt()
    scored = {i: w for i, w in weights.items() if category in ings[i].get("score_categories", [category])}
    best: dict[str, tuple[float, int, list[str]]] = {}
    sun_pos = _positions("sunscreen")
    frag_pos, alc_pos = _positions("fragrance"), _positions("drying_alcohol")

    for idx in df.index[df.category == category]:
        if category == "Suncare" and sun_pos[idx] is None:
            continue                                       # must actually contain a UV filter
        if q.avoid_fragrance and (frag_pos[idx] is not None or df.fragrance_free[idx] == "False"):
            continue
        skip, penalty = False, 0.0
        for a_id, a in avoid.items():
            if a["categories"] and category not in a["categories"]:
                continue
            if _positions(a_id)[idx] is not None:
                if a["hard"]:
                    skip = True
                    break
                penalty += SOFT_AVOID_PENALTY
        if skip:
            continue
        score, matched = 0.0, []
        for ing_id, w in scored.items():
            pos = _positions(ing_id)[idx]
            if pos is not None:
                score += w * _position_bonus(pos)
                matched.append(ing_id)
        score -= penalty
        if not matched or score <= 0:
            continue
        key = df.dedup_key[idx]
        if key not in best or score > best[key][0]:
            best[key] = (score, idx, matched)

    out = []
    for score, idx, matched in sorted(best.values(), key=lambda t: -t[0])[:top_k]:
        r = df.loc[idx]
        flags = []
        if frag_pos[idx] is None and r.fragrance_free != "False":
            flags.append(T["no_frag"])
        if alc_pos[idx] is None:
            flags.append(T["no_alc"])
        top = sorted(matched, key=lambda i: -weights[i])
        reason = T["reason"].format(all=", ".join(ing_names[i] for i in top), top=ing_names[top[0]],
                                    pos=_positions(top[0])[idx] + 1)
        if flags:
            reason += " " + ", ".join(flags).capitalize() + "."
        out.append(ProductMatch(product_id=r.product_id, links=_csv_links(r.url), brand=r.brand, name=r["name"], category=category, url=r.url, image_url=r.image_url,
                                matched_ingredients=[ing_names[i] for i in top], flags=flags,
                                score=round(score, 3), reason=reason))
    return out


def _routine(weights: dict[str, float], products: dict[str, list[ProductMatch]]) -> dict[str, list[str]]:
    has = weights.__contains__
    T = _txt()
    pagi = [T["am_clean"]]
    malam = [T["pm_clean"]]
    if has("antifungal"):
        malam.append(T["antifungal"])
    if has("benzoyl_peroxide"):
        pagi.append(T["bpo"])
    day_actives = [n for i, n in (("niacinamide", "niacinamide"), ("vitamin_c", T["vit_c"])) if has(i)]
    if day_actives:
        x = " / ".join(day_actives)
        pagi.append(T["serum"].format(x=x[:1].upper() + x[1:] if _en() else x))
    night = [n for i, n in (("retinoid_otc", "retinol/retinal"), ("salicylic_acid", "BHA"), ("azelaic_acid", "azelaic acid"),
                            ("aha", "AHA"), ("sulfur", "sulfur")) if has(i)]
    if night:
        malam.append(T["night"].format(x=" / ".join(night)))
    pagi.append(T["am_moist"])
    malam.append(T["pm_moist"])
    pagi.append(T["spf"])
    return {"pagi": pagi, "malam": malam}
