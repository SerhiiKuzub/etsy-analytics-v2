CREATE OR REPLACE VIEW marts.order_items AS
WITH items AS (
    SELECT
        t.shop_id,
        t.receipt_id,
        t.transaction_id,
        t.listing_id,
        r.created_at,
        t.quantity,
        t.price * t.quantity - t.discount AS item_revenue
    FROM staging.transactions AS t
    JOIN staging.receipts AS r
        ON r.shop_id = t.shop_id AND r.receipt_id = t.receipt_id
    WHERE r.status <> 'Canceled'
)
SELECT
    i.*,
    c.commissions * i.item_revenue
        / NULLIF(sum(i.item_revenue) OVER (PARTITION BY i.shop_id, i.receipt_id), 0)
        AS item_commission,
    c.offsite_ads_commissions * i.item_revenue
        / NULLIF(sum(i.item_revenue) OVER (PARTITION BY i.shop_id, i.receipt_id), 0)
        AS item_offsite_ads_commission
FROM items AS i
JOIN marts.order_commissions AS c
    ON c.shop_id = i.shop_id AND c.receipt_id = i.receipt_id;