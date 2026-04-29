"""
UrbanBite F&B Analytics
Notebook 3: Customer RFM Segmentation & Cohort Retention
=========================================================
"""

import duckdb, pandas as pd, numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import seaborn as sns
import os, warnings

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", font_scale=1.1)
COLORS = sns.color_palette("Set2")

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "urbanbite.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)
FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

print("=" * 60)
print(" UrbanBite  |  Customer RFM & Retention Analysis")
print("=" * 60)

# ── Pull RFM data ────────────────────────────────────────────
rfm = con.execute("""
    WITH cs AS (
        SELECT
            customer_id,
            COUNT(DISTINCT order_id)                                           AS frequency,
            SUM(total_vnd)                                                     AS monetary,
            ROUND(AVG(total_vnd), 0)                                           AS avg_order_value,
            DATE_DIFF('day', MAX(order_date), CURRENT_DATE)                   AS recency_days,
            MIN(order_date)                                                     AS first_order
        FROM fact_orders
        WHERE customer_id IS NOT NULL
        GROUP BY 1
    ),
    scored AS (
        SELECT *,
            NTILE(5) OVER (ORDER BY recency_days  DESC) AS r,
            NTILE(5) OVER (ORDER BY frequency      ASC) AS f,
            NTILE(5) OVER (ORDER BY monetary        ASC) AS m
        FROM cs
    )
    SELECT *,
        CASE
            WHEN r=5 AND f=5 AND m>=4          THEN 'Champion'
            WHEN r>=4 AND f>=4                  THEN 'Loyal'
            WHEN r>=4 AND f BETWEEN 2 AND 3     THEN 'Potential Loyalist'
            WHEN r>=4 AND f=1                   THEN 'New Customer'
            WHEN r=3 AND f>=3                   THEN 'At Risk'
            WHEN r=3 AND f<=2                   THEN 'Needs Attention'
            WHEN r<=2 AND f>=4                  THEN 'Cannot Lose Them'
            WHEN r=2 AND f BETWEEN 2 AND 3      THEN 'Hibernating'
            ELSE                                     'Lost'
        END AS segment
    FROM scored
""").df()

print(f"\nTotal identified customers: {len(rfm):,}")

# ── 1. Segment distribution treemap (using bar chart proxy) ──
seg_summary = rfm.groupby("segment").agg(
    count=("customer_id","count"),
    avg_revenue=("monetary","mean"),
    total_revenue=("monetary","sum"),
    avg_recency=("recency_days","mean"),
    avg_frequency=("frequency","mean"),
).reset_index().sort_values("total_revenue", ascending=False)

seg_summary["revenue_pct"] = (seg_summary["total_revenue"] / seg_summary["total_revenue"].sum() * 100).round(1)
seg_summary["customer_pct"] = (seg_summary["count"] / seg_summary["count"].sum() * 100).round(1)

# Bubble chart: x=avg_frequency, y=avg_revenue, size=count, color=segment
fig, ax = plt.subplots(figsize=(12, 7))
palette = sns.color_palette("tab10", len(seg_summary))
for i, (_, row) in enumerate(seg_summary.iterrows()):
    ax.scatter(row["avg_frequency"], row["avg_revenue"]/1000,
               s=row["count"] * 0.5, alpha=0.7, color=palette[i], label=row["segment"],
               edgecolors="white", linewidth=1)
    ax.annotate(row["segment"],
                xy=(row["avg_frequency"], row["avg_revenue"]/1000),
                xytext=(5, 5), textcoords="offset points", fontsize=8)

ax.set_xlabel("Avg Purchase Frequency (orders)")
ax.set_ylabel("Avg Monetary Value (000 VND)")
ax.set_title("RFM Segments — Frequency vs Monetary Value\n(bubble size = customer count)", fontsize=13, fontweight="bold")
ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=8)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/08_rfm_segments.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 2. Revenue concentration (Pareto) ───────────────────────
rfm_sorted = rfm.sort_values("monetary", ascending=False).copy()
rfm_sorted["cumulative_revenue"] = rfm_sorted["monetary"].cumsum()
rfm_sorted["cumulative_revenue_pct"] = rfm_sorted["cumulative_revenue"] / rfm_sorted["monetary"].sum() * 100
rfm_sorted["customer_pct"] = np.arange(1, len(rfm_sorted)+1) / len(rfm_sorted) * 100

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(rfm_sorted["customer_pct"], rfm_sorted["cumulative_revenue_pct"], color=COLORS[0], linewidth=2.5)
ax.axhline(80, color="red", linestyle="--", alpha=0.6, label="80% revenue threshold")
ax.fill_between(rfm_sorted["customer_pct"], rfm_sorted["cumulative_revenue_pct"], alpha=0.15, color=COLORS[0])
ax.set_xlabel("Cumulative % of Customers (ranked by revenue)")
ax.set_ylabel("Cumulative % of Revenue")
ax.set_title("Revenue Concentration — Pareto Curve", fontsize=13, fontweight="bold")
ax.legend()
# Annotate the 80/20 point
idx_80 = (rfm_sorted["cumulative_revenue_pct"] - 80).abs().idxmin()
pct_at_80 = rfm_sorted.loc[idx_80, "customer_pct"]
ax.annotate(f"Top {pct_at_80:.0f}% customers\n= 80% revenue",
            xy=(pct_at_80, 80), xytext=(pct_at_80+8, 60),
            arrowprops=dict(arrowstyle="->", color="black"), fontsize=9)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/09_pareto_revenue.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 3. Cohort Retention Heatmap ──────────────────────────────
cohort_raw = con.execute("""
    WITH first_orders AS (
        SELECT customer_id,
               strftime(MIN(order_date), '%Y-%m') AS cohort_month
        FROM fact_orders WHERE customer_id IS NOT NULL
        GROUP BY 1
    ),
    order_months AS (
        SELECT DISTINCT customer_id,
               strftime(order_date, '%Y-%m') AS order_month
        FROM fact_orders WHERE customer_id IS NOT NULL
    ),
    joined AS (
        SELECT fo.cohort_month, om.order_month,
               COUNT(DISTINCT om.customer_id) AS retained
        FROM first_orders fo
        JOIN order_months om ON fo.customer_id = om.customer_id
        GROUP BY 1,2
    ),
    sizes AS (
        SELECT cohort_month, COUNT(*) AS cohort_size
        FROM first_orders GROUP BY 1
    )
    SELECT j.cohort_month, j.order_month,
           DATEDIFF('month',
               CAST(j.cohort_month || '-01' AS DATE),
               CAST(j.order_month  || '-01' AS DATE)) AS month_number,
           j.retained, s.cohort_size,
           ROUND(100.0 * j.retained / s.cohort_size, 1) AS retention_pct
    FROM joined j
    JOIN sizes s ON j.cohort_month = s.cohort_month
    WHERE DATEDIFF('month',
              CAST(j.cohort_month || '-01' AS DATE),
              CAST(j.order_month  || '-01' AS DATE)) BETWEEN 0 AND 11
    ORDER BY 1,3
""").df()

cohort_pivot = cohort_raw.pivot_table(
    index="cohort_month", columns="month_number", values="retention_pct"
).iloc[:16]   # show first 16 cohorts

fig, ax = plt.subplots(figsize=(14, 8))
mask = cohort_pivot.isna()
sns.heatmap(cohort_pivot, annot=True, fmt=".0f", cmap="YlGn",
            vmin=0, vmax=100, linewidths=.3, mask=mask, ax=ax,
            cbar_kws={"label": "Retention %"})
ax.set_title("Monthly Cohort Retention Heatmap (%)", fontsize=13, fontweight="bold")
ax.set_xlabel("Months Since First Order")
ax.set_ylabel("Cohort (First Order Month)")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/10_cohort_retention.png", dpi=150, bbox_inches="tight")
plt.show()

# Print key insight
m1_avg = cohort_raw[cohort_raw.month_number == 1]["retention_pct"].mean()
m3_avg = cohort_raw[cohort_raw.month_number == 3]["retention_pct"].mean()
print(f"\nKey Retention Metrics:")
print(f"  Month-1 retention (avg across cohorts): {m1_avg:.1f}%")
print(f"  Month-3 retention (avg across cohorts): {m3_avg:.1f}%")

# ── Segment action table ─────────────────────────────────────
ACTIONS = {
    "Champion":          "Reward & upsell. Referral & exclusive previews.",
    "Loyal":             "Loyalty points acceleration + tier upgrade nudges.",
    "Potential Loyalist":"Frequency campaigns with personalised offers.",
    "New Customer":      "Second-visit offer within 14 days of sign-up.",
    "At Risk":           "Win-back: 'We miss you' + time-limited discount.",
    "Needs Attention":   "Light re-engagement survey to understand drop-off.",
    "Cannot Lose Them":  "Priority re-engagement: VIP direct outreach.",
    "Hibernating":       "Bold reactivation offer — high discount threshold.",
    "Lost":              "Assess reactivation cost vs new customer acquisition.",
}
seg_summary["recommended_action"] = seg_summary["segment"].map(ACTIONS)
print("\nSegment Action Plan:")
print(seg_summary[["segment","count","customer_pct","revenue_pct","recommended_action"]].to_string(index=False))

con.close()
print("\n✓ Notebook 3 complete")
