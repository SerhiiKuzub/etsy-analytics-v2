"""
Вивантаження (receipts) data/raw/<shop_code>/receipts.

python -m src.extract.extract_receipts
"""
import json

from src.extract.etsy_client import get_pages
from src.shop import Shop, get_shop, shop_codes


def extract_receipts(shop: Shop) -> None:
    out_dir = shop.raw_dir / "receipts"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Прибираємо файли минулого запуску
    for old in out_dir.glob("receipts_*.json"):
        old.unlink()

    total = 0
    pages = get_pages(
        shop,
        f"/shops/{shop.shop_id}/receipts",
        {"sort_on": "created", "sort_order": "asc"},
    )
    for n, page in enumerate(pages, start=1):
        path = out_dir / f"receipts_{n:03d}.json"
        path.write_text(json.dumps(page, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        total += len(page.get("results", []))
    print(f"{shop.code}: замовлень вивантажено {total}")


def main() -> None:
    for code in shop_codes():
        extract_receipts(get_shop(code))


if __name__ == "__main__":
    main()