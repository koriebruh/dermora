# Opens product pages for card-only rows (most-recommended products first). Env: MAXP (max page loads).
import json, time, os
D = str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'data' / 'products' / 'links_work') + '/'
cdp("Emulation.setDeviceMetricsOverride", width=1280, height=900, deviceScaleFactor=1, mobile=False)
todo = [r for r in map(json.loads, open(D + "todo.jsonl"))][:int(os.environ.get("MAXP", "60"))]
TOK = """(()=>{const g=id=>{const e=document.querySelector('[data-testid="'+id+'"]');return e?e.innerText.trim():''};
  return {name:g('lblPDPDetailProductName'),price:g('pdpProductPrice'),shop:g('llbPDPFooterShopName'),
  os:!!document.querySelector('[data-testid="pdpShopBadgeOS"], img[alt="Official Store"]'),url:location.href.split('?')[0]}})()"""
BLI = """(()=>{const t=document.title;const m=t.match(/Di Seller (.*?) \\| Blibli/);
  const pr=[...document.querySelectorAll('*')].find(e=>e.children.length==0&&/^Rp[0-9.]+$/.test(e.innerText||''));
  return {name:'',price:pr?pr.innerText:'',shop:m?m[1]:'',os:!!document.querySelector('img[alt="official store"], img[src*="logo-flagship-store"]'),url:location.href.split('?')[0],title:t}})()"""
for d in todo:
    time.sleep(5)
    try:
        goto_url(d["href"]); wait_for_load(); time.sleep(4)
        if d["mkt"] == "blibli":
            for _ in range(8):
                if "Di Seller" in js("document.title"): break
                time.sleep(1)
        d.update({"status": "pdp", "pdp": js(TOK if d["mkt"] == "tokopedia" else BLI)})
    except Exception as e:
        d.update({"status": "card", "err": str(e)[:200]})
    with open(D + "raw_verify.jsonl", "a") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush()
print("verified", len(todo))
