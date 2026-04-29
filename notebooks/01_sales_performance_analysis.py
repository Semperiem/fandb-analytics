"""
UrbanBite F&B Analytics
Notebook 1: Sales Performance & Revenue Trends
================================================
Run as a script or open with Jupytext / convert to .ipynb:
    jupytext --to notebook 01_sales_performance_analysis.py
"""

# ── Setup ────────────────────────────────────────────────────
import duckdb, pandas as pd, numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import warnings, os

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", palette="Set2", font_scale=1.1)
COLORS = sns.color_palette("Set2")

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "urbanbite.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def vnd_fmt(x, _):
    if x >= 1e9:  return f"{x/1e9:.1f}B"
    if x >= 1e6:  return f"{x/1e6:.0f}M"
    return f"{x/1e3:.0f}K"


print("=" * 60)
print(" UrbanBite  |  Sales Performance Analysis")
print("=" * 60)

# ── 1. Monthly Revenue Trend ─────────────────────────────────
monthly = con.execute("""
    SELECT
        year, month,
        strftime(order_date, '%Y-%m')       AS ym,
        COUNT(DISTINCT order_id)             AS orders,
        SUM(total_vnd)                       AS revenue_vnd,
        ROUND(AVG(total_vnd), 0)             AS avg_check_vnd
    FROM fact_orders
    GROUP BY 1,2,3
    ORDER BY 1,2
""").df()

fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=True)
fig.suptitle("Monthly Revenue & Order Volume — All Stores", fontsize=14, fontweight="bold")

ax1 = axes[0]
ax1.bar(monthly["ym"], monthly["revenue_vnd"] / 1e9, color=COLORS[0], alpha=0.85)
ax1.set_ylabel("Gross Revenue (Billion VND)")
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.1f}B"))

ax2 = axes[1]
ax2.plot(monthly["ym"], monthly["orders"], color=COLORS[1], linewidth=2.5, marker="o", markersize=4)
ax2.set_ylabel("Total Orders")
ax2.set_xlabel("Month")
ax2.tick_params(axis="x", rotation=45)

for ax in axes:
    ax.grid(axis="y", linestyle="--", alpha=0.6)

plt.tight_layout()
plt.savefig(f"{FIG_DIR}/01_monthly_revenue.png", dpi=150, bbox_inches="tight")
plt.show()
print(f"[Revenue] 2024 total: {monthly[monthly.year==2024]['revenue_vnd'].sum()/1e9:.2f}B VND")
print(f"[Revenue] 2025 total: {monthly[monthly.year==2025]['revenue_vnd'].sum()/1e9:.2f}B VND")

# ── 2. Channel Revenue Mix ───────────────────────────────────
channel_mix = con.execute("""
    SELECT
        channel,
        COUNT(*)            AS orders,
        SUM(total_vnd)      AS revenue_vnd,
        ROUND(AVG(total_vnd), 0) AS avg_check
    FROM fact_orders
    GROUP BY 1
    ORDER BY revenue_vnd DESC
""").df()

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.suptitle("Channel Mix — Revenue & Order Share", fontsize=14, fontweight="bold")

wedge_props = dict(width=0.55, edgecolor="white", linewidth=2)
axes[0].pie(channel_mix["revenue_vnd"], labels=channel_mix["channel"],
            autopct="%1.1f%%", colors=COLORS, startangle=90, **wedge_props)
axes[0].set_title("Revenue Share")

axes[1].pie(channel_mix["orders"], labels=channel_mix["channel"],
            autopct="%1.1f%%", colors=COLORS, startangle=90, **wedge_props)
axes[1].set_title("Order Volume Share")

plt.tight_layout()
plt.savefig(f"{FIG_DIR}/02_channel_mix.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 3. Peak Hour Heatmap ─────────────────────────────────────
heat_data = con.execute("""
    SELECT
        day_of_week,
        order_hour,
        COUNT(*) AS orders
    FROM fact_orders
    GROUP BY 1,2
""").df()

DOW_ORDER = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
heat_pivot = (
    heat_data
    .assign(day_of_week=pd.Categorical(heat_data["day_of_week"], categories=DOW_ORDER, ordered=True))
    .pivot_table(index="day_of_week", columns="order_hour", values="orders", aggfunc="sum")
    .fillna(0)
)

fig, ax = plt.subplots(figsize=(16, 5))
sns.heatmap(heat_pivot, cmap="YlOrRd", linewidths=.3, ax=ax, fmt=".0f", annot=True, annot_kws={"size": 7})
ax.set_title("Order Volume Heatmap — Day of Week × Hour", fontsize=14, fontweight="bold")
ax.set_xlabel("Hour of Day")
ax.set_ylabel("")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/03_peak_hour_heatmap.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 4. YoY Same-Store Sales Growth ───────────────────────────
sssg = con.execute("""
    WITH q AS (
        SELECT
            o.restaurant_id,
            r.name,
            d.year,
            d.quarter,
            SUM(o.total_vnd) AS rev
        FROM fact_orders o
        JOIN fact_orders_dim_date d ON o.order_date = d.date
        JOIN dim_restaurant r ON o.restaurant_id = r.restaurant_id
        WHERE o.restaurant_id IN (
            -- stores open before 2024-01-01 (mature)
            SELECT restaurant_id FROM dim_restaurant
            WHERE opening_date < '2024-01-01'
        )
        GROUP BY 1,2,3,4
    )
    SELECT
        c.restaurant_id, c.name,
        c.year, c.quarter,
        c.rev AS curr_rev, p.rev AS prev_rev,
        ROUND(100.0*(c.rev - p.rev)/NULLIF(p.rev,0),1) AS sssg_pct
    FROM q c JOIN q p
      ON c.restaurant_id = p.restaurant_id
     AND c.year = p.year + 1
     AND c.quarter = p.quarter
    ORDER BY c.year, c.quarter, sssg_pct DESC
""").df()

# fallback if view not available — compute directly
if sssg.empty:
    sssg = con.execute("""
        WITH q AS (
            SELECT restaurant_id,
                   EXTRACT(year FROM order_date)::INT    AS year,
                   EXTRACT(quarter FROM order_date)::INT AS quarter,
                   SUM(total_vnd) AS rev
            FROM fact_orders
            WHERE restaurant_id IN (
                SELECT restaurant_id FROM dim_restaurant
                WHERE opening_date < '2024-01-01'
            )
            GROUP BY 1,2,3
        )
        SELECT c.restaurant_id, c.year, c.quarter,
               c.rev AS curr_rev, p.rev AS prev_rev,
               ROUND(100.0*(c.rev - p.rev)/NULLIF(p.rev,0),1) AS sssg_pct
        FROM q c JOIN q p
          ON c.restaurant_id = p.restaurant_id
         AND c.year = p.year + 1
         AND c.quarter = p.quarter
        ORDER BY c.year, c.quarter, sssg_pct DESC
    """).df()

if not sssg.empty:
    avg_sssg = sssg.groupby(["year","quarter"])["sssg_pct"].mean().reset_index()
    avg_sssg["period"] = avg_sssg["year"].astype(str) + "-Q" + avg_sssg["quarter"].astype(str)

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(avg_sssg["period"], avg_sssg["sssg_pct"],
                  color=[COLORS[2] if v >= 0 else "#e74c3c" for v in avg_sssg["sssg_pct"]])
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Same-Store Sales Growth % (YoY, Quarterly Avg)", fontsize=13, fontweight="bold")
    ax.set_ylabel("SSSG %")
    for bar, val in zip(bars, avg_sssg["sssg_pct"]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{val:.1f}%", ha="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/04_sssg.png", dpi=150, bbox_inches="tight")
    plt.show()

con.close()
print("\n✓ Notebook 1 complete — figures saved to data/processed/figures/")
