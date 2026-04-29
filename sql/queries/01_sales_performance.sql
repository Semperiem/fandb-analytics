-- ============================================================
-- Sales Performance Analysis
-- Covers: monthly trends, YoY growth, same-store sales, channel mix
-- ============================================================

-- ── 1. Monthly Revenue & Order KPIs ─────────────────────────
WITH monthly AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        d.fiscal_period,
        COUNT(DISTINCT o.order_id)                          AS total_orders,
        COUNT(DISTINCT o.customer_id)                       AS unique_customers,
        SUM(o.total_vnd)                                    AS gross_revenue_vnd,
        SUM(o.subtotal_vnd * o.discount_pct / 100)         AS total_discount_vnd,
        SUM(o.delivery_fee_vnd)                             AS delivery_fees_vnd,
        SUM(o.tax_vnd)                                      AS tax_collected_vnd,
        ROUND(AVG(o.total_vnd), 0)                          AS avg_check_vnd,
        ROUND(AVG(o.n_items), 2)                            AS avg_items_per_order
    FROM fact_orders o
    JOIN dim_date d ON o.order_date = d.date
    GROUP BY 1,2,3,4
),
monthly_yoy AS (
    SELECT
        *,
        LAG(gross_revenue_vnd, 12) OVER (ORDER BY year, month) AS prev_year_revenue,
        LAG(total_orders, 12)      OVER (ORDER BY year, month) AS prev_year_orders
    FROM monthly
)
SELECT
    *,
    ROUND(100.0 * (gross_revenue_vnd - prev_year_revenue) / NULLIF(prev_year_revenue,0), 1) AS revenue_yoy_pct,
    ROUND(100.0 * (total_orders - prev_year_orders)       / NULLIF(prev_year_orders,0),  1) AS orders_yoy_pct
FROM monthly_yoy
ORDER BY year, month;


-- ── 2. Same-Store Sales Growth (SSSG) ────────────────────────
-- Only restaurants open for the full comparison period in both years
WITH restaurant_age AS (
    SELECT
        restaurant_id,
        opening_date,
        DATEDIFF('month', opening_date, CURRENT_DATE) AS months_open
    FROM dim_restaurant
),
mature_stores AS (
    SELECT restaurant_id
    FROM restaurant_age
    WHERE months_open >= 24   -- open at least 2 full years
),
quarterly_by_store AS (
    SELECT
        o.restaurant_id,
        d.year,
        d.quarter,
        SUM(o.total_vnd) AS revenue_vnd
    FROM fact_orders o
    JOIN dim_date d ON o.order_date = d.date
    WHERE o.restaurant_id IN (SELECT restaurant_id FROM mature_stores)
    GROUP BY 1,2,3
),
sssg AS (
    SELECT
        c.restaurant_id,
        r.name,
        c.year,
        c.quarter,
        c.revenue_vnd                          AS current_revenue,
        p.revenue_vnd                          AS prior_revenue,
        ROUND(100.0 * (c.revenue_vnd - p.revenue_vnd)
              / NULLIF(p.revenue_vnd, 0), 1)   AS sssg_pct
    FROM quarterly_by_store c
    JOIN quarterly_by_store p
      ON  c.restaurant_id = p.restaurant_id
      AND c.year          = p.year + 1
      AND c.quarter       = p.quarter
    JOIN dim_restaurant r ON c.restaurant_id = r.restaurant_id
)
SELECT * FROM sssg
ORDER BY year, quarter, sssg_pct DESC;


-- ── 3. Channel Mix & Revenue Contribution ────────────────────
SELECT
    channel,
    order_type,
    COUNT(*)                                        AS orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2) AS order_share_pct,
    SUM(total_vnd)                                  AS revenue_vnd,
    ROUND(100.0 * SUM(total_vnd) / SUM(SUM(total_vnd)) OVER(), 2) AS revenue_share_pct,
    ROUND(AVG(total_vnd), 0)                        AS avg_check_vnd,
    ROUND(AVG(n_items), 2)                          AS avg_items
FROM fact_orders
GROUP BY 1,2
ORDER BY revenue_vnd DESC;


-- ── 4. Peak Hour Heatmap (orders by hour × day-of-week) ──────
SELECT
    day_of_week,
    order_hour,
    COUNT(*)            AS orders,
    SUM(total_vnd)      AS revenue_vnd,
    ROUND(AVG(total_vnd), 0) AS avg_check_vnd
FROM fact_orders
GROUP BY 1,2
ORDER BY
    CASE day_of_week
        WHEN 'Monday'    THEN 1 WHEN 'Tuesday'  THEN 2
        WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4
        WHEN 'Friday'    THEN 5 WHEN 'Saturday' THEN 6
        WHEN 'Sunday'    THEN 7
    END,
    order_hour;


-- ── 5. Revenue per Available Seat Hour (RevPASH) ─────────────
-- Industry KPI: how hard each seat is working per hour
WITH hourly_rev AS (
    SELECT
        o.restaurant_id,
        d.date,
        o.order_hour,
        SUM(o.subtotal_vnd) AS hourly_revenue
    FROM fact_orders o
    JOIN dim_date d ON o.order_date = d.date
    WHERE o.order_type = 'Dine-in'
    GROUP BY 1,2,3
)
SELECT
    hr.restaurant_id,
    r.name,
    r.seating_capacity,
    ROUND(AVG(hr.hourly_revenue), 0)                                          AS avg_hourly_revenue,
    ROUND(AVG(hr.hourly_revenue) / NULLIF(r.seating_capacity, 0), 0)         AS avg_revpash_vnd,
    ROUND(AVG(hr.hourly_revenue) / NULLIF(r.seating_capacity, 0) / 23000, 2) AS avg_revpash_usd
FROM hourly_rev hr
JOIN dim_restaurant r ON hr.restaurant_id = r.restaurant_id
GROUP BY 1,2,3
ORDER BY avg_revpash_vnd DESC;
