"""Find product photos whose URL no longer loads (shops delete old thumbnails) and clear them in the DB, so the
catalogue sorts products with a real photo first and never shows a broken image as its first impression.

    uv run python scripts/check_product_images.py          # report only
    uv run python scripts/check_product_images.py --apply  # set image_url = '' for dead photos

Read-only towards the shops: one small GET per photo, 6 at a time, ordinary browser user agent, no retries.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import store  # noqa: E402

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156 Safari/537.36"


def status(client: httpx.Client, url: str) -> int:
    """HTTP status of the photo; 415 when the answer is not an image; 0 when the network failed (kept)."""
    try:  # GET with a 1-byte range: some CDNs answer HEAD differently from GET
        r = client.get(url, headers={"Range": "bytes=0-0"})
    except httpx.HTTPError:
        return 0
    if r.status_code < 400 and not r.headers.get("content-type", "").startswith("image/"):
        return 415
    return r.status_code


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    with store.connect() as conn:
        rows = conn.execute("SELECT product_id, image_url FROM products WHERE coalesce(image_url, '') <> ''").fetchall()
    with httpx.Client(timeout=15, follow_redirects=True, headers={"User-Agent": UA}) as client, ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda r: status(client, r[1]), rows))
    dead = [pid for (pid, _), code in zip(rows, codes) if code in (404, 410, 415)]
    print(f"checked {len(rows)} photos: {len(dead)} dead, {sum(c == 0 for c in codes)} unreachable (kept)")
    if args.apply and dead:
        with store.connect() as conn:
            conn.execute("UPDATE products SET image_url = '' WHERE product_id = ANY(%s)", (dead,))
        print(f"cleared {len(dead)} dead photo URLs")


if __name__ == "__main__":
    main()
