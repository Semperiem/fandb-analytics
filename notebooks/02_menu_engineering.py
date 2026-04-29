"""
UrbanBite F&B Analytics
Notebook 2: Menu Engineering — BCG Matrix & Profitability
=========================================================
"""

import duckdb, pandas as pd, numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
import os, warnings

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", font_scale=1.1)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "urbanbite.duckdb")
con = duckdb.connect(DB_PATH, read_only=True)
FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

print("=" * 60)
print(" UrbanBite  |  Menu Engineering Analysis")
print("=" * 60)

# ── Pull item-level data ─────────────────────────────────────
item_data = con.execute("""
    SELECT
        oi.item_id,
        m.item_name,
        m.category,
        m.subcategory,
        m.price_vnd,
        m.cost_vnd,
        m.price_vnd - m.cost_vnd                        AS unit_margin_vnd,
        ROUND(100.0 * m.cost_vnd / m.price_vnd, 1)     AS food_cost_pct,
        SUM(oi.quantity)                                  AS units_sold,
        SUM(oi.line_revenue)                              AS revenue_vnd,
        SUM(oi.line_revenue - oi.line_cogs)              AS gross_margin_vnd,
        COUNT(DISTINCT oi.order_id)                       AS orders
    FROM fact_order_items oi
    JOIN dim_menu_item m ON oi.item_id = m.item_id
    GROUP BY 1,2,3,4,5,6,7,8
    HAVING SUM(oi.quantity) > 0
""").df()

# ── BCG Classification ───────────────────────────────────────
avg_qty    = item_data["units_sold"].mean()
avg_margin = item_data["unit_margin_vnd"].mean()

def classify(row):
    high_vol = row["units_sold"]    >= avg_qty
    high_mar = row["unit_margin_vnd"] >= avg_margin
    if high_vol and high_mar:   return "Star"
    if high_vol and not high_mar: return "Plowhorse"
    if not high_vol and high_mar: return "Puzzle"
    return "Dog"

item_data["bcg_class"] = item_data.apply(classify, axis=1)

BCG_COLORS = {
    "Star":      "#2ecc71",
    "Plowhorse": "#3498db",
    "Puzzle":    "#f39c12",
    "Dog":       "#e74c3c",
}

# ── 1. BCG Scatter Plot ──────────────────────────────────────
fig, ax = plt.subplots(figsize=(13, 8))

for cls, grp in item_data.groupby("bcg_class"):
    ax.scatter(
        grp["units_sold"], grp["unit_margin_vnd"] / 1000,
        label=cls, color=BCG_COLORS[cls],
        s=grp["gross_margin_vnd"] / grp["gross_margin_vnd"].max() * 800 + 40,
        alpha=0.75, edgecolors="white", linewidth=0.8
    )
    # label top items per quadrant
    top = grp.nlargest(2, "gross_margin_vnd")
    for _, row in top.iterrows():
        ax.annotate(row["item_name"][:22],
                    xy=(row["units_sold"], row["unit_margin_vnd"] / 1000),
                    xytext=(6, 3), textcoords="offset points", fontsize=7, alpha=0.85)

ax.axvline(avg_qty,            color="grey", linestyle="--", linewidth=1)
ax.axhline(avg_margin / 1000,  color="grey", linestyle="--", linewidth=1)

# Quadrant labels
xlim, ylim = ax.get_xlim(), ax.get_ylim()
kwargs = dict(fontsize=10, fontweight="bold", alpha=0.18)
ax.text(xlim[1]*0.75, ylim[1]*0.9, "STARS ★",      color=BCG_COLORS["Star"],      **kwargs)
ax.text(xlim[0]*1.01, ylim[1]*0.9, "PUZZLES ?",    color=BCG_COLORS["Puzzle"],    **kwargs)
ax.text(xlim[1]*0.75, ylim[0]*1.1, "PLOWHORSES ↔", color=BCG_COLORS["Plowhorse"],**kwargs)
ax.text(xlim[0]*1.01, ylim[0]*1.1, "DOGS ✗",       color=BCG_COLORS["Dog"],      **kwargs)

ax.set_xlabel("Units Sold (volume)")
ax.set_ylabel("Unit Contribution Margin (000 VND)")
ax.set_title("Menu Engineering — BCG Matrix\n(bubble size = total gross margin)", fontsize=13, fontweight="bold")
ax.legend(title="Quadrant", frameon=True)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/05_bcg_matrix.png", dpi=150, bbox_inches="tight")
plt.show()

# Print BCG summary
print("\nBCG Class Distribution:")
print(item_data.groupby("bcg_class").agg(
    items=("item_id","count"),
    total_revenue_M=("revenue_vnd", lambda x: round(x.sum()/1e6, 1)),
    total_margin_M=("gross_margin_vnd", lambda x: round(x.sum()/1e6, 1))
).to_string())

# ── 2. Category-level margin waterfall ───────────────────────
cat_summary = item_data.groupby("category").agg(
    revenue_vnd=("revenue_vnd","sum"),
    gross_margin_vnd=("gross_margin_vnd","sum"),
    units_sold=("units_sold","sum"),
).reset_index().sort_values("gross_margin_vnd", ascending=False)

cat_summary["gp_margin_pct"] = (cat_summary["gross_margin_vnd"] / cat_summary["revenue_vnd"] * 100).round(1)

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.suptitle("Category Revenue & Margin Analysis", fontsize=14, fontweight="bold")

palette = sns.color_palette("Set2", len(cat_summary))

axes[0].barh(cat_summary["category"], cat_summary["revenue_vnd"] / 1e6, color=palette)
axes[0].set_xlabel("Revenue (Million VND)")
axes[0].set_title("Revenue by Category")
for i, (v, r) in enumerate(zip(cat_summary["revenue_vnd"], cat_summary["category"])):
    axes[0].text(v / 1e6 + 0.5, i, f"{v/1e6:.0f}M", va="center", fontsize=8)

axes[1].barh(cat_summary["category"], cat_summary["gp_margin_pct"], color=palette)
axes[1].axvline(cat_summary["gp_margin_pct"].mean(), color="red", linestyle="--", label="Avg")
axes[1].set_xlabel("Gross Margin %")
axes[1].set_title("Margin % by Category")
axes[1].legend()

plt.tight_layout()
plt.savefig(f"{FIG_DIR}/06_category_margin.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 3. Food-cost % distribution ──────────────────────────────
fig, ax = plt.subplots(figsize=(10, 5))
ax.hist(item_data["food_cost_pct"], bins=20, color=sns.color_palette("Set2")[0], edgecolor="white")
ax.axvline(30, color="orange", linestyle="--", linewidth=1.5, label="30% target")
ax.axvline(35, color="red",    linestyle="--", linewidth=1.5, label="35% alert")
ax.set_xlabel("Food Cost %")
ax.set_ylabel("Number of SKUs")
ax.set_title("Food Cost % Distribution Across Menu", fontsize=13, fontweight="bold")
ax.legend()
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/07_food_cost_distribution.png", dpi=150, bbox_inches="tight")
plt.show()

# ── 4. Top 15 revenue generators ────────────────────────────
top15 = item_data.nlargest(15, "gross_margin_vnd")[["item_name","category","units_sold","gross_margin_vnd","food_cost_pct","bcg_class"]]
top15["gross_margin_M"] = (top15["gross_margin_vnd"] / 1e6).round(1)
print("\nTop 15 Gross Margin Contributors:")
print(top15[["item_name","category","units_sold","gross_margin_M","food_cost_pct","bcg_class"]].to_string(index=False))

con.close()
print("\n✓ Notebook 2 complete")
