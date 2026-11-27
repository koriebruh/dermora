import os

os.environ["ACNE_FAKE"] = "1"

import base64
import hashlib
import io
import json
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main

client = TestClient(main.app)
Q = json.dumps({"skin_type": "oily"})
PAGES = ["/", "/analisis", "/skincare", "/bahan-aktif", "/konsultasi", "/tentang", "/halaman-tidak-ada"]


@pytest.fixture(autouse=True)
def reset():
    main._hits.clear()
    client.cookies.clear()


@pytest.mark.parametrize("path", ["/", "/analisis", "/api/health"])
def test_security_headers(path):
    h = client.get(path).headers
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "strict-origin-when-cross-origin"
    assert h["permissions-policy"] == "camera=(self), microphone=(), geolocation=()"
    csp = h["content-security-policy"]
    assert "frame-ancestors 'none'" in csp and "object-src 'none'" in csp and "'unsafe-inline'" not in csp.split("style-src")[0]
    assert "strict-transport-security" not in h  # plain http
    assert "max-age=31536000" in client.get(path, headers={"x-forwarded-proto": "https"}).headers["strict-transport-security"]


class _Handlers(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = set()

    def handle_starttag(self, tag, attrs):
        self.found |= {v for k, v in attrs if k.startswith("on")}


@pytest.mark.parametrize("lang", ["id", "en"])
def test_every_inline_handler_is_allowed_by_csp(lang):
    p = _Handlers()
    for path in PAGES:
        p.feed(client.get(f"{path}?lang={lang}").text)
    sha = {f"sha256-{base64.b64encode(hashlib.sha256(v.encode()).digest()).decode()}": v for v in p.found}
    missing = {k: v for k, v in sha.items() if k not in main.HANDLER_HASHES}
    assert not missing, f"add to main.HANDLER_HASHES: {missing}"


def test_lang_cookie_flags():
    c = client.get("/?lang=en", headers={"x-forwarded-proto": "https"}).headers["set-cookie"].lower()
    assert "httponly" in c and "secure" in c
    assert "secure" not in client.get("/?lang=en").headers["set-cookie"].lower()


def test_products_cache_control():
    assert "s-maxage=300" in client.get("/api/products?lang=id").headers["cache-control"]
    pid = client.get("/api/products?per_page=1").json()["items"][0]["product_id"]
    assert "s-maxage=300" in client.get(f"/api/products/{pid}?lang=id").headers["cache-control"]


def _post(body: bytes, ctype="image/png", headers=None):
    files = {"image": ("face.png", body, ctype)}
    return client.post("/api/analyze", files=files, data={"questionnaire": Q}, headers=headers)


def test_huge_dimensions_rejected_before_decoding():
    buf = io.BytesIO()
    Image.new("1", (5000, 4000)).save(buf, "PNG")  # 20 MP, a few KB
    r = _post(buf.getvalue())
    assert r.status_code == 400 and isinstance(r.json()["detail"], str)


def test_bad_content_length_is_400():
    r = client.post("/api/analyze", content=b"x", headers={"content-length": "abc", "content-type": "text/plain"})
    assert r.status_code == 400


def test_rate_limit_keyed_on_forwarded_for(monkeypatch):
    monkeypatch.setenv("TRUST_PROXY", "1")  # behind a trusted proxy (on Vercel: env VERCEL)
    for _ in range(main.RATE_LIMIT):
        _post(b"x", "text/plain", {"x-forwarded-for": "1.1.1.1, 10.0.0.1"})
    assert _post(b"x", "text/plain", {"x-forwarded-for": "1.1.1.1"}).status_code == 429
    assert _post(b"x", "text/plain", {"x-forwarded-for": "2.2.2.2"}).status_code == 415


def test_forwarded_for_ignored_without_trusted_proxy(monkeypatch):
    """Without a trusted proxy a client could send a new fake X-Forwarded-For per request and never be limited."""
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    main._hits.clear()
    for i in range(main.RATE_LIMIT):
        _post(b"x", "text/plain", {"x-forwarded-for": f"9.9.9.{i}"})
    assert _post(b"x", "text/plain", {"x-forwarded-for": "8.8.8.8"}).status_code == 429
    main._hits.clear()


def test_products_cache_shared_only_with_lang_in_url():
    """A cookie-chosen language must not land in a CDN copy keyed on the URL alone."""
    r = client.get("/api/products", cookies={"lang": "en"})
    assert r.headers["cache-control"].startswith("private") and "Cookie" in r.headers["vary"]
    assert "s-maxage=300" in client.get("/api/products?lang=en").headers["cache-control"]

