-- ============================================================
-- Store Benchmarking & Operational KPI Scorecard
-- ============================================================

WITH store_monthly AS (
    SELECT
        o.restaurant_id,
        d.year,
        d.month,
        COUNT(DISTINCT o.order_id)          AS orders,
        COUNT(DISTINCT o.customer_id)       AS unique_customers,
        SUM(o.total_vnd)                    AS revenue_vnd,
        SUM(o.subtotal_vnd * o.discount_pct / 100) AS discount_vnd,
        ROUND(AVG(o.total_vnd), 0)          AS avg_check_vnd,
        ROUND(AVG(o.n_items), 2)            AS avg_items_per_order,
        SUM(o.delivery_fee_vnd)             AS delivery_fees_vnd
    FROM fact_orders o
    JOIN dim_date d ON o.order_date = d.date
    GROUP BY 1,2,3
),
store_annual AS (
    SELECT
        restaurant_id,
        year,
        SUM(orders)                         AS annual_orders,
        SUM(unique_customers)               AS annual_customers,
        SUM(revenue_vnd)                    AS annual_revenue_vnd,
        SUM(discount_vnd)                   AS annual_discount_vnd,
        ROUND(AVG(avg_check_vnd), 0)        AS avg_check_vnd,
        ROUND(AVG(avg_items_per_order), 2)  AS avg_items_per_order,
        ROUND(100.0 * SUM(discount_vnd)
              / NULLIF(SUM(revenue_vnd), 0), 2) AS discount_rate_pct
    FROM store_monthly
    GROUP BY 1,2
),
inventory_waste AS (
    SELECT
        restaurant_id,
        EXTRACT(YEAR FROM CAST(date AS DATE)) AS year,
        SUM(waste_cost_vnd)                   AS total_waste_cost_vnd,
        SUM(actual_usage * unit_cost_vnd)     AS total_cogs_approx_vnd
    FROM fact_inventory_daily
    GROUP BY 1,2
),
ranked AS (
    SELECT
        sa.*,
        r.name,
        r.city,
        r.format,
        r.seating_capacity,
        r.area_manager,
        iw.total_waste_cost_vnd,
        iw.total_cogs_approx_vnd,
        ROUND(100.0 * iw.total_waste_cost_vnd
              / NULLIF(iw.total_cogs_approx_vnd, 0), 2) AS waste_pct,
        ROUND(sa.annual_revenue_vnd
              / NULLIF(r.seating_capacity, 0) / 1e6, 2) AS revenue_per_seat_m_vnd,
        -- peer-group ranking
        RANK() OVER (PARTITION BY sa.year ORDER BY sa.annual_revenue_vnd DESC)      AS revenue_rank,
        RANK() OVER (PARTITION BY sa.year ORDER BY sa.avg_check_vnd DESC)           AS check_size_rank,
        RANK() OVER (PARTITION BY sa.year ORDER BY iw.total_waste_cost_vnd ASC)     AS waste_rank
    FROM store_annual sa
    JOIN dim_restaurant r ON sa.restaurant_id = r.restaurant_id
    LEFT JOIN inventory_waste iw
      ON sa.restaurant_id = iw.restaurant_id AND sa.year = iw.year
)
SELECT
    year,
    revenue_rank,
    restaurant_id,
    name,
    city,
    format,
    seating_capacity,
    area_manager,
    annual_orders,
    annual_revenue_vnd,
    avg_check_vnd,
    avg_items_per_order,
    discount_rate_pct,
    waste_pct,
    revenue_per_seat_m_vnd,
    check_size_rank,
    waste_rank
FROM ranked
ORDER BY year, revenue_rank;


-- ── Week-over-Week Trend Alert (last 8 weeks) ────────────────
WITH weekly AS (
    SELECT
        restaurant_id,
        DATE_TRUNC('week', order_date)     AS week_start,
        COUNT(DISTINCT order_id)            AS orders,
        SUM(total_vnd)                      AS revenue_vnd
    FROM fact_orders
    WHERE order_date >= CURRENT_DATE - INTERVAL '56 days'
    GROUP BY 1,2
),
wow AS (
    SELECT
        *,
        LAG(revenue_vnd) OVER (PARTITION BY restaurant_id ORDER BY week_start) AS prev_week_revenue,
        ROUND(100.0 * (revenue_vnd - LAG(revenue_vnd) OVER (
                           PARTITION BY restaurant_id ORDER BY week_start))
              / NULLIF(LAG(revenue_vnd) OVER (
                           PARTITION BY restaurant_id ORDER BY week_start), 0), 1) AS wow_pct
    FROM weekly
)
SELECT
    w.*,
    r.name,
    CASE
        WHEN wow_pct <= -15 THEN 'RED — significant decline'
        WHEN wow_pct BETWEEN -15 AND -5 THEN 'AMBER — moderate decline'
        WHEN wow_pct BETWEEN -5  AND  5 THEN 'GREEN — stable'
        ELSE                                  'BLUE — growth'
    END AS traffic_light
FROM wow w
JOIN dim_restaurant r ON w.restaurant_id = r.restaurant_id
ORDER BY week_start DESC, wow_pct ASC;
