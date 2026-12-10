CREATE OR REPLACE VIEW marts.channel_summary AS
SELECT
    r.shop_id,
    date_trunc('month', r.created_at)::date AS month,
    CASE WHEN c.offsite_ads_commissions <> 0 THEN 'offsite_ads' ELSE 'other' END AS channel,
    count(*)                                AS orders,
    sum(r.subtotal)                         AS revenue,
    sum(c.commissions)                      AS commissions,
    sum(c.offsite_ads_commissions)          AS offsite_ads_commissions,
    (sum(r.subtotal) - sum(c.commissions))
        / nullif(sum(r.subtotal), 0)        AS margin_without_cogs,
    (sum(r.subtotal) - sum(c.commissions) + sum(c.offsite_ads_commissions))
        / nullif(sum(r.subtotal), 0)        AS base_margin_without_cogs
FROM staging.receipts r
JOIN marts.order_commissions c USING (shop_id, receipt_id)
WHERE r.status <> 'Canceled'
GROUP BY 1, 2, 3;