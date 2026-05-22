# E-Commerce A/B Testing & Funnel Analytics Dashboard

May 2026

## Project Objective

This project analyzes an e-commerce advertising A/B test to determine whether the treatment ad experience improved conversion performance versus a PSA control. The workflow combines Python data preparation, statistical testing, SQL analysis, and a Tableau dashboard for funnel diagnostics, segment performance, experiment results, and business recommendations.

The core business question:

> Did the ad treatment improve conversion and revenue outcomes enough to justify rollout?

## Dataset Source

Base dataset:

- Kaggle: Marketing A/B Testing
- Author: Favio Vazquez
- Listed license: CC0 / Public Domain
- Source file used: `data/raw/marketing_AB.csv`

The original dataset includes user-level experiment assignment, conversion outcome, ad exposure count, and highest-exposure day/hour fields.

## Real vs. Augmented Fields

Original A/B assignment, exposure, and conversion data come from Kaggle. Funnel, segment, and revenue fields are documented synthetic e-commerce augmentations used for dashboarding and business interpretation.

Original Kaggle fields preserved:

- user id
- test group
- converted
- total ads
- most ads day
- most ads hour

Augmented fields added for dashboarding:

- funnel stages: session start, product view, add to cart, checkout, purchase
- segments: device, channel, region, customer type, campaign
- revenue fields: order value, revenue per user, AOV

Synthetic fields are flagged in the processed data with `augmentation_flag`.

## Methodology

1. Cleaned and standardized the Kaggle user-level A/B test file.
2. Mapped `ad` to treatment and `psa` to control.
3. Preserved the original conversion flag as the purchase outcome.
4. Added a deterministic e-commerce augmentation layer for funnel, segment, and revenue analysis.
5. Ran data quality guardrails:
   - missing data checks
   - duplicate user checks
   - sample-ratio mismatch check
   - revenue outlier checks
   - revenue flag validation
6. Calculated conversion rates, absolute lift, relative lift, confidence interval, and p-value using a two-proportion z-test.
7. Estimated incremental revenue using measured conversion lift and synthetic control AOV.
8. Loaded processed CSVs into SQLite and wrote SQL queries for experiment, funnel, revenue, and segment analysis.
9. Built a Tableau dashboard summarizing KPIs, funnel diagnostics, segment performance, revenue metrics, validation checks, and recommendation.

## Key Results

| Metric | Control | Treatment |
| --- | ---: | ---: |
| Users | 23,524 | 564,577 |
| Conversions | 420 | 14,423 |
| Conversion rate | 1.79% | 2.55% |
| Revenue per visitor | $1.51 | $2.21 |
| AOV | $84.64 | $86.70 |

Experiment summary:

| Metric | Result |
| --- | ---: |
| Absolute conversion lift | +0.77 percentage points |
| Relative conversion lift | +43.09% |
| 95% confidence interval | +0.60 to +0.94 percentage points |
| Two-proportion z-test p-value | 1.71e-13 |
| Estimated incremental conversions | 4,342.98 |
| Estimated incremental revenue | $367,589.80 |
| Sample-ratio mismatch p-value | 0.9998 |

## SQL and Python Analysis

Python pipeline:

- `scripts/prepare_ab_test_project.py`: cleans raw data, creates the deterministic augmentation layer, validates guardrails, runs statistical testing, and exports processed CSVs.
- `scripts/build_sqlite_db.py`: loads processed CSVs into SQLite for SQL analysis.

SQL files:

- `sql/00_create_tables.sql`: table definitions
- `sql/01_core_ab_metrics.sql`: users, conversion rate, lift, revenue per visitor, and AOV
- `sql/02_funnel_and_segments.sql`: funnel dropoff and segment-level performance
- `sql/03_experiment_summary_table.sql`: final experiment summary query

## Tableau Dashboard

![E-Commerce A/B Testing Tableau Dashboard](tableau/dashboard_screenshot.png)

Final Tableau files:

- Workbook: `tableau/ecommerce_ab_testing_dashboard.twb`
- Packaged workbook: `tableau/ecommerce_ab_testing_dashboard.twbx`
- Screenshot: `tableau/dashboard_screenshot.png`
- Dashboard documentation: `tableau/TABLEAU_DASHBOARD_BUILD_GUIDE.md`

The dashboard design includes:

- KPI cards for users, treatment conversion rate, lift, p-value, and revenue impact
- funnel completion by variant
- segment conversion performance
- revenue per visitor by variant
- AOV and validation checks
- recommendation panel with synthetic-data caveat

Tableau workbook status: `tableau/ecommerce_ab_testing_dashboard.twbx` is static, not data-backed. It does not contain datasource-backed Tableau worksheets or live CSV connections. The processed CSVs, SQL outputs, screenshot, and dashboard build guide are included so the dashboard can be rebuilt as a fully data-driven Tableau workbook.

## Reproduce the Processed Data

1. Confirm the raw dataset is available:

```bash
ls data/raw/marketing_AB.csv
```

If the raw file is not present, follow `data/raw/DOWNLOAD_INSTRUCTIONS.md`.

2. Create processed CSVs and statistical outputs:

```bash
python3 scripts/prepare_ab_test_project.py
```

This regenerates the large user-level and funnel outputs that are excluded from GitHub:

- `data/processed/ab_user_level.csv`
- `data/processed/funnel_events.csv`

3. Build the SQLite database:

```bash
python3 scripts/build_sqlite_db.py
```

This regenerates the large local database excluded from GitHub:

- `outputs/ecommerce_ab_testing.sqlite`

4. Run SQL analysis examples:

```bash
sqlite3 outputs/ecommerce_ab_testing.sqlite < sql/01_core_ab_metrics.sql
sqlite3 outputs/ecommerce_ab_testing.sqlite < sql/02_funnel_and_segments.sql
sqlite3 outputs/ecommerce_ab_testing.sqlite < sql/03_experiment_summary_table.sql
```

## Project Structure

```text
.
|-- README.md
|-- data/
|   |-- raw/
|   |   |-- DOWNLOAD_INSTRUCTIONS.md
|   |   `-- marketing_AB.csv
|   `-- processed/
|       |-- DATA_DICTIONARY.md
|       |-- experiment_summary.csv
|       `-- segment_performance.csv
|-- outputs/
|   |-- ab_test_results.csv
|   |-- executive_summary.md
|   `-- validation_report.json
|-- scripts/
|   |-- build_sqlite_db.py
|   `-- prepare_ab_test_project.py
|-- sql/
|   |-- 00_create_tables.sql
|   |-- 01_core_ab_metrics.sql
|   |-- 02_funnel_and_segments.sql
|   `-- 03_experiment_summary_table.sql
|-- tableau/
|   |-- TABLEAU_DASHBOARD_BUILD_GUIDE.md
|   |-- dashboard_screenshot.png
|   |-- ecommerce_ab_testing_dashboard.twb
|   `-- ecommerce_ab_testing_dashboard.twbx
`-- requirements.txt
```

## Limitations and Assumptions

- The source dataset is not a full clickstream or transaction dataset.
- Funnel, segment, and revenue fields are synthetic augmentations and should be interpreted as dashboarding assumptions.
- Revenue impact is a modeled estimate based on synthetic order values, not a Kaggle-provided revenue result.
- The treatment/control allocation is highly imbalanced, which is consistent with the source dataset but different from a standard 50/50 experiment design.
- The statistical test evaluates conversion rate, not revenue distribution.

## GitHub Upload Note

The GitHub-ready version excludes generated files that exceed GitHub's normal 100 MB file limit:

- `outputs/ecommerce_ab_testing.sqlite` - regenerate with `python3 scripts/build_sqlite_db.py`
- `data/processed/funnel_events.csv` - regenerate with `python3 scripts/prepare_ab_test_project.py`
- `data/processed/ab_user_level.csv` - regenerate with `python3 scripts/prepare_ab_test_project.py`

These paths are listed in `.gitignore`. If you want to version the full local artifacts, use Git LFS instead.

## Business Recommendation

Roll out the ad treatment if media costs remain below estimated incremental value. The treatment produced a statistically significant conversion lift of +0.77 percentage points versus control, with an estimated incremental revenue impact of $367.6K under the documented e-commerce augmentation assumptions.
