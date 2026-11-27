# Executed inside browser-harness (helpers pre-imported). Env: START, END, NVERIFY, MKTS.
import os, csv, json, re, time, urllib.parse
D = str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'data' / 'products' / 'links_work') + '/'
OUT = D + "raw.jsonl"
T = list(csv.DictReader(open("/home/jamalkya/dev-ai/acne-ml/data/products/link_targets.csv")))
S, E = int(os.environ["START"]), int(os.environ["END"])
NV = int(os.environ.get("NVERIFY", "1"))
MKTS = os.environ.get("MKTS", "tokopedia,blibli").split(",")
SIZE = re.compile(r"\b\d+[.,]?\d*\s?(ml|gr|g|gram|pcs|mg)\b", re.I)
STOP = {"x", "dan", "with", "the", "for", "&", "-", "+", "untuk", "free", "gift", "dengan"}
last = [0.0]
cdp("Emulation.setDeviceMetricsOverride", width=1280, height=900, deviceScaleFactor=1, mobile=False)

def go(url):
    w = 5 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    goto_url(url); wait_for_load(); time.sleep(4); last[0] = time.time()

def toks(s): return [t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP]

def name_toks(brand, name):
    b = set(toks(brand)); return [t for t in toks(SIZE.sub(" ", name)) if t not in b]

def score(brand, name, cand):
    nt = name_toks(brand, name); c = set(toks(cand))
    miss = sum(t not in c for t in nt)
    if miss > max(0, (len(nt) - 4) // 3): return 0.0   # short names: every token must match
    return round(1 - miss / max(1, len(nt)), 2)

BUNDLE = re.compile(r"paket|bundl|twin|trip|2\s?pcs|3\s?pcs|isi \d|\bset\b|\bkit\b|\bduo\b|(?<!pa)(?<!\+)\+(?!\+)|\||\bx\b", re.I)
def bundle_mismatch(name, cand): return bool(BUNDLE.search(cand)) and not BUNDLE.search(name)

def query(brand, name, n=7):
    nt = name_toks(brand, name)
    return " ".join([brand.lower()] + nt[:n])

def emit(d):
    with open(OUT, "a") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush()

def tokped(p):
    q = query(p["brand"], p["name"])
    go("https://www.tokopedia.com/search?shop_tier=2&q=" + urllib.parse.quote(q))
    if "/search" not in page_info()["url"]:
        emit({**p, "mkt": "tokopedia", "status": "wall", "url": page_info()["url"]}); return
    cards = js("""[...document.querySelectorAll('a[href*="tokopedia.com/"]')].filter(a=>/Rp/.test(a.innerText)).slice(0,30).map(a=>({href:a.href.split('?')[0],text:a.innerText,os:!![...a.querySelectorAll('img[alt="shop badge"]')].find(i=>/badge_os/.test(i.src))}))""") or []
    best = {}
    for c in cards:
        lines = [l for l in c["text"].split("\n") if l.strip()]
        nm = max(lines, key=len); shop = lines[-2] if len(lines) >= 2 else ""
        price = next((l for l in lines if l.startswith("Rp")), "")
        slug = c["href"].split("tokopedia.com/")[1].split("/")[0]
        sc = score(p["brand"], p["name"], nm)
        if c["os"] and sc > 0 and not bundle_mismatch(p['name'], nm) and (slug not in best or sc > best[slug]["score"]):
            best[slug] = {"href": c["href"], "card_name": nm, "card_shop": shop, "card_price": price, "score": sc}
    cands = sorted(best.values(), key=lambda d: (-d["score"], len(d["card_name"])))[:3]
    if not cands: emit({**p, "mkt": "tokopedia", "status": "none", "q": q}); return
    for i, c in enumerate(cands):
        d = {**p, "mkt": "tokopedia", "q": q, **c, "status": "card"}
        if i < NV:
            go(c["href"])
            r = js("""(()=>{const g=id=>{const e=document.querySelector('[data-testid="'+id+'"]');return e?e.innerText.trim():''};
              return {name:g('lblPDPDetailProductName'),price:g('pdpProductPrice'),shop:g('llbPDPFooterShopName'),
              os:!!document.querySelector('[data-testid="pdpShopBadgeOS"], img[alt="Official Store"]'),url:location.href.split('?')[0]}})()""")
            d.update({"status": "pdp", "pdp": r})
        emit(d)

def blibli(p, n=7):
    q = query(p["brand"], p["name"], n)
    go("https://www.blibli.com/cari/" + urllib.parse.quote(q) + "?seller=Flagship+Store")
    for _ in range(12):
        if js("document.querySelectorAll('a[id^=\"product-card__\"]').length>0 || /Produknya belum ada/.test(document.body.innerText)"): break
        time.sleep(1)
    time.sleep(1)
    u = page_info()["url"]
    cards = js("""[...document.querySelectorAll('a[id^="product-card__"]')].slice(0,30).map(a=>({href:a.href.split('?')[0],text:a.innerText}))""") or []
    best = {}
    for c in cards:
        lines = [l for l in c["text"].split("\n") if l.strip()]
        shop = next((l for l in lines if "Flagship Store" in l or "Official Store" in l), "")
        if not shop: continue
        nm = max(lines, key=len); price = next((l for l in lines if l.startswith("Rp")), "")
        sc = score(p["brand"], p["name"], nm)
        if sc > 0 and not bundle_mismatch(p['name'], nm) and (shop not in best or sc > best[shop]["score"]):
            best[shop] = {"href": c["href"], "card_name": nm, "card_shop": shop, "card_price": price, "score": sc}
    cands = sorted(best.values(), key=lambda d: (-d["score"], len(d["card_name"])))[:3]
    if not cands:
        if n > 3: return blibli(p, 3)
        emit({**p, "mkt": "blibli", "status": "none", "q": q, "search_url": u}); return
    for i, c in enumerate(cands):
        d = {**p, "mkt": "blibli", "q": q, **c, "status": "card"}
        if i < NV:
            go(c["href"])
            r = js("""(()=>{const t=document.title;const m=t.match(/Di Seller (.*?)(?: - Gudang Blibli)? \\| Blibli/);
              const h=document.querySelector('h1');const pr=[...document.querySelectorAll('*')].find(e=>e.children.length==0&&/^Rp[0-9.]+$/.test(e.innerText||''));
              const ml=[...document.querySelectorAll('a[href*="/merchant/"]')].map(a=>a.href.split('?')[0])[0]||'';
              return {name:h?h.innerText.trim():'',price:pr?pr.innerText:'',shop:m?m[1]:'',os:!!document.querySelector('img[alt="official store"], img[src*="logo-flagship-store"]'),url:location.href.split('?')[0],merchant:ml,title:t}})()""")
            d.update({"status": "pdp", "pdp": r})
        emit(d)

for p in T[S:E]:
    p = {k: p[k] for k in ("product_id", "brand", "name", "times_recommended")}
    for m in MKTS:
        try: (tokped if m == "tokopedia" else blibli)(p)
        except Exception as e: emit({**p, "mkt": m, "status": "error", "err": str(e)[:200]})
print("done", S, E)
