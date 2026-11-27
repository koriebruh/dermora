"""Match catalogue products to their BPOM cosmetic notification (and BPJPH halal certificate).

    set -a; . ./.env; set +a
    uv run --no-sync python -u scripts/match_bpom.py [--limit N] [--days 30] [--no-halal] [--show 20]

Sources (public, read-only, plain HTTP, <= 1 request/second):
  BPOM   https://cekbpom.pom.go.id/produk-dt/12   DataTables JSON behind /produk-kosmetika (CSRF token from that page)
  BPJPH  https://bpjph.halal.go.id/cari/sertifikat?produk=...   server-rendered search page (RSC payload)

Steps
  1. fetch: per catalogue brand, page through BPOM cosmetics with product_brand=<brand> (100 rows/page);
     raw rows are cached in data/bpom/<brand>.json (reused for --days).
  2. match (offline): a product matches only when the BPOM brand equals the catalogue brand (alphanumerics,
     case-insensitive) and the names agree: Dice overlap of name tokens (brand, size and filler words dropped)
     >= THRESHOLD, numbers/percentages/SPF identical when both names carry them, and the best registered
     name beats the runner-up (a different name) by MARGIN. Otherwise "none" or "ambiguous".
  3. halal (only for BPOM matches): search BPJPH with the registered BPOM name; accept a certificate only when
     the certificate holder is the BPOM registrant and the product name matches with the same rules.
Results: one row per product in product_registrations (status matched / ambiguous / none). Nothing is guessed:
products without a confident match get no mark.
"""

import argparse
import hashlib
import html
import json
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db                                  # noqa: E402
from app.recommend import recommender as rec        # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "bpom"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
BPOM = "https://cekbpom.pom.go.id"
HALAL = "https://bpjph.halal.go.id/cari/sertifikat"
THRESHOLD = 0.8
MARGIN = 0.1
# catalogue brand -> (BPOM search text, exact BPOM brand). Only brands checked by hand on cekbpom: the same brand
# registered under its legal/longer name or another spelling. Not added: COCOON, YOU BEAUTY, NAMA BEAUTY, DERMA B.
BRAND_ALIAS: dict[str, tuple[str, str]] = {
    "CLEORA": ("CLEORA", "CLEORA BEAUTY"), "EMBRYOLISSE": ("EMBRYOLISSE", "LABORATOIRES EMBRYOLISSE"),
    "INDOGANIC": ("INDOGANIC", "INDOGANIC BEAUTY"), "KLAIRS": ("KLAIRS", "DEAR KLAIRS"),
    "NOERA": ("NOERA", "NOERA BY REISHA"), "PRECIOUS SKIN": ("PRECIOUS SKIN", "PRECIOUS SKIN THAILAND"),
    "LACOCO": ("LACOCO", "LACOCO EN NATURE"), "HADA LABO": ("HADA", "HADALABO"),
    "GARNIER INDONESIA": ("GARNIER", "GARNIER"), "LOREAL PARIS": ("L'OREAL", "L'OREAL"),
    "SCARLETT WHITENING": ("SCARLETT", "SCARLETT"), "KIEHLS": ("KIEHL", "KIEHL'S"), "LA'DOR": ("LADOR", "LADOR"),
    "SKIN THEORY": ("SKINTHEORY", "SKINTHEORY"), "JUNG SAEM MOOL": ("JUNGSAEMMOOL", "JUNGSAEMMOOL"),
    "ELSHE SKIN": ("ELSHE", "ELSHESKIN"), "ELSHESKIN": ("ELSHE", "ELSHESKIN"), "GIRL PAL": ("GIRLPAL", "GIRLPAL"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS product_registrations (
    product_id    text PRIMARY KEY REFERENCES products (product_id) ON DELETE CASCADE,
    status        text NOT NULL,                -- matched / ambiguous / none
    bpom_number   text,                         -- e.g. NA18220110213
    bpom_name     text,
    registrant    text,
    valid_until   date,
    score         real,
    bpom_url      text,
    notes         text NOT NULL DEFAULT '',     -- candidates when ambiguous
    halal_cert    text,
    halal_name    text,
    halal_issued  date,
    halal_valid_until date,                     -- BPJPH search shows no expiry; stays NULL
    halal_url     text,
    checked_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS product_registrations_product_id ON product_registrations (product_id);
"""

UPSERT = """
INSERT INTO product_registrations (product_id, status, bpom_number, bpom_name, registrant, valid_until, score,
    bpom_url, notes, halal_cert, halal_name, halal_issued, halal_url, checked_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, now())
ON CONFLICT (product_id) DO UPDATE SET status = EXCLUDED.status, bpom_number = EXCLUDED.bpom_number,
    bpom_name = EXCLUDED.bpom_name, registrant = EXCLUDED.registrant, valid_until = EXCLUDED.valid_until,
    score = EXCLUDED.score, bpom_url = EXCLUDED.bpom_url, notes = EXCLUDED.notes, halal_cert = EXCLUDED.halal_cert,
    halal_name = EXCLUDED.halal_name, halal_issued = EXCLUDED.halal_issued, halal_url = EXCLUDED.halal_url,
    checked_at = now()
"""

# ---------------------------------------------------------------- name matching

STOP = {"the", "and", "with", "for", "dengan", "dan", "untuk", "x", "by", "new", "trial", "mini", "travel", "size",
        "twinpack", "free", "gift", "isi", "refill", "pouch", "pack", "kit", "set", "bundle", "edition", "ver",
        "version", "v", "original", "bpom", "official", "clearance", "series", "promo", "limited"}
_UNIT = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:ml|mls|gr|grm|gram|grams|g|gm|kg|l|oz|fl|pcs|pc|sheets?|s)\b")


def alnum(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", html.unescape(s or "").upper())


def tokens(name: str, brand: str) -> list[str]:
    s = html.unescape(name or "").lower()
    s = re.sub(r"spf\s*(\d+)\+?", r" spf\1 ", s)
    s = re.sub(r"pa\s*\+{1,4}", " ", s)
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*%", lambda m: " " + m.group(1).replace(",", ".") + "pct ", s)
    s = re.sub(r"\(.*?\)", " ", s)
    s = _UNIT.sub(" ", s)
    s = re.sub(r"[^a-z0-9.]+", " ", s).replace(". ", " ").strip(". ")
    b = re.sub(r"[^a-z0-9]+", " ", html.unescape(brand).lower()).split()
    drop = set(b) | {"".join(b)} | STOP
    return [t.strip(".") for t in s.split() if t.strip(".") and t.strip(".") not in drop]


FORMS = {"foam", "cleanser", "wash", "toner", "serum", "cream", "lotion", "gel", "mask", "essence", "oil", "balm",
         "mist", "spray", "sunscreen", "stick", "pad", "pads", "scrub", "peel", "peeling", "ampoule", "moisturizer",
         "moisturiser", "cushion", "powder", "soap", "patch", "water", "milk", "emulsion"}


def _numbers(toks) -> set[str]:
    return {t for t in toks if re.search(r"\d", t)}


def score(a: list[str], b: list[str]) -> float:
    """Dice overlap of token sets, a = catalogue name, b = registered name. 0 when a's numbers (2%, SPF 50) are not
    all in b, when each name keeps a word the other lacks (a substitution: "Deep Cleansing Oil" vs "Fresh Cleansing
    Oil"), or when a's extra word is a product form ("Snail Cream To Foam" vs "Snail Cream"). Near-spellings pair up
    first ("brigth"/"bright", "vit"/"vitamin"); other extra words on one side (a line name, "Ultimate") are allowed."""
    if not a or not b:
        return 0.0
    if "".join(a) == "".join(b):
        return 1.0
    na, nb = _numbers(a), _numbers(b)
    if not na <= nb:                        # every number of the catalogue name (2%, SPF 50, B3) must be there too
        return 0.0
    sa, sb = set(a), set(b)
    only_a, only_b, paired = sorted(sa - sb), set(sb - sa), 0
    for x in only_a:
        y = next((y for y in sorted(only_b) if _near(x, y)), None)
        if y:
            only_b.discard(y)
            paired += 1
    left_a = {x for x in only_a if not any(_near(x, y) for y in sb)}
    if (left_a and only_b) or left_a & FORMS:  # a substitution, or the catalogue names another form ("... To Foam")
        return 0.0
    return 2 * (len(sa & sb) + paired) / (len(sa) + len(sb))


def _near(x: str, y: str) -> bool:
    if re.search(r"\d", x + y):
        return False
    short, long_ = sorted((x, y), key=len)
    if len(short) >= 3 and long_.startswith(short) and len(long_) - len(short) <= 4:     # vit/vitamin, pad/pads
        return True
    if len(short) < 5:
        return False
    if len(x) == len(y):                    # a swapped pair of letters (brigth/bright); never a substitution
        diff = [i for i in range(len(x)) if x[i] != y[i]]       # (retinol/retinal, serum/sebum differ in meaning)
        return len(diff) == 2 and diff[1] == diff[0] + 1 and x[diff[0]] == y[diff[1]] and x[diff[1]] == y[diff[0]]
    return len(long_) - len(short) == 1 and any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def best_match(cat_name: str, brand: str, rows: list[dict], name_key: str):
    """-> (status, best_row, score, notes). rows sharing a registered name count as one candidate."""
    a = tokens(cat_name, brand)
    by_name: dict[str, tuple[float, list[dict]]] = {}
    for r in rows:
        key = " ".join(tokens(r[name_key], brand))            # "2 In 1" and "2in1" count as one name below
        if key not in by_name:
            by_name[key] = (score(a, tokens(r[name_key], brand)), [])
        by_name[key][1].append(r)
    merged: dict[str, tuple[float, list[dict]]] = {}
    for key, (sc, rs) in by_name.items():
        m = merged.setdefault(key.replace(" ", ""), (sc, []))
        m[1].extend(rs)
    ranked = sorted(merged.values(), key=lambda x: -x[0])
    if not ranked or ranked[0][0] < THRESHOLD:
        return "none", None, ranked[0][0] if ranked else 0.0, ""
    # the catalogue name is a subset of several registered names ("Sekkisei Lotion" vs "Sekkisei Enriched Lotion" and
    # "Sekkisei Clear Wellness Lotion"): Dice would favour the shortest, so unless one is an exact match it is a guess
    supersets = [k for k, (sc, _) in by_name.items() if sc > 0 and set(a) <= set(k.split())]
    # several registered names equal this one up to typos ("Multipurpose"/"Multipurposes"): one product, many filings
    top = [c for c in ranked if c[0] == 1.0]
    t0 = tokens(top[0][1][0][name_key], brand) if top else []
    if top and all(score(t0, tokens(c[1][0][name_key], brand)) == 1.0 for c in top):
        ranked = [(1.0, [r for c in top for r in c[1]])] + ranked[len(top):]
    exact = ranked[0][0] == 1.0 and (len(ranked) == 1 or ranked[1][0] < 1.0)   # one registered name is this name
    if not exact and ((len(ranked) > 1 and ranked[1][0] > ranked[0][0] - MARGIN) or len(supersets) > 1):
        notes = " | ".join(f"{html.unescape(c[1][0][name_key])} ({c[0]:.2f})" for c in ranked[:3])
        return "ambiguous", None, ranked[0][0], notes
    return "matched", ranked[0][1], ranked[0][0], ""


# ---------------------------------------------------------------- HTTP

class Polite:
    """One httpx client with >= 1 s between requests."""
    def __init__(self):
        self.c = httpx.Client(headers={"User-Agent": UA, "Accept-Language": "id,en;q=0.8"}, timeout=40,
                              follow_redirects=True)
        self.last = 0.0

    def __call__(self, method, url, **kw):
        for attempt in range(4):
            wait = 1.05 - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            try:
                r = self.c.request(method, url, **kw)
                if r.status_code < 500:
                    return r
            except httpx.HTTPError as e:
                print(f"  ! {e!r}", flush=True)
            time.sleep(5 * (attempt + 1))
        raise RuntimeError(f"giving up on {url}")


class Bpom:
    def __init__(self, http: Polite):
        self.http, self.token = http, None

    def _refresh(self):
        page = self.http("GET", f"{BPOM}/produk-kosmetika").text
        self.token = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)

    def page(self, brand: str, start: int) -> dict:
        for _ in range(2):
            if not self.token:
                self._refresh()
            data = {"draw": "1", "start": str(start), "length": "100", "search[value]": "", "product_register": "",
                    "product_name": "", "product_brand": brand}
            r = self.http("POST", f"{BPOM}/produk-dt/12", data=data, headers={
                "X-CSRF-TOKEN": self.token, "X-Requested-With": "XMLHttpRequest",
                "Referer": f"{BPOM}/produk-kosmetika"})
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                return r.json()
            self.token = None                       # 419 / expired session: new token, try once more
        raise RuntimeError(f"BPOM search failed for {brand!r}: {r.status_code}")

    def brand_rows(self, brand: str, max_age_days: int) -> list[dict]:
        CACHE.mkdir(parents=True, exist_ok=True)
        # keyed by the exact query text: "LA'DOR" and "LADOR" are different BPOM searches
        f = CACHE / f"{alnum(brand) or 'x'}-{hashlib.sha1(brand.encode()).hexdigest()[:8]}.json"
        if f.exists() and datetime.now().timestamp() - f.stat().st_mtime < max_age_days * 86400:
            return json.loads(f.read_text())
        rows, start = [], 0
        while True:
            d = self.page(brand, start)
            rows += d["data"]
            start += 100
            if start >= d["recordsFiltered"] or not d["data"] or start >= 5000:
                break
        keep = ["PRODUCT_ID", "APPLICATION_ID", "PRODUCT_REGISTER", "PRODUCT_NAME", "PRODUCT_BRANDS", "STATUS",
                "PRODUCT_EXPIRED", "PRODUCT_DATE", "REGISTRAR", "MANUFACTURER_NAME", "is_grace_period_expired"]
        rows = [{k: html.unescape(r[k]) if isinstance(r.get(k), str) else r.get(k) for k in keep} for r in rows]
        f.write_text(json.dumps(rows, ensure_ascii=False))
        return rows


def halal_search(http: Polite, produk: str, max_pages: int = 3) -> tuple[list[dict], str]:
    """All words must occur in the certified product name (BPJPH's own search); 10 rows per page."""
    url = f"{HALAL}?{urlencode({'produk': produk})}"
    rows, page, pages = [], 1, 1
    while page <= min(pages, max_pages):
        s = http("GET", url + (f"&page={page}" if page > 1 else "")).text
        pushes = re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', s)
        rsc = "".join(json.loads(f'"{p}"') for p in pushes)
        i = rsc.find('"data":[')
        if i < 0:
            break
        got, end = json.JSONDecoder().raw_decode(rsc, i + 7)
        rows += got
        m = re.search(r'"totalPages":(\d+)', rsc[end:])
        pages = int(m.group(1)) if m else 1
        page += 1
    return rows, url


def company(s: str) -> str:
    s = re.sub(r"\b(PT|CV|TBK|LTD|CO|INC|CORP)\b\.?", " ", html.unescape(s or "").upper())
    return re.sub(r"\([^)]*\)", "", re.sub(r"[^A-Z0-9()]", "", s))


# ---------------------------------------------------------------- main

def _date(s: str | None):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date() if s else None
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="products to check this run (0 = all)")
    ap.add_argument("--days", type=int, default=30, help="skip products checked within N days; BPOM cache age")
    ap.add_argument("--no-halal", action="store_true")
    ap.add_argument("--show", type=int, default=20, help="print N matches with both names")
    ap.add_argument("--rematch", action="store_true",
                    help="re-check every product now (BPOM rows still come from the cache when fresh)")
    args = ap.parse_args()

    from app.recommend import catalog
    with db.connect() as conn:
        conn.execute(SCHEMA)
        done = set() if args.rematch else {r[0] for r in conn.execute(
            "SELECT product_id FROM product_registrations WHERE checked_at > now() - %s::interval",
            (f"{args.days} days",))}
    df = catalog.catalog()["df"]
    todo = df[~df.product_id.isin(done)]
    if args.limit:
        todo = todo.head(args.limit)
    print(f"{len(df)} cards, {len(done)} checked within {args.days} d, {len(todo)} to check", flush=True)

    http = Polite()
    bpom = Bpom(http)
    today = date.today()
    counts = {"matched": 0, "ambiguous": 0, "none": 0, "halal": 0}
    shown, no_brand = 0, set()
    rows_by_brand: dict[str, list[dict]] = {}
    with db.connect() as conn:
        for n, p in enumerate(todo.itertuples(index=False), 1):
            query, bpom_brand = BRAND_ALIAS.get(p.brand.upper(), (p.brand, p.brand))
            want, brand_words = alnum(bpom_brand), f"{p.brand} {bpom_brand}"   # both names are stripped from titles
            if p.brand not in rows_by_brand:
                raw = bpom.brand_rows(query, args.days)
                rows_by_brand[p.brand] = [r for r in raw if alnum(r["PRODUCT_BRANDS"]) == want]
                print(f"[{p.brand}] {len(raw)} BPOM rows, {len(rows_by_brand[p.brand])} with this exact brand",
                      flush=True)
            # only registrations BPOM lists as valid today (past expiry but inside BPOM's renewal grace period counts)
            rows = [r for r in rows_by_brand[p.brand] if r["STATUS"] == "Berlaku" and (
                (_date(r["PRODUCT_EXPIRED"]) or today) >= today or r.get("is_grace_period_expired") is False)]
            if not rows:
                no_brand.add(p.brand)
            status, group, sc, notes = best_match(p.name, brand_words, rows, "PRODUCT_NAME")
            reg = max(group, key=lambda r: r["PRODUCT_EXPIRED"] or "") if group else None
            halal = (None, None, None, None)
            if reg and not args.no_halal:
                halal = find_halal(http, reg, bpom_brand)
                counts["halal"] += halal[0] is not None
            counts[status] += 1
            conn.execute(UPSERT, (
                p.product_id, status, reg and reg["PRODUCT_REGISTER"], reg and reg["PRODUCT_NAME"],
                reg and reg["REGISTRAR"], reg and _date(reg["PRODUCT_EXPIRED"]), round(sc, 3),
                reg and f"{BPOM}/produk/{reg['PRODUCT_ID']}/{reg['APPLICATION_ID']}/detail", notes, *halal))
            if reg and shown < args.show:
                shown += 1
                print(f"  ✓ {sc:.2f}  {p.brand} | {p.name}\n         BPOM {reg['PRODUCT_REGISTER']} | "
                      f"{reg['PRODUCT_NAME']}" + (f"\n         HALAL {halal[0]} | {halal[1]}" if halal[0] else ""),
                      flush=True)
            elif status == "ambiguous" and shown < args.show:
                print(f"  ? {sc:.2f}  {p.brand} | {p.name}\n         {notes}", flush=True)
            if n % 25 == 0:
                conn.commit()
                print(f"{n}/{len(todo)} {counts}", flush=True)
        conn.commit()
        total = dict(conn.execute("SELECT status, count(*) FROM product_registrations GROUP BY status").fetchall())
        halal_total = conn.execute("SELECT count(*) FROM product_registrations WHERE halal_cert IS NOT NULL").fetchone()[0]
    print(f"this run: {counts}")
    print(f"all checked: {total}, halal: {halal_total}")
    if no_brand:
        print(f"brands with no valid BPOM cosmetics under the exact name ({len(no_brand)}): {sorted(no_brand)}")


def halal_query(name: str, brand: str) -> str:
    """Letters-only words of the registered name (BPJPH ANDs every word, so sizes/SPF/PA would only hide hits)."""
    words = [w for w in re.sub(r"[^\w ]", " ", html.unescape(name)).split()
             if not re.search(r"\d", w) and w.lower() not in {"spf", "pa"} and alnum(w) != alnum(brand)]
    return " ".join(words[:5])


def _brand_on_cert(r: dict, brand: str) -> bool:
    """The certificate names this brand: in the product name, or as one of its listed trademarks."""
    b = re.sub(r"[^a-z0-9]+", " ", html.unescape(brand).lower()).strip()
    name = " " + re.sub(r"[^a-z0-9]+", " ", html.unescape(r.get("nama_produk") or "").lower()) + " "
    marks = {alnum(x) for x in (r.get("merek_dagang") or "").split(",")}
    return f" {b} " in name or alnum(brand) in marks


def find_halal(http: Polite, reg: dict, brand: str):
    """-> (cert, name, issued, url) or Nones. A certificate counts only when it names the brand and its product
    name matches the BPOM registered name (same scoring); holders equal to the BPOM registrant/manufacturer win."""
    q = halal_query(reg["PRODUCT_NAME"], brand)
    if len(q.split()) < 2:
        return None, None, None, None
    found, url = halal_search(http, q)
    rows = [r for r in found if _brand_on_cert(r, brand) and (r.get("sertifikat") or {}).get("no_sertifikat")]
    status, group, _, _ = best_match(reg["PRODUCT_NAME"], brand, rows, "nama_produk")
    if status != "matched":
        return None, None, None, None
    own = {company(reg["REGISTRAR"]), company(reg["MANUFACTURER_NAME"])}
    def issued(r):
        try:
            return datetime.strptime(r["sertifikat"]["tgl_terbit_sertifikat"], "%d %B %Y").date()
        except (KeyError, TypeError, ValueError):
            return None
    r = max(group, key=lambda r: (company((r.get("pelaku_usaha") or {}).get("nama_pelaku_usaha")) in own,
                                  issued(r) or date.min))
    return r["sertifikat"]["no_sertifikat"], r["nama_produk"], issued(r), url


def _selfcheck():
    t = lambda n, b="SOMETHINC": tokens(n, b)                                     # noqa: E731
    assert t("SOMETHINC 2% BHA Salicylic Acid 20ml") == ["2pct", "bha", "salicylic", "acid"]
    assert score(t("Sun SPF 50 PA++++"), t("Sun SPF 30")) == 0.0
    rows = [{"n": "2% BHA Salicylic Acid Acne Treatment"}, {"n": "Acne Treatment 2% Salicylic Acid Serum"}]
    assert best_match("Somethinc Acne Treatment 2% Salicylic Acid Serum 20ml", "SOMETHINC", rows, "n")[1] == rows[1:]
    assert best_match("Salicylic Acid Serum", "SOMETHINC", rows, "n")[0] != "matched"
    rows = [{"n": "Sekkisei Enriched Lotion"}, {"n": "Sekkisei Clear Wellness Lotion"}]
    assert best_match("Sekkisei Lotion", "KOSE", rows, "n")[0] == "ambiguous"
    assert best_match("Sekkisei Enriched Lotion 100ml", "KOSE", rows, "n")[0] == "matched"
    rows = [{"n": "Acne Power Clear Micellar Water"}, {"n": "5in1 Acne Power Clear Micellar Water"}, {"n": "2 In 1 Toner"},
            {"n": "2in1 Toner"}]
    assert best_match("Acne Power Clear Micellar Water 100ml", "NPURE", rows, "n")[1] == rows[:1]
    assert best_match("2in1 Toner", "NPURE", rows, "n")[0] == "matched"
    rows = [{"n": "HPR Retinal Serum"}, {"n": "HPR Retinol Serum"}, {"n": "Multipurposes Toner"}, {"n": "Multipurpose Toner"}]
    assert best_match("HPR Retinol Serum", "BHUMI", rows, "n")[1] == rows[1:2]
    assert best_match("Multipurpose Toner", "BHUMI", rows, "n")[0] == "matched"
    assert score(t("Calming Toner"), t("Claming Toner")) == 1.0 and score(t("Clear Serum"), t("Clear Sebum")) == 0.0
    assert score(t("Low pH Cleanser 100 ml"), t("LOW PH CLEANSER")) == 1.0
    assert score(t("Gentle Black Deep Cleansing Oil"), t("Gentle Black Fresh Cleansing Oil")) == 0.0
    assert score(t("Glowing Brigth Mild Cleanser"), t("Glowing Bright Mild Cleanser")) == 1.0
    assert score(t("Rosehip Oil & Vit C Face Oil"), t("Rosehip Oil & Vitamin C Face Oil")) == 1.0
    assert score(t("Gokujyun Light Lotion"), t("Gokujyun Ultimate Light Lotion")) > THRESHOLD
    assert score(t("Royal Black Snail Cream To Foam"), t("Royal Black Snail Cream")) == 0.0
    assert score(t("Retinol B3 Serum"), t("Retinol Serum")) == 0.0
    assert score(t("Dailyadvance Lotion"), t("Baby Daily Lotion")) == 0.0
    assert company("ROYAL PESONA INDONESIA , PT") == company("PT. Royal Pesona Indonesia")
    assert alnum("POND&#039;S") == alnum("Pond's")


if __name__ == "__main__":
    _selfcheck()
    main()
