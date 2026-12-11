# Etsy shop analytics
 
In this project I analyse two real Etsy shops. I get the data from the Etsy API, load it into PostgreSQL and answer questions with SQL.
 
Etsy's rules do not allow me to publish the real data, so the repository includes generated demo data in the same format.
 
## Questions
 
- How much money is left after Etsy fees?
- Is Offsite Ads worth its cost?
- Which products bring the most revenue and margin?
- How do orders with and without a discount differ?
- Which listings get many views but few orders?
 
## What I found in the real shops
 
Main shop, data as of December 2026. Margin here means revenue minus Etsy fees. Cost of goods and postage are not included.
 
- Orders that Etsy attributed to Offsite Ads bring 10.2% of revenue.
- Their margin is 53.9%, compared with 79.8% for other orders.
- The base fees are about 20% in both groups. The difference is the Offsite Ads fee and the VAT on it.
- The ads pay off only if at least about 32% of these orders would not have happened without them. The data has no clicks, so I can't check this.
 
PayPal fees are not in the data, so the real margin is lower.
 
The second shop has too few ad orders to compare.
 
## How it works
 
1. Python scripts download listings, orders, payments and the account ledger from the Etsy API.
2. The raw JSON is loaded into PostgreSQL as it is (`raw` schema).
3. SQL views turn it into typed tables (`staging` schema).
4. Report views calculate fees, margin, discounts and ads (`marts` schema).
5. Tests check that the numbers match between the layers.
 
Each metric is described in [docs/metrics.md](docs/metrics.md).
 
Some decisions I made:
 
- Canceled orders are not counted as revenue.
- Paid but not yet completed orders are counted, so recent weeks can still change.
- Order fees are split between products by their share of the order revenue.
 
Tools: PostgreSQL 18, SQL, Python, pandas, Streamlit, pytest.
 
## Project structure
 
```
sql/         SQL files, run in order
src/extract  Etsy API download
src/load     loading JSON into PostgreSQL
src/demo     demo data generator
dashboard/   Streamlit app
tests/       checks for totals and row counts
docs/        metric definitions
data/        demo data
```
 
## Run on demo data
 
You need Windows PowerShell, Python 3 and PostgreSQL with `psql` in `Path`. Run the commands from the project folder.
 
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
 
$env:PGHOST = "localhost"
$env:PGUSER = "postgres"
$env:PGPASSWORD = "your_password"
$env:PGCLIENTENCODING = "UTF8"
 
psql -d postgres -c "CREATE DATABASE etsy_demo;"
$env:PGDATABASE = "etsy_demo"
 
$files = Get-ChildItem sql\*.sql | Sort-Object Name | ForEach-Object { "-f"; $_.FullName }
psql -v ON_ERROR_STOP=1 @files
 
$env:RAW_DIR = "data/synthetic"
python -m src.load.load_raw
python -m pytest tests -q
```
 
All 33 tests should pass. The demo data uses simplified fee rates, so its results differ from the findings above.
 
## Dashboard
 
The dashboard compares a year with the same months of the year before. It has tabs for the monthly trend, Offsite Ads, products and discounts.
 
![Revenue by month](docs/dashboard.png)
 
![Offsite Ads tab](docs/dashboard_ads.png)
 
After loading the demo data, run:
 
```powershell
streamlit run dashboard/app.py
```
 
## Next steps
 
- Power BI dashboard
 
---
 
The term 'Etsy' is a trademark of Etsy, Inc. This Application uses Etsy's API, but is not endorsed or certified by Etsy.