CREATE OR REPLACE VIEW staging.listings AS
SELECT DISTINCT ON (f.shop_id, (l.value->>'listing_id')::bigint)
    f.shop_id,
    (l.value->>'listing_id')::bigint                      AS listing_id,
    l.value->>'state'                                     AS state,
    l.value->>'title'                                     AS title,
    to_timestamp((l.value->>'original_creation_timestamp')::bigint) AS created_at,
    to_timestamp((l.value->>'last_modified_timestamp')::bigint)     AS modified_at,
    staging.money(l.value->'price')                       AS price,
    (l.value->>'quantity')::int                           AS quantity,
    (l.value->>'views')::int                              AS views,
    (l.value->>'num_favorers')::int                       AS favorers,
    (l.value->>'taxonomy_id')::bigint                     AS taxonomy_id,
    (l.value->>'shop_section_id')::bigint                 AS shop_section_id,
    (l.value->>'has_variations')::boolean                 AS has_variations,
    (l.value->>'is_personalizable')::boolean              AS is_personalizable,
    (l.value->>'should_auto_renew')::boolean              AS should_auto_renew
FROM raw.files AS f
CROSS JOIN LATERAL jsonb_array_elements(f.payload->'results') AS l(value)
WHERE f.entity = 'listings'
ORDER BY f.shop_id, (l.value->>'listing_id')::bigint, f.loaded_at DESC;