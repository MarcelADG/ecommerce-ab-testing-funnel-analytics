#!/usr/bin/env python3
"""Prepare processed data for an e-commerce A/B testing portfolio project.

Base dataset:
    Kaggle Marketing A/B Testing by Favio Vazquez
    https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing

The original data contains user id, treatment/control assignment, conversion,
ad exposure count, and peak exposure timing. This script preserves those fields
and adds a deterministic synthetic e-commerce layer for dashboarding: funnel
stages, revenue, and business segments.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "marketing_AB.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"
EXPERIMENT_ID = "EXP-ECOM-AB-001"
SYNTHETIC_VERSION = "synthetic_ecommerce_layer_v2"
EXPECTED_ALLOCATION = {"treatment": 0.96, "control": 0.04}
BASE_MONDAY = datetime(2024, 7, 1)

STAGES = [
    ("session_start", 1),
    ("product_view", 2),
    ("add_to_cart", 3),
    ("checkout_start", 4),
    ("purchase", 5),
]

REQUIRED_COLUMNS = [
    "user id",
    "test group",
    "converted",
    "total ads",
    "most ads day",
    "most ads hour",
]


def stable_rng(seed: int, *parts: Any) -> random.Random:
    key = "|".join([str(seed), *[str(part) for part in parts]])
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def weighted_choice(rng: random.Random, choices: list[tuple[str, float]]) -> str:
    total = sum(weight for _, weight in choices)
    pick = rng.random() * total
    running = 0.0
    for value, weight in choices:
        running += weight
        if pick <= running:
            return value
    return choices[-1][0]


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def parse_bool(value: str) -> int:
    normalized = value.strip().lower()
    if normalized == "true":
        return 1
    if normalized == "false":
        return 0
    raise ValueError(f"Unexpected boolean value: {value}")


def money(value: float) -> float:
    return round(value, 2)


def pct(value: float) -> float:
    return round(value, 6)


def normal_cdf(value: float) -> float:
    return 0.5 * (1 + math.erf(value / math.sqrt(2)))


def quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] * (hi - pos) + ordered[hi] * (pos - lo)


def day_offset(day: str) -> int:
    return {
        "Monday": 0,
        "Tuesday": 1,
        "Wednesday": 2,
        "Thursday": 3,
        "Friday": 4,
        "Saturday": 5,
        "Sunday": 6,
    }.get(day.title(), 0)


def read_raw(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing raw file: {path}")

    rows: list[dict[str, Any]] = []
    missing_counts: Counter[str] = Counter()
    seen_users: set[int] = set()
    duplicate_rows = 0
    skipped_rows = 0
    duplicate_group_conflicts = 0
    group_by_user: dict[int, str] = {}

    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing_columns = [col for col in REQUIRED_COLUMNS if col not in (reader.fieldnames or [])]
        if missing_columns:
            raise ValueError(f"Missing required raw columns: {missing_columns}")

        for raw in reader:
            for col in REQUIRED_COLUMNS:
                if not str(raw.get(col, "")).strip():
                    missing_counts[col] += 1

            try:
                user_id = int(raw["user id"])
                test_group = raw["test group"].strip().lower()
                if test_group not in {"ad", "psa"}:
                    raise ValueError(test_group)
                variant = "treatment" if test_group == "ad" else "control"
                converted = parse_bool(raw["converted"])
                total_ads = int(raw["total ads"])
                most_ads_day = raw["most ads day"].strip().title()
                most_ads_hour = int(raw["most ads hour"])
            except Exception:
                skipped_rows += 1
                continue

            if user_id in seen_users:
                duplicate_rows += 1
                if group_by_user.get(user_id) != variant:
                    duplicate_group_conflicts += 1
                continue

            seen_users.add(user_id)
            group_by_user[user_id] = variant
            rows.append(
                {
                    "experiment_id": EXPERIMENT_ID,
                    "user_id": user_id,
                    "variant": variant,
                    "test_group_raw": test_group,
                    "converted": converted,
                    "purchase_flag": converted,
                    "total_ads": total_ads,
                    "most_ads_day": most_ads_day,
                    "most_ads_hour": most_ads_hour,
                }
            )

    validation = {
        "raw_rows_loaded": len(rows) + duplicate_rows + skipped_rows,
        "clean_user_rows": len(rows),
        "skipped_rows": skipped_rows,
        "duplicate_user_rows_removed": duplicate_rows,
        "duplicate_user_group_conflicts": duplicate_group_conflicts,
        "missing_value_counts": dict(missing_counts),
    }
    return rows, validation


def assign_segments(row: dict[str, Any], seed: int) -> dict[str, str]:
    rng = stable_rng(seed, "segments", row["user_id"])
    hour = int(row["most_ads_hour"])
    exposure = int(row["total_ads"])

    device_weights = [("mobile", 0.58), ("desktop", 0.34), ("tablet", 0.08)]
    if hour >= 18 or hour <= 7:
        device_weights = [("mobile", 0.66), ("desktop", 0.26), ("tablet", 0.08)]
    elif 9 <= hour <= 16:
        device_weights = [("mobile", 0.49), ("desktop", 0.43), ("tablet", 0.08)]

    device = weighted_choice(rng, device_weights)
    channel = weighted_choice(
        rng,
        [
            ("Paid Social", 0.32),
            ("Paid Search", 0.25),
            ("Display", 0.18),
            ("Email", 0.10),
            ("Organic", 0.10),
            ("Affiliate", 0.05),
        ],
    )
    region = weighted_choice(
        rng,
        [
            ("North America", 0.46),
            ("Europe", 0.24),
            ("APAC", 0.18),
            ("Latin America", 0.08),
            ("Middle East & Africa", 0.04),
        ],
    )
    returning_probability = clamp(0.24 + min(exposure, 180) / 180 * 0.13, 0.24, 0.37)
    customer_type = "returning" if rng.random() < returning_probability else "new"

    if row["variant"] == "control":
        campaign = "PSA Control"
    elif channel == "Paid Social":
        campaign = weighted_choice(rng, [("Prospecting Carousel", 0.55), ("Social Retargeting", 0.45)])
    elif channel == "Paid Search":
        campaign = weighted_choice(rng, [("Brand Search Promo", 0.60), ("Category Search Promo", 0.40)])
    elif channel == "Display":
        campaign = "Display Retargeting"
    elif channel == "Email":
        campaign = "Free Shipping Email"
    elif channel == "Affiliate":
        campaign = "Partner Offer"
    else:
        campaign = "Organic Holdout"

    return {
        "device": device,
        "channel": channel,
        "region": region,
        "customer_type": customer_type,
        "campaign": campaign,
    }


def session_ts(row: dict[str, Any], seed: int) -> str:
    rng = stable_rng(seed, "session", row["user_id"])
    dt = BASE_MONDAY + timedelta(
        days=day_offset(row["most_ads_day"]),
        hours=int(row["most_ads_hour"]),
        minutes=rng.randint(0, 59),
        seconds=rng.randint(0, 59),
    )
    return dt.isoformat(sep=" ")


def funnel_flags(row: dict[str, Any], segments: dict[str, str], seed: int) -> dict[str, int]:
    rng = stable_rng(seed, "funnel", row["user_id"])
    purchased = int(row["purchase_flag"])
    exposure_score = clamp(math.log1p(int(row["total_ads"])) / math.log1p(350), 0, 1)

    product_prob = 0.54 + 0.28 * exposure_score
    cart_prob = 0.16 + 0.18 * exposure_score
    checkout_prob = 0.38 + 0.15 * exposure_score

    if row["variant"] == "treatment":
        product_prob += 0.02
        cart_prob += 0.015
    if segments["customer_type"] == "returning":
        product_prob += 0.035
        cart_prob += 0.04
        checkout_prob += 0.04
    if segments["device"] == "desktop":
        cart_prob += 0.025
        checkout_prob += 0.03
    elif segments["device"] == "mobile":
        checkout_prob -= 0.015
    if segments["channel"] in {"Email", "Paid Search"}:
        cart_prob += 0.025
    if segments["channel"] == "Display":
        product_prob += 0.025
        checkout_prob -= 0.015

    product_view = purchased or rng.random() < clamp(product_prob, 0.42, 0.95)
    add_to_cart = product_view and (purchased or rng.random() < clamp(cart_prob, 0.08, 0.60))
    checkout_start = add_to_cart and (purchased or rng.random() < clamp(checkout_prob, 0.20, 0.75))

    return {
        "session_start_flag": 1,
        "product_view_flag": int(product_view),
        "add_to_cart_flag": int(add_to_cart),
        "checkout_start_flag": int(checkout_start),
    }


def order_value(row: dict[str, Any], segments: dict[str, str], seed: int) -> float:
    if not row["purchase_flag"]:
        return 0.0

    rng = stable_rng(seed, "revenue", row["user_id"])
    value = rng.lognormvariate(math.log(72), 0.43)

    if segments["customer_type"] == "returning":
        value *= 1.18
    if segments["device"] == "desktop":
        value *= 1.10
    elif segments["device"] == "mobile":
        value *= 0.95
    if segments["channel"] == "Email":
        value *= 1.08
    elif segments["channel"] == "Affiliate":
        value *= 0.94
    if segments["region"] == "North America":
        value *= 1.06
    elif segments["region"] == "Latin America":
        value *= 0.88
    if segments["campaign"] in {"Free Shipping Email", "Partner Offer"}:
        value *= 1.05

    return money(clamp(value, 12, 425))


def build_user_rows(source_rows: list[dict[str, Any]], seed: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in source_rows:
        segments = assign_segments(row, seed)
        value = order_value(row, segments, seed)
        is_revenue = 1 if value > 0 else 0
        rows.append(
            {
                **row,
                "session_ts": session_ts(row, seed),
                **segments,
                **funnel_flags(row, segments, seed),
                "order_value": value,
                "revenue_per_user": value,
                "aov": value if is_revenue else None,
                "is_revenue": is_revenue,
                "is_revenue_outlier": 0,
                "augmentation_flag": SYNTHETIC_VERSION,
            }
        )

    purchase_values = [float(row["order_value"]) for row in rows if row["is_revenue"] == 1]
    q1 = quantile(purchase_values, 0.25)
    q3 = quantile(purchase_values, 0.75)
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr
    outlier_count = 0
    for row in rows:
        if row["is_revenue"] == 1 and float(row["order_value"]) > upper_fence:
            row["is_revenue_outlier"] = 1
            outlier_count += 1

    return rows, {
        "purchase_order_count": len(purchase_values),
        "revenue_q1": money(q1),
        "revenue_q3": money(q3),
        "revenue_iqr": money(iqr),
        "revenue_upper_outlier_fence": money(upper_fence),
        "revenue_outlier_count": outlier_count,
        "revenue_outlier_rate_among_purchases": pct(outlier_count / len(purchase_values)) if purchase_values else 0,
        "is_revenue_definition": "1 when order_value > 0; otherwise 0",
    }


def build_funnel_events(rows: list[dict[str, Any]], seed: int) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for row in rows:
        rng = stable_rng(seed, "events", row["user_id"])
        start = datetime.fromisoformat(row["session_ts"])
        offsets = {
            "session_start": 0,
            "product_view": rng.randint(2, 8),
        }
        offsets["add_to_cart"] = offsets["product_view"] + rng.randint(3, 12)
        offsets["checkout_start"] = offsets["add_to_cart"] + rng.randint(4, 20)
        offsets["purchase"] = offsets["checkout_start"] + rng.randint(2, 45)
        flags = {
            "session_start": 1,
            "product_view": row["product_view_flag"],
            "add_to_cart": row["add_to_cart_flag"],
            "checkout_start": row["checkout_start_flag"],
            "purchase": row["purchase_flag"],
        }

        for stage, stage_order in STAGES:
            if not flags[stage]:
                continue
            events.append(
                {
                    "experiment_id": row["experiment_id"],
                    "user_id": row["user_id"],
                    "variant": row["variant"],
                    "stage": stage,
                    "stage_order": stage_order,
                    "event_timestamp": (start + timedelta(minutes=offsets[stage])).isoformat(sep=" "),
                    "reached_stage": 1,
                    "purchase_flag": 1 if stage == "purchase" else 0,
                    "stage_revenue": row["order_value"] if stage == "purchase" else 0.0,
                    "device": row["device"],
                    "channel": row["channel"],
                    "region": row["region"],
                    "customer_type": row["customer_type"],
                    "campaign": row["campaign"],
                    "augmentation_flag": row["augmentation_flag"],
                }
            )
    return events


def variant_metrics(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["variant"]].append(row)

    metrics: dict[str, dict[str, float]] = {}
    for variant, variant_rows in grouped.items():
        users = len(variant_rows)
        conversions = sum(int(row["purchase_flag"]) for row in variant_rows)
        revenue = sum(float(row["order_value"]) for row in variant_rows)
        metrics[variant] = {
            "users": users,
            "conversions": conversions,
            "conversion_rate": conversions / users,
            "revenue": revenue,
            "revenue_per_visitor": revenue / users,
            "aov": revenue / conversions if conversions else 0.0,
        }
    return metrics


def two_prop_z(treatment_conversions: int, treatment_users: int, control_conversions: int, control_users: int) -> dict[str, float]:
    treatment_rate = treatment_conversions / treatment_users
    control_rate = control_conversions / control_users
    diff = treatment_rate - control_rate
    pooled = (treatment_conversions + control_conversions) / (treatment_users + control_users)
    pooled_se = math.sqrt(pooled * (1 - pooled) * (1 / treatment_users + 1 / control_users))
    z_stat = diff / pooled_se
    p_value = 2 * (1 - normal_cdf(abs(z_stat)))
    unpooled_se = math.sqrt(
        treatment_rate * (1 - treatment_rate) / treatment_users
        + control_rate * (1 - control_rate) / control_users
    )
    return {
        "absolute_lift": diff,
        "relative_lift": diff / control_rate,
        "z_stat": z_stat,
        "p_value": p_value,
        "ci_low": diff - 1.96 * unpooled_se,
        "ci_high": diff + 1.96 * unpooled_se,
    }


def srm_check(rows: list[dict[str, Any]]) -> dict[str, float]:
    counts = Counter(row["variant"] for row in rows)
    total = sum(counts.values())
    chi_square = 0.0
    for variant, share in EXPECTED_ALLOCATION.items():
        expected = total * share
        chi_square += (counts[variant] - expected) ** 2 / expected
    p_value = math.erfc(math.sqrt(chi_square / 2))
    return {
        "expected_treatment_share": EXPECTED_ALLOCATION["treatment"],
        "expected_control_share": EXPECTED_ALLOCATION["control"],
        "observed_treatment_users": counts["treatment"],
        "observed_control_users": counts["control"],
        "observed_treatment_share": counts["treatment"] / total,
        "observed_control_share": counts["control"] / total,
        "srm_chi_square": chi_square,
        "srm_p_value": p_value,
        "srm_flag": int(p_value < 0.01),
    }


def summary_rows(metrics: dict[str, dict[str, float]], stats: dict[str, float], srm: dict[str, float]) -> list[dict[str, Any]]:
    control = metrics["control"]
    treatment = metrics["treatment"]
    incremental_conversions = stats["absolute_lift"] * treatment["users"]
    incremental_revenue = incremental_conversions * control["aov"]
    observed_revenue_delta = (treatment["revenue_per_visitor"] - control["revenue_per_visitor"]) * treatment["users"]

    rows: list[dict[str, Any]] = []
    for variant in ["control", "treatment"]:
        m = metrics[variant]
        rows.append(
            {
                "experiment_id": EXPERIMENT_ID,
                "variant": variant,
                "users": int(m["users"]),
                "conversions": int(m["conversions"]),
                "conversion_rate": pct(m["conversion_rate"]),
                "revenue": money(m["revenue"]),
                "revenue_per_visitor": money(m["revenue_per_visitor"]),
                "aov": money(m["aov"]),
                "control_conversion_rate": pct(control["conversion_rate"]),
                "treatment_conversion_rate": pct(treatment["conversion_rate"]),
                "absolute_lift": pct(stats["absolute_lift"]),
                "relative_lift": pct(stats["relative_lift"]),
                "ci_low": pct(stats["ci_low"]),
                "ci_high": pct(stats["ci_high"]),
                "z_stat": round(stats["z_stat"], 4),
                "p_value": stats["p_value"],
                "srm_p_value": srm["srm_p_value"],
                "srm_flag": int(srm["srm_flag"]),
                "estimated_incremental_conversions": round(incremental_conversions, 2),
                "estimated_incremental_revenue": money(incremental_revenue),
                "observed_revenue_delta_at_treatment_traffic": money(observed_revenue_delta),
                "analysis_note": "A/B assignment and conversion are from Kaggle; funnel, segment, and revenue fields are synthetic augmentation.",
            }
        )
    return rows


def segment_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    segment_fields = ["device", "channel", "region", "customer_type", "campaign"]
    grouped: dict[tuple[str, str, str], dict[str, float]] = defaultdict(lambda: {"users": 0, "conversions": 0, "revenue": 0.0})

    for row in rows:
        for field in segment_fields:
            key = (field, row[field], row["variant"])
            grouped[key]["users"] += 1
            grouped[key]["conversions"] += row["purchase_flag"]
            grouped[key]["revenue"] += row["order_value"]

    lift_lookup: dict[tuple[str, str], tuple[float | None, float | None]] = {}
    for segment_type, segment_value in {(k[0], k[1]) for k in grouped}:
        t = grouped.get((segment_type, segment_value, "treatment"))
        c = grouped.get((segment_type, segment_value, "control"))
        if not t or not c:
            lift_lookup[(segment_type, segment_value)] = (None, None)
            continue
        t_rate = t["conversions"] / t["users"]
        c_rate = c["conversions"] / c["users"]
        lift_lookup[(segment_type, segment_value)] = (t_rate - c_rate, (t_rate - c_rate) / c_rate if c_rate else None)

    out: list[dict[str, Any]] = []
    for (segment_type, segment_value, variant), m in sorted(grouped.items()):
        users = m["users"]
        conversions = m["conversions"]
        revenue = m["revenue"]
        absolute_lift, relative_lift = lift_lookup[(segment_type, segment_value)]
        out.append(
            {
                "experiment_id": EXPERIMENT_ID,
                "segment_type": segment_type,
                "segment_value": segment_value,
                "variant": variant,
                "users": int(users),
                "conversions": int(conversions),
                "conversion_rate": pct(conversions / users if users else 0),
                "revenue": money(revenue),
                "revenue_per_visitor": money(revenue / users if users else 0),
                "aov": money(revenue / conversions if conversions else 0),
                "absolute_lift_vs_control": pct(absolute_lift) if absolute_lift is not None else None,
                "relative_lift_vs_control": pct(relative_lift) if relative_lift is not None else None,
            }
        )
    return out


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fields)
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(
    rows: list[dict[str, Any]],
    events: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    segments: list[dict[str, Any]],
    validation: dict[str, Any],
) -> None:
    user_fields = [
        "experiment_id", "user_id", "variant", "test_group_raw", "converted", "purchase_flag",
        "total_ads", "most_ads_day", "most_ads_hour", "session_ts", "device", "channel",
        "region", "customer_type", "campaign", "session_start_flag", "product_view_flag",
        "add_to_cart_flag", "checkout_start_flag", "order_value", "revenue_per_user", "aov",
        "is_revenue", "is_revenue_outlier", "augmentation_flag",
    ]
    event_fields = [
        "experiment_id", "user_id", "variant", "stage", "stage_order", "event_timestamp",
        "reached_stage", "purchase_flag", "stage_revenue", "device", "channel", "region",
        "customer_type", "campaign", "augmentation_flag",
    ]
    summary_fields = [
        "experiment_id", "variant", "users", "conversions", "conversion_rate", "revenue",
        "revenue_per_visitor", "aov", "control_conversion_rate", "treatment_conversion_rate",
        "absolute_lift", "relative_lift", "ci_low", "ci_high", "z_stat", "p_value",
        "srm_p_value", "srm_flag", "estimated_incremental_conversions",
        "estimated_incremental_revenue", "observed_revenue_delta_at_treatment_traffic",
        "analysis_note",
    ]
    segment_fields = [
        "experiment_id", "segment_type", "segment_value", "variant", "users", "conversions",
        "conversion_rate", "revenue", "revenue_per_visitor", "aov",
        "absolute_lift_vs_control", "relative_lift_vs_control",
    ]

    write_csv(PROCESSED_DIR / "ab_user_level.csv", rows, user_fields)
    write_csv(PROCESSED_DIR / "funnel_events.csv", events, event_fields)
    write_csv(PROCESSED_DIR / "experiment_summary.csv", summaries, summary_fields)
    write_csv(PROCESSED_DIR / "segment_performance.csv", segments, segment_fields)

    result = summaries[1]
    result_row = {
        "experiment_id": EXPERIMENT_ID,
        "control_users": summaries[0]["users"],
        "treatment_users": summaries[1]["users"],
        "control_conversions": summaries[0]["conversions"],
        "treatment_conversions": summaries[1]["conversions"],
        "control_conversion_rate": summaries[0]["conversion_rate"],
        "treatment_conversion_rate": summaries[1]["conversion_rate"],
        "absolute_lift": result["absolute_lift"],
        "relative_lift": result["relative_lift"],
        "ci_low": result["ci_low"],
        "ci_high": result["ci_high"],
        "z_stat": result["z_stat"],
        "p_value": result["p_value"],
        "control_aov": summaries[0]["aov"],
        "treatment_aov": summaries[1]["aov"],
        "control_rpv": summaries[0]["revenue_per_visitor"],
        "treatment_rpv": summaries[1]["revenue_per_visitor"],
        "estimated_incremental_conversions": result["estimated_incremental_conversions"],
        "estimated_incremental_revenue": result["estimated_incremental_revenue"],
        "srm_p_value": result["srm_p_value"],
        "srm_flag": result["srm_flag"],
    }
    write_csv(OUTPUT_DIR / "ab_test_results.csv", [result_row], list(result_row.keys()))
    (OUTPUT_DIR / "validation_report.json").write_text(json.dumps(validation, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "executive_summary.md").write_text(
        f"""# Executive Summary

- Control conversion rate: {float(summaries[0]['conversion_rate']) * 100:.2f}%
- Treatment conversion rate: {float(summaries[1]['conversion_rate']) * 100:.2f}%
- Absolute lift: {float(result['absolute_lift']) * 100:.2f} percentage points
- Relative lift: {float(result['relative_lift']) * 100:.2f}%
- P-value: {float(result['p_value']):.6g}
- Estimated incremental revenue: ${float(result['estimated_incremental_revenue']):,.2f}

Recommendation: roll out the treatment if media costs remain below estimated incremental value. Revenue, funnel, and segment fields are synthetic augmentations; conversion and assignment are from the source A/B test.
""",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-path", type=Path, default=RAW_PATH)
    parser.add_argument("--seed", type=int, default=20260519)
    args = parser.parse_args()

    source_rows, validation = read_raw(args.raw_path)
    user_rows, revenue_validation = build_user_rows(source_rows, args.seed)
    validation.update(revenue_validation)
    events = build_funnel_events(user_rows, args.seed)
    metrics = variant_metrics(user_rows)
    stats = two_prop_z(
        int(metrics["treatment"]["conversions"]),
        int(metrics["treatment"]["users"]),
        int(metrics["control"]["conversions"]),
        int(metrics["control"]["users"]),
    )
    srm = srm_check(user_rows)
    validation["sample_ratio_mismatch"] = srm
    validation["statistical_test"] = stats
    validation["synthetic_augmentation"] = {
        "version": SYNTHETIC_VERSION,
        "fields_added": ["device", "channel", "region", "customer_type", "campaign", "funnel stages", "order_value", "revenue_per_user", "aov", "is_revenue"],
        "source_fields_preserved": ["user_id", "test_group_raw", "converted", "total_ads", "most_ads_day", "most_ads_hour"],
    }
    summaries = summary_rows(metrics, stats, srm)
    segments = segment_rows(user_rows)
    write_outputs(user_rows, events, summaries, segments, validation)

    print("Processed A/B testing portfolio data")
    print(f"Users: {len(user_rows):,}")
    print(f"Funnel event rows: {len(events):,}")
    print(f"Control conversion rate: {metrics['control']['conversion_rate']:.4%}")
    print(f"Treatment conversion rate: {metrics['treatment']['conversion_rate']:.4%}")
    print(f"Absolute lift: {stats['absolute_lift']:.4%}")
    print(f"Relative lift: {stats['relative_lift']:.2%}")
    print(f"P-value: {stats['p_value']:.6g}")
    print(f"is_revenue rule: 1 when order_value > 0, else 0")


if __name__ == "__main__":
    main()
