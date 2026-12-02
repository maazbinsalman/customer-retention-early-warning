"""
Online Retail II: where the revenue went, and which customers to call next.

  1. Load the two yearly sheets and audit them
  2. Clean: duplicates, cancellations, non-product lines, missing customer ids
  3. Customer revenue bridge, Dec 2009–Nov 2010 vs Dec 2010–Nov 2011
  4. How concentrated revenue is
  5. An "overdue customer" early warning, tested on past data, and the list it gives today
  6. Export small tables for Power BI

Data: UCI Machine Learning Repository, "Online Retail II" (CC BY 4.0)
https://archive.ics.uci.edu/dataset/502/online+retail+ii

Usage:  python customer_analysis.py --data ../data/raw/online_retail_II.xlsx --out ../data/model
"""

import argparse
import os

import numpy as np
import pandas as pd

YEAR_1 = ("2009-12-01", "2010-12-01")
YEAR_2 = ("2010-12-01", "2011-12-01")
BACKTEST_DATE, BACKTEST_END = pd.Timestamp("2011-06-01"), pd.Timestamp("2011-12-01")
TODAY = pd.Timestamp("2011-12-01")
OVERDUE_RATIO = 2.0          # days since last order >= 2x the customer's usual gap
MIN_ORDERS = 3               # need a few orders to know what "usual" is
NON_PRODUCT_CODES = {"POST", "DOT", "M", "C2", "D", "S", "B", "BANK CHARGES", "ADJUST", "AMAZONFEE",
                     "PADS", "CRUK", "TEST001", "TEST002"}


# ------------------------------------------------------------------ 1-2. load, audit, clean

def load(path):
    if path.endswith(".csv"):
        df = pd.read_csv(path, dtype={"Invoice": str, "StockCode": str}, parse_dates=["InvoiceDate"])
    else:
        sheets = pd.read_excel(path, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
        df = pd.concat(sheets.values(), ignore_index=True)
    df["revenue"] = df.Quantity * df.Price
    return df


def audit_and_clean(df):
    non_product = df.StockCode.str.upper().isin(NON_PRODUCT_CODES) | df.StockCode.str.contains("gift_", case=False)
    cancelled = df.Invoice.str.startswith("C")
    checks = {
        "rows": len(df),
        "exact duplicate rows": int(df.duplicated().sum()),
        "cancellation lines": int(cancelled.sum()),
        "non-product lines (postage, fees, manual adjustments)": int(non_product.sum()),
        "zero or negative price": int((df.Price <= 0).sum()),
        "no customer id": int(df["Customer ID"].isna().sum()),
        "share of sales value with no customer id": round(
            df.loc[df["Customer ID"].isna() & ~cancelled & (df.Price > 0), "revenue"].sum()
            / df.loc[~cancelled & (df.Price > 0), "revenue"].sum() * 100, 1),
    }
    df = df.drop_duplicates()
    keep = ~df.Invoice.str.startswith("C") & (df.Quantity > 0) & (df.Price > 0) & df["Customer ID"].notna()
    keep &= ~(df.StockCode.str.upper().isin(NON_PRODUCT_CODES) | df.StockCode.str.contains("gift_", case=False))
    sales = df[keep].copy()
    sales["customer_id"] = sales["Customer ID"].astype(int)
    sales["day"] = sales.InvoiceDate.dt.normalize()
    checks["clean sales lines"] = len(sales)
    checks["customers"] = sales.customer_id.nunique()
    return sales, checks


# ------------------------------------------------------------------ 3. revenue bridge

def revenue_bridge(sales):
    def spend(window):
        a, b = window
        return sales[(sales.InvoiceDate >= a) & (sales.InvoiceDate < b)].groupby("customer_id").revenue.sum()

    y1, y2 = spend(YEAR_1), spend(YEAR_2)
    lost = y1.index.difference(y2.index)
    new = y2.index.difference(y1.index)
    kept = y1.index.intersection(y2.index)
    change = y2[kept] - y1[kept]
    bridge = pd.Series({
        "Year 1 revenue": y1.sum(),
        "Customers who stopped buying": -y1[lost].sum(),
        "Existing customers buying less": change[change < 0].sum(),
        "Existing customers buying more": change[change > 0].sum(),
        "New customers": y2[new].sum(),
        "Year 2 revenue": y2.sum(),
    })
    counts = pd.Series({
        "year 1 customers": len(y1), "year 2 customers": len(y2), "stopped": len(lost), "new": len(new),
        "kept": len(kept), "kept and buying less": int((change < 0).sum()),
        "kept and spending under half": int((y2[kept] < 0.5 * y1[kept]).sum()),
    })
    return bridge, counts, y1, y2


# ------------------------------------------------------------------ 4. concentration

def concentration(y1):
    ranked = y1.sort_values(ascending=False).reset_index(drop=True)
    decile = pd.qcut(ranked.index, 10, labels=[f"Top {i * 10}%" if i == 1 else f"{(i - 1) * 10}–{i * 10}%" for i in range(1, 11)])
    share = ranked.groupby(decile, observed=True).sum() / ranked.sum() * 100
    return share


# ------------------------------------------------------------------ 5. early warning

def customer_status(sales, asof, lookback_days=365):
    """For each customer with enough history: their usual gap between order days and how overdue they are."""
    days = sales[sales.day < asof].groupby(["customer_id", "day"]).revenue.sum().reset_index().sort_values("day")
    days["gap"] = days.groupby("customer_id").day.diff().dt.days
    g = days.groupby("customer_id")
    st = pd.DataFrame({
        "order_days": g.day.nunique(),
        "last_order": g.day.max(),
        "usual_gap_days": g.gap.median(),
        "spend_last_12m": days[days.day >= asof - pd.Timedelta(days=lookback_days)].groupby("customer_id").revenue.sum(),
    })
    st = st[(st.order_days >= MIN_ORDERS) & st.spend_last_12m.notna()].copy()
    st["days_since_last"] = (asof - st.last_order).dt.days
    st["overdue_ratio"] = st.days_since_last / st.usual_gap_days.clip(lower=1)
    st["overdue"] = st.overdue_ratio >= OVERDUE_RATIO
    return st


def backtest(sales):
    st = customer_status(sales, BACKTEST_DATE)
    came_back = sales[(sales.day >= BACKTEST_DATE) & (sales.day < BACKTEST_END)].customer_id.unique()
    st["no_order_next_6m"] = ~st.index.isin(came_back)
    result = st.groupby("overdue").agg(customers=("no_order_next_6m", "size"),
                                       lapse_rate=("no_order_next_6m", "mean"),
                                       spend_last_12m=("spend_last_12m", "sum"))
    result["lapse_rate"] *= 100
    return result.rename(index={True: "Flagged overdue", False: "Not flagged"})


def call_list(sales):
    st = customer_status(sales, TODAY)
    country = sales.groupby("customer_id").Country.agg(lambda s: s.mode().iat[0])
    flagged = st[st.overdue].join(country).sort_values("spend_last_12m", ascending=False)
    flagged["last_order"] = flagged.last_order.dt.strftime("%Y-%m-%d")
    return st, flagged.round(1)


# ------------------------------------------------------------------ 6. export

def export(sales, status, flagged, out):
    os.makedirs(out, exist_ok=True)
    sales = sales.assign(month=sales.InvoiceDate.dt.to_period("M").astype(str))
    tables = {
        "fact_customer_month": sales.groupby(["customer_id", "month"]).agg(
            revenue=("revenue", "sum"), orders=("Invoice", "nunique"), units=("Quantity", "sum")).round(2).reset_index(),
        "fact_product_month": sales.groupby(["StockCode", "month"]).agg(
            revenue=("revenue", "sum"), units=("Quantity", "sum"), customers=("customer_id", "nunique")).round(2).reset_index(),
        "dim_customer": sales.groupby("customer_id").agg(
            country=("Country", lambda s: s.mode().iat[0]), first_order=("day", "min"), last_order=("day", "max"),
            lifetime_revenue=("revenue", "sum")).round({"lifetime_revenue": 2}).join(
            status[["usual_gap_days", "days_since_last", "overdue_ratio", "overdue"]]).reset_index(),
        "dim_product": sales.groupby("StockCode").Description.agg(lambda s: s.dropna().mode().iat[0] if s.notna().any() else "").reset_index(),
        "call_list": flagged.reset_index(),
    }
    for name, df in tables.items():
        df.to_csv(os.path.join(out, f"{name}.csv"), index=False)
    return list(tables)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="../data/raw/online_retail_II.xlsx")
    ap.add_argument("--out", default="../data/model")
    a = ap.parse_args()
    pd.set_option("display.float_format", lambda x: f"{x:,.1f}")

    sales, checks = audit_and_clean(load(a.data))
    print("DATA CHECKS")
    for k, v in checks.items():
        print(f"  {k}: {v:,}" if isinstance(v, int) else f"  {k}: {v}")

    bridge, counts, y1, y2 = revenue_bridge(sales)
    print("\nREVENUE BRIDGE (£)\n", bridge.to_string())
    print(counts.to_string())
    share = concentration(y1)
    print("\nREVENUE SHARE BY CUSTOMER DECILE, YEAR 1 (%)\n", share.to_string())
    print("\nEARLY WARNING BACKTEST (flagged 1 Jun 2011, outcome to 30 Nov 2011)\n", backtest(sales).to_string())
    status, flagged = call_list(sales)
    print(f"\nOVERDUE TODAY (1 Dec 2011): {len(flagged)} customers, £{flagged.spend_last_12m.sum():,.0f} spent in the last 12 months")
    print(f"  of which spent £1,000+: {(flagged.spend_last_12m >= 1000).sum()} customers, "
          f"£{flagged.loc[flagged.spend_last_12m >= 1000, 'spend_last_12m'].sum():,.0f}")
    print("\nExported:", ", ".join(export(sales, status, flagged, a.out)))


if __name__ == "__main__":
    main()
