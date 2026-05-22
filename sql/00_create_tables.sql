DROP TABLE IF EXISTS ab_user_level;
DROP TABLE IF EXISTS funnel_events;
DROP TABLE IF EXISTS experiment_summary;
DROP TABLE IF EXISTS segment_performance;

CREATE TABLE ab_user_level (
    experiment_id TEXT NOT NULL,
    user_id INTEGER PRIMARY KEY,
    variant TEXT NOT NULL CHECK (variant IN ('control', 'treatment')),
    test_group_raw TEXT NOT NULL,
    converted INTEGER NOT NULL CHECK (converted IN (0, 1)),
    purchase_flag INTEGER NOT NULL CHECK (purchase_flag IN (0, 1)),
    total_ads INTEGER NOT NULL,
    most_ads_day TEXT NOT NULL,
    most_ads_hour INTEGER NOT NULL,
    session_ts TEXT NOT NULL,
    device TEXT NOT NULL,
    channel TEXT NOT NULL,
    region TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    campaign TEXT NOT NULL,
    session_start_flag INTEGER NOT NULL,
    product_view_flag INTEGER NOT NULL,
    add_to_cart_flag INTEGER NOT NULL,
    checkout_start_flag INTEGER NOT NULL,
    order_value REAL NOT NULL,
    revenue_per_user REAL NOT NULL,
    aov REAL,
    is_revenue INTEGER NOT NULL CHECK (is_revenue IN (0, 1)),
    is_revenue_outlier INTEGER NOT NULL CHECK (is_revenue_outlier IN (0, 1)),
    augmentation_flag TEXT NOT NULL,
    CHECK ((order_value > 0 AND is_revenue = 1) OR (order_value = 0 AND is_revenue = 0))
);

CREATE TABLE funnel_events (
    experiment_id TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    variant TEXT NOT NULL CHECK (variant IN ('control', 'treatment')),
    stage TEXT NOT NULL,
    stage_order INTEGER NOT NULL,
    event_timestamp TEXT NOT NULL,
    reached_stage INTEGER NOT NULL CHECK (reached_stage IN (0, 1)),
    purchase_flag INTEGER NOT NULL CHECK (purchase_flag IN (0, 1)),
    stage_revenue REAL NOT NULL,
    device TEXT NOT NULL,
    channel TEXT NOT NULL,
    region TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    campaign TEXT NOT NULL,
    augmentation_flag TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES ab_user_level(user_id)
);

CREATE TABLE experiment_summary (
    experiment_id TEXT NOT NULL,
    variant TEXT NOT NULL CHECK (variant IN ('control', 'treatment')),
    users INTEGER NOT NULL,
    conversions INTEGER NOT NULL,
    conversion_rate REAL NOT NULL,
    revenue REAL NOT NULL,
    revenue_per_visitor REAL NOT NULL,
    aov REAL NOT NULL,
    control_conversion_rate REAL NOT NULL,
    treatment_conversion_rate REAL NOT NULL,
    absolute_lift REAL NOT NULL,
    relative_lift REAL NOT NULL,
    ci_low REAL NOT NULL,
    ci_high REAL NOT NULL,
    z_stat REAL NOT NULL,
    p_value REAL NOT NULL,
    srm_p_value REAL NOT NULL,
    srm_flag INTEGER NOT NULL,
    estimated_incremental_conversions REAL NOT NULL,
    estimated_incremental_revenue REAL NOT NULL,
    observed_revenue_delta_at_treatment_traffic REAL NOT NULL,
    analysis_note TEXT NOT NULL
);

CREATE TABLE segment_performance (
    experiment_id TEXT NOT NULL,
    segment_type TEXT NOT NULL,
    segment_value TEXT NOT NULL,
    variant TEXT NOT NULL CHECK (variant IN ('control', 'treatment')),
    users INTEGER NOT NULL,
    conversions INTEGER NOT NULL,
    conversion_rate REAL NOT NULL,
    revenue REAL NOT NULL,
    revenue_per_visitor REAL NOT NULL,
    aov REAL NOT NULL,
    absolute_lift_vs_control REAL,
    relative_lift_vs_control REAL
);

CREATE INDEX idx_ab_user_variant ON ab_user_level(variant);
CREATE INDEX idx_ab_user_revenue ON ab_user_level(is_revenue, order_value);
CREATE INDEX idx_funnel_variant_stage ON funnel_events(variant, stage_order);
CREATE INDEX idx_segment_type ON segment_performance(segment_type, segment_value);
