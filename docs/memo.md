# Memo: the customers we're losing without noticing

**To:** Managing Director
**From:** Maaz Bin Salman, Analytics
**Date:** December 2011

*Based on the public UCI Online Retail II dataset. Figures cover sales to identified customers.*

---

## The short version

Sales to known customers were flat this year: £8.22M against £8.33M. That hides two big moves. Existing customers cut their spending by £2.1M, and new customers covered most of it. If new-customer growth slows, the decline will show up in the totals.

The customers pulling back aren't leaving in one go. They order less often. We can spot that early, and a simple rule does it well.

## What the data shows

- **1,591 existing customers spent less this year**, £2.12M in total. 729 of them spent less than half of last year.
- **They ordered 38% less often**, while their average order fell only 7%.
- **The top 10% of customers bring 60% of revenue**, and £1.32M of the £2.12M decline came from them.
- **1,531 customers stopped buying altogether** (£1.05M). 1,585 new customers added £1.45M.

## The early warning

A customer is flagged when they haven't ordered for twice their own usual gap between orders. Tested as of 1 June 2011, 41% of flagged customers placed no order in the following six months, against 19% of everyone else.

Today it flags 515 customers. **169 of them each spent £1,000 or more in the last year, £581K in total.** The list is attached, sorted by value.

## What I recommend

| | Action | Owner | By |
|---|---|---|---|
| 1 | Send account managers a weekly overdue list, highest value first, starting with the 169 | Head of Sales | January |
| 2 | Call a random half of the list and leave the other half, then compare next-quarter spending to see whether outreach works | Head of Sales with Analytics | End of Q1 |
| 3 | Report revenue from existing customers separately from new-customer revenue each month | Finance | January |

**How we'll know it worked:** the called group spends more next quarter than the group we didn't call, and spending decline among existing customers is smaller in 2012 than this year's £2.12M.

## What I'm less sure of

- About 15% of sales have no customer id, so those customers can't be tracked.
- The rule finds customers at risk. Whether a call brings them back is what recommendation 2 tests.
- Some declines will be seasonal or planned by the customer. The weekly list is a prompt for a conversation, not a verdict.
