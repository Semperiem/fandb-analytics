"""
UrbanBite F&B Analytics
Notebook 5: Demand Forecasting — Prophet + Material Planning
=============================================================
Forecasts next 30 days of order volume and generates an
ingredient order recommendation for procurement.
"""

import duckdb, pandas as pd, numpy as np
import matplotlib.pyplot as plt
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
print(" UrbanBite  |  Demand Forecasting")
print("=" * 60)

# ── Pull daily order data ────────────────────────────────────
daily = con.execute("""
    SELECT
        order_date   AS ds,
        COUNT(*)     AS y,
        SUM(total_vnd) AS revenue_vnd
    FROM fact_orders
    GROUP BY 1
    ORDER BY 1
""").df()
daily["ds"] = pd.to_datetime(daily["ds"])

print(f"Training on {len(daily)} days of data ({daily.ds.min().date()} → {daily.ds.max().date()})")

# ── Prophet Forecast ─────────────────────────────────────────
try:
    from prophet import Prophet

    # Vietnamese holidays
    vn_holidays = pd.DataFrame({
        "holiday": ["Tet"] * 6 + ["National Day"] * 2 + ["Labour Day"] * 2 + ["Reunification"] * 2,
        "ds": pd.to_datetime([
            "2024-02-08","2024-02-09","2024-02-10","2024-02-11","2024-02-12","2024-02-13",
            "2024-09-02","2025-09-02",
            "2024-05-01","2025-05-01",
            "2024-04-30","2025-04-30",
        ]),
        "lower_window": 0,
        "upper_window": 1,
    })

    model = Prophet(
        holidays=vn_holidays,
        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False,
        changepoint_prior_scale=0.05,
    )
    model.fit(daily[["ds","y"]])

    future   = model.make_future_dataframe(periods=30)
    forecast = model.predict(future)

    fig = model.plot(forecast, figsize=(14, 6))
    plt.title("Daily Order Volume Forecast — Next 30 Days (Prophet)", fontsize=13, fontweight="bold")
    plt.xlabel("Date"); plt.ylabel("Orders")
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/15_demand_forecast.png", dpi=150, bbox_inches="tight")
    plt.show()

    fig2 = model.plot_components(forecast, figsize=(14, 10))
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/16_forecast_components.png", dpi=150, bbox_inches="tight")
    plt.show()

    next_30 = forecast[forecast["ds"] > daily["ds"].max()].head(30)
    print(f"\nForecast — next 30 days:")
    print(f"  Total predicted orders : {next_30['yhat'].sum():.0f}")
    print(f"  Avg daily orders       : {next_30['yhat'].mean():.0f}")
    print(f"  Peak day forecast      : {next_30.loc[next_30['yhat'].idxmax(), 'ds'].date()} ({next_30['yhat'].max():.0f} orders)")

except ImportError:
    print("Prophet not installed — using simple rolling average fallback")

    # Simple 7-day rolling average + linear trend as fallback
    daily["ma7"] = daily["y"].rolling(7).mean()
    last_28 = daily.tail(28)
    trend = np.polyfit(range(len(last_28)), last_28["y"], 1)
    future_days = pd.date_range(daily["ds"].max() + pd.Timedelta("1D"), periods=30, freq="D")
    forecast_vals = [trend[0] * (len(last_28) + i) + trend[1] for i in range(30)]

    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(daily["ds"].tail(60), daily["y"].tail(60), color=COLORS[0], label="Actual", linewidth=1.5)
    ax.plot(future_days, forecast_vals, color=COLORS[1], linestyle="--", label="Forecast (trend)", linewidth=2)
    ax.fill_between(future_days,
                    [v * 0.9 for v in forecast_vals],
                    [v * 1.1 for v in forecast_vals],
                    alpha=0.2, color=COLORS[1], label="±10% band")
    ax.set_title("Daily Order Forecast — Trend Extrapolation", fontsize=13, fontweight="bold")
    ax.set_xlabel("Date"); ax.set_ylabel("Orders")
    ax.legend()
    plt.tight_layout()
    plt.savefig(f"{FIG_DIR}/15_demand_forecast.png", dpi=150, bbox_inches="tight")
    plt.show()

# ── Material Order Recommendation ────────────────────────────
# Based on avg daily order volume → calculate weekly ingredient needs
avg_daily_orders = daily["y"].tail(28).mean()
weekly_orders    = avg_daily_orders * 7 * 1.10  # +10% safety stock

INGREDIENT_PER_ORDER = {
    "Beef Patty 120g (kg)":        0.024,
    "Chicken Breast (kg)":         0.018,
    "Chicken Wings (kg)":          0.012,
    "Pizza Dough Ball (units)":    0.15,
    "Burger Bun (units)":          0.48,
    "Mozzarella Cheese (kg)":      0.022,
    "Tomato Sauce (litre)":        0.030,
    "Potato for Fries (kg)":       0.095,
    "Cooking Oil (litre)":         0.040,
    "Packaging set (sets)":        1.0,
}
UNIT_COST = {
    "Beef Patty 120g (kg)":        180000,
    "Chicken Breast (kg)":         120000,
    "Chicken Wings (kg)":          110000,
    "Pizza Dough Ball (units)":    12000,
    "Burger Bun (units)":          4500,
    "Mozzarella Cheese (kg)":      210000,
    "Tomato Sauce (litre)":        28000,
    "Potato for Fries (kg)":       18000,
    "Cooking Oil (litre)":         38000,
    "Packaging set (sets)":        8000,
}

proc_rows = []
for ing, qty_per_order in INGREDIENT_PER_ORDER.items():
    weekly_qty = round(weekly_orders * qty_per_order, 1)
    weekly_cost = weekly_qty * UNIT_COST[ing]
    proc_rows.append({
        "Ingredient":           ing,
        "Weekly Qty (per store)": weekly_qty,
        "Unit Cost (VND)":      UNIT_COST[ing],
        "Weekly Cost (VND)":    round(weekly_cost, 0),
    })

proc_df = pd.DataFrame(proc_rows)
proc_df["Weekly Cost (M VND)"] = (proc_df["Weekly Cost (VND)"] / 1e6).round(2)

print(f"\nMaterial Order Recommendation (per store, 1 week, based on {avg_daily_orders:.0f} avg daily orders):")
print(proc_df[["Ingredient","Weekly Qty (per store)","Weekly Cost (M VND)"]].to_string(index=False))
print(f"\nTotal weekly ingredient cost per store: {proc_df['Weekly Cost (VND)'].sum()/1e6:.2f}M VND")
print(f"Across 15 stores: {proc_df['Weekly Cost (VND)'].sum() * 15 / 1e9:.2f}B VND")

con.close()
print("\n✓ Notebook 5 complete")
