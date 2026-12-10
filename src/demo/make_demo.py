"""Build an anonymised copy of data/raw in data/demo.

What changes:
  * every id (keys ending in `_id`, plus ledger file prefixes) is replaced by a
    new number; the same old id always gets the same new id in every table, so
    all links between receipts, transactions, ledger, payments and listings
    still work, and the order of ids is kept;
  * names, e-mails, addresses, messages, tracking codes, tags, descriptions,
    SKUs and URLs are blanked; product titles become `Product 001`, ...;
    ledger descriptions (they can contain item titles) become the ledger type.
What does not change: amounts, dates, statuses, quantities, countries, counts.

Usage (from the project root):
    python src/demo/make_demo.py [--src data/raw] [--dst data/demo] [--force]

Put words that must never appear in the output (shop names, product words,
surnames, e-mail domains), one per line, in local/denylist.txt, which must be
git-ignored. The script stops with an error if any of them is found.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ID_BASE = 1_000_000
ID_MIN = 1_000_000
KEEP_ID_KEYS = {"taxonomy_id"}
REDACT = {
    "seller_email", "buyer_email", "name", "first_line", "second_line", "city",
    "zip", "formatted_address", "payment_email", "message_from_payment",
    "message_from_seller", "message_from_buyer", "gift_message", "gift_sender",
    "tracking_code", "title", "description", "rich_description", "sku", "skus",
    "url", "tags", "materials", "style", "file_data", "variations",
    "product_data", "production_partners", "suggested_title", "note_from_issuer", "carrier_name", 
}
SKIP_LEAK_KEYS = ("timestamp", "date", "amount", "balance", "count")


def is_id_key(key):
    return key.endswith("_id") and key not in KEEP_ID_KEYS


def is_id_value(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= ID_MIN


def collect(obj, ids, listing_ids):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if is_id_key(key) and is_id_value(value):
                ids.add(value)
                if key == "listing_id":
                    listing_ids.add(value)
            else:
                collect(value, ids, listing_ids)
    elif isinstance(obj, list):
        for value in obj:
            collect(value, ids, listing_ids)


def transform(obj, idmap, product_names):
    if isinstance(obj, list):
        return [transform(v, idmap, product_names) for v in obj]
    if not isinstance(obj, dict):
        return obj
    out = {}
    for key, value in obj.items():
        if key in REDACT:
            out[key] = [] if isinstance(value, list) else ("" if isinstance(value, str) else value)
        elif is_id_key(key) and is_id_value(value):
            out[key] = idmap[value]
        else:
            out[key] = transform(value, idmap, product_names)
    if "state" in obj and "first_line" in obj:
        out["state"] = ""
    if "title" in obj and "listing_id" in obj:
        out["title"] = product_names[obj["listing_id"]]
    if "ledger_type" in obj and "description" in obj:
        out["description"] = obj["ledger_type"]
    return out


def find_leaks(obj, old_ids, denylist, path=""):
    """Return a list of places where an old id or a denylisted word survived."""
    hits = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if is_id_value(value) and not is_id_key(key) and value in old_ids \
                    and not any(s in key for s in SKIP_LEAK_KEYS):
                hits.append(f"{path}/{key}: old id {value}")
            else:
                hits += find_leaks(value, old_ids, denylist, f"{path}/{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            hits += find_leaks(value, old_ids, denylist, f"{path}[{i}]")
    elif isinstance(obj, str):
        low = obj.lower()
        hits += [f"{path}: denylisted word '{w}'" for w in denylist if w in low]
    return hits


def read_denylist(path):
    if not path.exists():
        print(f"WARNING: {path} not found, the denylist check is skipped", file=sys.stderr)
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [ln.strip().lower() for ln in lines if ln.strip() and not ln.startswith("#")]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default="data/raw")
    ap.add_argument("--dst", default="data/demo")
    ap.add_argument("--denylist", default="local/denylist.txt")
    ap.add_argument("--force", action="store_true", help="overwrite the destination")
    args = ap.parse_args()
    src, dst = Path(args.src), Path(args.dst)

    if dst.exists():
        if not args.force:
            sys.exit(f"{dst} already exists; use --force to overwrite it")
        shutil.rmtree(dst)

    files, ids, listing_ids, shop_ids = [], set(), set(), {}
    for shop_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        for path in sorted(shop_dir.rglob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            files.append((shop_dir.name, path.relative_to(shop_dir), data))
            collect(data, ids, listing_ids)
            prefix = path.name.split("_")[0]
            if prefix.isdigit():
                ids.add(int(prefix))
            if path.parent.name == "listings" and shop_dir.name not in shop_ids:
                results = data.get("results") or [{}]
                shop_ids[shop_dir.name] = results[0].get("shop_id")
    if not files:
        sys.exit(f"no JSON files found in {src}")

    idmap = {old: ID_BASE + i for i, old in enumerate(sorted(ids), 1)}
    product_names = {old: f"Product {i:03d}" for i, old in enumerate(sorted(listing_ids), 1)}

    denylist = read_denylist(Path(args.denylist))
    problems = []
    for shop_code, rel, data in files:
        out = transform(data, idmap, product_names)
        problems += [f"{shop_code}/{rel}{h}" for h in find_leaks(out, ids, denylist)]
        name = rel.name
        prefix, _, rest = name.partition("_")
        if rest and prefix.isdigit():
            name = f"{idmap[int(prefix)]}_{rest}"
        target = dst / shop_code / rel.parent / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    shops = {code: idmap.get(real) for code, real in shop_ids.items()}
    (dst / "shops.json").write_text(json.dumps(shops, indent=1), encoding="utf-8")

    if problems:
        shutil.rmtree(dst)
        print("Leak check failed, nothing written:", file=sys.stderr)
        for line in problems[:20]:
            print("  " + line, file=sys.stderr)
        sys.exit(1)
    print(f"{len(files)} files written to {dst}; {len(ids)} ids remapped; shops: {shops}")


if __name__ == "__main__":
    main()