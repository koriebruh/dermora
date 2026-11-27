"""Build data/products/extra_products.csv: face skincare products that fill the catalog's active-ingredient gaps.

Sources
  1. Skinsort (Kaggle "19000+ Skincare Products Database of Skinsort", MIT):
     data/raw/skinsort/datasheet.csv. Kept: face skincare types, brands sold in Indonesia
     (= brands already in products.csv, plus VERIFIED_BRANDS below, checked by hand).
  2. data/products/manual_products.csv: hand-researched Indonesian products. Each row has the
     verbatim INCI list (`ingredients_raw`) and the `source_url` it was copied from.

Output columns = products.csv columns + product_id, source, source_url, available_in_id, notes.
Ingredients are normalized like scripts/build_datasets.py (lowercase, split on commas outside
parentheses, "|"-joined). Active detection reuses the recommender's own matcher.

Run:  uv run --no-sync python scripts/build_extra_products.py
"""

import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.recommend.recommender import _SIZE, load_rules, matches   # noqa: E402  (pandas-only, no ML imports)
from app.schemas import product_id                      # noqa: E402

PRODUCTS = ROOT / "data" / "products" / "products.csv"
MANUAL = ROOT / "data" / "products" / "manual_products.csv"
SKINSORT = ROOT / "data" / "raw" / "skinsort" / "datasheet.csv"
OUT = ROOT / "data" / "products" / "extra_products.csv"
KAGGLE_URL = "https://www.kaggle.com/datasets/kazireyazulhasan/19000-skincare-products-database-of-skinsort"

# Skinsort type -> (category, subcategory). Types not listed (body, hair, makeup, eye, lip, tools...) are dropped.
TYPE_MAP = {
    "Face Cleanser": ("Cleanser", "Face Wash"),
    "Makeup Remover": ("Cleanser", "Make Up Remover"),
    "Serum": ("Treatment", "Serum"),
    "Facial Treatment": ("Treatment", "Acne Treatment"),
    "Toner": ("Treatment", "Toner"),
    "Essence": ("Treatment", "Essence"),
    "Exfoliator": ("Treatment", "Scrub Or Exfoliator"),
    "Wet Mask": ("Treatment", "Face Mask"),
    "Sheet Mask": ("Treatment", "Face Mask"),
    "Overnight Mask": ("Treatment", "Face Mask"),
    "General Moisturizer": ("Moisturizer", "Cream or Lotion"),
    "Day Moisturizer": ("Moisturizer", "Cream or Lotion"),
    "Night Moisturizer": ("Moisturizer", "Cream or Lotion"),
    "Emulsion": ("Moisturizer", "Cream or Lotion"),
    "Oil": ("Moisturizer", "Face Oil"),
    "Sunscreen": ("Suncare", ""),
}

# Brands NOT in the Sociolla catalog, checked by hand to be sold in Indonesia through an official channel
# (checked 2026-11-26). Brand-level only: a given Skinsort SKU (often a US version) may not be sold in Indonesia.
VERIFIED_BRANDS = {
    "The Ordinary": "official Indonesia storefront https://theordinary.com/en-id/",
    "CeraVe": "official store CeraVe ID (PT L'Oreal Indonesia) https://www.tokopedia.com/ceraveindonesia",
    "La Roche-Posay": "Watsons Indonesia brand page https://www.watsons.co.id/all-brands/b/163118",
}
BRAND_ALIAS = {"garnierindonesia": "garnier", "etudehouse": "etude", "dearklairs": "klairs"}

# key_ingredients label -> recommender ingredient id (word-boundary matching from ingredient_rules.json),
# or a regex for labels the rules file has no entry for. Labels follow products.csv.
KEY_RULES = [
    ("Salicylic Acid", r"(?<![a-z])salicylic acid"),
    ("AHA", "aha"),
    ("Niacinamide", "niacinamide"),
    ("Retinol", r"(?<![a-z])retinol(?![a-z])"),
    ("Retinoid", r"retinal|retinaldehyde|retinoate|retinyl|tretinoin"),
    ("Adapalene", r"adapalene"),
    ("Benzoyl Peroxide", "benzoyl_peroxide"),
    ("Azelaic Acid", r"(?<![a-z])azelaic acid"),
    ("Potassium Azeloyl Diglycinate", r"potassium azeloyl diglycinate"),
    ("Sulfur", "sulfur"),
    ("Zinc Pyrithione", r"zinc pyrithione|pyrithione zinc"),
    ("Ketoconazole", r"ketoconazole"),
    ("Piroctone Olamine", r"piroctone olamine"),
    ("Selenium Sulfide", r"selenium sulfide"),
    ("Tea Tree", "tea_tree"),
    ("Vitamin C", "vitamin_c"),
    ("Ceramides", "ceramide"),
    ("Hyaluronic Acid", "hyaluronic_acid"),
    ("Panthenol", "panthenol"),
    ("Chemical UV Filter", r"octocrylene|homosalate|ethylhexyl salicylate|methoxycinnamate|octinoxate|avobenzone|"
                           r"butyl methoxydibenzoylmethane|triazine|triazone|hydroxybenzoyl hexyl benzoate|"
                           r"benzotriazolyl|sulfonic acid|drometrizole|oxybenzone|benzophenone-3"),
    ("Mineral UV Filter", r"zinc oxide|titanium dioxide"),
]
RULE_IDS = set(load_rules()["ingredients"])
GAP_LABELS = ["Benzoyl Peroxide", "Azelaic Acid", "Potassium Azeloyl Diglycinate", "Sulfur", "Zinc Pyrithione",
              "Ketoconazole", "Piroctone Olamine", "Selenium Sulfide", "Adapalene"]

DRYING_ALCOHOL = re.compile(r"^(alcohol(?! free)|alcohol denat|denatured alcohol|ethanol|sd alcohol|isopropyl alcohol)"
                            r"(?![a-z])")
FRAGRANCE = re.compile(r"(?<![a-z])(fragrance|parfum|perfume)(?![a-z])")
COLUMNS = ["brand", "name", "category", "subcategory", "key_ingredients", "ingredients", "alcohol_free",
           "fragrance_free", "url", "image_url", "product_id", "source", "source_url", "available_in_id", "notes"]


def norm(s: str) -> str:
    """Lowercase ASCII alphanumerics only ("L'Oréal Paris" -> "lorealparis")."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]", "", s)
    return BRAND_ALIAS.get(s, s)


def slug(s: str) -> str:
    """Skinsort URL slug: "Kiehl's" -> "kiehl-s", "Azelaic Acid Suspension 10%" -> "azelaic-acid-suspension-10"."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def split_ingredients(text):
    """Copy of scripts/build_datasets.py: split an INCI list on commas outside parentheses; lowercase, trim."""
    out, depth, cur = [], 0, []
    for ch in text:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth <= 0:
            out.append("".join(cur))
            cur, depth = [], 0
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [s.strip().strip(".").strip().lower() for s in out if s.strip().strip(".").strip()]


def repair_numeric(items):
    """Skinsort splits locants on their comma ("1", "2-hexanediol"): glue a bare number to the next item."""
    out = []
    for it in items:
        if out and re.fullmatch(r"\d+", out[-1]) and it[:1].isdigit():
            out[-1] += "," + it
        else:
            out.append(it)
    return out


def normalize_ingredients(text: str) -> str:
    return "|".join(repair_numeric(split_ingredients(text)))


def key_ingredients(ings: str) -> list[str]:
    out = []
    for label, rule in KEY_RULES:
        hit = matches(rule, ings) if rule in RULE_IDS else re.search(rule, ings) is not None
        if hit:
            out.append(label)
    return out


def flags(ings: str) -> tuple[str, str]:
    items = ings.split("|")
    alcohol_free = not any(DRYING_ALCOHOL.match(i) for i in items)
    frag = re.sub(r"fragrance[- ]free|no fragrance|without fragrance", "", ings)
    return str(alcohol_free), str(FRAGRANCE.search(frag) is None)


def dedup_key(brand: str, name: str) -> str:
    return " ".join((norm(brand) + " " + re.sub(_SIZE, " ", name.lower())).split())


def load_skinsort(brand_of: dict[str, str]) -> pd.DataFrame:
    s = pd.read_csv(SKINSORT, dtype=str, keep_default_na=False)
    s = s[s["type"].isin(TYPE_MAP) & (s["ingridients"].str.len() >= 3)]
    verified = {norm(b): (b, note) for b, note in VERIFIED_BRANDS.items()}
    rows = []
    for r in s.itertuples(index=False):
        bn = norm(r.brand)
        if bn in brand_of:
            brand, note = brand_of[bn], "brand in Sociolla catalog"
        elif bn in verified:
            brand, note = verified[bn][0], "brand sold in Indonesia: " + verified[bn][1]
        else:
            continue
        cat, sub = TYPE_MAP[r.type]
        rows.append({"brand": brand, "name": r.name.strip(), "category": cat, "subcategory": sub,
                     "ingredients": normalize_ingredients(r.ingridients), "url": "", "image_url": "",
                     "source": "skinsort",
                     "source_url": f"https://skinsort.com/products/{slug(r.brand)}/{slug(r.name)}",
                     "available_in_id": "True",
                     "notes": f"{note}; INCI from {KAGGLE_URL} (Skinsort type: {r.type})"})
    return pd.DataFrame(rows)


def load_manual() -> pd.DataFrame:
    if not MANUAL.exists():
        return pd.DataFrame()
    m = pd.read_csv(MANUAL, dtype=str, keep_default_na=False)
    missing = m[(m.source_url.str.strip() == "") | (m.ingredients_raw.str.strip() == "")]
    assert missing.empty, f"manual rows without source_url/ingredients: {missing.name.tolist()}"
    avail = m.availability_url.str.strip()
    return pd.DataFrame({
        "brand": m.brand.str.strip(), "name": m.name.str.strip(), "category": m.category.str.strip(),
        "subcategory": m.subcategory.str.strip(), "ingredients": m.ingredients_raw.map(normalize_ingredients),
        "url": m.get("url", ""), "image_url": m.get("image_url", ""), "source": "manual",
        "source_url": m.source_url.str.strip(), "available_in_id": "True",
        "notes": ("availability: " + avail + "; " + m.notes.str.strip()).str.strip("; "),
    })


def main():
    cat = pd.read_csv(PRODUCTS, dtype=str, keep_default_na=False)
    brand_of = {}
    for b in sorted(cat.brand.unique()):
        brand_of.setdefault(norm(b), b)
        brand_of.setdefault(norm(b).removesuffix("indonesia"), b)
    seen_ids = set(cat.apply(lambda r: product_id(r.brand, r["name"]), axis=1))
    seen_keys = set(cat.apply(lambda r: dedup_key(r.brand, r["name"]), axis=1))
    seen_formula = set(zip(cat.brand.map(norm), cat.ingredients))

    manual, skinsort = load_manual(), load_skinsort(brand_of)
    df = pd.concat([manual, skinsort], ignore_index=True)    # manual first: it wins duplicates
    n_in = df.source.value_counts().to_dict()
    df["product_id"] = [product_id(b, n) for b, n in zip(df.brand, df.name)]
    df["_key"] = [dedup_key(b, n) for b, n in zip(df.brand, df.name)]
    df["_formula"] = list(zip(df.brand.map(norm), df.ingredients))
    df = df[~df.product_id.isin(seen_ids) & ~df._key.isin(seen_keys) & ~df._formula.isin(seen_formula)]
    df = df.drop_duplicates("product_id").drop_duplicates("_key").drop_duplicates("_formula")

    df["key_ingredients"] = [str(key_ingredients(i)) for i in df.ingredients]
    df[["alcohol_free", "fragrance_free"]] = [flags(i) for i in df.ingredients]
    df = df.sort_values(["source", "brand", "name"], key=lambda s: s.str.lower())[COLUMNS]
    df.to_csv(OUT, index=False)

    print(f"wrote {OUT.relative_to(ROOT)}: {len(df)} rows (before dedup vs products.csv/each other: {n_in})")
    print("per source:", df.source.value_counts().to_dict())
    print("per category:", df.category.value_counts().to_dict())
    print("per source x category:\n", pd.crosstab(df.category, df.source).to_string())
    print("per gap active (rows whose INCI contains it; manual / skinsort):")
    for label in GAP_LABELS:
        has = df.key_ingredients.str.contains(f"'{label}'", regex=False)
        print(f"  {label:30s} {has.sum():4d}  ({(has & (df.source == 'manual')).sum()} / "
              f"{(has & (df.source == 'skinsort')).sum()})")


def _selfcheck():
    assert repair_numeric(["water", "1", "2-hexanediol", "glycerin"]) == ["water", "1,2-hexanediol", "glycerin"]
    assert normalize_ingredients("Water, Benzoyl Peroxide (5%), 1,2-Hexanediol") == \
        "water|benzoyl peroxide (5%)|1,2-hexanediol"
    assert flags("water|alcohol denat.|cetyl alcohol") == ("False", "True")
    assert flags("water|cetearyl alcohol|parfum") == ("True", "False")
    assert key_ingredients("water|benzoyl peroxide|sulfur|potassium azeloyl diglycinate") == \
        ["Benzoyl Peroxide", "Potassium Azeloyl Diglycinate", "Sulfur"]
    assert slug("Kiehl's") == "kiehl-s" and slug("Azelaic Acid Suspension 10%") == "azelaic-acid-suspension-10"


if __name__ == "__main__":
    _selfcheck()
    main()
