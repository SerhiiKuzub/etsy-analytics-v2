# Metrics dictionary
 
One page. Every number in a query or dashboard must match a definition here.
Reconciliation checks for these definitions live in `tests/`
(run with `python -m pytest tests`).
 
## Revenue
 
- **Definition:** Money from items sold, after discounts.
- **Formula:** `subtotal = total_price - discount_amt` (per order); sum over
  orders with `status <> 'Canceled'`.
- **Source:** receipts JSON: `total_price`, `discount_amt`.
- **Excludes:** shipping paid by the buyer, sales tax, VAT. Buyer shipping only
  repays our postage, so it is not shop income.
  Orders with `status = 'Canceled'`: the buyer was refunded, so the order
  brings no income. Etsy also refunds the fees on them, so their commission
  is zero. Counting them would overstate revenue and understate margin.
- **Caveats:** all amounts are USD. Per-item revenue is
  `price * quantity - discount` (see Item discount); summed over the lines of
  an order it equals the order `subtotal`.
  - Partial refunds: none found in the ledger at the last check. A refund made
    outside Etsy Payments may leave no trace there.
  - Orders with `status = 'Paid'` are included: the buyer has paid, the order
    is just not completed yet. They can still be canceled, so revenue for the
    last few weeks is provisional.
- **Used in:** `marts.order_items`, `marts.channel_summary`, dashboard
 
## Orders and average order
 
- **Definition:** Number of orders, and revenue per order.
- **Formula:** orders = count of orders with `status <> 'Canceled'`;
  average order = `revenue / orders`.
- **Source:** `marts.channel_summary`, `staging.receipts`.
- **Excludes:** Canceled orders.
- **Used in:** dashboard
 
## Item discount
 
- **Definition:** Shop discount (`shop_coupon` in the Etsy data) applied to
  one order line, for the whole line, not per unit.
- **Formula:** `item_revenue = price * quantity - discount`, where `price` is
  the unit price. Per order, the line discounts add up to `discount_amt`.
- **Source:** receipts JSON, `transactions[]`: `price`, `quantity`,
  `shop_coupon`; in `staging.transactions` as `price`, `quantity`,
  `discount`.
- **Excludes:** `buyer_coupon`. It does not always equal the order discount.
- **Caveats:**
  - Line discounts add up to the order discount to the cent (see `tests/`).
  - The discount is for the whole line, also when quantity is above 1.
  - This is Etsy's own figure, not a split we model.
  - All amounts are USD.
- **Used in:** `marts.order_items`, `marts.discount_summary`
 
## Commissions
 
- **Definition:** Etsy fees charged because of a specific sale: transaction
  fee on items and on shipping, payment processing fee, Offsite Ads fee, and
  VAT charged on those fees. Net of refunded fees.
- **Formula:** per order, sum of ledger entries of the included types linked
  to that order (shown as a positive cost; ledger amounts are negative).
  Per-item commission = order commission * item_revenue / order_revenue.
- **Source:** ledger (`staging.ledger`) linked to receipts through
  `staging.ledger_orders`.
  Included types: `transaction`, `shipping_transaction`,
  `PAYMENT_PROCESSING_FEE`, `offsite_ads_fee`, `vat_on_processing_fees`,
  `vat_seller_services` and its refund `vat_seller_services_refund` (only
  when the source fee, found by following `parent_entry_id` up to two
  levels, is an included fee), and refunds `transaction_refund`,
  `shipping_transaction_refund`, `REFUND_PROCESSING_FEE`,
  `offsite_ads_fee_refund`.
  Checked: ledger `sales_tax` equals receipts `total_tax_cost` to the cent.
- **Excludes:** listing and renewal fees (`listing`, `renew*`,
  `auto_renew_expired`, and their refunds) and Etsy Ads (`prolist`), tracked
  separately as shop costs. Pass-through money is not a fee: `sales_tax`,
  `vat_tax`, `PAYMENT_GROSS`, `REFUND_GROSS`, `DISBURSE2`, `billing_payment`.
- **Caveats:**
  - `renew_sold` and `renew_sold_auto` are triggered by a sale but are
    listing renewal fees; kept out of Commissions (modelling choice).
  - Processing fees are linked to orders through the Etsy payments API
    (`ledger-entries/payments`): ledger `reference_id` = `payment_id`, and
    the payment has the `receipt_id`. Refunds of processing fees are linked
    through `parent_entry_id`.
  - VAT on fees takes its order from the parent entry. VAT on listing,
    renewal and Etsy Ads fees is excluded.
  - Orders not paid by card (PayPal) have no processing fee in the ledger, so
    their margin is overstated.
  - `buyer_fee` is paid by the buyer: it is included in the order
    `grandtotal` and appears as a negative ledger entry equal to that
    excess. Passed through, not a shop fee.
  - `offsite_ads_fee` is 15% of `subtotal + shipping_cost` of the order.
    Taxes and VAT are not in the base.
  - Commission as a percentage of revenue is not an Etsy rate: revenue
    excludes buyer shipping, while some fees are charged on it. Compare
    products only after separating Offsite Ads orders from the rest.
  - `transaction_quantity` is the multi-quantity listing fee: 0.20 USD for
    each extra unit, a shop cost.
  - `MISC_CR_SL` is money credited by Etsy, not tied to an order
    (category `etsy_credit`), so it is not part of Commissions.
  - The per-item split is a modelling choice, not an Etsy figure.
  - All amounts are USD.
- **Split:**
  - Offsite Ads commission: `offsite_ads_fee` and `offsite_ads_fee_refund`,
    picked by `source_type` in `staging.ledger_orders`. The VAT on processing
    fees is not part of it.
  - Base commission = commissions - Offsite Ads commission.
  - Columns: `offsite_ads_commissions` in `marts.order_commissions`,
    `item_offsite_ads_commission` in `marts.order_items`.
- **Used in:** `marts.order_commissions`, `marts.order_items`,
  `marts.product_margin`, `marts.channel_summary`, dashboard
 
## Offsite Ads channel
 
- **Definition:** Orders attributed to Offsite Ads compared with all other
  orders, by shop and month.
- **Formula:** channel is `offsite_ads` when the order has a net Offsite Ads
  commission (`offsite_ads_commissions <> 0`), otherwise `other`. Revenue,
  commissions and margins as defined above, summed per channel.
  Channel cost share = `offsite_ads_commissions / revenue`.
- **Source:** `marts.channel_summary` (from `staging.receipts` and
  `marts.order_commissions`).
- **Excludes:** Canceled orders, cost of goods, our postage, listing fees,
  Etsy Ads.
- **Caveats:**
  - Attribution is Etsy's. The ledger has no clicks, so it cannot show
    whether an attributed sale would have happened without the ad, and
    return on ad spend cannot be calculated.
  - Break-even share of truly additional orders is at least
    `offsite_ads_commissions / (revenue - base commissions)`; cost of
    goods and postage only raise it.
  - Do not draw conclusions from a channel with only a few orders.
  - An order whose Offsite Ads fee was fully refunded nets to zero and
    falls into `other`.
  - Channel cost share is a share of the revenue of Offsite Ads orders
    only. The share of all revenue is much lower: see
    `offsite_ads_share_of_revenue` in `marts.ads_by_year`. Do not put the
    two on one chart without labels.
- **Used in:** `marts.channel_summary`, `marts.ads_by_year`
 
## Etsy Ads
 
- **Definition:** Cost of Etsy Ads (pay per click), a shop cost, not part of
  Commissions.
- **Formula:** `-sum(amount)` of ledger entries with
  `ledger_type = 'prolist'`.
- **Source:** ledger (`staging.ledger`).
- **Excludes:** VAT on these fees.
- **Caveats:**
  - The ledger does not link clicks to sales, so return on ad spend cannot
    be calculated from it.
  - Share of revenue by year is not meaningful in years with only a few
    orders.
- **Used in:** `marts.ads_by_year`
 
## Margin without cost of goods
 
- **Definition:** Share of revenue left after commissions. Not profit.
  The dashboard calls it "Margin after fees".
- **Formula:** `(revenue - commissions) / revenue`, summed first, then
  divided. The base margin also adds back the Offsite Ads commission.
- **Source:** `marts.order_items`; per product in `marts.product_margin`.
- **Excludes:** cost of goods, our postage, listing and renewal fees,
  Etsy Ads.
- **Caveats:**
  - Cost of goods for the main shop is not available, so it is not estimated.
  - Per-product commission depends on the revenue-share split (see
    Commissions).
- **Used in:** `marts.product_margin`, `marts.channel_summary`, dashboard
 
## Listing funnel
 
- **Definition:** Views and favorites of an active listing compared with its
  orders.
- **Formula:** `orders_per_100_views = 100 * orders / views`; favorites the
  same way.
- **Source:** `staging.listings` (`views`, `favorers`),
  `marts.product_margin` (`orders`).
- **Excludes:** listings that are not active, Canceled orders.
- **Caveats:**
  - Not a true conversion rate: orders and views may cover different periods.
  - Views are updated once a day. Whether they are lifetime views is not
    confirmed.
  - Favorites are a current count, not events over time.
- **Used in:** `marts.listing_funnel`