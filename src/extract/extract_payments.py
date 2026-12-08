"""
Платежі для комісій обробки -> data/raw/<shop_code>/payments.

python -m src.extract.extract_payments
"""
import json

from src.extract.etsy_client import get
from src.shop import Shop, get_shop, shop_codes

BATCH = 50


def extract_payments(shop: Shop) -> None:
    ids = []
    for path in sorted((shop.raw_dir / "ledger").glob("*.json")):
        page = json.loads(path.read_text(encoding="utf-8"))
        ids += [str(e["entry_id"]) for e in page["results"]
                if e["reference_type"] == "processing_fee"]

    out_dir = shop.raw_dir / "payments"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.json"):
        old.unlink()

    total = 0
    for n, i in enumerate(range(0, len(ids), BATCH), start=1):
        data = get(shop, f"/shops/{shop.shop_id}/payment-account/ledger-entries/payments",
                   {"ledger_entry_ids": ",".join(ids[i:i + BATCH])})
        (out_dir / f"{n:03d}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        total += len(data["results"])

    print(f"{shop.code}: записів журналу {len(ids)}, платежів {total}")


if __name__ == "__main__":
    for code in shop_codes():
        extract_payments(get_shop(code))