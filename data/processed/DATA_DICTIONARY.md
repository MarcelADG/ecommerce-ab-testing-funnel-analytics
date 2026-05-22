# Processed Data Dictionary

Produced by `scripts/prepare_ab_test_project.py`.

## Revenue Field Clarification

At the user-row grain, each row represents one user and at most one synthetic purchase.

- `order_value`: synthetic value of the user's purchase. It is `0` for non-purchasers.
- `revenue_per_user`: user-level revenue contribution. Because this table is one row per user, it is intentionally equal to `order_value` for every row.
- `aov`: user-row helper field for order value among purchasers only. It equals `order_value` when `is_revenue = 1` and is blank for non-purchasers. Aggregate AOV should be calculated as `SUM(order_value) / SUM(is_revenue)`.
- `is_revenue`: monetized-user flag. It is `1` when `order_value > 0` and `0` when `order_value = 0`.
- `is_revenue_outlier`: QA flag for unusually high positive order values using the IQR rule. This is separate from `is_revenue`.

For purchasing users, `order_value`, `revenue_per_user`, and `aov` are intentionally equal at the user-row level. For non-purchasers, `order_value = 0`, `revenue_per_user = 0`, `aov` is blank, and `is_revenue = 0`.

## `ab_user_level.csv`

One row per unique user.

| Field | Description | Source |
| --- | --- | --- |
| `experiment_id` | Portfolio experiment identifier | Synthetic label |
| `user_id` | Unique user identifier | Kaggle |
| `variant` | `treatment` for source `ad`, `control` for source `psa` | Derived from Kaggle |
| `test_group_raw` | Original Kaggle test group value | Kaggle |
| `converted` | Original conversion flag as 0/1 | Kaggle |
| `purchase_flag` | E-commerce purchase flag; same value as `converted` | Derived from Kaggle |
| `total_ads` | Number of ads shown to the user | Kaggle |
| `most_ads_day` | Day with most ad exposure | Kaggle |
| `most_ads_hour` | Hour with most ad exposure | Kaggle |
| `session_ts` | Synthetic session timestamp based on exposure day/hour | Synthetic augmentation |
| `device` | Synthetic device segment | Synthetic augmentation |
| `channel` | Synthetic marketing channel segment | Synthetic augmentation |
| `region` | Synthetic region segment | Synthetic augmentation |
| `customer_type` | Synthetic new/returning customer segment | Synthetic augmentation |
| `campaign` | Synthetic campaign label; control is `PSA Control` | Synthetic augmentation |
| `session_start_flag` | User reached session start | Synthetic augmentation |
| `product_view_flag` | User reached product view | Synthetic augmentation |
| `add_to_cart_flag` | User reached add to cart | Synthetic augmentation |
| `checkout_start_flag` | User reached checkout | Synthetic augmentation |
| `order_value` | Synthetic purchase value, 0 for non-purchasers | Synthetic augmentation |
| `revenue_per_user` | User-level revenue contribution; equal to `order_value` at this grain | Synthetic augmentation |
| `aov` | Purchaser-only order value helper; blank for non-purchasers | Synthetic augmentation |
| `is_revenue` | 1 when `order_value > 0`, else 0 | Derived synthetic QA |
| `is_revenue_outlier` | IQR-based high revenue outlier flag | Derived synthetic QA |
| `augmentation_flag` | Synthetic layer version marker | Synthetic augmentation |

## `funnel_events.csv`

One row per reached funnel stage per user.

| Field | Description |
| --- | --- |
| `stage` | `session_start`, `product_view`, `add_to_cart`, `checkout_start`, or `purchase` |
| `stage_order` | Numeric order for funnel sorting |
| `event_timestamp` | Synthetic event timestamp |
| `purchase_flag` | 1 only on purchase-stage rows |
| `stage_revenue` | Order value only on purchase-stage rows |

## `experiment_summary.csv`

Variant-level metrics and statistical-test outputs:

- users
- conversions
- conversion rate
- revenue
- revenue per visitor
- AOV
- treatment vs. control lift
- confidence interval
- z-statistic
- p-value
- sample-ratio mismatch p-value
- estimated incremental conversions
- estimated incremental revenue

## `segment_performance.csv`

Long-format segment table for Tableau. Segment types include `device`, `channel`, `region`, `customer_type`, and `campaign`.

Campaign-level lift is blank when there is no like-for-like control campaign.
