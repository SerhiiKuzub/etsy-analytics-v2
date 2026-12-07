"""
Вивантаження (ledger) data/raw/<shop_code>/ledger.
вікнами по 30 днів від створення магазину до сьогодні.

python -m src.extract.extract_ledger
"""
import json
import time

from src.extract.etsy_client import get, get_pages
from src.shop import Shop, get_shop, shop_codes

WINDOW = 30 * 24 * 3600  # 30 днів у секундах


def extract_ledger(shop: Shop) -> None:
    out_dir = shop.raw_dir / "ledger"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Прибираємо файли минулого запуску
    for old in out_dir.glob("*.json"):
        old.unlink()

    info = get(shop, f"/shops/{shop.shop_id}")
    start = int(info["create_date"])
    now = int(time.time())

    total = 0
    window_start = start
    while window_start < now:
        # -1 с, щоб межі сусідніх вікон не перетиналися
        window_end = min(window_start + WINDOW - 1, now)
        pages = get_pages(
            shop,
            f"/shops/{shop.shop_id}/payment-account/ledger-entries",
            {"min_created": window_start, "max_created": window_end},
        )
        for n, page in enumerate(pages, start=1):
            results = page.get("results", [])
            if not results:
                break
            path = out_dir / f"{window_start}_{n:03d}.json"
            path.write_text(json.dumps(page, ensure_ascii=False, indent=2),
                            encoding="utf-8")
            total += len(results)
        window_start = window_end + 1

    print(f"{shop.code}: записів журналу вивантажено {total}")


def main() -> None:
    for code in shop_codes():
        extract_ledger(get_shop(code))


if __name__ == "__main__":
    main()