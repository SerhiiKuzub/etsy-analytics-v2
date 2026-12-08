CREATE OR REPLACE VIEW staging.ledger AS
SELECT
    f.shop_id,
    (e.value->>'entry_id')::bigint                      AS entry_id,
    (e.value->>'parent_entry_id')::bigint               AS parent_entry_id,
    e.value->>'ledger_type'                             AS ledger_type,
    e.value->>'reference_type'                          AS reference_type,
    (e.value->>'reference_id')::bigint                  AS reference_id,
    round((e.value->>'amount')::numeric / 100, 2)       AS amount,
    round((e.value->>'balance')::numeric / 100, 2)      AS balance,
    e.value->>'currency'                                AS currency,
    to_timestamp((e.value->>'created_timestamp')::bigint) AS created_at,
    (e.value->>'sequence_number')::bigint               AS sequence_number
FROM raw.files f
CROSS JOIN LATERAL jsonb_array_elements(f.payload->'results') AS e(value)
WHERE f.entity = 'ledger';