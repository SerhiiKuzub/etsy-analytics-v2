"""Shop performance dashboard. Reads the report views, demo database by default.

streamlit run dashboard/app.py
"""
import os
from pathlib import Path

import altair as alt
import pandas as pd
import psycopg
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
DB = os.environ.get("DASHBOARD_DB", "etsy_demo")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@st.cache_data(ttl=600)
def query(sql, params=()):
    with psycopg.connect(dbname=DB) as conn:
        cur = conn.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def table(df, money=(), percent=()):
    """Plain report table: text on the left, formatted numbers on the right."""
    out = df.copy()
    for col in out.columns:
        if col in money:
            out[col] = out[col].map("${:,.0f}".format)
        elif col in percent:
            out[col] = out[col].map("{:.1%}".format)
        elif pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].map("{:,.2f}".format)
    html = out.to_html(index=False, border=0, classes="report")
    st.markdown(html, unsafe_allow_html=True)


def totals(df):
    revenue, fees = df["revenue"].sum(), df["fees"].sum()
    orders = int(df["orders"].sum())
    return {"revenue": revenue, "orders": orders,
            "aov": revenue / orders if orders else 0,
            "margin": (revenue - fees) / revenue if revenue else 0}


def change(now, before):
    return f"{now / before - 1:+.1%}" if before else None


st.set_page_config(page_title="Shop performance")
st.markdown("""<style>
.block-container {max-width: 1100px;}
table.report {width: 100%; border-collapse: collapse; margin-bottom: 1.5rem;}
table.report th, table.report td {border: 0; padding: 0.45rem 0.6rem; text-align: right;}
table.report th {border-bottom: 2px solid #bbb; font-weight: 600;}
table.report td {border-bottom: 1px solid #333;}
table.report th:first-child, table.report td:first-child {text-align: left;}
</style>""", unsafe_allow_html=True)

shops = query("SELECT shop_id, shop_code FROM marts.dim_shop ORDER BY shop_code")
code = st.sidebar.selectbox("Shop", shops["shop_code"])
shop_id = int(shops.loc[shops["shop_code"] == code, "shop_id"].iloc[0])

sales = query("""SELECT EXTRACT(YEAR FROM month)::int AS year,
                        EXTRACT(MONTH FROM month)::int AS month,
                        channel, orders, revenue, commissions AS fees,
                        offsite_ads_commissions AS ad_fees
                 FROM marts.channel_summary WHERE shop_id = %s""", (shop_id,))
sales = sales.astype({"revenue": float, "fees": float, "ad_fees": float})
year = st.sidebar.selectbox("Year", sorted(sales["year"].unique(), reverse=True))
year = int(year)

current = sales[sales["year"] == year]
last_month = int(current["month"].max())
previous = sales[(sales["year"] == year - 1) & (sales["month"] <= last_month)]
period = f"Jan to {MONTHS[last_month - 1]} {year}"

st.title("Shop performance")
st.caption(f"{period}, compared with the same months of {year - 1}. "
           "Margin is after Etsy fees, before cost of goods and postage.")

now, before = totals(current), totals(previous)
def pct(key):
    return change(now[key], before[key]) or "n/a"


has_before = before["orders"] > 0
rows = [("Revenue", "revenue", "${:,.0f}"), ("Orders", "orders", "{:,}"),
        ("Average order", "aov", "${:,.2f}"), ("Margin after fees", "margin", "{:.1%}")]
summary = []
for label, key, fmt in rows:
    diff = pct(key)
    if key == "margin" and has_before:
        diff = f"{(now[key] - before[key]) * 100:+.1f} pp"
    summary.append({"Metric": label, str(year): fmt.format(now[key]),
                    str(year - 1): fmt.format(before[key]) if has_before else "n/a",
                    "Change": diff})
table(pd.DataFrame(summary))

trend_tab, ads_tab, product_tab, discount_tab = st.tabs(
    ["Monthly trend", "Offsite Ads", "Products", "Discounts"])

with trend_tab:
    both = pd.concat([current, previous])
    both = both.groupby(["year", "month"], as_index=False)["revenue"].sum()
    both["Month"] = both["month"].map(lambda m: MONTHS[m - 1])
    both["Year"] = both["year"].astype(str)
    top_value = float(both["revenue"].max()) * 1.35
    base = alt.Chart(both).encode(
        x=alt.X("Month:N", sort=MONTHS, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Year:N", sort=[str(year - 1), str(year)]),
        y=alt.Y("revenue:Q", title=None, axis=None,
                scale=alt.Scale(domain=[0, top_value])))
    bars = base.mark_bar().encode(color=alt.Color(
        "Year:N", legend=alt.Legend(orient="top", title=None),
        scale=alt.Scale(domain=[str(year - 1), str(year)], range=["#6b6b6b", "#6fa8dc"])))
    labels = base.mark_text(angle=270, align="left", baseline="middle", dx=4,
                            fontSize=14, color="#e6e6e6").encode(text=alt.Text("revenue:Q", format="$,.0f"))
    chart = bars + labels
    st.subheader("Revenue by month, USD")
    st.altair_chart(chart.properties(height=420).configure_axis(labelFontSize=15)
                    .configure_legend(labelFontSize=15).configure_view(stroke=None))

with ads_tab:
    ch = current.groupby("channel")[["orders", "revenue", "fees", "ad_fees"]].sum()
    view = pd.DataFrame({
        "Orders from": ch.index.map({"offsite_ads": "Offsite Ads", "other": "Other"}),
        "Orders": ch["orders"], "Revenue": ch["revenue"],
        "Average order": ch["revenue"] / ch["orders"],
        "Fees, % of revenue": ch["fees"] / ch["revenue"],
        "Margin after fees": 1 - ch["fees"] / ch["revenue"]})
    table(view, money=["Revenue", "Average order"],
          percent=["Fees, % of revenue", "Margin after fees"])
    if "offsite_ads" in ch.index:
        ad = ch.loc["offsite_ads"]
        need = ad["ad_fees"] / (ad["revenue"] - ad["fees"] + ad["ad_fees"])
        st.markdown(f"Ad fees pay off if at least **{need:.0%}** of ad orders would not "
                    "have happened without the ad. The data has no clicks to test this.")

with product_tab:
    products = query("""
        SELECT d.title AS "Product", sum(i.quantity) AS "Units",
               sum(i.item_revenue) AS "Revenue",
               sum(i.item_revenue - i.item_commission) AS "Left after fees"
        FROM marts.order_items i
        JOIN marts.dim_listing d USING (shop_id, listing_id)
        WHERE i.shop_id = %s AND i.item_revenue > 0
          AND EXTRACT(YEAR FROM i.created_at) = %s
        GROUP BY d.listing_id, d.title ORDER BY 4 DESC""", (shop_id, year))
    products = products.astype({"Revenue": float, "Left after fees": float})
    top = products.head(10)
    share = top["Revenue"].sum() / products["Revenue"].sum()
    st.markdown(f"Top 10 of {len(products)} sold products bring **{share:.0%}** of revenue.")
    table(top, money=["Revenue", "Left after fees"])

    st.subheader("Listings to review")
    funnel = query("""
        SELECT d.title AS "Product", f.views AS "Views", f.favorers AS "Favorites",
               round(f.orders_per_100_views, 2) AS "Orders per 100 views"
        FROM marts.listing_funnel f
        JOIN marts.dim_listing d USING (shop_id, listing_id)
        WHERE f.shop_id = %s AND f.views >= (
            SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY views)
            FROM marts.listing_funnel WHERE shop_id = %s)
        ORDER BY f.orders_per_100_views LIMIT 10""", (shop_id, shop_id))
    table(funnel)
    st.caption("Active listings with above-median views and the fewest orders per view. "
               "All-time snapshot, the year filter does not apply.")

with discount_tab:
    discounts = query("""
        SELECT CASE WHEN r.discount_amt > 0 THEN 'With discount'
                    ELSE 'No discount' END AS "Orders",
               count(*) AS "Count", avg(r.subtotal) AS "Average order",
               1 - sum(c.commissions) / sum(r.subtotal) AS "Margin after fees"
        FROM staging.receipts r
        JOIN marts.order_commissions c USING (shop_id, receipt_id)
        WHERE r.shop_id = %s AND r.status <> 'Canceled'
          AND EXTRACT(YEAR FROM r.created_at) = %s
          AND EXTRACT(MONTH FROM r.created_at) <= %s
        GROUP BY 1 ORDER BY 1""", (shop_id, year, last_month))
    discounts = discounts.astype({"Average order": float, "Margin after fees": float})
    table(discounts, money=["Average order"], percent=["Margin after fees"])
    st.caption("A comparison, not a test: it does not show whether discounts add sales.")

st.sidebar.caption(f"Database: {DB}")