CREATE OR REPLACE VIEW staging.payments AS
SELECT DISTINCT ON (f.shop_id, (p.value->>'payment_id')::bigint)
    f.shop_id,
    (p.value->>'payment_id')::bigint   AS payment_id,
    (p.value->>'receipt_id')::bigint   AS receipt_id,
    staging.money(p.value->'amount_fees') AS amount_fees
FROM raw.files AS f
CROSS JOIN LATERAL jsonb_array_elements(f.payload->'results') AS p(value)
WHERE f.entity = 'payments'
ORDER BY f.shop_id, (p.value->>'payment_id')::bigint, f.loaded_at DESC;