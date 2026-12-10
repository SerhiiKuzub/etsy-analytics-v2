CREATE OR REPLACE VIEW marts.discount_summary AS
WITH orders AS (
    SELECT
        i.shop_id,
        i.receipt_id,
        sum(i.quantity) AS units,
        sum(i.item_revenue) AS revenue,
        sum(i.item_commission) AS commission,
        sum(t.discount) AS discount
    FROM marts.order_items AS i
    JOIN staging.transactions AS t
        ON t.shop_id = i.shop_id AND t.transaction_id = i.transaction_id
    GROUP BY i.shop_id, i.receipt_id
)
SELECT
    shop_id,
    discount > 0 AS discounted,
    count(*) AS orders,
    round(avg(units), 2) AS avg_units,
    round(avg(revenue), 2) AS avg_order,
    round(sum(discount), 2) AS discount_total,
    round(100 * sum(discount) / NULLIF(sum(revenue) + sum(discount), 0), 1) AS discount_pct,
    round(sum(revenue) - sum(commission), 2) AS after_commissions
FROM orders
GROUP BY shop_id, discount > 0;