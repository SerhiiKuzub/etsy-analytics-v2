CREATE OR REPLACE VIEW marts.dim_shop AS
SELECT shop_id, shop_code
FROM raw.shops;

CREATE OR REPLACE VIEW marts.dim_listing AS
SELECT shop_id, listing_id, title, state, price
FROM staging.listings;