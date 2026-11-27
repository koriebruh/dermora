-- Product catalog. Idempotent: safe to run on every import. Plain Postgres (works on Neon).

CREATE TABLE IF NOT EXISTS products (
    product_id      text PRIMARY KEY,              -- app.schemas.product_id(brand, name)
    brand           text NOT NULL,
    name            text NOT NULL,
    category        text NOT NULL CHECK (category IN ('Cleanser', 'Treatment', 'Moisturizer', 'Suncare')),
    subcategory     text NOT NULL DEFAULT '',
    ingredients     text[] NOT NULL DEFAULT '{}',  -- lowercase INCI, label order
    key_ingredients text[] NOT NULL DEFAULT '{}',
    alcohol_free    boolean,
    fragrance_free  boolean,
    image_url       text NOT NULL DEFAULT '',
    source          text NOT NULL,                 -- sociolla / beautyhaul / skinsort / manual ...
    source_url      text NOT NULL DEFAULT '',
    available_in_id boolean,
    updated_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS products_ingredients_gin ON products USING gin (ingredients);
CREATE INDEX IF NOT EXISTS products_brand_lower ON products (lower(brand));
CREATE INDEX IF NOT EXISTS products_category ON products (category);

CREATE TABLE IF NOT EXISTS product_links (
    id          serial PRIMARY KEY,
    product_id  text NOT NULL REFERENCES products (product_id) ON DELETE CASCADE,
    marketplace text NOT NULL,                     -- shopee / tokopedia / blibli / sociolla / beautyhaul / official / other
    store_name  text NOT NULL DEFAULT '',
    store_badge text NOT NULL DEFAULT '',          -- Shopee Mall / Official Store / Mall / Official site
    url         text NOT NULL UNIQUE,
    price_idr   integer,
    checked_at  date,
    verified    boolean NOT NULL DEFAULT false,
    notes       text NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS product_links_product_id ON product_links (product_id);

-- brand-level official stores, used when a product has no product-level link
CREATE TABLE IF NOT EXISTS brand_stores (
    id          serial PRIMARY KEY,
    brand       text NOT NULL,
    marketplace text NOT NULL,
    store_name  text NOT NULL DEFAULT '',
    store_badge text NOT NULL DEFAULT '',
    store_url   text NOT NULL UNIQUE,
    verified    boolean NOT NULL DEFAULT false,
    checked_at  date
);
CREATE INDEX IF NOT EXISTS brand_stores_brand_lower ON brand_stores (lower(brand));
