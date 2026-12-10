CREATE OR REPLACE VIEW marts.listing_funnel AS
SELECT
    l.shop_id,
    l.listing_id,
    l.created_at::date AS created_date,
    l.views,
    l.favorers,
    COALESCE(m.orders, 0) AS orders,
    COALESCE(m.units, 0) AS units,
    100.0 * l.favorers / NULLIF(l.views, 0) AS favorers_per_100_views,
    100.0 * COALESCE(m.orders, 0) / NULLIF(l.views, 0) AS orders_per_100_views
FROM staging.listings AS l
LEFT JOIN marts.product_margin AS m
    ON m.shop_id = l.shop_id AND m.listing_id = l.listing_id
WHERE l.state = 'active';