-- ============================================================
-- Inventory & Waste Analysis
-- Theoretical vs Actual usage, variance tracking, waste cost
-- ============================================================

-- ── 1. Monthly waste by restaurant ───────────────────────────
SELECT
    DATE_TRUNC('month', CAST(i.date AS DATE))   AS month,
    i.restaurant_id,
    r.name                                       AS restaurant_name,
    SUM(i.waste_cost_vnd)                        AS waste_cost_vnd,
    SUM(i.actual_usage * i.unit_cost_vnd)        AS total_cogs_vnd,
    ROUND(100.0 * SUM(i.waste_cost_vnd)
          / NULLIF(SUM(i.actual_usage * i.unit_cost_vnd), 0), 2) AS waste_pct,
    ROUND(SUM(i.waste_qty), 2)                   AS total_waste_units
FROM fact_inventory_daily i
JOIN dim_restaurant r ON i.restaurant_id = r.restaurant_id
GROUP BY 1,2,3
ORDER BY 1, waste_cost_vnd DESC;


-- ── 2. Top waste contributors by ingredient ───────────────────
SELECT
    ingredient_id,
    ingredient_name,
    category,
    unit,
    ROUND(SUM(waste_qty), 2)                     AS total_waste_qty,
    SUM(waste_cost_vnd)                          AS total_waste_cost_vnd,
    ROUND(100.0 * SUM(waste_cost_vnd)
          / SUM(SUM(waste_cost_vnd)) OVER (), 2) AS pct_of_total_waste,
    ROUND(100.0 * SUM(waste_qty)
          / NULLIF(SUM(actual_usage), 0), 2)     AS waste_rate_pct
FROM fact_inventory_daily
GROUP BY 1,2,3,4
ORDER BY total_waste_cost_vnd DESC
LIMIT 15;


-- ── 3. Theoretical vs Actual usage variance ───────────────────
-- Values > 0 indicate over-usage (possible theft, mismeasurement, or waste)
SELECT
    i.restaurant_id,
    r.name,
    i.ingredient_name,
    i.category,
    ROUND(SUM(i.theoretical_usage), 2)  AS theoretical_qty,
    ROUND(SUM(i.actual_usage), 2)       AS actual_qty,
    ROUND(SUM(i.actual_usage - i.theoretical_usage), 2) AS variance_qty,
    ROUND(100.0 * SUM(i.actual_usage - i.theoretical_usage)
          / NULLIF(SUM(i.theoretical_usage), 0), 2)     AS variance_pct,
    SUM((i.actual_usage - i.theoretical_usage) * i.unit_cost_vnd) AS variance_cost_vnd
FROM fact_inventory_daily i
JOIN dim_restaurant r ON i.restaurant_id = r.restaurant_id
GROUP BY 1,2,3,4
HAVING ABS(ROUND(100.0 * SUM(i.actual_usage - i.theoretical_usage)
           / NULLIF(SUM(i.theoretical_usage), 0), 2)) > 5  -- >5% variance flag
ORDER BY ABS(variance_cost_vnd) DESC;


-- ── 4. Stockout risk — low closing stock days ─────────────────
SELECT
    restaurant_id,
    ingredient_name,
    COUNT(*) FILTER (WHERE closing_stock < par_level * 0.15) AS near_stockout_days,
    COUNT(*)                                                  AS total_days,
    ROUND(100.0 * COUNT(*) FILTER (WHERE closing_stock < par_level * 0.15)
          / COUNT(*), 1)                                      AS stockout_risk_pct
FROM fact_inventory_daily
GROUP BY 1,2
HAVING COUNT(*) FILTER (WHERE closing_stock < par_level * 0.15) > 0
ORDER BY near_stockout_days DESC
LIMIT 20;
