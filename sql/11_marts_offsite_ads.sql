CREATE OR REPLACE VIEW marts.offsite_ads_summary AS
WITH orders AS (
    SELECT
        shop_id,
        receipt_id,
        sum(item_revenue) AS revenue,
        sum(item_commission) AS commission,
        sum(item_offsite_ads_commission) AS offsite
    FROM marts.order_items
    GROUP BY shop_id, receipt_id
)
SELECT
    shop_id,
    offsite > 0 AS from_offsite_ads,
    count(*) AS orders,
    round(avg(revenue), 2) AS avg_order,
    round(sum(revenue), 2) AS revenue,
    round(sum(commission), 2) AS commissions,
    round(100 * sum(commission) / NULLIF(sum(revenue), 0), 1) AS commission_pct,
    round(sum(revenue) - sum(commission), 2) AS after_commissions
FROM orders
GROUP BY shop_id, offsite > 0;