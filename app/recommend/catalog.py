"""Product catalogue behind /skincare: search, filter and page over the buyable products.

Built once per process from recommender.load_products() (Postgres or CSV) plus the per-ingredient
matches of the rules, so every request is a few numpy masks.
"""

import re
from functools import lru_cache
from urllib.parse import quote

import numpy as np

from app import db
from app.recommend import recommender as rec

# beneficial actives shown as filter chips and card chips (rule ids, in display order)
ACTIVES = ["niacinamide", "salicylic_acid", "benzoyl_peroxide", "azelaic_acid", "retinoid_otc", "aha", "sulfur",
           "tea_tree", "vitamin_c", "ceramide", "hyaluronic_acid", "panthenol", "sunscreen", "antifungal"]
SHORT = {"retinoid_otc": "Retinol / Retinal", "sunscreen": "Filter UV", "hyaluronic_acid": "Hyaluronic Acid",
         "aha": "AHA", "vitamin_c": "Vitamin C", "tea_tree": "Tea Tree"}
SHORT_EN = {"sunscreen": "UV filters", "antifungal": "Antifungal"}   # the only short names that differ in English
OFFICIAL = ("tokopedia", "blibli")
BPOM_SEARCH = "https://cekbpom.pom.go.id/all-produk?query="
HALAL_SEARCH = "https://bpjph.halal.go.id/cari/sertifikat?produk="
CAUTION_IDS = ["fragrance", "essential_oils", "drying_alcohol"]     # rule ingredients shown as cautions when present


def short_name(ing_id: str, lang: str = "id") -> str:
    """Chip label of a rule ingredient: SHORT override, else its rule name without the bracketed part."""
    ing = rec.load_rules()["ingredients"][ing_id]
    if lang == "en":
        name = SHORT_EN.get(ing_id) or SHORT.get(ing_id) or ing.get("name_en") or ing["name"]
    else:
        name = SHORT.get(ing_id) or ing["name"]
    return re.sub(r"\s*\(.*?\)", "", name)


def _links(df) -> dict:
    """product_id -> list[ProductLink]; DB links (trusted first) or the CSV retailer page."""
    if db.enabled():
        return db.get_links(df.product_id.tolist())
    return {pid: rec._csv_links(url) for pid, url in zip(df.product_id, df.url)}


@lru_cache(maxsize=1)
def catalog() -> dict:
    full = rec.load_products()
    masks = {i: np.array([p is not None for p in rec._positions(i)], dtype=bool) for i in rec.load_rules()["ingredients"]}
    masks["fragrance"] |= (full.fragrance_free == "False").to_numpy()
    masks["drying_alcohol"] |= (full.alcohol_free == "False").to_numpy()

    # one card per product: size variants share a dedup_key, their links are merged
    own = _links(full)
    by_key: dict[str, dict] = {}
    for pid, key in zip(full.product_id, full.dedup_key):
        for link in own.get(pid, []):
            by_key.setdefault(key, {}).setdefault(link.url, link)
    keep = ~full.dedup_key.duplicated().to_numpy()
    df = full[keep].reset_index(drop=True)
    masks = {i: m[keep] for i, m in masks.items()}
    links = [db.sort_links(list(by_key.get(k, {}).values())) for k in df.dedup_key]
    official = np.array([any(l.verified and l.marketplace in OFFICIAL for l in ls) for ls in links], dtype=bool)
    # BPOM/halal matches (scripts/match_bpom.py) join on dedup_key, so a card keeps them whichever variant it shows
    regs = db.get_registrations() if db.enabled() else {}
    reg_by_key: dict[str, dict] = {}
    for pid, key in zip(full.product_id, full.dedup_key):
        if pid in regs:
            reg_by_key.setdefault(key, regs[pid])
    key_idx = {k: i for i, k in enumerate(df.dedup_key)}
    quality = [{"bpom": None, "halal": None, **reg_by_key.get(k, {}), "official_store": bool(o)}
               for k, o in zip(df.dedup_key, official)]

    # default order: official store first, then with a photo, then A-Z
    order = np.lexsort((df.name.str.lower().to_numpy(), df.brand.str.lower().to_numpy(),
                        (df.image_url == "").to_numpy(), ~official))
    order_az = np.lexsort((df.name.str.lower().to_numpy(), df.brand.str.lower().to_numpy()))
    return {"df": df, "links": links, "masks": masks, "official": official, "quality": quality,
            "index": {pid: key_idx[k] for pid, k in zip(full.product_id, full.dedup_key)},   # variant id -> card
            "order": order, "order_az": order_az,
            "text": (df.brand + " " + df.name).str.lower().to_numpy(dtype=str),
            "category": df.category.to_numpy(dtype=str),
            "stats": {"products": len(df), "brands": int(df.brand.str.lower().nunique()),
                      "verified_links": sum(l.verified for ls in links for l in ls)}}


def search(q: str = "", category: str = "", ingredient: str = "", no_fragrance: bool = False,
           no_alcohol: bool = False, official_only: bool = False, page: int = 1, per_page: int = 24,
           sort: str = "relevance", lang: str = "id") -> dict:
    """sort: "relevance" (official store, then with photo, then A-Z) or "az" (brand, then name). lang: label language."""
    c = catalog()
    n = len(c["df"])
    base = np.ones(n, dtype=bool)
    for word in q.lower().split():
        base &= np.char.find(c["text"], word) >= 0
    if no_fragrance:
        base &= ~c["masks"]["fragrance"]
    if no_alcohol:
        base &= ~c["masks"]["drying_alcohol"]
    if official_only:
        base &= c["official"]
    cat_mask = c["category"] == category if category else np.ones(n, dtype=bool)
    ing_mask = c["masks"][ingredient] if ingredient else np.ones(n, dtype=bool)
    hit = base & cat_mask & ing_mask

    # facets count everything except their own filter, so a chip shows what clicking it would give
    by_ing = base & ing_mask
    categories = {k: int((by_ing & (c["category"] == k)).sum()) for k in rec.CATEGORIES}
    by_cat = base & cat_mask
    ingredients = {i: int((by_cat & c["masks"][i]).sum()) for i in ACTIVES}

    order = c["order_az"] if sort == "az" else c["order"]
    rows = order[hit[order]]
    total = len(rows)
    df = c["df"]
    items = []
    for idx in rows[(page - 1) * per_page: page * per_page]:
        r = df.iloc[idx]
        items.append({
            "product_id": r.product_id, "brand": r.brand, "name": r["name"], "category": r.category,
            "image_url": r.image_url, "url": r.url,
            "matched_ingredients": [short_name(i, lang) for i in ACTIVES if c["masks"][i][idx]],
            "links": [l.model_dump() for l in c["links"][idx]],
            "quality": c["quality"][idx],
        })
    return {"total": total, "page": page, "per_page": per_page, "items": items,
            "facets": {"categories": categories, "ingredients": ingredients},
            "ingredient_names": {i: short_name(i, lang) for i in ACTIVES}, "stats": c["stats"]}


def halal_query(brand: str, name: str) -> str:
    """BPJPH's search ANDs every word, so keep letters-only words (no sizes, SPF, PA+++): brand + first 4 of the name."""
    words = [w for w in re.sub(r"[^\w ]", " ", name).split()
             if not re.search(r"\d", w) and w.lower() not in {"spf", "pa", "ml", "gr", "g"}
             and w.lower() not in brand.lower().split()]
    return " ".join([brand, *words[:4]])


def _loc(d: dict, key: str, lang: str) -> str:
    return (d.get(key + "_en") or d.get(key, "")) if lang == "en" else d.get(key, "")


def detail(product_id: str, lang: str = "id") -> dict | None:
    """Everything the product dialog shows; None for an unknown id (size variants resolve to their card)."""
    c = catalog()
    idx = c["index"].get(product_id)
    if idx is None:
        return None
    r = c["df"].iloc[idx]
    rules = rec.load_rules()
    ings = rules["ingredients"]
    has = lambda i: bool(c["masks"][i][idx])                             # noqa: E731
    actives = [{"id": i, "name": short_name(i, lang), "reason": _loc(ings[i], "reason", lang),
                "caution": _loc(ings[i], "caution", lang)} for i in ACTIVES if has(i)]
    cautions = []
    for rule in rules["rules"]:                         # pregnancy: the avoid list of the pregnant/breastfeeding rule
        if "pregnant_or_breastfeeding" not in rule.get("if_answer", {}):
            continue
        for a in rule.get("avoid", []):
            if has(a["id"]) and (not a.get("categories") or r.category in a["categories"]):
                cautions.append({"kind": "pregnancy", "id": a["id"], "name": _loc(ings[a["id"]], "name", lang),
                                 "text": _loc(ings[a["id"]], "reason", lang)})
    for i in CAUTION_IDS:
        if has(i):
            cautions.append({"kind": "alcohol" if i == "drying_alcohol" else "fragrance", "id": i,
                             "name": _loc(ings[i], "name", lang), "text": _loc(ings[i], "reason", lang)})
    q = c["quality"][idx]
    return {
        "product_id": r.product_id, "brand": r.brand, "name": r["name"], "category": r.category,
        "image_url": r.image_url, "url": r.url,
        "ingredients": [x.strip() for x in r.ingredients.split("|") if x.strip()],
        "actives": actives,
        "flags": {"fragrance_free": not has("fragrance") and not has("essential_oils"),
                  "alcohol_free": not has("drying_alcohol")},
        "cautions": cautions,
        "quality": q,
        "links": [l.model_dump() for l in c["links"][idx]],
        "check_links": {
            "bpom": BPOM_SEARCH + quote(q["bpom"]["number"] if q["bpom"] else r["name"]),
            "halal": (q["halal"] or {}).get("url") or HALAL_SEARCH + quote(halal_query(r.brand, r["name"]))},
    }
