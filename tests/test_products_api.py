"""GET /api/products on the CSV catalogue (no database needed)."""

import pytest
from fastapi.testclient import TestClient

from app import main
from app.recommend import catalog, recommender
from app.schemas import ProductLink

client = TestClient(main.app)


def _clear():
    recommender.load_products.cache_clear()
    recommender._positions.cache_clear()
    catalog.catalog.cache_clear()


@pytest.fixture(autouse=True)
def csv_mode(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _clear()
    yield
    _clear()           # leave no CSV-built caches for tests that use the database


def get(**params):
    r = client.get("/api/products", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_default_listing_and_shape():
    d = get()
    assert d["page"] == 1 and d["per_page"] == 24 and len(d["items"]) == 24
    assert d["total"] == d["stats"]["products"] > 2000
    assert sum(d["facets"]["categories"].values()) == d["total"]
    item = d["items"][0]
    assert {"product_id", "brand", "name", "category", "image_url", "url", "matched_ingredients", "links"} <= item.keys()
    assert all(l["marketplace"] in ("sociolla", "beautyhaul") for i in d["items"] for l in i["links"])


def test_search_is_case_insensitive_on_brand_and_name():
    d = get(q="ACNE", per_page=48)
    assert d["total"] > 0
    assert all("acne" in f"{i['brand']} {i['name']}".lower() for i in d["items"])
    assert get(q="zzzz-no-such-product")["total"] == 0


def test_category_and_facets():
    d = get(category="Suncare", per_page=48)
    assert d["total"] == d["facets"]["categories"]["Suncare"] > 0
    assert {i["category"] for i in d["items"]} == {"Suncare"}
    assert d["facets"]["categories"]["Cleanser"] > 0          # own filter excluded from its facet


def test_ingredient_filter_uses_rule_matches():
    d = get(ingredient="niacinamide", per_page=48)
    assert 0 < d["total"] < get()["total"]
    assert all("Niacinamide" in i["matched_ingredients"] for i in d["items"])
    assert d["total"] == d["facets"]["ingredients"]["niacinamide"]


def test_fragrance_and_alcohol_toggles_exclude():
    total = get()["total"]
    nf, na = get(no_fragrance=True), get(no_alcohol=True)
    assert 0 < nf["total"] < total and 0 < na["total"] < total
    df = recommender.load_products()
    frag = {pid for pid, s in zip(df.product_id, df.ingredients) if recommender.matches("fragrance", s)}
    assert not frag & {i["product_id"] for i in get(no_fragrance=True, per_page=48, page=1)["items"]}


def test_official_only(monkeypatch):
    df = recommender.load_products()
    target = df.product_id[~df.dedup_key.duplicated(keep=False)].iloc[5]     # not a merged size variant
    real = catalog._links

    def fake(df):
        out = real(df)
        out[target] = [ProductLink(marketplace="tokopedia", store_name="Toko X", store_badge="Mall",
                                   url="https://www.tokopedia.com/x/y", price_idr=10000, verified=True)] + out[target]
        return out
    monkeypatch.setattr(catalog, "_links", fake)
    catalog.catalog.cache_clear()
    d = get(official_only=True)
    assert d["total"] == 1 and d["items"][0]["product_id"] == target
    assert d["items"][0]["links"][0]["marketplace"] == "tokopedia"
    assert get()["items"][0]["product_id"] == target                  # official stores sort first


def test_pagination_bounds():
    d1, d2 = get(per_page=10, page=1), get(per_page=10, page=2)
    assert len(d1["items"]) == len(d2["items"]) == 10
    assert not {i["product_id"] for i in d1["items"]} & {i["product_id"] for i in d2["items"]}
    assert get(page=9999)["items"] == []
    for bad in ({"per_page": 49}, {"per_page": 0}, {"page": 0}):
        assert client.get("/api/products", params=bad).status_code == 422


def test_bad_ingredient_or_category_is_422():
    r = client.get("/api/products", params={"ingredient": "unicorn_dust"})
    assert r.status_code == 422 and "Bahan aktif" in r.json()["detail"]
    assert client.get("/api/products", params={"category": "Toner"}).status_code == 422


def test_sort_az_and_english_labels():
    items = get(sort="az", per_page=48)["items"]
    keys = [(i["brand"].lower(), i["name"].lower()) for i in items]
    assert keys == sorted(keys)
    assert client.get("/api/products", params={"sort": "price"}).status_code == 422
    client.cookies.clear()
    assert get(lang="id")["ingredient_names"]["sunscreen"] == "Filter UV"
    en = get(lang="en", ingredient="sunscreen")
    client.cookies.clear()
    assert en["ingredient_names"]["sunscreen"] == "UV filters"
    assert all("UV filters" in i["matched_ingredients"] for i in en["items"])
