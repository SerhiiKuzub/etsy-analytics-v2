"""Row counts. Demo counts are in git, counts for real data stay in local/."""
import importlib.util
from pathlib import Path

import pytest

import expected_synthetic

REAL = Path(__file__).resolve().parents[1] / "local" / "expected_real.py"


@pytest.fixture
def exp(rows):
    if rows("SELECT max(shop_id) < 10000 FROM raw.shops")[0][0]:
        return expected_synthetic
    if not REAL.exists():
        pytest.skip("counts for real data are not stored in git")
    spec = importlib.util.spec_from_file_location("expected_real", REAL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_shop(rows):
    return {code: n for code, n in rows}


def test_receipts_count(rows, exp):
    got = by_shop(rows("""
        SELECT s.shop_code, count(*) FROM staging.receipts r
        JOIN raw.shops s USING (shop_id) GROUP BY 1"""))
    assert got == exp.RECEIPTS


def test_ledger_entries_count(rows, exp):
    got = by_shop(rows("""
        SELECT s.shop_code, count(*) FROM staging.ledger l
        JOIN raw.shops s USING (shop_id) GROUP BY 1"""))
    assert got == exp.LEDGER_ENTRIES


def test_active_listings_count(rows, exp):
    got = by_shop(rows("""
        SELECT s.shop_code, count(*) FROM staging.listings l
        JOIN raw.shops s USING (shop_id) WHERE l.state = 'active' GROUP BY 1"""))
    assert got == exp.ACTIVE_LISTINGS


def test_canceled_orders_count(rows, exp):
    got = by_shop(rows("""
        SELECT s.shop_code, count(*) FILTER (WHERE r.status = 'Canceled')
        FROM staging.receipts r JOIN raw.shops s USING (shop_id) GROUP BY 1"""))
    assert got == exp.CANCELED_ORDERS


def test_transaction_rows(rows, exp):
    assert rows("SELECT count(*) FROM staging.transactions")[0][0] == exp.TRANSACTION_ROWS
