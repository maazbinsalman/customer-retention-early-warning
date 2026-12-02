"""Draw the README charts.

Usage:  python make_charts.py --data ../data/raw/online_retail_II.xlsx --out ../images
"""

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import customer_analysis as c

INK, SOFT, GRID = "#1f2328", "#6b7280", "#e5e7eb"
ACCENT, MUTED = "#1d4ed8", "#9ca3af"
GOOD, BAD = "#4d9a6a", "#c2574f"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": SOFT,
    "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 150, "savefig.bbox": "tight", "savefig.pad_inches": 0.25,
})


def title(ax, main, sub):
    ax.set_title(main.replace("$", r"\$"), loc="left", fontsize=14, fontweight="bold", color=INK, pad=28)
    ax.text(0, 1.035, sub, transform=ax.transAxes, fontsize=10.5, color=SOFT)


def gbp(v):
    return f"£{abs(v) / 1e6:,.2f}M"


def bridge_chart(bridge, out):
    labels = ["Dec 09–Nov 10", "Stopped\nbuying", "Existing:\nbought less", "Existing:\nbought more",
              "New\ncustomers", "Dec 10–Nov 11"]
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    level = 0
    for i, v in enumerate(bridge.values):
        total = i in (0, len(bridge) - 1)
        if total:
            bottom, h, color, level = 0, v, MUTED, v
        else:
            bottom = level if v > 0 else level + v
            h, color = abs(v), GOOD if v > 0 else BAD
            level += v
        ax.bar(i, h, bottom=bottom, color=color, width=0.62)
        txt = gbp(v) if total else ("+" if v > 0 else "−") + gbp(v)
        ax.text(i, bottom + h + 0.12e6, txt, ha="center", va="bottom", color=INK, fontweight="bold" if i == 2 else "normal")
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(0, bridge.iloc[0] * 1.16)
    title(ax, "Sales held flat. Underneath, existing customers cut £2.1M.",
          "Customer revenue, year on year. Green adds, red takes away. New customers covered most of the gap.")
    fig.savefig(os.path.join(out, "customer-revenue-bridge.png"))
    plt.close(fig)


def backtest_chart(bt, out):
    rows = [("Flagged overdue on 1 Jun 2011", bt.loc["Flagged overdue", "lapse_rate"], ACCENT),
            ("Everyone else", bt.loc["Not flagged", "lapse_rate"], MUTED)]
    fig, ax = plt.subplots(figsize=(8, 2.7))
    for i, (label, v, col) in enumerate(rows):
        ax.barh(i, v, color=col, height=0.55)
        ax.text(v + 1, i, f"{v:.0f}%", va="center", color=INK, fontweight="bold" if col == ACCENT else "normal")
    ax.set_yticks(range(2), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 60)
    ax.set_xticks([])
    for sp in ["bottom", "left"]:
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)
    title(ax, "Overdue customers were twice as likely to stop buying",
          "Share who placed no order in the next six months. Overdue = no order for twice their usual gap.")
    fig.savefig(os.path.join(out, "early-warning-backtest.png"))
    plt.close(fig)


def concentration_chart(share, out):
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    colors = [ACCENT] + [MUTED] * (len(share) - 1)
    ax.bar(range(len(share)), share.values, color=colors, width=0.7)
    for i, v in enumerate(share.values):
        ax.text(i, v + 1, f"{v:.0f}%", ha="center", color=INK, fontsize=10, fontweight="bold" if i == 0 else "normal")
    ax.set_xticks(range(len(share)), ["Top\n10%"] + [s.replace("–", "–\n") for s in share.index[1:]], fontsize=9)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(0, 70)
    title(ax, "The top 10% of customers bring in 60% of revenue",
          "Share of Dec 2009–Nov 2010 revenue by customer decile, highest spenders first")
    fig.savefig(os.path.join(out, "revenue-concentration.png"))
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="../data/raw/online_retail_II.xlsx")
    ap.add_argument("--out", default="../images")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    sales, _ = c.audit_and_clean(c.load(a.data))
    bridge, _, y1, _ = c.revenue_bridge(sales)
    bridge_chart(bridge, a.out)
    backtest_chart(c.backtest(sales), a.out)
    concentration_chart(c.concentration(y1), a.out)
    print("charts written to", a.out)


if __name__ == "__main__":
    main()
