import csv, json, re, time, urllib.parse
D = str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'data' / 'products' / 'links_work') + '/'
cdp("Emulation.setDeviceMetricsOverride", width=1280, height=900, deviceScaleFactor=1, mobile=False)
T = list(csv.DictReader(open("/home/jamalkya/dev-ai/acne-ml/data/products/link_targets.csv")))
freq = {}
for r in T: freq[r["brand"]] = freq.get(r["brand"], 0) + int(r["times_recommended"])
brands = sorted(freq, key=lambda b: -freq[b])
recs = [json.loads(l) for f in ("raw.jsonl", "old_raw1.jsonl") for l in open(D + f)]
last = [0.0]
def go(u):
    w = 5 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    goto_url(u); wait_for_load(); time.sleep(4); last[0] = time.time()
def btok(b): return re.sub(r"[^a-z0-9]", "", b.lower().split()[0])
def emit(d):
    with open(D + "stores.jsonl", "a") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n")
def tok_cands(b):
    c = []
    for d in recs:
        if d["brand"] == b and d["mkt"] == "tokopedia" and "href" in d:
            s = d["href"].split("tokopedia.com/")[1].split("/")[0]
            if btok(b) in (s + d.get("card_shop", "")).lower().replace("-", "") and s not in c: c.append(s)
    if c: return c
    go("https://www.tokopedia.com/search?shop_tier=2&q=" + urllib.parse.quote(b.lower()))
    cards = js("""[...document.querySelectorAll('a[href*="tokopedia.com/"]')].filter(a=>/Rp/.test(a.innerText)).slice(0,40).map(a=>({href:a.href.split('?')[0],text:a.innerText,os:!![...a.querySelectorAll('img[alt="shop badge"]')].find(i=>/badge_os/.test(i.src))}))""") or []
    for x in cards:
        lines = [l for l in x["text"].split("\n") if l.strip()]; shop = lines[-2] if len(lines) > 1 else ""
        s = x["href"].split("tokopedia.com/")[1].split("/")[0]
        if x["os"] and btok(b) in (s + shop).lower().replace("-", "").replace(" ", "") and s not in c: c.append(s)
    return c
def bli_cands(b):
    c = []
    for d in recs:
        if d["brand"] == b and d["mkt"] == "blibli" and "href" in d and btok(b) in d.get("card_shop", "").lower().replace(" ", ""):
            c.append((d["card_shop"], d["href"]))
    if not c:
        go("https://www.blibli.com/cari/" + urllib.parse.quote(b.lower()) + "?seller=Flagship+Store")
        for _ in range(10):
            if js("""document.querySelectorAll('a[id^="product-card__"]').length>0"""): break
            time.sleep(1)
        for x in js("""[...document.querySelectorAll('a[id^="product-card__"]')].slice(0,40).map(a=>({href:a.href.split('?')[0],text:a.innerText}))""") or []:
            shop = next((l for l in x["text"].split("\n") if "Flagship Store" in l), "")
            if shop and btok(b) in shop.lower().replace(" ", ""): c.append((shop, x["href"]))
    out = {}
    for shop, href in c:
        m = re.search(r"/(?:ps|is)--([A-Z0-9]+-\d+)-", href)
        if m: out.setdefault(shop, "https://www.blibli.com/merchant/" + re.sub(r"[^a-z0-9]+", "-", shop.lower()).strip("-") + "/" + m.group(1))
    return list(out.items())
for b in brands:
    try:
        for s in tok_cands(b)[:2]:
            go("https://www.tokopedia.com/" + s)
            r = js("""(()=>{const e=document.querySelector('[data-testid=shopTierTypeHeader]');const n=document.querySelector('[data-testid=shopNameHeader]');
              return {bg:e?getComputedStyle(e).backgroundImage:'',name:n?n.innerText.trim():'',url:location.href.split('?')[0]}})()""")
            emit({"brand": b, "mkt": "tokopedia", "slug": s, **r, "os": "badge_os" in r["bg"]})
        for shop, u in bli_cands(b)[:1]:
            go(u)
            for _ in range(8):
                if shop.split()[0].lower() in js("document.title").lower(): break
                time.sleep(1)
            r = js("""({title:document.title,url:location.href.split('?')[0],os:!!document.querySelector('img[alt="official store"], img[src*="logo-flagship-store"], img[src*="flagship"]')})""")
            emit({"brand": b, "mkt": "blibli", "shop": shop, **r})
    except Exception as e:
        emit({"brand": b, "err": str(e)[:200]})
print("stores done")
