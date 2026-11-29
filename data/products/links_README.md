# Marketplace purchase links

Files:

- `link_targets.csv` lists the products the recommender shows most often. It comes from `uv run --no-sync python -m scripts.select_link_targets`, which runs 15 expert and questionnaire scenarios at `top_k=5`. The file has 126 products from 56 brands. It reads `products.csv` only, because the recommender does not read `extra_products.csv` yet.
- `links.csv` holds product-level links: `product_id` (`app.schemas.product_id`), the marketplace, the store, the badge, the URL, `price_idr`, `checked_at` and `verified`. `notes` records the listing title as seen, plus a warning when the listing's size differs from the catalog size.
- `brand_stores.csv` holds each brand's official store per marketplace, as a fallback for products that have no product link.

Checked on the night of 2026-11-26/27 (WIB; `checked_at` says 2026-11-26 because the session crossed midnight), using a real Chrome via browser-harness. Browsing was logged out, read-only, one tab, at least 5 s between page loads, with images blocked.

## Rules

A row is `verified=true` only when its own page was opened and all of these were seen on it:

- **Tokopedia product page**: the title, the price, the shop name, and the Official Store badge (`data-testid=pdpShopBadgeOS`, image `badge_os.png`, alt "Official Store").
- **Tokopedia store page**: the `shopTierTypeHeader` icon is `badge_os.png`.
- **Blibli**: the page title reads "… Di Seller <store> | Blibli", and the badge image is `logo-flagship-store.svg` (alt "official store"). Merchant pages are at `/merchant/<slug>/<code>`.

Candidates came only from searches filtered to trusted sellers: Tokopedia `shop_tier=2` ("Mall") and Blibli `seller=Flagship+Store`.

Listings were rejected when they were:

- a different brand,
- missing words from the catalog name (names of three words or fewer must appear as an exact phrase),
- a bundle, twin pack or regime pack,
- a gift, sample, mini or refill listing,
- a day/night (or similar) variant that differs from the catalog product,
- a different size from the catalog.

Catalog items that are sets, kits or combos were skipped, because no listing can be confirmed as the same product. Prices are as shown while logged out, and some are short flash-sale or new-user prices.

## What the badges are called today

| Marketplace | Filter label | Badge on page |
|---|---|---|
| Tokopedia (TikTok Shop) | "Mall" (other tier: "Power Shop") | image alt "Official Store" (`badge_os.png`) |
| Blibli | "Flagship Store" | the store name ends in "Flagship Store"; logo alt "official store" |
| Shopee | not reached | not reached |

## Coverage (2026-11-26)

| | Tokopedia | Blibli | Shopee |
|---|---|---|---|
| Product links (all verified) | 66 | 58 | 0 |
| Targets with ≥1 link | 39 / 126 | 38 / 126 | 0 |
| Brand stores (all verified) | 45 (41 brands) | 16 (16 brands) | 0 |

- 56 of the 126 targets have at least one link. Of the top 30, 13 do.
- On Tokopedia, 6 targets have 3 stores, 15 have 2 and 18 have 1. On Blibli, 6 have 3, 8 have 2 and 24 have 1.
- 3 rows carry a "size differs" note, where the listing shows no size.
- 15 target brands have no verified store on either marketplace: BANOBAGI, BASE, BENTON, COCOON, HADA LABO, JARKEEN, KITSCHY, KLAIRS, MIRELLE BEAUTY, NEOGEN, OMNISKIN, PRECIOUS SKIN, SATURDAY LOOKS, THIS IS YOUR, YADAH.

**Why some targets have no link:**

- Some catalog names are odd or are sets.
- Some products have no Mall or Flagship listing.
- The search found no listing that passed the strict title match.

Use `brand_stores.csv` for these. For example, NATUR, COSRX, ADARA, AVOSKIN and TEDDY CLUBS have no product link but do have a verified brand store.

**Shopee:** three tries, both in the agent profile and in a clean logged-out context. Every page returned the "Masuk Diperlukan" traffic-verification wall (`/verify/traffic/error`). This included search and shop pages. No bypass was attempted.

## Caveats

- **Mall-badged resellers.** Some Mall-badged sellers are resellers rather than brand stores, such as nihonmart, Watsons, Style Korean, Apotek Alpro, GoApotik pharmacies, and stores like "Aki Murah Jakarta", "Mitech" and "Kios 0fficial". The last uses a zero in place of the O in "Official", so the name imitates an official store. Tokopedia shows the Official Store badge for them, so they were kept. Filter by `store_name` if only brand-owned stores are wanted.
- **Possible regional distributor.** `Wardah Beauty Sumatra` is Mall-badged but may be a regional distributor.

## Re-running

`extra_products.csv` (1,934 rows) is not targeted, because the recommender does not load it. Once it does, re-run `select_link_targets` and then the scraper on the new IDs.

The scraper scripts (`scrape.py`, `verify.py`, `stores.py`, `convert.py`) were kept outside the repository, in the agent's scratchpad.

## Lead review (2026-11-27)
- Removed store names that imitate "Official" with a zero ("Kios 0fficial"): a lookalike name
  carrying a marketplace badge is not treated as trusted.
- Scraper/verification scripts moved from the session scratchpad to `scripts/links/`; their working
  files (`*.jsonl`) live in `data/products/links_work/`.
