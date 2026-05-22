# Tableau Dashboard Build Guide

Dashboard name: **E-Commerce A/B Testing & Funnel Analytics**

Use this guide to build the Tableau dashboard from the processed CSV outputs. The dashboard should read like a business experimentation review, not a technical scratchpad.

## Data Sources

Add these CSV files as separate Tableau data sources:

1. `data/processed/experiment_summary.csv`
2. `data/processed/ab_user_level.csv`
3. `data/processed/funnel_events.csv`
4. `data/processed/segment_performance.csv`

Recommended aliases:

- `control` -> `Control: PSA`
- `treatment` -> `Treatment: Ad`

## Global Formatting

- Dashboard size: **1200 x 850**, fixed size.
- Font: Tableau Book or Arial.
- Primary color: treatment = blue, control = gray.
- Number formats:
  - Conversion rates, lift, and p-values: percentage or decimal as noted below.
  - Revenue fields: currency with 0 or 2 decimals depending on chart density.
- Add filters to the dashboard:
  - Variant
  - Device
  - Channel
  - Customer Type
  - Region

## Calculated Fields

Create these in the named data source.

### Data Source: `experiment_summary.csv`

**Variant Label**

```tableau
IF [Variant] = "treatment" THEN "Treatment: Ad"
ELSE "Control: PSA"
END
```

**Users**

```tableau
SUM([Users])
```

**Conversion Rate**

```tableau
SUM([Conversions]) / SUM([Users])
```

**Treatment Conversion Rate**

```tableau
MIN([Treatment Conversion Rate])
```

**Control Conversion Rate**

```tableau
MIN([Control Conversion Rate])
```

**Absolute Lift**

```tableau
MIN([Absolute Lift])
```

Format as percentage. This is percentage-point lift.

**Relative Lift**

```tableau
MIN([Relative Lift])
```

Format as percentage.

**P-Value**

```tableau
MIN([P Value])
```

Format as number with 4-6 decimal places, or scientific notation.

**Revenue Impact**

```tableau
MIN([Estimated Incremental Revenue])
```

Format as currency.

**Revenue Per Visitor**

```tableau
SUM([Revenue]) / SUM([Users])
```

**AOV**

```tableau
SUM([Revenue]) / SUM([Conversions])
```

### Data Source: `ab_user_level.csv`

**Variant Label**

```tableau
IF [Variant] = "treatment" THEN "Treatment: Ad"
ELSE "Control: PSA"
END
```

**Users**

```tableau
COUNTD([User Id])
```

**Conversions**

```tableau
SUM([Purchase Flag])
```

**Conversion Rate**

```tableau
SUM([Purchase Flag]) / COUNTD([User Id])
```

**Revenue Per Visitor**

```tableau
SUM([Revenue Per User]) / COUNTD([User Id])
```

**AOV**

```tableau
SUM([Order Value]) / SUM([Purchase Flag])
```

**Revenue Outlier Label**

```tableau
IF [Is Revenue Outlier] = 1 THEN "Revenue outlier"
ELSE "Normal order"
END
```

### Data Source: `funnel_events.csv`

**Stage Label**

```tableau
CASE [Stage]
WHEN "session_start" THEN "1. Session Start"
WHEN "product_view" THEN "2. Product View"
WHEN "add_to_cart" THEN "3. Add to Cart"
WHEN "checkout_start" THEN "4. Checkout Start"
WHEN "purchase" THEN "5. Purchase"
END
```

**Variant Label**

```tableau
IF [Variant] = "treatment" THEN "Treatment: Ad"
ELSE "Control: PSA"
END
```

**Users at Stage**

```tableau
COUNTD([User Id])
```

**Session Users by Variant**

```tableau
{ FIXED [Variant] :
    COUNTD(IF [Stage] = "session_start" THEN [User Id] END)
}
```

**Stage Conversion %**

```tableau
[Users at Stage] / [Session Users by Variant]
```

**Stage Dropoff %**

```tableau
1 - ([Users at Stage] / LOOKUP([Users at Stage], -1))
```

Use table calculation settings: compute using `Stage Label`.

### Data Source: `segment_performance.csv`

**Variant Label**

```tableau
IF [Variant] = "treatment" THEN "Treatment: Ad"
ELSE "Control: PSA"
END
```

**Segment Label**

```tableau
[Segment Type] + ": " + [Segment Value]
```

**Conversion Rate %**

```tableau
AVG([Conversion Rate])
```

**Revenue Per Visitor**

```tableau
AVG([Revenue Per Visitor])
```

**AOV**

```tableau
AVG([Aov])
```

**Lift vs Control**

```tableau
AVG([Absolute Lift Vs Control])
```

Use this only for segment values that exist in both control and treatment. Campaign-specific rows intentionally have null lift because the control group has only `PSA Control`.

## Worksheets

### 1. KPI Card: Users

- Data source: `experiment_summary.csv`
- Mark type: Text
- Text: `Users`
- Filter: none
- Title: **Users in Experiment**
- Format: whole number, no decimals.

### 2. KPI Card: Conversion Rate

- Data source: `experiment_summary.csv`
- Mark type: Text
- Text: `Treatment Conversion Rate`
- Detail/Tooltip: include `Control Conversion Rate`
- Title: **Treatment Conversion Rate**
- Annotation: `Control: 1.79%`

### 3. KPI Card: Lift

- Data source: `experiment_summary.csv`
- Mark type: Text
- Text: `Absolute Lift`
- Secondary text in tooltip: `Relative Lift`
- Title: **Conversion Lift**
- Format: percentage with two decimals.

### 4. KPI Card: P-Value

- Data source: `experiment_summary.csv`
- Mark type: Text
- Text: `P-Value`
- Title: **Statistical Significance**
- Add subtitle or tooltip: `Two-proportion z-test`.

### 5. KPI Card: Revenue Impact

- Data source: `experiment_summary.csv`
- Mark type: Text
- Text: `Revenue Impact`
- Title: **Estimated Incremental Revenue**
- Format: currency, no decimals.
- Tooltip caveat: `Revenue is synthetic augmentation based on purchase flags.`

### 6. Funnel Chart by Variant

- Data source: `funnel_events.csv`
- Columns: `Stage Conversion %`
- Rows: `Stage Label`
- Color: `Variant Label`
- Label: `Users at Stage` and `Stage Conversion %`
- Sort: ascending by `Stage Order`
- Mark type: Bar
- Title: **Funnel Completion by Variant**
- Annotation: `Treatment retains more users through checkout and purchase.`

### 7. Conversion Rate by Segment

- Data source: `segment_performance.csv`
- Filter: `Segment Type`; show as single-value dropdown.
- Columns: `Conversion Rate %`
- Rows: `Segment Value`
- Color: `Variant Label`
- Label: `Conversion Rate %`
- Sort: descending by treatment conversion rate.
- Title: **Segment Conversion Performance**
- Default segment filter: `device`.

### 8. Device / Channel / Customer-Type Performance

Create three versions or use one sheet with a parameter:

- Data source: `segment_performance.csv`
- Filter `Segment Type` to `device`, `channel`, or `customer_type`.
- Columns: `Revenue Per Visitor`
- Rows: `Segment Value`
- Color: `Variant Label`
- Label: `Revenue Per Visitor`
- Title examples:
  - **Revenue per Visitor by Device**
  - **Revenue per Visitor by Channel**
  - **Revenue per Visitor by Customer Type**

### 9. Revenue Per Visitor by Variant

- Data source: `experiment_summary.csv`
- Columns: `Variant Label`
- Rows: `Revenue Per Visitor`
- Mark type: Bar
- Label: `Revenue Per Visitor`
- Title: **Revenue per Visitor**

### 10. AOV by Variant

- Data source: `experiment_summary.csv`
- Columns: `Variant Label`
- Rows: `AOV`
- Mark type: Bar
- Label: `AOV`
- Title: **Average Order Value**

### 11. Recommendation Panel

- Data source: `experiment_summary.csv`
- Mark type: Text
- Text:

```text
Recommendation: Roll out the ad treatment if media costs remain below estimated incremental value.

Why: Treatment conversion rate is 2.55% vs. 1.79% control, a +0.77 percentage-point lift. The z-test p-value is < 0.001.

Watchouts: Revenue, funnel stages, and segments are synthetic augmentations. Use them for dashboard storytelling and diagnostics, not as original Kaggle facts.
```

## Dashboard Layout

1. Top band: dashboard title and one-line business question.
   - Title: **E-Commerce A/B Testing & Funnel Analytics**
   - Subtitle: **Did the ad treatment improve conversion and revenue outcomes versus PSA control?**
2. KPI row: five equal-width KPI cards.
   - Users
   - Treatment Conversion Rate
   - Conversion Lift
   - P-Value
   - Estimated Incremental Revenue
3. Main row:
   - Left 60% width: **Funnel Completion by Variant**
   - Right 40% width: **Recommendation Panel**
4. Segment row:
   - Left 50% width: **Segment Conversion Performance**
   - Right 50% width: **Revenue per Visitor by Variant**
5. Bottom row:
   - Left 50% width: **AOV by Variant**
   - Right 50% width: **Device / Channel / Customer-Type Performance**
6. Filter strip:
   - Place filters across the top-right or in a slim left panel.
   - Include clear filter labels.

## Suggested Dashboard Annotations

- **Experiment Result:** Treatment ad group produced statistically significant conversion lift.
- **Funnel Diagnostic:** Biggest loss occurs between product view and add to cart.
- **Segment Diagnostic:** Returning users and desktop users show stronger revenue per visitor in the synthetic e-commerce layer.
- **Assumption Note:** Synthetic fields are intentionally flagged and documented; original Kaggle fields are preserved.
