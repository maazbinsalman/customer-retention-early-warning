-- Online Retail II: cleaning, revenue bridge and concentration in SQL (SQLite)
-- Load the raw data first: python python/load_sqlite.py  (creates table online_retail)
-- Results match python/customer_analysis.py. The early-warning rule uses a median gap,
-- which is simpler in Python, so it lives there.

------------------------------------------------------------------------------
-- 1. Clean sales lines
------------------------------------------------------------------------------
DROP VIEW IF EXISTS v_sales;
CREATE VIEW v_sales AS
SELECT DISTINCT
       Invoice, StockCode, Description, Quantity, InvoiceDate, Price,
       CAST("Customer ID" AS INTEGER) AS customer_id, Country,
       Quantity * Price AS revenue
FROM online_retail
WHERE Invoice NOT LIKE 'C%'                       -- cancellations
  AND Quantity > 0
  AND Price > 0
  AND "Customer ID" IS NOT NULL
  AND UPPER(StockCode) NOT IN ('POST', 'DOT', 'M', 'C2', 'D', 'S', 'B', 'BANK CHARGES', 'ADJUST',
                               'AMAZONFEE', 'PADS', 'CRUK', 'TEST001', 'TEST002')
  AND LOWER(StockCode) NOT LIKE '%gift\_%' ESCAPE '\';

------------------------------------------------------------------------------
-- 2. Customer revenue bridge: Dec 2009–Nov 2010 vs Dec 2010–Nov 2011
------------------------------------------------------------------------------
WITH y1 AS (
    SELECT customer_id, SUM(revenue) AS rev FROM v_sales
    WHERE InvoiceDate >= '2009-12-01' AND InvoiceDate < '2010-12-01' GROUP BY customer_id
),
y2 AS (
    SELECT customer_id, SUM(revenue) AS rev FROM v_sales
    WHERE InvoiceDate >= '2010-12-01' AND InvoiceDate < '2011-12-01' GROUP BY customer_id
),
both_years AS (
    SELECT y1.customer_id, y1.rev AS rev1, y2.rev AS rev2 FROM y1 JOIN y2 USING (customer_id)
)
SELECT 'Year 1 revenue' AS step, ROUND(SUM(rev), 0) AS amount FROM y1
UNION ALL
SELECT 'Customers who stopped buying', -ROUND(SUM(rev), 0) FROM y1 WHERE customer_id NOT IN (SELECT customer_id FROM y2)
UNION ALL
SELECT 'Existing customers buying less', ROUND(SUM(rev2 - rev1), 0) FROM both_years WHERE rev2 < rev1
UNION ALL
SELECT 'Existing customers buying more', ROUND(SUM(rev2 - rev1), 0) FROM both_years WHERE rev2 > rev1
UNION ALL
SELECT 'New customers', ROUND(SUM(rev), 0) FROM y2 WHERE customer_id NOT IN (SELECT customer_id FROM y1)
UNION ALL
SELECT 'Year 2 revenue', ROUND(SUM(rev), 0) FROM y2;

------------------------------------------------------------------------------
-- 3. How much of year-1 revenue came from the top 10% of customers
------------------------------------------------------------------------------
WITH y1 AS (
    SELECT customer_id, SUM(revenue) AS rev FROM v_sales
    WHERE InvoiceDate >= '2009-12-01' AND InvoiceDate < '2010-12-01' GROUP BY customer_id
),
ranked AS (
    SELECT rev, NTILE(10) OVER (ORDER BY rev DESC) AS decile FROM y1
)
SELECT decile, COUNT(*) AS customers, ROUND(100.0 * SUM(rev) / (SELECT SUM(rev) FROM y1), 1) AS revenue_share_pct
FROM ranked
GROUP BY decile
ORDER BY decile;

------------------------------------------------------------------------------
-- 4. Customers who bought less: fewer orders, or smaller ones?
------------------------------------------------------------------------------
WITH per_year AS (
    SELECT customer_id,
           SUM(CASE WHEN InvoiceDate < '2010-12-01' THEN revenue END) AS rev1,
           SUM(CASE WHEN InvoiceDate >= '2010-12-01' THEN revenue END) AS rev2,
           COUNT(DISTINCT CASE WHEN InvoiceDate < '2010-12-01' THEN Invoice END) AS orders1,
           COUNT(DISTINCT CASE WHEN InvoiceDate >= '2010-12-01' THEN Invoice END) AS orders2
    FROM v_sales
    WHERE InvoiceDate >= '2009-12-01' AND InvoiceDate < '2011-12-01'
    GROUP BY customer_id
)
SELECT COUNT(*)                            AS customers_buying_less,
       SUM(orders1)                        AS orders_year1,
       SUM(orders2)                        AS orders_year2,
       ROUND(SUM(rev1) / SUM(orders1), 0)  AS avg_order_year1,
       ROUND(SUM(rev2) / SUM(orders2), 0)  AS avg_order_year2
FROM per_year
WHERE rev1 > 0 AND rev2 > 0 AND rev2 < rev1;
