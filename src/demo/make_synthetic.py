"""Generate synthetic Etsy-like data in data/synthetic. No real data is read."""
import json
import random
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("data/synthetic")
SHOPS = {"shop_1": {"shop_id": 1001, "listings": 60, "orders": 600},
         "shop_2": {"shop_id": 1002, "listings": 30, "orders": 120}}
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


def make_receipts(shop_id, count, listings):
    sellable = [x for x in listings if x["state"] != "draft"]
    dates = sorted(START + int((END - START) * rng.random() ** 0.7) for _ in range(count))
    receipts, line_no = [], 0
    for n, created in enumerate(dates, 1):
        available = [x for x in sellable if x["original_creation_timestamp"] <= created]
        size = rng.choices([1, 2, 3], weights=[80, 15, 5])[0]
        picked = rng.choices(available, weights=[x["views"] for x in available], k=size)
        rate = rng.choices([0, 10, 20], weights=[60, 25, 15])[0]
        lines, total, discount = [], 0, 0
        for listing in picked:
            line_no += 1
            price = listing["price"]["amount"]
            qty = rng.choices([1, 2], weights=[92, 8])[0]
            coupon = price * qty * rate // 100
            total += price * qty
            discount += coupon
            lines.append({"transaction_id": shop_id * 100_000_000 + line_no,
                          "listing_id": listing["listing_id"], "quantity": qty,
                          "price": money(price), "shop_coupon": coupon / 100})
        subtotal = total - discount
        shipping = rng.choice([0, 450, 650, 900])
        tax = subtotal * 7 // 100 if rng.random() < 0.5 else 0
        status = "Paid" if created > END - 14 * 86400 else "Completed"
        if rng.random() < 0.015:
            status = "Canceled"
        receipts.append({
            "receipt_id": shop_id * 10_000_000 + n, "created_timestamp": created,
            "status": status, "is_paid": True, "is_shipped": status == "Completed",
            "payment_method": rng.choices(["cc", "pp"], weights=[70, 30])[0],
            "total_price": money(total), "discount_amt": money(discount),
            "subtotal": money(subtotal), "total_shipping_cost": money(shipping),
            "total_tax_cost": money(tax), "total_vat_cost": money(0),
            "grandtotal": money(subtotal + shipping + tax), "transactions": lines})
    return receipts


def make_payments(receipts):
    payments = []
    for r in receipts:
        if r["payment_method"] != "cc":
            continue
        gross = r["grandtotal"]["amount"]
        fee = gross * 3 // 100 + 25
        payments.append({
            "payment_id": r["receipt_id"] + 5_000_000,
            "receipt_id": r["receipt_id"],
            "amount_gross": money(gross), "amount_fees": money(fee),
            "amount_net": money(gross - fee),
            "create_timestamp": r["created_timestamp"], "status": "SETTLED"})
    return payments


def make_ledger(shop_id, receipts, payments, listings):
    entries = []

    def add(kind, ts, amount, ref_type="etsy", ref_id=0, parent=None):
        entry = {"entry_id": shop_id * 1_000_000_000 + len(entries) + 1,
                 "ledger_type": kind, "amount": amount, "currency": "USD",
                 "created_timestamp": ts, "reference_type": ref_type,
                 "reference_id": ref_id, "parent_entry_id": parent}
        entries.append(entry)
        return entry

    card = {p["receipt_id"]: p for p in payments}
    for x in listings:
        add("listing", x["original_creation_timestamp"], -20, "listing", x["listing_id"])
    for r in receipts:
        ts, rid = r["created_timestamp"], r["receipt_id"]
        canceled = r["status"] == "Canceled"
        shipping, tax = r["total_shipping_cost"]["amount"], r["total_tax_cost"]["amount"]
        fees = []
        for line in r["transactions"]:
            net = line["price"]["amount"] * line["quantity"] - round(line["shop_coupon"] * 100)
            fees.append(("transaction_refund", add(
                "transaction", ts, -(net * 65 // 1000), "transaction", line["transaction_id"])))
        if shipping:
            fees.append(("shipping_transaction_refund", add(
                "shipping_transaction", ts, -(shipping * 65 // 1000), "receipt", rid)))
        if tax:
            add("sales_tax", ts, -tax, "receipt", rid)
        if rid in card:
            pay = card[rid]
            add("PAYMENT_GROSS", ts, r["grandtotal"]["amount"], "shop_payment", pay["payment_id"])
            fee = add("PAYMENT_PROCESSING_FEE", ts, -pay["amount_fees"]["amount"],
                      "processing_fee", pay["payment_id"])
            fees.append(("REFUND_PROCESSING_FEE", fee))
        if canceled:
            for kind, f in fees:
                add(kind, ts + 2 * 86400, -f["amount"], f["reference_type"],
                    f["reference_id"], f["entry_id"])
            if rid in card:
                add("REFUND_GROSS", ts + 2 * 86400, -r["grandtotal"]["amount"])
        elif rng.random() < 0.12:
            base = r["subtotal"]["amount"] + shipping
            ad = add("offsite_ads_fee", ts, -(base * 15 // 100), "receipt", rid)
            add("vat_seller_services", ts, -(-ad["amount"] // 5), parent=ad["entry_id"])
    for _ in range(40):
        add("prolist", rng.randint(START, START + 700 * 86400), -rng.randint(50, 400), "prolist")
    balance = 0
    entries.sort(key=lambda e: (e["created_timestamp"], e["entry_id"]))
    for seq, e in enumerate(entries, 1):
        balance += e["amount"]
        e["sequence_number"], e["balance"] = seq, balance
    return entries


def main():
    for code, shop in SHOPS.items():
        listings = make_listings(shop["shop_id"], shop["listings"])
        write(OUT / code / "listings" / "listings.json",
              {"count": len(listings), "results": listings})
        print(code, len(listings), "listings")
        receipts = make_receipts(shop["shop_id"], shop["orders"], listings)
        write(OUT / code / "receipts" / "receipts.json",
              {"count": len(receipts), "results": receipts})
        print(code, len(receipts), "orders")
        payments = make_payments(receipts)
        write(OUT / code / "payments" / "payments.json",
              {"count": len(payments), "results": payments})
        print(code, len(payments), "payments")
        ledger = make_ledger(shop["shop_id"], receipts, payments, listings)
        write(OUT / code / "ledger" / "ledger.json",
              {"count": len(ledger), "results": ledger})
        print(code, len(ledger), "ledger entries")
    write(OUT / "shops.json", {c: s["shop_id"] for c, s in SHOPS.items()})

if __name__ == "__main__":
    main()