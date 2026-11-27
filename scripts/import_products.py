"""Idempotent upsert of the product catalog CSVs into Postgres (DATABASE_URL).

    set -a; . ./.env; set +a
    uv run --no-sync python scripts/import_products.py [--data-dir data/products]

Files (optional ones are skipped when missing):
  products.csv        Sociolla/BeautyHaul catalog; its `url` becomes a product_links row
  extra_products.csv  same columns + product_id, source, source_url, available_in_id
  links.csv           product_id, brand, name, marketplace, store_name, store_badge, url, price_idr, checked_at, verified, notes
  brand_stores.csv    brand, marketplace, store_name, store_badge, store_url, verified, checked_at
"""

import argparse
import ast
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import connect                       # noqa: E402
from app.schemas import product_id               # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "app" / "db" / "schema.sql"
CATEGORIES = ("Cleanser", "Treatment", "Moisturizer", "Suncare")
RETAILERS = {"sociolla.com": ("sociolla", "Sociolla"), "beautyhaul.com": ("beautyhaul", "BeautyHaul"),
             "shopee.co.id": ("shopee", "Shopee"), "tokopedia.com": ("tokopedia", "Tokopedia"),
             "blibli.com": ("blibli", "Blibli")}

UPSERT_PRODUCT = """
INSERT INTO products (product_id, brand, name, category, subcategory, ingredients, key_ingredients, alcohol_free,
                      fragrance_free, image_url, source, source_url, available_in_id, updated_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, now())
ON CONFLICT (product_id) DO UPDATE SET
  brand = EXCLUDED.brand, name = EXCLUDED.name, category = EXCLUDED.category,
  subcategory = coalesce(nullif(EXCLUDED.subcategory, ''), products.subcategory),
  ingredients = CASE WHEN cardinality(EXCLUDED.ingredients) > 0 THEN EXCLUDED.ingredients ELSE products.ingredients END,
  key_ingredients = CASE WHEN cardinality(EXCLUDED.key_ingredients) > 0 THEN EXCLUDED.key_ingredients
                         ELSE products.key_ingredients END,
  alcohol_free = coalesce(EXCLUDED.alcohol_free, products.alcohol_free),
  fragrance_free = coalesce(EXCLUDED.fragrance_free, products.fragrance_free),
  image_url = coalesce(nullif(EXCLUDED.image_url, ''), products.image_url),
  source = EXCLUDED.source,
  source_url = coalesce(nullif(EXCLUDED.source_url, ''), products.source_url),
  available_in_id = coalesce(EXCLUDED.available_in_id, products.available_in_id),
  updated_at = now()"""

UPSERT_LINK = """
INSERT INTO product_links (product_id, marketplace, store_name, store_badge, url, price_idr, checked_at, verified, notes)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (url) DO UPDATE SET
  product_id = EXCLUDED.product_id, marketplace = EXCLUDED.marketplace, store_name = EXCLUDED.store_name,
  store_badge = EXCLUDED.store_badge, price_idr = coalesce(EXCLUDED.price_idr, product_links.price_idr),
  checked_at = coalesce(EXCLUDED.checked_at, product_links.checked_at),
  verified = EXCLUDED.verified,
  notes = coalesce(nullif(EXCLUDED.notes, ''), product_links.notes)"""

UPSERT_STORE = """
INSERT INTO brand_stores (brand, marketplace, store_name, store_badge, store_url, verified, checked_at)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (store_url) DO UPDATE SET
  brand = EXCLUDED.brand, marketplace = EXCLUDED.marketplace, store_name = EXCLUDED.store_name,
  store_badge = EXCLUDED.store_badge, verified = EXCLUDED.verified, checked_at = EXCLUDED.checked_at"""


def read(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path, dtype=str, keep_default_na=False).map(str.strip) if path.exists() else None


def to_bool(s: str) -> bool | None:
    s = s.lower()
    return True if s in ("true", "1", "yes", "y") else False if s in ("false", "0", "no", "n") else None


def to_int(s: str) -> int | None:
    try:
        return int(float(s.replace(",", ""))) if s else None
    except ValueError:
        return None


def to_date(s: str) -> str | None:
    try:
        return date.fromisoformat(s).isoformat() if s else None
    except ValueError:
        print(f"  bad checked_at {s!r} (want YYYY-MM-DD), stored as NULL")
        return None


def to_list(s: str) -> list[str]:
    try:
        v = ast.literal_eval(s) if s.startswith("[") else s.split("|") if s else []
    except (ValueError, SyntaxError):
        v = s.split("|")
    return [str(x).strip() for x in v]


def retailer(url: str) -> tuple[str, str] | None:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return next((v for d, v in RETAILERS.items() if host == d or host.endswith("." + d)), None)


def col(r, name: str, default: str = "") -> str:
    return r.get(name, default) or default


def import_products(cur, df: pd.DataFrame, default_source: str | None) -> tuple[int, list[tuple]]:
    rows, links = [], []
    for r in df.to_dict("records"):
        if not r["brand"] or not r["name"] or r["category"] not in CATEGORIES:
            print(f"  skip product (missing brand/name or category not in {CATEGORIES}): {r['brand']} | {r['name']}")
            continue
        pid = product_id(r["brand"], r["name"])
        if col(r, "product_id") and r["product_id"] != pid:
            print(f"  product_id {r['product_id']} != product_id(brand, name) {pid}, using the latter: {r['name']}")
        shop = retailer(r["url"]) if r.get("url") else None
        source = col(r, "source") or default_source or (shop[0] if shop else "manual")
        source_url = col(r, "source_url") or r.get("url", "")
        avail = to_bool(col(r, "available_in_id")) if "available_in_id" in r else (True if shop else None)
        # ingredients are kept item-for-item (also empty items) so the "|"-joined string round-trips exactly
        ings = r["ingredients"].split("|") if r["ingredients"] else []
        rows.append((pid, r["brand"], r["name"], r["category"], col(r, "subcategory"), ings,
                     to_list(col(r, "key_ingredients")), to_bool(col(r, "alcohol_free")),
                     to_bool(col(r, "fragrance_free")), col(r, "image_url"), source, source_url, avail))
        if shop:     # a retailer product page is a buy link; other urls (skinsort, brand sites) go via links.csv
            links.append((pid, shop[0], shop[1], "Official site", r["url"], None, None, False, "from catalog csv"))
    cur.executemany(UPSERT_PRODUCT, rows)
    return len(rows), links


def main(data_dir: Path = ROOT / "data" / "products") -> dict[str, int]:
    summary: dict[str, int] = {}
    with connect() as conn, conn.cursor() as cur:
        cur.execute(SCHEMA.read_text())
        links: list[tuple] = []
        for fname, source in (("products.csv", None), ("extra_products.csv", None)):
            df = read(data_dir / fname)
            if df is not None:
                n, ls = import_products(cur, df, source)
                summary[f"{fname} rows"] = n
                links += ls

        df = read(data_dir / "links.csv")
        if df is not None:
            for r in df.to_dict("records"):
                if not r.get("url"):
                    continue
                pid = col(r, "product_id") or product_id(r.get("brand", ""), r.get("name", ""))
                links.append((pid, (col(r, "marketplace") or "other").lower(), col(r, "store_name"),
                              col(r, "store_badge"), r["url"], to_int(col(r, "price_idr")),
                              to_date(col(r, "checked_at")), bool(to_bool(col(r, "verified"))), col(r, "notes")))

        known = {p for (p,) in cur.execute("SELECT product_id FROM products").fetchall()}
        ok = [l for l in links if l[0] in known]
        for l in links:
            if l[0] not in known:
                print(f"  skip link, unknown product_id {l[0]}: {l[4]}")
        cur.executemany(UPSERT_LINK, list({l[4]: l for l in ok}.values()))   # last row per url wins
        summary["links upserted"], summary["links skipped (unknown product)"] = len(ok), len(links) - len(ok)

        df = read(data_dir / "brand_stores.csv")
        if df is not None:
            rows = [(r["brand"], (col(r, "marketplace") or "other").lower(), col(r, "store_name"), col(r, "store_badge"),
                     r["store_url"], bool(to_bool(col(r, "verified"))), to_date(col(r, "checked_at")))
                    for r in df.to_dict("records") if r.get("brand") and r.get("store_url")]
            cur.executemany(UPSERT_STORE, rows)
            summary["brand_stores rows"] = len(rows)

        for t in ("products", "product_links", "brand_stores"):
            summary[f"table {t}"] = cur.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    for k, v in summary.items():
        print(f"{k:35s} {v}")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=ROOT / "data" / "products")
    main(ap.parse_args().data_dir)
