-- Categories:
--   order_fee         fee caused by a sale (counts in Commissions)
--   order_fee_refund  refund of such a fee (reduces Commissions)
--   vat_on_fee        VAT on a fee; belongs to Commissions only if its parent
--                     entry is an order fee (resolved later via parent_entry_id)
--   shop_cost         listing / renewal fees, not tied to one order
--   shop_cost_refund  refund of such a fee
--   ads               Etsy Ads spend (prolist)
--   pass_through      money that is not an Etsy fee: taxes, payouts, gross payments
--   etsy_credit       money credited by Etsy, not tied to an order
--   unknown           not understood yet, excluded from metrics

CREATE TABLE IF NOT EXISTS staging.ledger_type_map (
    ledger_type text PRIMARY KEY,
    category    text NOT NULL
);

INSERT INTO staging.ledger_type_map (ledger_type, category) VALUES
    ('transaction',                 'order_fee'),
    ('shipping_transaction',        'order_fee'),
    ('PAYMENT_PROCESSING_FEE',      'order_fee'),
    ('vat_on_processing_fees',      'order_fee'),
    ('offsite_ads_fee',             'order_fee'),
    ('transaction_refund',          'order_fee_refund'),
    ('shipping_transaction_refund', 'order_fee_refund'),
    ('REFUND_PROCESSING_FEE',       'order_fee_refund'),
    ('offsite_ads_fee_refund',      'order_fee_refund'),
    ('vat_seller_services',         'vat_on_fee'),
    ('vat_seller_services_refund',  'vat_on_fee'),
    ('listing',                     'shop_cost'),
    ('renew',                       'shop_cost'),
    ('renew_sold',                  'shop_cost'),
    ('renew_sold_auto',             'shop_cost'),
    ('renew_expired',               'shop_cost'),
    ('auto_renew_expired',          'shop_cost'),
    ('listing_refund',              'shop_cost_refund'),
    ('renew_sold_refund',           'shop_cost_refund'),
    ('renew_sold_auto_refund',      'shop_cost_refund'),
    ('renew_expired_refund',        'shop_cost_refund'),
    ('prolist',                     'ads'),
    ('sales_tax',                   'pass_through'),
    ('sales_tax_refund',            'pass_through'),
    ('vat_tax',                     'pass_through'),
    ('PAYMENT_GROSS',               'pass_through'),
    ('REFUND_GROSS',                'pass_through'),
    ('DISBURSE2',                   'pass_through'),
    ('billing_payment',             'pass_through'),
    ('transaction_quantity',        'shop_cost'),
    ('buyer_fee',                   'pass_through'),
    ('MISC_CR_SL',                  'etsy_credit')
ON CONFLICT (ledger_type) DO UPDATE SET category = EXCLUDED.category;