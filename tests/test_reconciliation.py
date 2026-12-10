import pytest


def no_rows(rows, sql):
    bad = rows(sql)
    assert not bad, f"{len(bad)} violating rows, first 5: {bad[:5]}"



def test_line_total_equals_order_total_price(rows):
    no_rows(rows, """
        SELECT r.shop_id, r.receipt_id, r.total_price, t.s
        FROM staging.receipts r
        LEFT JOIN (SELECT shop_id, receipt_id, sum(price * quantity) s
                   FROM staging.transactions GROUP BY 1, 2) t USING (shop_id, receipt_id)
        WHERE abs(r.total_price - coalesce(t.s, 0)) > 0.005""")


def test_line_discounts_equal_order_discount(rows):
    no_rows(rows, """
        SELECT r.shop_id, r.receipt_id, r.discount_amt, t.s
        FROM staging.receipts r
        LEFT JOIN (SELECT shop_id, receipt_id, sum(discount) s
                   FROM staging.transactions GROUP BY 1, 2) t USING (shop_id, receipt_id)
        WHERE abs(coalesce(r.discount_amt, 0) - coalesce(t.s, 0)) > 0.005""")


def test_lines_after_discount_equal_subtotal(rows):
    no_rows(rows, """
        SELECT r.shop_id, r.receipt_id, r.subtotal, t.s
        FROM staging.receipts r
        LEFT JOIN (SELECT shop_id, receipt_id, sum(price * quantity - coalesce(discount, 0)) s
                   FROM staging.transactions GROUP BY 1, 2) t USING (shop_id, receipt_id)
        WHERE abs(r.subtotal - coalesce(t.s, 0)) > 0.005""")


def test_every_line_has_a_listing(rows):
    no_rows(rows, """
        SELECT t.shop_id, t.transaction_id, t.listing_id
        FROM staging.transactions t
        LEFT JOIN staging.listings l USING (shop_id, listing_id)
        WHERE l.listing_id IS NULL""")


@pytest.mark.parametrize("table, key", [
    ("staging.receipts", "shop_id, receipt_id"),
    ("staging.transactions", "shop_id, transaction_id"),
    ("staging.ledger", "shop_id, entry_id"),
    ("staging.ledger_orders", "shop_id, entry_id"),
    ("staging.listings", "shop_id, listing_id"),
    ("marts.order_items", "shop_id, transaction_id"),
    ("marts.order_commissions", "shop_id, receipt_id"),
])
def test_no_duplicate_keys(rows, table, key):
    no_rows(rows, f"SELECT {key}, count(*) FROM {table} GROUP BY {key} HAVING count(*) > 1")


def test_ledger_sales_tax_equals_receipts_tax(rows):
    no_rows(rows, """
        SELECT l.shop_id, l.s, r.s
        FROM (SELECT shop_id, abs(sum(amount)) s FROM staging.ledger
              WHERE ledger_type = 'sales_tax' GROUP BY 1) l
        FULL JOIN (SELECT shop_id, sum(tax_cost) s FROM staging.receipts GROUP BY 1) r
             USING (shop_id)
        WHERE abs(coalesce(l.s, 0) - coalesce(r.s, 0)) > 0.005""")



def test_revenue_equals_subtotal_for_not_canceled(rows):
    no_rows(rows, """
        SELECT r.shop_id, r.receipt_id, r.subtotal, i.s
        FROM staging.receipts r
        LEFT JOIN (SELECT shop_id, receipt_id, sum(item_revenue) s
                   FROM marts.order_items GROUP BY 1, 2) i USING (shop_id, receipt_id)
        WHERE r.status <> 'Canceled'
          AND abs(r.subtotal - coalesce(i.s, 0)) > 0.005""")


def test_canceled_orders_have_no_revenue(rows):
    no_rows(rows, """
        SELECT i.shop_id, i.receipt_id, i.item_revenue
        FROM marts.order_items i
        JOIN staging.receipts r USING (shop_id, receipt_id)
        WHERE r.status = 'Canceled' AND coalesce(i.item_revenue, 0) <> 0""")


def test_canceled_orders_have_no_commission(rows):
    no_rows(rows, """
        SELECT c.shop_id, c.receipt_id, c.commissions
        FROM marts.order_commissions c
        JOIN staging.receipts r USING (shop_id, receipt_id)
        WHERE r.status = 'Canceled' AND abs(coalesce(c.commissions, 0)) > 0.005""")


COMMISSION_CATEGORIES = "('order_fee', 'order_fee_refund')"

def test_order_commissions_equal_ledger(rows):
    no_rows(rows, f"""
        SELECT shop_id, l.s, c.s
        FROM (SELECT shop_id, -sum(amount) s FROM staging.ledger_orders
              WHERE source_category IN {COMMISSION_CATEGORIES} GROUP BY 1) l
        FULL JOIN (SELECT shop_id, sum(commissions) s
                   FROM marts.order_commissions GROUP BY 1) c USING (shop_id)
        WHERE abs(coalesce(l.s, 0) - coalesce(c.s, 0)) > 0.005""")


def test_every_commission_entry_has_an_order(rows):
    no_rows(rows, f"""
        SELECT shop_id, entry_id, ledger_type, amount
        FROM staging.ledger_orders
        WHERE source_category IN {COMMISSION_CATEGORIES} AND receipt_id IS NULL""")


def test_item_commissions_add_up_to_order(rows):
    no_rows(rows, """
        SELECT c.shop_id, c.receipt_id, c.commissions, i.ic
        FROM marts.order_commissions c
        JOIN staging.receipts r USING (shop_id, receipt_id)
        LEFT JOIN (SELECT shop_id, receipt_id,
                          sum(item_commission) ic,
                          sum(item_offsite_ads_commission) io
                   FROM marts.order_items GROUP BY 1, 2) i USING (shop_id, receipt_id)
        WHERE r.status <> 'Canceled'
          AND (abs(c.commissions - coalesce(i.ic, 0)) > 0.005
               OR abs(c.offsite_ads_commissions - coalesce(i.io, 0)) > 0.005)""")


def test_offsite_ads_commission_equals_ledger(rows):
    no_rows(rows, """
        SELECT shop_id, l.s, c.s
        FROM (SELECT shop_id, -sum(amount) s FROM staging.ledger_orders
              WHERE source_type IN ('offsite_ads_fee', 'offsite_ads_fee_refund')
              GROUP BY 1) l
        FULL JOIN (SELECT shop_id, sum(offsite_ads_commissions) s
                   FROM marts.order_commissions GROUP BY 1) c USING (shop_id)
        WHERE abs(coalesce(l.s, 0) - coalesce(c.s, 0)) > 0.005""")


def test_offsite_ads_fee_is_15_percent(rows):
    no_rows(rows, """
        SELECT r.shop_id, r.receipt_id, -sum(l.amount) AS fee,
               0.15 * (r.subtotal + r.shipping_cost) AS expected
        FROM staging.ledger_orders l
        JOIN staging.receipts r USING (shop_id, receipt_id)
        WHERE l.ledger_type = 'offsite_ads_fee' AND r.status <> 'Canceled'
        GROUP BY r.shop_id, r.receipt_id, r.subtotal, r.shipping_cost
        HAVING abs(-sum(l.amount) - 0.15 * (r.subtotal + r.shipping_cost)) > 0.02""")



def test_product_revenue_equals_order_items(rows):
    no_rows(rows, """
        SELECT shop_id, p.s, i.s
        FROM (SELECT shop_id, sum(revenue) s FROM marts.product_margin GROUP BY 1) p
        FULL JOIN (SELECT shop_id, sum(item_revenue) s
                   FROM marts.order_items GROUP BY 1) i USING (shop_id)
        WHERE abs(coalesce(p.s, 0) - coalesce(i.s, 0)) > 0.005""")


def test_product_margin_formula(rows):
    no_rows(rows, """
        SELECT shop_id, listing_id, margin_without_cogs, base_margin_without_cogs
        FROM marts.product_margin
        WHERE revenue > 0
          AND (abs(margin_without_cogs - (revenue - commissions) / revenue) > 0.001
               OR abs(base_margin_without_cogs
                      - (revenue - commissions + offsite_ads_commissions) / revenue) > 0.001)""")


def test_funnel_only_active_listings(rows):
    no_rows(rows, """
        SELECT f.shop_id, f.listing_id
        FROM marts.listing_funnel f
        LEFT JOIN staging.listings l USING (shop_id, listing_id)
        WHERE l.state IS DISTINCT FROM 'active'""")


def test_funnel_rates(rows):
    no_rows(rows, """
        SELECT shop_id, listing_id, views, orders, orders_per_100_views
        FROM marts.listing_funnel
        WHERE views > 0
          AND (abs(orders_per_100_views - 100.0 * orders / views) > 0.01
               OR abs(favorers_per_100_views - 100.0 * favorers / views) > 0.01)""")


def test_funnel_orders_match_product_margin(rows):
    no_rows(rows, """
        SELECT f.shop_id, f.listing_id, f.orders, p.orders
        FROM marts.listing_funnel f
        LEFT JOIN marts.product_margin p USING (shop_id, listing_id)
        WHERE f.orders IS DISTINCT FROM coalesce(p.orders, 0)""")


def test_channel_summary_matches_orders(rows):
    no_rows(rows, """
        SELECT shop_id, s.rev, o.rev, s.com, o.com
        FROM (SELECT shop_id, sum(revenue) rev, sum(commissions) com,
                     sum(offsite_ads_commissions) ad, sum(orders) n
              FROM marts.channel_summary GROUP BY 1) s
        JOIN (SELECT r.shop_id, sum(r.subtotal) rev, sum(c.commissions) com,
                     sum(c.offsite_ads_commissions) ad, count(*) n
              FROM staging.receipts r
              JOIN marts.order_commissions c USING (shop_id, receipt_id)
              WHERE r.status <> 'Canceled' GROUP BY 1) o USING (shop_id)
        WHERE abs(s.rev - o.rev) > 0.005 OR abs(s.com - o.com) > 0.005
           OR abs(s.ad - o.ad) > 0.005 OR s.n <> o.n""")


def test_ads_by_year_matches_channel_summary(rows):
    no_rows(rows, """
        SELECT shop_id, a.rev, c.rev, a.ad, c.ad, a.n, c.n
        FROM (SELECT shop_id, sum(revenue) rev, sum(offsite_ads_cost) ad, sum(orders) n
              FROM marts.ads_by_year GROUP BY 1) a
        JOIN (SELECT shop_id, sum(revenue) rev, sum(offsite_ads_commissions) ad, sum(orders) n
              FROM marts.channel_summary GROUP BY 1) c USING (shop_id)
        WHERE abs(a.rev - c.rev) > 0.005 OR abs(a.ad - c.ad) > 0.005 OR a.n <> c.n""")


def test_ads_by_year_etsy_ads_equals_ledger(rows):
    no_rows(rows, """
        SELECT shop_id, a.s, l.s
        FROM (SELECT shop_id, sum(etsy_ads_cost) s FROM marts.ads_by_year GROUP BY 1) a
        FULL JOIN (SELECT shop_id, -sum(amount) s FROM staging.ledger
                   WHERE ledger_type = 'prolist' GROUP BY 1) l USING (shop_id)
        WHERE abs(coalesce(a.s, 0) - coalesce(l.s, 0)) > 0.005""")