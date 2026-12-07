CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;


CREATE TABLE IF NOT EXISTS raw.shops (
    shop_id   bigint PRIMARY KEY,
    shop_code text   NOT NULL UNIQUE
);


CREATE TABLE IF NOT EXISTS raw.files (
    file_id   bigserial   PRIMARY KEY,
    shop_id   bigint      NOT NULL REFERENCES raw.shops (shop_id),
    entity    text        NOT NULL CHECK (entity IN ('listings', 'receipts', 'ledger')),
    file_name text        NOT NULL,
    payload   jsonb       NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (shop_id, entity, file_name)
);