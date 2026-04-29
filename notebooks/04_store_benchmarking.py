"""
UrbanBite F&B Analytics
Notebook 4: Store Benchmarking & Operational Scorecard
=======================================================
"""

import duckdb, pandas as pd, numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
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
print(" UrbanBite  |  Store Benchmarking Analysis")
print("=" * 60)

# ── Annual store performance ──────────────────────────────────
store_perf = con.execute("""
    SELECT
        o.restaurant_id,
        r.name,
        r.city,
        r.region,
        r.seating_capacity,
        r.area_manager,
        EXTRACT(year FROM o.order_date)::INT   AS year,
        COUNT(DISTINCT o.order_id)              AS orders,
        SUM(o.total_vnd)                        AS revenue_vnd,
        ROUND(AVG(o.total_vnd), 0)              AS avg_check_vnd,
        ROUND(AVG(o.n_items), 2)                AS avg_items,
        COUNT(*) FILTER (WHERE o.channel = 'Walk-in') AS walkin_orders,
        COUNT(*) FILTER (WHERE o.order_type = 'Delivery') AS delivery_orders
    FROM fact_orders o
    JOIN dim_restaurant r ON o.restaurant_id = r.restaurant_id
    GROUP BY 1,2,3,4,5,6,7
    ORDER BY year, revenue_vnd DESC
""").df()

store_perf["delivery_mix_pct"] = (store_perf["delivery_orders"] / store_perf["orders"] * 100).round(1)
store_perf["revenue_per_seat_m"] = (store_perf["revenue_vnd"] / store_perf["seating_capacity"] / 1e6).round(2)

y2025 = store_perf[store_perf.year == 2025].copy()
y2024 = store_perf[store_perf.year == 2024].copy()

# ── 1. Revenue League Table ──────────────────────────────────
fig, ax = plt.subplots(figsize=(12, 7))
bars = ax.barh(y2025.sort_values("revenue_vnd")["name"],
               y2025.sort_values("revenue_vnd")["revenue_vnd"] / 1e9,
               color=sns.color_palette("RdYlGn", len(y2025)))
ax.set_xlabel("Annual Revenue (Billion VND)")
ax.set_title("2025 Store Revenue League Table", fontsize=13, fontweight="bold")
for bar in bars:
    ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height()/2,
            f"{bar.get_width():.1f}B", va="center", fontsize=8)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/11_store_revenue_rank.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 2. Revenue per Seat — efficiency metric ───────────────────
fig, ax = plt.subplots(figsize=(12, 6))
colors_rps = [COLORS[0] if r == "South" else COLORS[1] if r == "North" else COLORS[2]
              for r in y2025.sort_values("revenue_per_seat_m")["region"]]
ax.barh(y2025.sort_values("revenue_per_seat_m")["name"],
        y2025.sort_values("revenue_per_seat_m")["revenue_per_seat_m"],
        color=colors_rps)
ax.set_xlabel("Annual Revenue per Seat (Million VND)")
ax.set_title("2025 Revenue Efficiency — Revenue per Seat\n(normalises for store size)", fontsize=13, fontweight="bold")
from matplotlib.patches import Patch
legend_handles = [Patch(color=COLORS[0], label="South"), Patch(color=COLORS[1], label="North"), Patch(color=COLORS[2], label="Central")]
ax.legend(handles=legend_handles)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/12_revenue_per_seat.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 3. Avg Check Size vs Delivery Mix — positioning ──────────
fig, ax = plt.subplots(figsize=(11, 7))
region_colors = {"South": COLORS[0], "North": COLORS[1], "Central": COLORS[2]}
for reg, grp in y2025.groupby("region"):
    ax.scatter(grp["delivery_mix_pct"], grp["avg_check_vnd"] / 1000,
               label=reg, color=region_colors.get(reg, "grey"),
               s=grp["seating_capacity"] * 3, alpha=0.75, edgecolors="white", linewidth=1)
    for _, row in grp.iterrows():
        ax.annotate(row["name"].replace("UrbanBite ", ""),
                    xy=(row["delivery_mix_pct"], row["avg_check_vnd"]/1000),
                    xytext=(4, 4), textcoords="offset points", fontsize=7, alpha=0.85)

ax.set_xlabel("Delivery Order Mix (%)")
ax.set_ylabel("Average Check Size (000 VND)")
ax.set_title("Store Positioning — Avg Check vs Delivery Mix\n(bubble size = seating capacity)", fontsize=13, fontweight="bold")
ax.legend(title="Region")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/13_store_positioning.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 4. YoY Growth by Store ───────────────────────────────────
merged = y2025.merge(y2024[["restaurant_id","revenue_vnd"]], on="restaurant_id", suffixes=("_25","_24"))
merged["yoy_pct"] = ((merged["revenue_vnd_25"] - merged["revenue_vnd_24"]) / merged["revenue_vnd_24"] * 100).round(1)
merged = merged.sort_values("yoy_pct")

fig, ax = plt.subplots(figsize=(11, 6))
bar_colors = [COLORS[2] if v >= 0 else "#e74c3c" for v in merged["yoy_pct"]]
bars = ax.barh(merged["name"].str.replace("UrbanBite ", ""), merged["yoy_pct"], color=bar_colors)
ax.axvline(0, color="black", linewidth=0.8)
ax.set_xlabel("YoY Revenue Growth (%)")
ax.set_title("2025 vs 2024 — Revenue Growth by Store", fontsize=13, fontweight="bold")
for bar, val in zip(bars, merged["yoy_pct"]):
    ax.text(bar.get_width() + (0.3 if val >= 0 else -0.3), bar.get_y() + bar.get_height()/2,
            f"{val:+.1f}%", va="center", ha="left" if val >= 0 else "right", fontsize=8)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/14_yoy_growth_by_store.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 5. Area Manager scorecard ────────────────────────────────
am_scorecard = y2025.groupby("area_manager").agg(
    stores=("restaurant_id","count"),
    total_revenue_B=("revenue_vnd", lambda x: round(x.sum()/1e9, 2)),
    avg_check=("avg_check_vnd","mean"),
    avg_delivery_mix=("delivery_mix_pct","mean"),
).reset_index().sort_values("total_revenue_B", ascending=False)

print("\nArea Manager Scorecard (2025):")
print(am_scorecard.to_string(index=False))

con.close()
print("\n✓ Notebook 4 complete")
