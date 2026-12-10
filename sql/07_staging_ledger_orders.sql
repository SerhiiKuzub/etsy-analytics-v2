CREATE OR REPLACE VIEW staging.ledger_orders AS
WITH direct AS (
    SELECT l.shop_id, l.entry_id, l.parent_entry_id, l.ledger_type,
           l.amount, l.created_at, m.category,
           CASE l.reference_type
               WHEN 'receipt'        THEN l.reference_id
               WHEN 'transaction'    THEN t.receipt_id
               WHEN 'processing_fee' THEN p.receipt_id
           END AS receipt_id
    FROM staging.ledger AS l
    LEFT JOIN staging.ledger_type_map AS m ON m.ledger_type = l.ledger_type
    LEFT JOIN staging.transactions AS t
        ON t.shop_id = l.shop_id AND t.transaction_id = l.reference_id
    LEFT JOIN staging.payments AS p
        ON p.shop_id = l.shop_id AND p.payment_id = l.reference_id
)
SELECT d.shop_id, d.entry_id, d.ledger_type, d.amount, d.created_at,
       COALESCE(d.receipt_id, par.receipt_id, gp.receipt_id) AS receipt_id,
       CASE
           WHEN d.category   <> 'vat_on_fee' THEN d.category
           WHEN par.category <> 'vat_on_fee' THEN par.category
           ELSE gp.category
       END AS source_category,
       CASE
           WHEN d.category   <> 'vat_on_fee' THEN d.ledger_type
           WHEN par.category <> 'vat_on_fee' THEN par.ledger_type
           ELSE gp.ledger_type
       END AS source_type
FROM direct AS d
LEFT JOIN direct AS par
    ON par.shop_id = d.shop_id AND par.entry_id = d.parent_entry_id
LEFT JOIN direct AS gp
    ON gp.shop_id = par.shop_id AND gp.entry_id = par.parent_entry_id
WHERE d.category IN ('order_fee', 'order_fee_refund', 'vat_on_fee');