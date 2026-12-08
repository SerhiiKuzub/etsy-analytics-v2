CREATE OR REPLACE FUNCTION staging.money(j jsonb)
RETURNS numeric
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT round((j->>'amount')::numeric / (j->>'divisor')::numeric, 2)
$$; 

CREATE OR REPLACE VIEW staging.receipts AS
SELECT
    f.shop_id,
    (r.value->>'receipt_id')::bigint                  AS receipt_id,
    to_timestamp((r.value->>'created_timestamp')::bigint) AS created_at,
    r.value->>'status'                                AS status,
    (r.value->>'is_paid')::boolean                    AS is_paid,
    (r.value->>'is_shipped')::boolean                 AS is_shipped,
    staging.money(r.value->'total_price')             AS total_price,
    staging.money(r.value->'discount_amt')            AS discount_amt,
    staging.money(r.value->'subtotal')                AS subtotal,
    staging.money(r.value->'total_shipping_cost')     AS shipping_cost,
    staging.money(r.value->'total_tax_cost')          AS tax_cost,
    staging.money(r.value->'total_vat_cost')          AS vat_cost,
    staging.money(r.value->'grandtotal')              AS grandtotal
FROM raw.files f
CROSS JOIN LATERAL jsonb_array_elements(f.payload->'results') AS r(value)
WHERE f.entity = 'receipts';