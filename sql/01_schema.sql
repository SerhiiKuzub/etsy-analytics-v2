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
    entity    text        NOT NULL CHECK (entity IN ('listings', 'receipts', 'ledger', 'payments')),
    file_name text        NOT NULL,
    payload   jsonb       NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (shop_id, entity, file_name)
);


ALTER TABLE raw.files DROP CONSTRAINT IF EXISTS files_entity_check;
ALTER TABLE raw.files ADD CONSTRAINT files_entity_check
    CHECK (entity IN ('listings', 'receipts', 'ledger', 'payments'));