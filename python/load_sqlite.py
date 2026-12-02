"""Load the raw Online Retail II workbook into SQLite for sql/customer_analysis.sql.

Usage:  python load_sqlite.py --data ../data/raw/online_retail_II.xlsx --db ../data/online_retail.db
"""

import argparse
import sqlite3

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="../data/raw/online_retail_II.xlsx")
ap.add_argument("--db", default="../data/online_retail.db")
args = ap.parse_args()

if args.data.endswith(".csv"):
    df = pd.read_csv(args.data, dtype={"Invoice": str, "StockCode": str})
else:
    df = pd.concat(pd.read_excel(args.data, sheet_name=None, dtype={"Invoice": str, "StockCode": str}).values())
df["InvoiceDate"] = pd.to_datetime(df.InvoiceDate).dt.strftime("%Y-%m-%d %H:%M:%S")

with sqlite3.connect(args.db) as conn:
    df.to_sql("online_retail", conn, if_exists="replace", index=False)
print(f"loaded {len(df):,} rows into online_retail")
