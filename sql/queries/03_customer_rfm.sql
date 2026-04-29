-- ============================================================
-- Customer RFM Segmentation
-- Recency · Frequency · Monetary — scored 1-5, then segmented
-- ============================================================

WITH customer_summary AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id)                        AS frequency,
        SUM(total_vnd)                                  AS monetary_vnd,
        ROUND(AVG(total_vnd), 0)                        AS avg_order_value,
        MAX(order_date)                                 AS last_order_date,
        MIN(order_date)                                 AS first_order_date,
        DATEDIFF('day', MAX(order_date), CURRENT_DATE)  AS recency_days,
        DATEDIFF('day', MIN(order_date), MAX(order_date)) AS customer_tenure_days,
        COUNT(DISTINCT restaurant_id)                   AS restaurants_visited,
        COUNT(DISTINCT channel)                         AS channels_used
    FROM fact_orders
    WHERE customer_id IS NOT NULL
    GROUP BY 1
),
rfm_scored AS (
    SELECT
        *,
        NTILE(5) OVER (ORDER BY recency_days DESC)      AS r_score,  -- lower days = higher score
        NTILE(5) OVER (ORDER BY frequency ASC)           AS f_score,
        NTILE(5) OVER (ORDER BY monetary_vnd ASC)        AS m_score
    FROM customer_summary
),
rfm_combined AS (
    SELECT
        *,
        CONCAT(r_score, f_score, m_score)               AS rfm_cell,
        ROUND((r_score + f_score + m_score) / 3.0, 2)  AS rfm_avg_score,
        CASE
            WHEN r_score >= 5 AND f_score >= 5 AND m_score >= 5 THEN 'Champion'
            WHEN r_score >= 4 AND f_score >= 4                  THEN 'Loyal Customer'
            WHEN r_score >= 4 AND f_score BETWEEN 2 AND 3       THEN 'Potential Loyalist'
            WHEN r_score BETWEEN 3 AND 4 AND f_score <= 2       THEN 'New Customer'
            WHEN r_score BETWEEN 2 AND 3 AND f_score BETWEEN 3 AND 4 THEN 'At Risk'
            WHEN r_score BETWEEN 2 AND 3 AND f_score <= 2       THEN 'Needs Attention'
            WHEN r_score = 1 AND f_score BETWEEN 3 AND 5        THEN 'Cannot Lose Them'
            WHEN r_score = 1 AND f_score BETWEEN 2 AND 3        THEN 'Hibernating'
            ELSE                                                      'Lost'
        END AS segment
    FROM rfm_scored
)
SELECT * FROM rfm_combined
ORDER BY monetary_vnd DESC;


-- ── Segment summary for marketing planning ───────────────────
SELECT
    segment,
    COUNT(*)                                    AS customer_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_customers,
    ROUND(AVG(recency_days), 0)                 AS avg_recency_days,
    ROUND(AVG(frequency), 1)                    AS avg_frequency,
    ROUND(AVG(monetary_vnd) / 1000, 0) * 1000  AS avg_ltv_vnd,
    SUM(monetary_vnd)                           AS total_segment_revenue_vnd,
    ROUND(100.0 * SUM(monetary_vnd)
          / SUM(SUM(monetary_vnd)) OVER (), 1)  AS revenue_pct,
    CASE segment
        WHEN 'Champion'         THEN 'Reward & upsell. Referral program, exclusive previews.'
        WHEN 'Loyal Customer'   THEN 'Loyalty points acceleration. Tier upgrade incentives.'
        WHEN 'Potential Loyalist' THEN 'Frequency campaigns. Personalised offers to build habit.'
        WHEN 'New Customer'     THEN 'Onboarding offers. Second-visit incentive within 14 days.'
        WHEN 'At Risk'          THEN 'Win-back: "We miss you" + discount. Urgency messaging.'
        WHEN 'Needs Attention'  THEN 'Light re-engagement. Survey to understand drop-off.'
        WHEN 'Cannot Lose Them' THEN 'Priority re-engagement. Direct outreach, VIP offer.'
        WHEN 'Hibernating'      THEN 'Reactivation campaign. Bold incentive required.'
        ELSE                         'Assess cost of re-engagement vs acquisition of new.'
    END AS action
FROM rfm_combined
GROUP BY 1
ORDER BY total_segment_revenue_vnd DESC;


-- ── Cohort Retention (monthly) ───────────────────────────────
WITH first_orders AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(order_date)) AS cohort_month
    FROM fact_orders
    WHERE customer_id IS NOT NULL
    GROUP BY 1
),
order_months AS (
    SELECT DISTINCT
        o.customer_id,
        DATE_TRUNC('month', o.order_date) AS order_month
    FROM fact_orders o
    WHERE o.customer_id IS NOT NULL
),
cohort_data AS (
    SELECT
        fo.cohort_month,
        om.order_month,
        DATEDIFF('month', fo.cohort_month, om.order_month) AS month_number,
        COUNT(DISTINCT om.customer_id)                      AS retained_customers
    FROM first_orders fo
    JOIN order_months om ON fo.customer_id = om.customer_id
    GROUP BY 1,2,3
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM first_orders
    GROUP BY 1
)
SELECT
    cd.cohort_month,
    cs.cohort_size,
    cd.month_number,
    cd.retained_customers,
    ROUND(100.0 * cd.retained_customers / cs.cohort_size, 1) AS retention_rate_pct
FROM cohort_data cd
JOIN cohort_size cs ON cd.cohort_month = cs.cohort_month
WHERE cd.month_number BETWEEN 0 AND 11
ORDER BY cd.cohort_month, cd.month_number;
