CREATE OR REPLACE VIEW marts.order_commissions AS
SELECT
    r.shop_id,
    r.receipt_id,
    r.created_at,
    COALESCE(-sum(lo.amount), 0) AS commissions
FROM staging.receipts AS r
LEFT JOIN staging.ledger_orders AS lo
    ON  lo.shop_id    = r.shop_id
    AND lo.receipt_id = r.receipt_id
    AND lo.source_category IN ('order_fee', 'order_fee_refund')
GROUP BY r.shop_id, r.receipt_id, r.created_at;