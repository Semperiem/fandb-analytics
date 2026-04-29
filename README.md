# UrbanBite F&B Analytics

End-to-end operational analytics for a 15-outlet Quick-Service Restaurant chain across Ho Chi Minh City, Hanoi, and Da Nang. Built to demonstrate how large-scale F&B transactional data can be transformed into clear insights, actionable recommendations, and scalable data products that directly improve restaurant performance.

> Stack: **Python · DuckDB · dbt · SQL · Pandas · Matplotlib · Seaborn · Prophet**

---

## What This Covers

| Domain | What it answers |
|---|---|
| **Sales Performance** | Monthly revenue trends, YoY growth, same-store sales, channel mix, peak-hour heatmap |
| **Menu Engineering** | BCG matrix (Stars / Plowhorses / Puzzles / Dogs), category margin analysis, food cost % |
| **Customer Analytics** | RFM segmentation, cohort retention, Pareto revenue concentration, CRM action plan |
| **Store Benchmarking** | Revenue league table, RevPASH, WoW traffic-light alerts, area-manager scorecard |
| **Inventory & Waste** | Theoretical vs actual usage variance, waste cost by ingredient, stockout risk |
| **Demand Forecasting** | Prophet model with Vietnamese holidays, 30-day order forecast, material order plan |

---

## Repository Structure

```
fandb-analytics/
├── generate_data.py          # Synthetic data generator (~500K orders, 15 stores)
├── load_to_duckdb.py         # Loads CSVs → DuckDB for querying
├── requirements.txt
│
├── data/
│   ├── raw/                  # Generated CSVs (gitignored — run generate_data.py)
│   └── processed/figures/    # Saved chart outputs
│
├── sql/
│   ├── ddl/01_star_schema.sql          # Full Star Schema DDL
│   └── queries/
│       ├── 01_sales_performance.sql    # Revenue KPIs, SSSG, RevPASH
│       ├── 02_menu_engineering.sql     # BCG matrix, attach rates
│       ├── 03_customer_rfm.sql         # RFM scoring, cohort retention
│       ├── 04_store_benchmarking.sql   # Peer ranking, WoW alerts
│       └── 05_inventory_waste.sql      # Variance analysis, stockout risk
│
├── dbt_project/
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── staging/          # stg_orders, stg_menu_items, stg_customers, stg_restaurants
│   │   ├── intermediate/     # int_order_enriched (joined, enriched layer)
│   │   └── marts/            # mart_store_daily_kpi, mart_menu_performance, mart_customer_rfm
│   └── tests/                # Custom data quality tests
│
└── notebooks/
    ├── 01_sales_performance_analysis.py
    ├── 02_menu_engineering.py
    ├── 03_customer_rfm_segmentation.py
    ├── 04_store_benchmarking.py
    └── 05_demand_forecasting.py
```

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate synthetic data (~500K orders across 2 years)
python generate_data.py

# 3. Load into DuckDB
python load_to_duckdb.py

# 4. Run SQL analyses directly
duckdb data/urbanbite.duckdb < sql/queries/01_sales_performance.sql

# 5. Run notebooks (as scripts)
python notebooks/01_sales_performance_analysis.py

# 6. Run dbt models
cd dbt_project
cp profiles.yml.example ~/.dbt/profiles.yml   # edit path if needed
dbt run
dbt test
```

---

## Data Model

Star schema centred on `fact_orders` and `fact_order_items`:

```
dim_date ──┐
dim_restaurant ─┤
dim_customer ───┼── fact_orders ──── fact_order_items ── dim_menu_item
dim_staff ──────┘
                         └── fact_inventory_daily
```

**Scale:** ~500,000 orders · 15 restaurants · 70 menu items · 28,000 customers · 730 days

---

## Key Analytical Findings (Synthetic Data)

- **Top 20% of customers** generate **~75% of revenue** — Champions and Loyal segments are the growth engine
- **Combos category** leads on volume; **Premium Burgers** lead on unit margin — both are Stars in BCG
- **Saturday 18:00–20:00** is the highest-revenue slot across all stores — peak staffing alignment is critical
- **Delivery mix** ranges from 30% (flagship dine-in stores) to 75% (delivery-first suburban outlets)
- **Beef Patty** is the #1 waste contributor by cost — theoretical vs actual variance averaging 8–12%
- Stores open 24+ months show **avg SSSG of +11.4%** in 2025 vs 2024

---

## dbt Model Layers

| Layer | Models | Materialised as |
|---|---|---|
| `staging` | `stg_orders`, `stg_order_items`, `stg_menu_items`, `stg_customers`, `stg_restaurants` | View |
| `intermediate` | `int_order_enriched` | View |
| `marts` | `mart_store_daily_kpi`, `mart_menu_performance`, `mart_customer_rfm` | Table |

Data quality tests cover: uniqueness, not-null, positive margins, no future-dated orders, and food cost < selling price.

---

## Background

Built as a portfolio project demonstrating the kind of analytics work done at PizzaHut Vietnam (2022–2024): RFM segmentation that targeted first-class customers in live campaigns, supply-chain demand planning on BigQuery, and BI redesign that drove an 82% increase in internal BI users year-on-year.
