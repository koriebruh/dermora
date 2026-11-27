"""Product database. DB tests skip unless DATABASE_URL points at a reachable Postgres."""

import os

import pytest

from app import db
from app.recommend import recommender
from app.schemas import CONCLUSIONS, Conclusion, ExpertResult, ProductLink, Questionnaire, product_id
from scripts import import_products

BRAND = "__test__ brand"


def _expert(**cfs) -> ExpertResult:
    cs = [Conclusion(code=k, name=CONCLUSIONS[k][1], category=CONCLUSIONS[k][2], cf=v, percent=v * 100, description="")
          for k, v in cfs.items()]
    return ExpertResult(facts={}, fact_names={}, fired_rules=[], conclusions=cs, trace=[])


def _reload():
    db.get_products.cache_clear()
    recommender.load_products.cache_clear()
    recommender._positions.cache_clear()     # row indexes into load_products(): clear together


def _all(rec):
    return [p for ps in rec.products.values() for p in ps]


def test_sort_links():
    L = lambda url, **kw: ProductLink(marketplace="shopee", store_name="s", url=url, **kw)
    links = [L("cheap-random", price_idr=10_000), L("mall", store_badge="Shopee Mall", price_idr=90_000),
             L("noprice"), L("verified", verified=True, price_idr=99_000),
             L("official", store_badge="Official Store", price_idr=50_000)]
    assert [l.url for l in db.sort_links(links)] == ["verified", "official", "mall", "cheap-random", "noprice"]


def test_csv_mode_has_product_id_and_link(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _reload()
    try:
        ps = _all(recommender.recommend(_expert(K01=0.8), Questionnaire()))
    finally:
        _reload()
    assert ps
    for p in ps:
        assert p.product_id == product_id(p.brand, p.name)
        assert p.links and p.links[0].url == p.url and p.links[0].marketplace in ("sociolla", "beautyhaul")


# ---------- needs Postgres ----------

@pytest.fixture(scope="module")
def conn():
    if not os.environ.get("DATABASE_URL"):
        pytest.skip("DATABASE_URL not set")
    try:
        c = db.connect(connect_timeout=2, autocommit=True)
    except Exception as e:                       # noqa: BLE001
        pytest.skip(f"database unreachable: {e}")
    yield c
    c.execute("DELETE FROM products WHERE brand = %s", (BRAND,))        # links cascade
    c.execute("DELETE FROM brand_stores WHERE brand = %s", (BRAND,))
    c.close()


@pytest.fixture(scope="module")
def test_data(conn, tmp_path_factory):
    d = tmp_path_factory.mktemp("products")
    head = "brand,name,category,subcategory,key_ingredients,ingredients,alcohol_free,fragrance_free,url,image_url"
    (d / "products.csv").write_text(
        f"{head}\n{BRAND},Linked Gel,Treatment,,[],water|glycerin,True,True,https://www.sociolla.com/x/__test__-1,\n")
    (d / "extra_products.csv").write_text(
        f"{head},product_id,source,source_url,available_in_id\n"
        f"{BRAND},Storeless Cream,Moisturizer,,[],water,,,,,,manual,https://example.com/__test__-2,true\n"
        f"{BRAND},Bad Category,Serum,,[],water,,,,,,manual,https://example.com/__test__-3,\n")  # skipped
    pid = product_id(BRAND, "Linked Gel")
    (d / "links.csv").write_text(
        "product_id,brand,name,marketplace,store_name,store_badge,url,price_idr,checked_at,verified,notes\n"
        f"{pid},,,Shopee,Toko A,,https://shopee.co.id/__test__-a,20000,2026-11-01,false,\n"
        f",{BRAND},Linked Gel,tokopedia,Toko B,Official Store,https://tokopedia.com/__test__-b,150000.0,2026-11-01,true,\n"
        f"{pid},,,blibli,Toko C,,https://blibli.com/__test__-c,30000,26/11/2026,false,\n"   # bad date -> NULL
        f"deadbeefdeadbeef,,,shopee,X,,https://shopee.co.id/__test__-orphan,,,,\n")
    (d / "brand_stores.csv").write_text(
        "brand,marketplace,store_name,store_badge,store_url,verified,checked_at\n"
        f"{BRAND},shopee,Test Official,Shopee Mall,https://shopee.co.id/__test__-store,true,2026-11-01\n")
    return d


def _counts(conn):
    return conn.execute("""SELECT (SELECT count(*) FROM products WHERE brand = %(b)s),
        (SELECT count(*) FROM product_links l JOIN products p USING (product_id) WHERE p.brand = %(b)s),
        (SELECT count(*) FROM brand_stores WHERE brand = %(b)s)""", {"b": BRAND}).fetchone()


def test_import_idempotent(conn, test_data):
    s1 = import_products.main(test_data)
    c1 = _counts(conn)
    s2 = import_products.main(test_data)
    assert c1 == _counts(conn) == (2, 4, 1)          # 2 products; csv link + 3 links.csv; 1 brand store
    assert s1["links skipped (unknown product)"] == s2["links skipped (unknown product)"] == 1
    assert s1["table products"] == s2["table products"]


def test_link_order_and_brand_fallback(conn, test_data):
    import_products.main(test_data)
    linked, storeless = product_id(BRAND, "Linked Gel"), product_id(BRAND, "Storeless Cream")
    links = db.get_links([linked, storeless, "nonexistent"])
    assert [l.url for l in links[linked]] == ["https://tokopedia.com/__test__-b",      # verified
                                              "https://www.sociolla.com/x/__test__-1",  # trusted "Official site"
                                              "https://shopee.co.id/__test__-a",        # cheapest
                                              "https://blibli.com/__test__-c"]
    assert links[linked][0].price_idr == 150000 and links[linked][0].checked_at == "2026-11-01"
    assert links[linked][2].marketplace == "shopee"                                     # lowercased
    fb = links[storeless]
    assert [l.url for l in fb] == ["https://shopee.co.id/__test__-store"]
    assert "Toko resmi brand" in fb[0].store_badge and fb[0].verified
    assert links["nonexistent"] == []


def test_recommender_via_db(conn):
    _reload()
    try:
        assert len(recommender.load_products()) > 1000
        ps = _all(recommender.recommend(_expert(K01=0.8, K08=0.7), Questionnaire(skin_type="oily")))
    finally:
        _reload()
    assert ps
    ids = {p for (p,) in conn.execute("SELECT product_id FROM products WHERE product_id = ANY(%s)",
                                      ([p.product_id for p in ps],)).fetchall()}
    for p in ps:
        assert p.product_id in ids and p.product_id == product_id(p.brand, p.name)
        assert all(isinstance(l, ProductLink) for l in p.links)
        if "sociolla.com" in p.url or "beautyhaul.com" in p.url:     # catalog rows always carry their retailer link
            assert p.links
    # products without own links get brand stores, else none yet (e.g. skinsort rows before links.csv exists)
