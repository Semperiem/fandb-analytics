"""
Load raw CSVs into DuckDB for SQL querying and dbt runs.
Run after generate_data.py:
    python load_to_duckdb.py
"""

import duckdb, os

RAW   = "data/raw"
DB    = "data/urbanbite.duckdb"

os.makedirs("data", exist_ok=True)

con = duckdb.connect(DB)

TABLES = {
    "dim_restaurant":   "restaurants.csv",
    "dim_menu_item":    "menu_items.csv",
    "dim_customer":     "customers.csv",
    "dim_staff":        "staff.csv",
    "dim_date":         "dim_date.csv",
    "fact_orders":      "orders.csv",
    "fact_order_items": "order_items.csv",
    "fact_inventory_daily": "inventory_daily.csv",
}

for table, filename in TABLES.items():
    path = f"{RAW}/{filename}"
    con.execute(f"DROP TABLE IF EXISTS {table}")
    con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv_auto('{path}', header=true)")
    count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"  ✓ {table:<30} {count:>10,} rows")

# Quick sanity checks
print("\nSanity checks:")
rev = con.execute("SELECT ROUND(SUM(total_vnd)/1e9, 2) FROM fact_orders").fetchone()[0]
print(f"  Total revenue:          {rev}B VND")
orders = con.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
print(f"  Total orders:           {orders:,}")
stores = con.execute("SELECT COUNT(*) FROM dim_restaurant").fetchone()[0]
print(f"  Restaurants:            {stores}")
items = con.execute("SELECT COUNT(*) FROM dim_menu_item").fetchone()[0]
print(f"  Menu items:             {items}")

con.close()
print(f"\n✓ DuckDB written to {DB}")
