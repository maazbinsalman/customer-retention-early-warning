# Power BI report

Built on the tables in [`data/model`](../data/model), written by `python/customer_analysis.py`. Measures are in [`dax_measures.dax`](dax_measures.dax).

## Model

- **Facts:** `fact_customer_month` (revenue, orders and units per customer per month), `fact_product_month`
- **Dimensions:** `dim_customer` (country, first and last order, usual gap, overdue status), `dim_product`, plus a month table with a Year 1 / Year 2 period column
- **List:** `call_list`, the customers flagged overdue on 1 December 2011

## Pages

**1. Where the revenue went**
- Waterfall: Year 1 → stopped buying → buying less → buying more → new customers → Year 2
- Columns by month: revenue from existing vs new customers
- Card: Top 10% Revenue Share

**2. Fading customers**
- Line by month for customers who cut back: orders and average order value, indexed to 100
- Table: the call list, sorted by spend in the last 12 months, with days since last order and usual gap

**3. Customers**
- Scatter: usual gap (x) vs days since last order (y), sized by revenue, with the 2× line drawn
- Slicers: country, value band
