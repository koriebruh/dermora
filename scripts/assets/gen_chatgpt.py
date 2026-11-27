"""Generate images in ChatGPT through the user's own Chrome (browser-harness), one job after another.

    BU_CDP_URL=http://127.0.0.1:9333 ASSET_JOBS=data/ai_assets/jobs.txt browser-harness < scripts/assets/gen_chatgpt.py

Job file: blocks "output/path.png|||prompt", separated by a line with ";;;". Each job starts in the same,
fresh ChatGPT chat; the script waits for a NEW image (never one shown before), saves it and prints
"saved <path>" or "FAILED <path>". If ChatGPT answers with a question instead of an image, it is told once
to just make the image. Runs inside browser-harness (its helpers: list_tabs, switch_tab, js, cdp, ...).
"""
import base64
import os
import time

jobs_file = os.environ.get("ASSET_JOBS", "data/ai_assets/jobs.txt")
c = [x for x in list_tabs() if "chatgpt.com" in x.get("url", "")][0]
switch_tab(c)
goto_url("https://chatgpt.com/"); wait_for_load(); time.sleep(4)   # a fresh chat: no older images to confuse
# uploaded references show up in our own message ("Lampiran pengguna" / "Uploaded image"): never a result
LAST = ("(()=>{const a=[...document.querySelectorAll('main img')].filter(i=>i.naturalWidth>400"
        "&&!/lampiran|upload|attach/i.test(i.alt||''));return a.length?a[a.length-1].src:''})()")
ALL = "[...document.querySelectorAll('main img')].map(i=>i.src)"


def busy():
    return js("!!document.querySelector('[data-testid=stop-button]')")


def send(prompt):
    for _ in range(20):                      # the box can be missing for a moment while a reply renders
        nodes = cdp("Accessibility.getFullAXTree")["nodes"]
        boxes = [n for n in nodes if n.get("role", {}).get("value") == "textbox"]
        if boxes:
            break
        time.sleep(3)
    q = cdp("DOM.getBoxModel", backendNodeId=boxes[0]["backendDOMNodeId"])["model"]["content"]
    click_at_xy(sum(q[0::2]) / 4, sum(q[1::2]) / 4)
    cdp("Input.insertText", text=prompt); time.sleep(1); press_key("Enter")


def wait_new(seen, limit=600):
    t0, nudged = time.time(), False
    time.sleep(8)
    while time.time() - t0 < limit:
        cur = js(LAST)
        if cur and cur not in seen and not busy():
            return cur
        if not nudged and not busy() and time.time() - t0 > 45:
            send("Langsung buat gambarnya sekarang sesuai permintaan terakhir, tanpa bertanya lagi."); nudged = True; time.sleep(10)
        time.sleep(5)
    return None


def attach(paths):
    """Upload reference images into the message box (ChatGPT's own file input)."""
    root = cdp("DOM.getDocument", depth=-1, pierce=True)["root"]["nodeId"]
    ids = cdp("DOM.querySelectorAll", nodeId=root, selector="input[type=file]")["nodeIds"]
    cdp("DOM.setFileInputFiles", nodeId=ids[0], files=[os.path.abspath(p) for p in paths])
    time.sleep(8)  # let the upload finish before the prompt is sent


for job in open(jobs_file, encoding="utf-8").read().split("\n;;;\n"):
    if not job.strip():
        continue
    path, prompt = job.split("|||", 1)
    prompt = prompt.strip()
    while busy():
        time.sleep(3)
    if prompt.startswith("[[ref:"):  # "[[ref:a.webp,b.webp]] prompt" uploads those images first
        refs, prompt = prompt[6:].split("]]", 1)
        attach([r.strip() for r in refs.split(",")])
        prompt = prompt.strip()
    seen = set(js(ALL))  # taken after the upload, so a reference preview is never saved as the result
    send(prompt.strip() + " Langsung buat satu gambar sekarang, jangan bertanya.")
    cur = wait_new(seen)
    if not cur:
        print("FAILED", path.strip(), flush=True)
        continue
    b64 = js("(async()=>{const b=await (await fetch(%r)).blob();return await new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(b)})})()" % cur)
    open(path.strip(), "wb").write(base64.b64decode(b64.split(",", 1)[1]))
    print("saved", path.strip(), flush=True)
