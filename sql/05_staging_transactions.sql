CREATE OR REPLACE VIEW staging.transactions AS
SELECT
    f.shop_id,
    (t.value->>'transaction_id')::bigint  AS transaction_id,
    (r.value->>'receipt_id')::bigint      AS receipt_id,
    (t.value->>'listing_id')::bigint      AS listing_id,
    (t.value->>'quantity')::int           AS quantity,
    staging.money(t.value->'price')       AS price,
    (t.value->>'shop_coupon')::numeric    AS discount
FROM raw.files AS f
CROSS JOIN LATERAL jsonb_array_elements(f.payload->'results') AS r(value)
CROSS JOIN LATERAL jsonb_array_elements(r.value->'transactions') AS t(value)
WHERE f.entity = 'receipts';