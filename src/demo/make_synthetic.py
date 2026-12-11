"""Generate synthetic Etsy-like data in data/synthetic. No real data is read."""
import json
import random
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("data/synthetic")
SHOPS = {"shop_1": {"shop_id": 1001, "listings": 60},
         "shop_2": {"shop_id": 1002, "listings": 30}}
START = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp())
END = int(datetime(2026, 11, 30, tzinfo=timezone.utc).timestamp())
rng = random.Random(42)

def money(cents):
    return {"amount": cents, "divisor": 100, "currency_code": "USD"}

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")

def make_listings(shop_id, count):
    listings = []
    for i in range(1, count + 1):
        created = START if i <= 10 else rng.randint(START, END)
        state = rng.choices(["active", "sold_out", "inactive", "expired", "draft"],
                            weights=[70, 10, 8, 8, 4])[0]
        views = rng.randint(20, 3000)
        listings.append({
            "listing_id": shop_id * 1_000_000 + i, "shop_id": shop_id,
            "title": f"Product {i:03d}", "state": state,
            "price": money(rng.randrange(800, 6000, 50)),
            "quantity": 0 if state == "sold_out" else rng.randint(1, 20),
            "views": views, "num_favorers": int(views * rng.uniform(0.01, 0.08)),
            "original_creation_timestamp": created,
            "last_modified_timestamp": rng.randint(created, END),
            "taxonomy_id": rng.choice([1, 2, 3]),
            "shop_section_id": rng.choice([11, 12, 13]),
            "has_variations": rng.random() < 0.3,
            "is_personalizable": rng.random() < 0.2,
            "should_auto_renew": rng.random() < 0.8})
    return listings

def main():
    for code, shop in SHOPS.items():
        listings = make_listings(shop["shop_id"], shop["listings"])
        write(OUT / code / "listings" / "listings.json",
              {"count": len(listings), "results": listings})
        print(code, len(listings), "listings")
    write(OUT / "shops.json", {c: s["shop_id"] for c, s in SHOPS.items()})

if __name__ == "__main__":
    main()