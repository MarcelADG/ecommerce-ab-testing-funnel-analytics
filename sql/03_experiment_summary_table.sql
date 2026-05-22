-- Optional experiment summary table built in SQL.

DROP TABLE IF EXISTS experiment_summary_sql;

CREATE TABLE experiment_summary_sql AS
WITH rates AS (
    SELECT
        variant,
        COUNT(DISTINCT user_id) AS users,
        SUM(purchase_flag) AS conversions,
        1.0 * SUM(purchase_flag) / COUNT(DISTINCT user_id) AS conversion_rate,
        SUM(order_value) AS revenue,
        SUM(order_value) / COUNT(DISTINCT user_id) AS revenue_per_visitor,
        SUM(order_value) / NULLIF(SUM(is_revenue), 0) AS aov
    FROM ab_user_level
    GROUP BY variant
),
lift AS (
    SELECT
        t.conversion_rate - c.conversion_rate AS absolute_lift,
        (t.conversion_rate - c.conversion_rate) / c.conversion_rate AS relative_lift,
        (t.conversion_rate - c.conversion_rate) * t.users AS estimated_incremental_conversions,
        ((t.conversion_rate - c.conversion_rate) * t.users) * c.aov AS estimated_incremental_revenue
    FROM rates t
    CROSS JOIN rates c
    WHERE t.variant = 'treatment'
      AND c.variant = 'control'
)
SELECT
    r.variant,
    r.users,
    r.conversions,
    ROUND(r.conversion_rate, 6) AS conversion_rate,
    ROUND(r.revenue, 2) AS revenue,
    ROUND(r.revenue_per_visitor, 4) AS revenue_per_visitor,
    ROUND(r.aov, 2) AS aov,
    ROUND(l.absolute_lift, 6) AS absolute_lift,
    ROUND(l.relative_lift, 6) AS relative_lift,
    ROUND(l.estimated_incremental_conversions, 2) AS estimated_incremental_conversions,
    ROUND(l.estimated_incremental_revenue, 2) AS estimated_incremental_revenue
FROM rates r
CROSS JOIN lift l
ORDER BY r.variant;

SELECT * FROM experiment_summary_sql;
