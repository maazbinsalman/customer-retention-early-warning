# Sales held flat. Underneath, existing customers cut £2.1M.

A UK online giftware retailer, many of whose customers are wholesalers, sold £8.33M to known customers in its first year and £8.22M in the next. On the surface, nothing happened. Underneath, 1,591 existing customers cut their spending by £2.1M, and new customers covered most of the gap.

I traced where the revenue went, found that the customers pulling back ordered less often rather than buying less per order, and built a simple early warning for exactly that. Tested on past data, it picks out customers twice as likely to stop buying. Run on the last day of the data, it flags 169 customers worth £581K a year who have gone quiet.

This uses **real public data**: about 1.07M transactions from December 2009 to December 2011 ([UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), CC BY 4.0).

![Customer revenue bridge, year on year](images/customer-revenue-bridge.png)

## What I found

**1. Flat sales hid two big movements.** Comparing December 2009–November 2010 with the following twelve months:

| | Customers | Revenue |
| --- | ---: | ---: |
| Stopped buying | 1,531 | −£1.05M |
| Existing customers buying less | 1,591 | −£2.12M |
| Existing customers buying more | 1,117 | +£1.62M |
| New customers | 1,585 | +£1.45M |
| **Net change** | | **−£0.11M (−1.3%)** |

729 of the customers who stayed spent less than half of what they spent the year before.

**2. They ordered less often, not smaller.** Customers who cut back placed 38% fewer orders (10,059 down to 6,212), while their average order fell only 7% (£492 to £455). The relationship didn't break in one go; it faded. That matters, because a fading customer can be spotted before they're gone.

**3. The best customers carry the business, and most of the decline.** The top 10% of customers brought in 60% of revenue. £1.32M of the £2.12M decline, 62%, came from customers in that top 10%.

![Revenue share by customer decile](images/revenue-concentration.png)

**4. A simple rule catches fading customers early.** I flagged customers with no order for twice their own usual gap between orders. To test the rule without hindsight, I ran it on the data as of 1 June 2011 and checked what happened next. 41% of flagged customers placed no order in the next six months, against 19% of everyone else.

![Lapse rate of flagged vs other customers](images/early-warning-backtest.png)

Run on 1 December 2011, the rule flags 515 customers. 169 of them each spent £1,000 or more in the last year, £581K in total. That list is in [`data/model/call_list.csv`](data/model/call_list.csv), sorted by value.

## What I recommended

- **Give account managers a weekly overdue list** led by the highest-value customers, starting with the 169.
- **Treat a slowing order rhythm as the signal, not a missed month.** The rule uses each customer's own buying pattern, so a monthly buyer and a quarterly buyer are judged fairly.
- **Prove the outreach works.** Call a random half of the list and compare their next-quarter spending with the other half before rolling it out.

Full reasoning and what I'm less sure of are in the [memo](docs/memo.md).

## How I did it

1. **Audited the raw data before trusting it.** Of 1,067,371 rows:
    - 34,335 were exact duplicates
    - 19,494 were cancellations
    - 5,927 were postage, fees and manual adjustments rather than products
    - 6,207 had a zero or negative price
    - 243,007 had no customer id, about 15% of sales value

   That left 776,582 clean sales lines from 5,852 customers.
2. **Built a customer revenue bridge** splitting the year-on-year change into stopped, buying less, buying more and new.
3. **Split the decline into order count and order size,** which pointed to frequency as the signal.
4. **Designed and backtested the early warning** on data the rule couldn't see, then applied it to the latest date.
5. **Cross-checked in SQL.** The cleaning, bridge, concentration and frequency split give the same numbers as the Python.

## Assumptions and limits

- Customer analysis covers sales with a customer id. Sales without one (about 15% of value) can't be tracked over time.
- Years run December to November, so both are full twelve months; the last nine days of data are left out of the comparison.
- The early warning needs at least three order days per customer. Very new or one-off customers aren't scored.
- The backtest shows the rule picks out higher-risk customers. It doesn't show that calling them brings them back; that's what the recommended test is for.

## Repo

| Folder | What's in it |
| --- | --- |
| [`python/`](python/) | `customer_analysis.py` (audit, cleaning, bridge, early warning, export), `make_charts.py`, `load_sqlite.py` |
| [`sql/`](sql/customer_analysis.sql) | Cleaning, the revenue bridge, concentration and the frequency split in SQL |
| [`powerbi/`](powerbi/) | DAX measures and the report layout |
| [`data/model/`](data/model/) | Customer-month and product-month tables, customer list with overdue status, and the call list |
| [`docs/`](docs/) | Memo |

**Run it**

Download `online_retail_II.xlsx` from the [UCI page](https://archive.ics.uci.edu/dataset/502/online+retail+ii) into `data/raw/`, then:

```bash
pip install pandas numpy matplotlib openpyxl
cd python
python customer_analysis.py   # prints the audit and results, writes data/model
python make_charts.py         # redraws the charts in images/
```

---

Data: Chen, D. (2019). Online Retail II [Dataset]. UCI Machine Learning Repository, CC BY 4.0.

Built by **Maaz Bin Salman**, Senior Data Analyst · [Portfolio](https://maazbinsalman.github.io) · [LinkedIn](https://www.linkedin.com/in/maazbinsalman/)
