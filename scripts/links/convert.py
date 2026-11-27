"""raw*.jsonl -> data/products/links.csv + brand_stores.csv (rewritten each time, idempotent)."""
import csv, glob, json, re, sys
D = str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'data' / 'products' / 'links_work') + '/'
P = "/home/jamalkya/dev-ai/acne-ml/data/products/"
DAY = "2026-11-26"
BADGE = {"tokopedia": "Mall", "blibli": "Flagship Store"}
SIZE = re.compile(r"\b(\d+[.,]?\d*)\s?(ml|gr|g|gram|pcs)\b", re.I)
price = lambda s: int(re.sub(r"\D", "", s.split("\n")[0])) if s and re.search(r"\d", s) else ""
rows, stores, seen = [], {}, set()
STOP = {"x", "dan", "with", "the", "for", "&", "-", "+", "untuk", "free", "gift", "dengan"}
BUNDLE = re.compile(r"regime|paket|bundl|twin|trip|2\s?pcs|3\s?pcs|isi \d|\bset\b|\bkit\b|\bduo\b|(?<!pa)(?<!\+)\+(?!\+)|\||\bx\b", re.I)
SZ = re.compile(r"\b\d+[.,]?\d*\s?(ml|gr|g|gram|pcs|mg)\b", re.I)
toks = lambda s: [t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP]
def match(brand, name, seen):
    b = set(toks(brand)); nt = [t for t in toks(SZ.sub(" ", name)) if t not in b]; c = set(toks(seen))
    miss = sum(t not in c for t in nt)
    if any(v in c and v not in set(toks(name)) for v in ("day", "night", "pagi", "malam", "kids", "body", "men")): return False
    if len(nt) <= 3 and " ".join(nt) not in " ".join(toks(seen)): return False
    if re.search(r"gift|hadiah|sample|trial|travel|mini|refill|\b5 ?ml\b", seen, re.I) and not re.search(r"gift|hadiah|sample|trial|travel|mini|refill|\b5 ?ml\b", name, re.I): return False
    if re.sub(r"[^a-z0-9]", "", brand.lower().split()[0]) not in re.sub(r"[^a-z0-9]", "", seen.lower()): return False
    return miss <= max(0, (len(nt) - 4) // 3) and not (BUNDLE.search(seen) and not BUNDLE.search(name))
recs = [json.loads(l) for f in sorted(glob.glob(D + "raw*.jsonl")) for l in open(f)]
# a later product-page check of the same url supersedes an earlier card-only row
best = {}
for d in recs:
    if d.get("status") not in ("pdp", "card"): continue
    url = (d.get("pdp") or {}).get("url") or d["href"]
    k = (d["product_id"], d["mkt"], url)
    if k not in best or d["status"] == "pdp": best[k] = d
for (pid, mkt, url), d in best.items():
    pd = dict(d.get("pdp") or {})
    if not pd.get("name") and pd.get("title"):
        pd["name"] = re.sub(r"^(Promo|Jual)\s+|(\s+Diskon \d+%)?\s+Di Seller .*$", "", pd["title"]).strip()
    if re.search(r"\b(set|kit|combo|paket|bundle)\b", d["name"], re.I): continue   # catalog bundles: no confirmable 1:1 listing
    notes = []
    if d["status"] == "pdp":
        ok = bool(pd.get("os") and pd.get("shop") and pd.get("name"))
        if not match(d["brand"], d["name"], pd.get("name") or d["card_name"]): continue   # wrong product
        if not pd.get("os"): notes.append("trusted badge not found on product page")
        name_seen = pd.get("name") or d["card_name"]
    else:
        if not match(d["brand"], d["name"], d["card_name"]): continue
        ok = False
        notes.append(f"seen in {BADGE[mkt]}-filtered search with badge; product page not opened")
        name_seen = d["card_name"]
    sz_cat = {m[0].replace(",", ".") for m in SIZE.findall(d["name"])}
    sz_seen = {m[0].replace(",", ".") for m in SIZE.findall(name_seen)}
    if sz_cat and sz_seen and not (sz_cat & sz_seen): continue   # different size variant
    if sz_cat and not (sz_cat & sz_seen): notes.append(f"size differs: catalog {'/'.join(sz_cat)}, listing {'/'.join(sz_seen) or '?'}")
    notes.append(f"listing title: {name_seen[:120]}")
    store = (pd.get("shop") or d.get("card_shop", "")).split(" - ")[0].strip()
    rows.append([pid, d["brand"], d["name"], mkt, store, BADGE[mkt], url, price(pd.get("price") or d.get("card_price", "")),
                 DAY, str(ok).lower(), "; ".join(notes)])
    # brand-level official store: store name / slug contains the brand
    btok = re.sub(r"[^a-z0-9]", "", d["brand"].lower().split()[0])
    if mkt == "tokopedia":
        slug = url.split("tokopedia.com/")[1].split("/")[0]; surl = "https://www.tokopedia.com/" + slug
        hay = (slug + store).lower().replace("-", "")
    else:
        surl = pd.get("merchant", ""); hay = store.lower().replace(" ", "")
    if btok and btok in hay and surl and ok:
        stores[(d["brand"], mkt, surl)] = [d["brand"], mkt, store, BADGE[mkt], surl, "true", DAY]
rows.sort(key=lambda r: (r[0], r[3], r[9] != "true"))
with open(P + "links.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow("product_id,brand,name,marketplace,store_name,store_badge,url,price_idr,checked_at,verified,notes".split(","))
    w.writerows(rows)
# brand store pages opened directly (stores.py)
for s in map(json.loads, open(D + "stores.jsonl")) if glob.glob(D + "stores.jsonl") else []:
    if s.get("err") or not s.get("os") or s.get("url", "").endswith("/saturdaysofficial"): continue   # different brand
    bt = re.sub(r"[^a-z0-9]", "", s["brand"].lower().split()[0])
    if s["mkt"] == "tokopedia":
        if not s.get("name"): continue
        stores[(s["brand"], "tokopedia", s["url"])] = [s["brand"], "tokopedia", s["name"], "Mall", s["url"], "true", DAY]
    elif "/merchant/" in s["url"] and bt in s["title"].lower().replace(" ", ""):
        stores[(s["brand"], "blibli", s["url"])] = [s["brand"], "blibli", s["shop"], "Flagship Store", s["url"], "true", DAY]
# product-derived blibli rows have no merchant url; keep only rows with a url
stores = {k: v for k, v in stores.items() if v[4]}
with open(P + "brand_stores.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow("brand,marketplace,store_name,store_badge,store_url,verified,checked_at".split(","))
    w.writerows(sorted(stores.values()))
print(len(rows), "links", sum(r[9] == "true" for r in rows), "verified;", len(stores), "brand stores")
