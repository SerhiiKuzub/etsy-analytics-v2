"""
Авторизація в Etsy API (OAuth 2.0 + PKCE) та оновлення токенів.

Перший запуск (одноразово): python -m src.extract.etsy_auth
"""
import base64
import hashlib
import json
import secrets
import sys
import time
from urllib.parse import parse_qs, quote, urlencode, urlparse

import requests

from src.shop import Shop, common_env, get_shop

AUTH_URL = "https://www.etsy.com/oauth/connect"
TOKEN_URL = "https://api.etsy.com/v3/public/oauth/token"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def save_tokens(shop: Shop, payload: dict) -> str:
    """Зберігає токени магазину локально й повертає access_token."""
    old: dict = {}
    if shop.token_file.exists():
        old = json.loads(shop.token_file.read_text(encoding="utf-8"))

    access_token = payload["access_token"]
    data = {
        "access_token": access_token,
        "refresh_token": payload.get("refresh_token", old.get("refresh_token")),
        "expires_at": time.time() + int(payload.get("expires_in", 3600)),
    }
    shop.token_file.parent.mkdir(parents=True, exist_ok=True)
    shop.token_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        shop.token_file.chmod(0o600)
    except OSError:
        # На Windows chmod має обмежену підтримку
        pass
    return access_token


def _check_token_response(resp: requests.Response) -> None:
    if resp.status_code >= 400:
        raise RuntimeError(f"Etsy token {resp.status_code}: {resp.text[:300]}")


def authorize(shop: Shop) -> None:
    client_id = shop.env("ETSY_API_KEY")
    redirect_uri = common_env("ETSY_REDIRECT_URI")
    scopes = common_env("ETSY_SCOPES", "listings_r shops_r transactions_r billing_r")

    # PKCE: випадковий verifier і його SHA-256 хеш (challenge)
    verifier = _b64url(secrets.token_bytes(48))
    challenge = _b64url(hashlib.sha256(verifier.encode()).digest())
    state = secrets.token_urlsafe(16)

    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": scopes,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    url = AUTH_URL + "?" + urlencode(params, quote_via=quote)

    print(f"\nМагазин: {shop.code}")
    print("1) Відкрий це посилання в браузері, увійди в Etsy-акаунт власниці магазину")
    print("   й натисни «Allow access»:\n")
    print(url)
    print("\n2) Після дозволу браузер перейде на redirect-адресу. Сторінка може")
    print("   показати помилку, це нормально. Скопіюй ПОВНУ адресу з рядка браузера.\n")
    redirected = input("Встав адресу сюди: ").strip()

    query = parse_qs(urlparse(redirected).query)
    if "error" in query:
        err = query["error"][0]
        desc = query.get("error_description", [""])[0]
        raise SystemExit(f"Помилка авторизації Etsy: {err} {desc}".strip())

    if query.get("state", [""])[0] != state:
        raise SystemExit("Помилка: state не збігається, авторизацію скасовано.")

    codes = query.get("code")
    if not codes:
        raise SystemExit("Помилка: у відповіді відсутній параметр 'code'.")

    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code": codes[0],
            "code_verifier": verifier,
        },
        timeout=30,
    )
    _check_token_response(resp)
    save_tokens(shop, resp.json())
    print(f"\nГотово: токени збережено в {shop.token_file}")


def get_access_token(shop: Shop) -> str:
    """Повертає чинний access-токен магазину, за потреби оновлюючи його."""
    if not shop.token_file.exists():
        raise SystemExit(
            f"Токенів для {shop.code} немає. Спершу: "
            f"python -m src.extract.etsy_auth {shop.code}"
        )

    data = json.loads(shop.token_file.read_text(encoding="utf-8"))
    if data["expires_at"] - 60 > time.time():
        return data["access_token"]

    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "client_id": shop.env("ETSY_API_KEY"),
            "refresh_token": data["refresh_token"],
        },
        timeout=30,
    )
    _check_token_response(resp)
    return save_tokens(shop, resp.json())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Використання: python -m src.extract.etsy_auth shop_1")
    authorize(get_shop(sys.argv[1]))