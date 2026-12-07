"""
Магазини проєкту.

Код магазину (shop_1, shop_2) іде в назви папок і файлів. Справжні назви
й ідентифікатори лежать лише в .env (поза git).
"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Shop:
    code: str  # shop_1, shop_2

    @property
    def raw_dir(self) -> Path:
        return ROOT / "data" / "raw" / self.code

    @property
    def token_file(self) -> Path:
        return ROOT / "secrets" / f"etsy_token_{self.code}.json"

    def env(self, name: str) -> str:
        """ETSY_API_KEY -> ETSY_API_KEY_SHOP_1 для shop_1 тощо."""
        return os.environ[f"{name}_{self.code.upper()}"]

    @property
    def shop_id(self) -> int:
        return int(self.env("ETSY_SHOP_ID"))


def common_env(name: str, default: str | None = None) -> str:
    """Змінна, спільна для всіх магазинів (ETSY_REDIRECT_URI, HASH_SALT...)."""
    value = os.environ.get(name, default)
    if value is None:
        raise KeyError(name)
    return value


def shop_codes() -> list[str]:
    return [c.strip() for c in common_env("SHOP_CODES").split(",") if c.strip()]


def get_shop(code: str) -> Shop:
    if code not in shop_codes():
        raise SystemExit(f"Невідомий магазин {code!r}. Доступні: {shop_codes()}")
    return Shop(code)