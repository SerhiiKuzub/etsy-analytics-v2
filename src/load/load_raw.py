"""
Load raw Etsy JSON files from data/raw into PostgreSQL (table raw.files).
Layout on disk: data/raw/<shop_code>/<entity>/<file>.json

python -m src.load.load_raw
"""
import json
import os
from collections import Counter
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# src/load/load_raw.py -> parents[2] is the repository root
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_DIR = "data/raw"

UPSERT_SHOP = """
INSERT INTO raw.shops (shop_id, shop_code)
VALUES (%s, %s)
ON CONFLICT (shop_id) DO UPDATE SET shop_code = EXCLUDED.shop_code
"""

UPSERT_FILE = """
INSERT INTO raw.files (shop_id, entity, file_name, payload)
VALUES (%s, %s, %s, %s::jsonb)
ON CONFLICT (shop_id, entity, file_name)
DO UPDATE SET payload = EXCLUDED.payload, loaded_at = now()
"""


def main() -> None:
    load_dotenv(ROOT / ".env")

    raw_dir = ROOT / os.environ.get("RAW_DIR", DEFAULT_RAW_DIR)
    shops_file = raw_dir / "shops.json"
    demo_ids = json.loads(shops_file.read_text(encoding="utf-8")) if shops_file.exists() else {}

    if demo_ids:
        shop_codes = list(demo_ids)
    else:
        shop_codes = [c.strip() for c in os.environ["SHOP_CODES"].split(",") if c.strip()]
    loaded = Counter()

    with psycopg.connect() as conn:
        if demo_ids:
            other = conn.execute(
                "SELECT count(*) FROM raw.shops WHERE shop_id <> ALL(%s)",
                ([int(v) for v in demo_ids.values()],),
            ).fetchone()[0]
            if other:
                raise SystemExit("This database already holds other shops; "
                                 "load demo data into an empty database (etsy_demo).")

        for code in shop_codes:
            if demo_ids:
                shop_id = int(demo_ids[code])
            else:
                shop_id = int(os.environ[f"ETSY_SHOP_ID_{code.upper()}"])
            conn.execute(UPSERT_SHOP, (shop_id, code))

            shop_dir = raw_dir / code
            if not shop_dir.is_dir():
                print(f"WARNING: folder not found, skipped: {shop_dir}")
                continue

            for path in sorted(shop_dir.rglob("*.json")):
                rel = path.relative_to(shop_dir)
                if len(rel.parts) < 2:
                    print(f"WARNING: file outside an entity folder, skipped: {rel}")
                    continue
                entity = rel.parts[0]
                file_name = "/".join(rel.parts[1:])
                text = path.read_text(encoding="utf-8-sig")
                conn.execute(UPSERT_FILE, (shop_id, entity, file_name, text))
                loaded[(code, entity)] += 1

    for (code, entity), n in sorted(loaded.items()):
        print(f"{code:8} {entity:10} {n} files")
    print(f"Total: {sum(loaded.values())} files")


if __name__ == "__main__":
    main()