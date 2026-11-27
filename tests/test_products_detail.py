"""GET /api/products/{id} and the `quality` object, on the CSV catalogue (no database, so no BPOM/halal marks)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main
from app.recommend import catalog, recommender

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
    _clear()


def detail(pid, **params):
    return client.get(f"/api/products/{pid}", params=params)


def first_with(ingredient):
    return client.get("/api/products", params={"ingredient": ingredient}).json()["items"][0]


def test_list_items_carry_quality():
    items = client.get("/api/products").json()["items"]
    for i in items:
        assert i["quality"]["bpom"] is None and i["quality"]["halal"] is None      # nothing matched without the DB
        assert isinstance(i["quality"]["official_store"], bool)


def test_detail_shape():
    item = client.get("/api/products").json()["items"][0]
    r = detail(item["product_id"])
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
    d = r.json()
    assert {"product_id", "brand", "name", "category", "image_url", "ingredients", "actives", "flags", "cautions",
            "quality", "links", "check_links"} <= d.keys()
    assert (d["product_id"], d["brand"], d["name"]) == (item["product_id"], item["brand"], item["name"])
    assert d["quality"] == item["quality"]
    assert d["links"] == item["links"]
    assert d["ingredients"] and all(isinstance(x, str) and x for x in d["ingredients"])
    assert set(d["flags"]) == {"fragrance_free", "alcohol_free"}
    assert d["check_links"]["bpom"].startswith("https://cekbpom.pom.go.id/")
    assert d["check_links"]["halal"].startswith("https://bpjph.halal.go.id/")


def test_actives_and_pregnancy_caution_follow_rules_and_language():
    item = first_with("retinoid_otc")
    d = detail(item["product_id"]).json()
    rules = recommender.load_rules()["ingredients"]
    assert "retinoid_otc" in [a["id"] for a in d["actives"]]
    assert any(c["kind"] == "pregnancy" and c["id"] == "retinoids_all" for c in d["cautions"])
    en = detail(item["product_id"], lang="en").json()
    ret = next(a for a in en["actives"] if a["id"] == "retinoid_otc")
    assert ret["reason"] == rules["retinoid_otc"]["reason_en"]


def test_salicylic_pregnancy_caution_only_for_leave_on():
    cleanser = client.get("/api/products", params={"ingredient": "salicylic_acid", "category": "Cleanser"}).json()["items"][0]
    treatment = client.get("/api/products", params={"ingredient": "salicylic_acid", "category": "Treatment"}).json()["items"][0]
    ids = lambda pid: {c["id"] for c in detail(pid).json()["cautions"]}                    # noqa: E731
    assert "salicylic_high" not in ids(cleanser["product_id"])
    assert "salicylic_high" in ids(treatment["product_id"])


@pytest.mark.parametrize("pid", ["0000000000000000", "nope", "..%2F..%2Fetc", "x" * 200])
def test_unknown_id_is_json_404(pid):
    r = detail(pid)
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/json")


def test_markup_in_data_is_returned_as_plain_json_text():
    c = catalog.catalog()
    evil = '<img src=x onerror="alert(1)"><script>alert(2)</script>'
    c["df"].loc[0, "name"] = evil
    d = detail(c["df"].product_id[0]).json()
    assert d["name"] == evil                                    # data, unchanged; the page renders it with textContent


def test_catalogue_js_never_puts_data_into_innerHTML():
    js = (Path(main.BASE) / "static" / "js" / "skincare.js").read_text(encoding="utf-8")
    uses = re.findall(r"innerHTML\s*=\s*([^;]+);", js)
    assert all(u.strip().startswith("'") for u in uses), uses  # only constant SVG markup
