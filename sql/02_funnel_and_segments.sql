-- Funnel diagnostics and segment performance.

-- Funnel dropoff by stage and variant.
WITH stage_counts AS (
    SELECT
        variant,
        stage,
        stage_order,
        COUNT(DISTINCT user_id) AS users_at_stage
    FROM funnel_events
    GROUP BY variant, stage, stage_order
),
funnel AS (
    SELECT
        variant,
        stage,
        stage_order,
        users_at_stage,
        FIRST_VALUE(users_at_stage) OVER (PARTITION BY variant ORDER BY stage_order) AS session_users,
        LAG(users_at_stage) OVER (PARTITION BY variant ORDER BY stage_order) AS previous_stage_users
    FROM stage_counts
)
SELECT
    variant,
    stage,
    stage_order,
    users_at_stage,
    ROUND(1.0 * users_at_stage / session_users, 6) AS share_of_sessions,
    ROUND(1.0 - 1.0 * users_at_stage / NULLIF(previous_stage_users, 0), 6) AS stage_dropoff_rate,
    ROUND(1.0 - 1.0 * users_at_stage / session_users, 6) AS cumulative_dropoff_rate
FROM funnel
ORDER BY variant, stage_order;

-- Segment-level conversion rates.
SELECT
    segment_type,
    segment_value,
    variant,
    users,
    conversions,
    conversion_rate,
    revenue_per_visitor,
    aov,
    absolute_lift_vs_control,
    relative_lift_vs_control
FROM segment_performance
ORDER BY segment_type, segment_value, variant;

-- Device, channel, and customer type performance.
SELECT
    'device' AS dimension,
    device AS value,
    variant,
    COUNT(DISTINCT user_id) AS users,
    SUM(purchase_flag) AS conversions,
    ROUND(1.0 * SUM(purchase_flag) / COUNT(DISTINCT user_id), 6) AS conversion_rate,
    ROUND(SUM(order_value) / COUNT(DISTINCT user_id), 4) AS revenue_per_visitor,
    ROUND(SUM(order_value) / NULLIF(SUM(is_revenue), 0), 2) AS aov
FROM ab_user_level
GROUP BY device, variant
UNION ALL
SELECT
    'channel' AS dimension,
    channel AS value,
    variant,
    COUNT(DISTINCT user_id) AS users,
    SUM(purchase_flag) AS conversions,
    ROUND(1.0 * SUM(purchase_flag) / COUNT(DISTINCT user_id), 6) AS conversion_rate,
    ROUND(SUM(order_value) / COUNT(DISTINCT user_id), 4) AS revenue_per_visitor,
    ROUND(SUM(order_value) / NULLIF(SUM(is_revenue), 0), 2) AS aov
FROM ab_user_level
GROUP BY channel, variant
UNION ALL
SELECT
    'customer_type' AS dimension,
    customer_type AS value,
    variant,
    COUNT(DISTINCT user_id) AS users,
    SUM(purchase_flag) AS conversions,
    ROUND(1.0 * SUM(purchase_flag) / COUNT(DISTINCT user_id), 6) AS conversion_rate,
    ROUND(SUM(order_value) / COUNT(DISTINCT user_id), 4) AS revenue_per_visitor,
    ROUND(SUM(order_value) / NULLIF(SUM(is_revenue), 0), 2) AS aov
FROM ab_user_level
GROUP BY customer_type, variant
ORDER BY dimension, value, variant;
