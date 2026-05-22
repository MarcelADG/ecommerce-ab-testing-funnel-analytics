-- Core A/B test metrics.

-- Total users by variant.
SELECT variant, COUNT(DISTINCT user_id) AS users
FROM ab_user_level
GROUP BY variant
ORDER BY variant;

-- Conversion rate by variant.
SELECT
    variant,
    COUNT(DISTINCT user_id) AS users,
    SUM(purchase_flag) AS conversions,
    ROUND(1.0 * SUM(purchase_flag) / COUNT(DISTINCT user_id), 6) AS conversion_rate
FROM ab_user_level
GROUP BY variant
ORDER BY variant;

-- Conversion lift.
WITH rates AS (
    SELECT
        variant,
        COUNT(DISTINCT user_id) AS users,
        SUM(purchase_flag) AS conversions,
        1.0 * SUM(purchase_flag) / COUNT(DISTINCT user_id) AS conversion_rate
    FROM ab_user_level
    GROUP BY variant
)
SELECT
    t.conversion_rate AS treatment_conversion_rate,
    c.conversion_rate AS control_conversion_rate,
    t.conversion_rate - c.conversion_rate AS absolute_lift,
    (t.conversion_rate - c.conversion_rate) / c.conversion_rate AS relative_lift
FROM rates t
CROSS JOIN rates c
WHERE t.variant = 'treatment'
  AND c.variant = 'control';

-- Revenue per visitor.
SELECT
    variant,
    COUNT(DISTINCT user_id) AS users,
    ROUND(SUM(revenue_per_user), 2) AS revenue,
    ROUND(SUM(revenue_per_user) / COUNT(DISTINCT user_id), 4) AS revenue_per_visitor
FROM ab_user_level
GROUP BY variant
ORDER BY variant;

-- Average order value.
SELECT
    variant,
    SUM(is_revenue) AS revenue_users,
    ROUND(SUM(order_value), 2) AS revenue,
    ROUND(SUM(order_value) / NULLIF(SUM(is_revenue), 0), 2) AS aov
FROM ab_user_level
GROUP BY variant
ORDER BY variant;

-- Revenue flag QA.
SELECT
    SUM(CASE WHEN order_value > 0 AND is_revenue <> 1 THEN 1 ELSE 0 END) AS positive_order_not_revenue,
    SUM(CASE WHEN order_value = 0 AND is_revenue <> 0 THEN 1 ELSE 0 END) AS zero_order_marked_revenue,
    SUM(CASE WHEN is_revenue = 1 THEN 1 ELSE 0 END) AS revenue_users
FROM ab_user_level;

-- Experiment summary table.
SELECT
    variant,
    users,
    conversions,
    conversion_rate,
    revenue,
    revenue_per_visitor,
    aov,
    absolute_lift,
    relative_lift,
    p_value,
    estimated_incremental_revenue
FROM experiment_summary
ORDER BY variant;
