"""
Вивантаження (listings) data/raw/<shop_code>/listings.

python -m src.extract.extract_listings
"""
import json

from src.extract.etsy_client import get_pages
from src.shop import Shop, get_shop, shop_codes

STATES = ["active", "inactive", "draft", "expired", "sold_out"]


def extract_listings(shop: Shop) -> None:
    out_dir = shop.raw_dir / "listings"
    out_dir.mkdir(parents=True, exist_ok=True)

    for state in STATES:
        # Прибираємо файли минулого запуску
        for old in out_dir.glob(f"{state}_*.json"):
            old.unlink()

        total = 0
        pages = get_pages(shop, f"/shops/{shop.shop_id}/listings", {"state": state})
        for n, page in enumerate(pages, start=1):
            path = out_dir / f"{state}_{n:03d}.json"
            path.write_text(json.dumps(page, ensure_ascii=False, indent=2),
                            encoding="utf-8")
            total += len(page.get("results", []))
        print(f"{shop.code}: {state}: {total} товарів")


def main() -> None:
    for code in shop_codes():
        extract_listings(get_shop(code))


if __name__ == "__main__":
    main()