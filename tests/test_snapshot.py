import pytest

import expected
import expected_synthetic


@pytest.fixture
def exp(rows):
    synthetic = rows("SELECT max(shop_id) < 10000 FROM raw.shops")[0][0]
    return expected_synthetic if synthetic else expected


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