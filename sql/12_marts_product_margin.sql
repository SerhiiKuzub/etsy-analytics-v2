CREATE OR REPLACE VIEW marts.product_margin AS
SELECT
    shop_id,
    listing_id,
    sum(quantity) AS units,
    count(DISTINCT receipt_id) AS orders,
    sum(item_revenue) AS revenue,
    sum(item_commission) AS commissions,
    sum(item_offsite_ads_commission) AS offsite_ads_commissions,
    (sum(item_revenue) - sum(item_commission))
        / NULLIF(sum(item_revenue), 0) AS margin_without_cogs,
    (sum(item_revenue) - sum(item_commission) + sum(item_offsite_ads_commission))
        / NULLIF(sum(item_revenue), 0) AS base_margin_without_cogs
FROM marts.order_items
GROUP BY shop_id, listing_id;