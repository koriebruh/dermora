"""Tools the consultation model may call (OpenAI function-calling format). They only READ the app's own
data, so answers are grounded in the same knowledge as the analysis. Each returns a small JSON-able dict."""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from app.recommend.recommender import load_products, load_rules, matches, recommend
from app.schemas import CONCLUSIONS, Conclusion, ExpertResult, Questionnaire, conclusion_name

KB = Path(__file__).resolve().parents[1] / "expert" / "knowledge_base.json"


@lru_cache(maxsize=1)
def _kb() -> dict:
    return json.loads(KB.read_text(encoding="utf-8"))


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def get_ingredient(name: str) -> dict:
    """Ingredient facts from ingredient_rules.json, matched by id, name or INCI term."""
    rules = load_rules()
    q = _norm(name)
    for iid, ing in rules["ingredients"].items():
        hay = [_norm(iid), _norm(ing["name"])] + [_norm(t) for t in ing.get("match_terms", [])]
        if any(q and (q in h or h in q) for h in hay if h):
            rec_for = [r.get("if_conclusion") for r in rules["rules"] if iid in r.get("recommend", {})]
            avoid_for = [r.get("if_conclusion") for r in rules["rules"] if iid in r.get("avoid", {})]
            return {"id": iid, "name": ing["name"], "fungsi": ing.get("reason", ""), "perhatian": ing.get("caution", ""),
                    "dianjurkan_untuk": sorted({CONCLUSIONS[c][1] for c in rec_for if c in CONCLUSIONS}),
                    "dihindari_untuk": sorted({CONCLUSIONS[c][1] for c in avoid_for if c in CONCLUSIONS}),
                    "sumber": rules["sources"].get(ing.get("source", ""), ing.get("source", ""))}
    return {"error": f"bahan '{name}' tidak ada di kamus", "bahan_tersedia": [i["name"] for i in rules["ingredients"].values()]}


def search_products(query: str = "", ingredient: str = "", category: str = "", no_fragrance: bool = False, limit: int = 5) -> dict:
    """Products from the app's catalogue (only buyable ones), optionally containing an ingredient."""
    df = load_products()
    if query:
        q = query.lower()
        df = df[df.brand.str.lower().str.contains(q, regex=False) | df.name.str.lower().str.contains(q, regex=False)]
    if category:
        df = df[df.category.str.lower().str.contains(category.lower(), regex=False)]
    if ingredient:
        ing = get_ingredient(ingredient)
        if "id" not in ing:
            return ing
        df = df[[matches(ing["id"], s) for s in df.ingredients]]
    if no_fragrance:
        df = df[~df.ingredients.str.contains(r"fragrance|parfum|perfume", case=False, regex=True)]
    rows = df.head(max(1, min(int(limit), 8)))
    return {"jumlah_cocok": int(len(df)),
            "produk": [{"brand": r.brand, "nama": r.name, "kategori": r.category, "url": r.url} for r in rows.itertuples()]}


def get_conclusion(code: str) -> dict:
    """Description and advice of an expert-system conclusion (K01-K13)."""
    code = code.strip().upper()
    c = _kb().get("conclusions", {}).get(code)
    if not c or code not in CONCLUSIONS:
        return {"error": "kode tidak dikenal", "kode_tersedia": {k: v[1] for k, v in CONCLUSIONS.items()}}
    return {"kode": code, "nama": CONCLUSIONS[code][1], "kategori": CONCLUSIONS[code][2],
            "penjelasan": c.get("description", ""), "saran": c.get("advice", "")}


def _rec_out(rec, per_cat: int = 2) -> dict:
    """Compact JSON of a Recommendation (the result page's object) for the model."""
    return {
        "dianjurkan": [{"bahan": i.name, "alasan": i.reason[:240], "perhatian": i.caution[:200]} for i in rec.ingredients[:7]],
        "dihindari": [{"bahan": i.name, "alasan": i.caution[:200]} for i in rec.avoid],
        "produk": {c: [{"brand": p.brand, "nama": p.name, "url": p.url, "bahan_cocok": p.matched_ingredients,
                        "link_lain": [l.url for l in p.links if l.url != p.url][:2]} for p in ps[:per_cat]]
                   for c, ps in rec.products.items()},
        "rutinitas": rec.routine,
        "catatan": rec.notes,
    }


def recommend_for_conclusions(codes: list[str], percents: list[float] | None = None,
                              skin_type: Literal["oily", "dry", "normal", "combination", "unknown"] = "unknown",
                              sensitive: bool = False, pregnant_or_breastfeeding: bool = False,
                              avoid_fragrance: bool = False) -> dict:
    """Run the SAME recommender as the result page (app/recommend/recommender.py) for expert-system
    conclusion codes (K01-K13), each with its certainty in percent (default 100)."""
    codes = [str(c).strip().upper() for c in codes][:13]
    bad = [c for c in codes if c not in CONCLUSIONS]
    if bad or not codes:
        return {"error": f"kode tidak dikenal: {bad}", "kode_tersedia": {k: v[1] for k, v in CONCLUSIONS.items()}}
    pct = [max(0.0, min(100.0, float(p))) for p in (percents or [])] + [100.0] * len(codes)
    concl = [Conclusion(code=c, name=conclusion_name(c), category=CONCLUSIONS[c][2], cf=p / 100, percent=p, description="")
             for c, p in zip(codes, pct)]
    expert = ExpertResult(facts={}, fact_names={}, fired_rules=[], trace=[], refer_to_doctor="K13" in codes,
                          conclusions=sorted(concl, key=lambda c: -c.cf))
    q = Questionnaire(skin_type=skin_type, sensitive=sensitive, pregnant_or_breastfeeding=pregnant_or_breastfeeding,
                      avoid_fragrance=avoid_fragrance)
    return _rec_out(recommend(expert, q))


def beginner_routine() -> dict:
    """Basic routine (cleanser, moisturiser, sunscreen) from the recommender's own routine text plus gentle catalogue
    products: fragrance-free cleanser, ceramide moisturiser, sunscreen with a UV filter."""
    rec = recommend(ExpertResult(facts={}, fact_names={}, fired_rules=[], conclusions=[], trace=[]), Questionnaire())
    pick = lambda **kw: search_products(no_fragrance=True, limit=2, **kw)["produk"]
    notes = [n for n in rec.notes if not n.startswith(("Tidak ditemukan produk", "No matching"))]  # we add products below
    return {"rutinitas": rec.routine, "catatan": notes,
            "produk": {"Cleanser": pick(category="Cleanser"), "Moisturizer": pick(category="Moisturizer", ingredient="ceramide"),
                       "Suncare": pick(category="Suncare", ingredient="sunscreen")}}


SPECS = [
    {"type": "function", "function": {"name": "get_ingredient", "description": "Fungsi, perhatian, kecocokan, dan sumber ilmiah sebuah bahan aktif skincare dari kamus aplikasi.",
     "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "nama bahan, mis. niacinamide, salicylic acid, benzoyl peroxide"}}, "required": ["name"]}}},
    {"type": "function", "function": {"name": "search_products", "description": "Cari produk skincare yang dijual di Indonesia dari katalog aplikasi.",
     "parameters": {"type": "object", "properties": {
         "query": {"type": "string", "description": "merek atau nama produk"}, "ingredient": {"type": "string", "description": "bahan aktif yang harus ada"},
         "category": {"type": "string", "description": "mis. Cleanser, Treatment, Moisturizer, Suncare"},
         "no_fragrance": {"type": "boolean"}, "limit": {"type": "integer", "minimum": 1, "maximum": 8}}}}},
    {"type": "function", "function": {"name": "get_conclusion", "description": "Penjelasan dan saran untuk kode kesimpulan sistem pakar (K01-K13).",
     "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}}},
    {"type": "function", "function": {"name": "recommend_for_conclusions", "description": "Rekomendasi bahan dianjurkan/dihindari, produk, dan rutinitas pagi/malam dari mesin rekomendasi aplikasi (sama dengan halaman hasil) untuk kode kesimpulan sistem pakar.",
     "parameters": {"type": "object", "properties": {
         "codes": {"type": "array", "items": {"type": "string", "pattern": "^K\\d{2}$"}, "description": "kode kesimpulan, mis. [\"K02\", \"K09\"]"},
         "percents": {"type": "array", "items": {"type": "number", "minimum": 0, "maximum": 100}, "description": "keyakinan tiap kode (%), urutan sama dengan codes"},
         "skin_type": {"type": "string", "enum": ["oily", "dry", "normal", "combination", "unknown"]},
         "sensitive": {"type": "boolean"}, "pregnant_or_breastfeeding": {"type": "boolean"}, "avoid_fragrance": {"type": "boolean"}},
         "required": ["codes"]}}},
    {"type": "function", "function": {"name": "beginner_routine", "description": "Rutinitas dasar pemula (pembersih, pelembap, tabir surya) dari aplikasi beserta contoh produk dari katalog.",
     "parameters": {"type": "object", "properties": {}}}},
]
FUNCS = {"get_ingredient": get_ingredient, "search_products": search_products, "get_conclusion": get_conclusion,
         "recommend_for_conclusions": recommend_for_conclusions, "beginner_routine": beginner_routine}


def call(name: str, arguments: str) -> dict:
    fn = FUNCS.get(name)
    if fn is None:
        return {"error": f"tool {name} tidak ada"}
    try:
        args = json.loads(arguments or "{}")
        return fn(**{k: v for k, v in args.items() if k in fn.__code__.co_varnames})
    except Exception as e:  # a bad argument from the model must not crash the request
        return {"error": f"argumen tidak valid: {type(e).__name__}"}
