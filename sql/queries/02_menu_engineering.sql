-- ============================================================
-- Menu Engineering — BCG Matrix (Popularity vs Profitability)
-- Stars / Plowhorses / Puzzles / Dogs + actionable recommendations
-- ============================================================

WITH item_sales AS (
    SELECT
        oi.item_id,
        SUM(oi.quantity)                        AS total_qty_sold,
        SUM(oi.line_revenue)                    AS total_revenue_vnd,
        SUM(oi.line_cogs)                       AS total_cogs_vnd,
        SUM(oi.line_revenue - oi.line_cogs)     AS total_contribution_margin,
        COUNT(DISTINCT oi.order_id)             AS orders_containing_item
    FROM fact_order_items oi
    GROUP BY 1
),
item_metrics AS (
    SELECT
        s.item_id,
        m.item_name,
        m.category,
        m.subcategory,
        m.price_vnd,
        m.cost_vnd,
        m.price_vnd - m.cost_vnd                AS unit_margin_vnd,
        ROUND(100.0 * m.cost_vnd / m.price_vnd, 1) AS food_cost_pct,
        s.total_qty_sold,
        s.total_revenue_vnd,
        s.total_contribution_margin,
        ROUND(s.total_contribution_margin * 1.0
              / NULLIF(s.total_qty_sold, 0), 0) AS avg_margin_per_unit
    FROM item_sales s
    JOIN dim_menu_item m ON s.item_id = m.item_id
),
thresholds AS (
    SELECT
        AVG(total_qty_sold)              AS avg_qty,
        AVG(unit_margin_vnd)             AS avg_unit_margin
    FROM item_metrics
),
bcg_classified AS (
    SELECT
        im.*,
        t.avg_qty,
        t.avg_unit_margin,
        ROUND(100.0 * im.total_qty_sold / SUM(im.total_qty_sold) OVER (), 2) AS menu_mix_pct,
        CASE
            WHEN im.total_qty_sold  >= t.avg_qty
             AND im.unit_margin_vnd >= t.avg_unit_margin THEN 'Star'
            WHEN im.total_qty_sold  >= t.avg_qty
             AND im.unit_margin_vnd <  t.avg_unit_margin THEN 'Plowhorse'
            WHEN im.total_qty_sold  <  t.avg_qty
             AND im.unit_margin_vnd >= t.avg_unit_margin THEN 'Puzzle'
            ELSE                                               'Dog'
        END AS bcg_class
    FROM item_metrics im
    CROSS JOIN thresholds t
)
SELECT
    bcg_class,
    item_id,
    item_name,
    category,
    price_vnd,
    cost_vnd,
    unit_margin_vnd,
    food_cost_pct,
    total_qty_sold,
    menu_mix_pct,
    total_revenue_vnd,
    total_contribution_margin,
    CASE bcg_class
        WHEN 'Star'       THEN 'Protect & promote. Feature prominently on menu and marketing.'
        WHEN 'Plowhorse'  THEN 'High volume but low margin. Review cost or adjust price slightly.'
        WHEN 'Puzzle'     THEN 'High margin, under-ordered. Reposition, bundle, or increase visibility.'
        WHEN 'Dog'        THEN 'Low volume & margin. Consider removal or limited-time relaunch.'
    END AS recommendation
FROM bcg_classified
ORDER BY bcg_class, total_contribution_margin DESC;


-- ── Category-level contribution summary ──────────────────────
SELECT
    m.category,
    COUNT(DISTINCT oi.item_id)                          AS sku_count,
    SUM(oi.quantity)                                    AS units_sold,
    ROUND(100.0 * SUM(oi.quantity)
          / SUM(SUM(oi.quantity)) OVER (), 1)           AS volume_mix_pct,
    SUM(oi.line_revenue)                                AS revenue_vnd,
    ROUND(100.0 * SUM(oi.line_revenue)
          / SUM(SUM(oi.line_revenue)) OVER (), 1)       AS revenue_mix_pct,
    SUM(oi.line_revenue - oi.line_cogs)                 AS gross_margin_vnd,
    ROUND(100.0 * SUM(oi.line_revenue - oi.line_cogs)
          / NULLIF(SUM(oi.line_revenue), 0), 1)         AS gp_margin_pct,
    ROUND(AVG(m.price_vnd - m.cost_vnd), 0)            AS avg_unit_margin_vnd
FROM fact_order_items oi
JOIN dim_menu_item m ON oi.item_id = m.item_id
GROUP BY 1
ORDER BY revenue_vnd DESC;


-- ── Attach-rate: items frequently ordered together ────────────
-- (simplified — pairs per order)
WITH order_pairs AS (
    SELECT
        a.item_id  AS item_a,
        b.item_id  AS item_b,
        COUNT(*)   AS co_occurrence
    FROM fact_order_items a
    JOIN fact_order_items b
      ON a.order_id = b.order_id
     AND a.item_id  < b.item_id   -- avoid duplicates
    GROUP BY 1,2
    HAVING COUNT(*) > 200
)
SELECT
    op.item_a,
    ma.item_name  AS item_a_name,
    op.item_b,
    mb.item_name  AS item_b_name,
    op.co_occurrence
FROM order_pairs op
JOIN dim_menu_item ma ON op.item_a = ma.item_id
JOIN dim_menu_item mb ON op.item_b = mb.item_id
ORDER BY co_occurrence DESC
LIMIT 20;
