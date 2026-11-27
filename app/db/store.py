"""Read access to the product catalog. Active only when env DATABASE_URL is set."""

import os
from datetime import date
from functools import lru_cache
from typing import get_args

import pandas as pd
import psycopg

from app.schemas import ProductLink

MARKETPLACES = set(get_args(ProductLink.model_fields["marketplace"].annotation))
TRUSTED_BADGES = ("shopee mall", "official store", "mall", "official site")
BRAND_STORE_BADGE = "Toko resmi brand"     # suffix on brand-level fallback links


def enabled() -> bool:
    return bool(os.environ.get("DATABASE_URL"))


def connect(**kw) -> psycopg.Connection:
    # prepare_threshold=None: no server-side prepared statements, which break behind a transaction-mode pooler
    # (Neon's pooled DATABASE_URL on Vercel); harmless on a direct connection.
    return psycopg.connect(os.environ["DATABASE_URL"], **{"connect_timeout": 10, "prepare_threshold": None, **kw})


def _bool_str(v: bool | None) -> str:
    return "" if v is None else str(v)     # same strings as products.csv ("True"/"False"/"")


@lru_cache(maxsize=1)
def get_products() -> pd.DataFrame:
    """Whole catalog in the column shape of products.csv (all strings) + product_id. Cached per process."""
    with connect() as conn:
        rows = conn.execute("""
            SELECT p.product_id, p.brand, p.name, p.category, p.subcategory, p.key_ingredients, p.ingredients,
                   p.alcohol_free, p.fragrance_free,
                   coalesce(nullif(p.source_url, ''),
                            (SELECT l.url FROM product_links l WHERE l.product_id = p.product_id ORDER BY l.id LIMIT 1),
                            '') AS url,
                   p.image_url,
                   EXISTS (SELECT 1 FROM product_links l WHERE l.product_id = p.product_id
                           AND l.marketplace IN ('shopee', 'tokopedia', 'blibli', 'sociolla', 'beautyhaul', 'official'))
                       AS buyable
            FROM products p ORDER BY p.source, p.brand, p.name""").fetchall()
    cols = ["product_id", "brand", "name", "category", "subcategory", "key_ingredients", "ingredients",
            "alcohol_free", "fragrance_free", "url", "image_url", "buyable"]
    df = pd.DataFrame(rows, columns=cols)
    df["key_ingredients"] = df.key_ingredients.map(str)
    df["ingredients"] = df.ingredients.map("|".join)
    for c in ("alcohol_free", "fragrance_free"):
        df[c] = df[c].map(_bool_str)
    return df


def _link(marketplace, store_name, store_badge, url, price_idr, checked_at, verified) -> ProductLink:
    m = (marketplace or "").strip().lower()
    return ProductLink(marketplace=m if m in MARKETPLACES else "other", store_name=store_name or "",
                       store_badge=store_badge or "", url=url, price_idr=price_idr,
                       checked_at=checked_at.isoformat() if checked_at else None, verified=bool(verified))


def sort_links(links: list[ProductLink]) -> list[ProductLink]:
    """Verified first, then trusted badges (Shopee Mall / Official Store / Mall / Official site), then cheapest."""
    def key(l: ProductLink):
        badge = l.store_badge.lower()
        trusted = any(badge.startswith(t) for t in TRUSTED_BADGES)
        return (not l.verified, not trusted, l.price_idr is None, l.price_idr or 0)
    return sorted(links, key=key)


def get_links(product_ids: list[str]) -> dict[str, list[ProductLink]]:
    """product_id -> ordered links. Products without own links get their brand's official stores."""
    ids = list(dict.fromkeys(product_ids))
    if not ids:
        return {}
    with connect() as conn:
        own = conn.execute("""
            SELECT product_id, marketplace, store_name, store_badge, url, price_idr, checked_at, verified
            FROM product_links WHERE product_id = ANY(%s)""", (ids,)).fetchall()
        brand = conn.execute("""
            SELECT p.product_id, s.marketplace, s.store_name,
                   CASE WHEN s.store_badge = '' THEN %s ELSE s.store_badge || ' · ' || %s END,
                   s.store_url, NULL::int, s.checked_at, s.verified
            FROM products p JOIN brand_stores s ON lower(s.brand) = lower(p.brand)
            WHERE p.product_id = ANY(%s)
              AND NOT EXISTS (SELECT 1 FROM product_links l WHERE l.product_id = p.product_id)""",
                             (BRAND_STORE_BADGE, BRAND_STORE_BADGE, ids)).fetchall()
    out: dict[str, list[ProductLink]] = {i: [] for i in ids}
    for pid, *r in own + brand:
        out[pid].append(_link(*r))
    return {i: sort_links(ls) for i, ls in out.items()}


def get_registrations() -> dict[str, dict]:
    """product_id -> BPOM/halal match from scripts/match_bpom.py (confident matches of registrations BPOM listed as
    valid when checked; `renewal` = past the expiry date but inside BPOM's renewal grace period). Empty when the
    table does not exist yet."""
    with connect() as conn:
        if conn.execute("SELECT to_regclass('product_registrations')").fetchone()[0] is None:
            return {}
        rows = conn.execute("""
            SELECT product_id, bpom_number, bpom_name, registrant, valid_until, bpom_url,
                   halal_cert, halal_name, halal_issued, halal_url
            FROM product_registrations
            WHERE status = 'matched' AND bpom_number IS NOT NULL""").fetchall()
    out = {}
    for pid, num, name, reg, until, url, hcert, hname, hissued, hurl in rows:
        out[pid] = {
            "bpom": {"number": num, "name": name, "registrant": reg,
                     "valid_until": until.isoformat() if until else None,
                     "renewal": bool(until and until < date.today()), "url": url},
            "halal": {"cert": hcert, "name": hname, "issued": hissued.isoformat() if hissued else None,
                      "url": hurl} if hcert else None}
    return out
