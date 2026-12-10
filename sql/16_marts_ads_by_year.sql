CREATE OR REPLACE VIEW marts.ads_by_year AS
WITH etsy_ads AS (
    SELECT shop_id,
           date_part('year', created_at)::int AS year,
           -sum(amount) AS etsy_ads_cost
    FROM staging.ledger
    WHERE ledger_type = 'prolist'
    GROUP BY 1, 2
),
orders AS (
    SELECT r.shop_id,
           date_part('year', r.created_at)::int AS year,
           count(*)                             AS orders,
           sum(r.subtotal)                      AS revenue,
           sum(c.offsite_ads_commissions)       AS offsite_ads_cost
    FROM staging.receipts r
    JOIN marts.order_commissions c USING (shop_id, receipt_id)
    WHERE r.status <> 'Canceled'
    GROUP BY 1, 2
)
SELECT shop_id,
       year,
       o.orders,
       o.revenue,
       a.etsy_ads_cost,
       o.offsite_ads_cost,
       a.etsy_ads_cost    / nullif(o.revenue, 0) AS etsy_ads_share_of_revenue,
       o.offsite_ads_cost / nullif(o.revenue, 0) AS offsite_ads_share_of_revenue
FROM orders o
FULL JOIN etsy_ads a USING (shop_id, year);