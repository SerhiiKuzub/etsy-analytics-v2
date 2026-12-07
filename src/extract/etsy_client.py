"""
Etsy Open API v3.

python -m src.extract.etsy_client
"""
import time

import requests

from src.extract.etsy_auth import get_access_token
from src.shop import Shop, get_shop, shop_codes

BASE_URL = "https://openapi.etsy.com/v3/application"


def _build_headers(shop: Shop) -> dict[str, str]:
    # Формат keystring:shared_secret обов'язковий з 9 лютого 2026
    api_key = f'{shop.env("ETSY_API_KEY")}:{shop.env("ETSY_SHARED_SECRET")}'
    return {
        "x-api-key": api_key,
        "Authorization": f"Bearer {get_access_token(shop)}",
    }


def _retry_delay(resp: requests.Response, attempt: int) -> float:
    retry_after = resp.headers.get("Retry-After")
    if retry_after:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            pass
    return float(2 ** attempt)


def get(shop: Shop, path: str, params: dict | None = None) -> dict:
    """GET-запит для магазину з повтором при ліміті запитів (HTTP 429)."""
    url = f"{BASE_URL}{path}"

    for attempt in range(5):
        resp = requests.get(url, headers=_build_headers(shop),
                            params=params, timeout=30)
        if resp.status_code == 429:
            time.sleep(_retry_delay(resp, attempt))
            continue
        if resp.status_code >= 400:
            raise RuntimeError(f"Etsy API {resp.status_code}: {resp.text[:300]}")
        return resp.json()

    raise RuntimeError("Etsy API: забагато запитів (429), спробуйте пізніше")


def get_pages(shop: Shop, path: str, params: dict | None = None,
              page_size: int = 100):
    """Іде по сторінках (limit/offset) і віддає кожну відповідь API як є."""
    offset = 0
    while True:
        page = get(shop, path, {**(params or {}), "limit": page_size, "offset": offset})
        yield page
        offset += page_size
        if not page.get("results") or offset >= page.get("count", 0):
            break


def main() -> None:
    for code in shop_codes():
        shop = get_shop(code)
        me = get(shop, "/users/me")
        api_shop_id = me.get("shop_id")
        if not api_shop_id:
            raise RuntimeError(f"{code}: немає shop_id у відповіді /users/me")
        if int(api_shop_id) != shop.shop_id:
            raise RuntimeError(
                f"{code}: ETSY_SHOP_ID у .env ({shop.shop_id}) "
                f"не збігається з Etsy ({api_shop_id})"
            )

        listings = get(shop, f"/shops/{shop.shop_id}/listings",
                       {"state": "active", "limit": 1})
        print(f"OK {code}: підключення працює, "
              f"активних товарів: {listings.get('count', 0)}")


if __name__ == "__main__":
    main()