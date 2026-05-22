#!/usr/bin/env python3
"""Load processed CSV outputs into a local SQLite database."""

from __future__ import annotations

import argparse
import csv
import sqlite3
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "outputs" / "ecommerce_ab_testing.sqlite"
SCHEMA_PATH = ROOT / "sql" / "00_create_tables.sql"

TABLE_FILES = {
    "ab_user_level": "ab_user_level.csv",
    "funnel_events": "funnel_events.csv",
    "experiment_summary": "experiment_summary.csv",
    "segment_performance": "segment_performance.csv",
}

INTEGER_COLUMNS = {
    "user_id", "converted", "purchase_flag", "total_ads", "most_ads_hour",
    "session_start_flag", "product_view_flag", "add_to_cart_flag",
    "checkout_start_flag", "is_revenue", "is_revenue_outlier",
    "stage_order", "reached_stage", "users", "conversions", "srm_flag",
}

REAL_COLUMNS = {
    "order_value", "revenue_per_user", "aov", "stage_revenue",
    "conversion_rate", "revenue", "revenue_per_visitor",
    "control_conversion_rate", "treatment_conversion_rate", "absolute_lift",
    "relative_lift", "ci_low", "ci_high", "z_stat", "p_value",
    "srm_p_value", "estimated_incremental_conversions",
    "estimated_incremental_revenue", "observed_revenue_delta_at_treatment_traffic",
    "absolute_lift_vs_control", "relative_lift_vs_control",
}


def coerce(column: str, value: str) -> Any:
    if value == "":
        return None
    if column in INTEGER_COLUMNS:
        return int(float(value))
    if column in REAL_COLUMNS:
        return float(value)
    return value


def load_csv(conn: sqlite3.Connection, table: str, path: Path) -> int:
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['?'] * len(columns))})"
        rows = [tuple(coerce(col, row[col]) for col in columns) for row in reader]
    conn.executemany(sql, rows)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--processed-dir", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--db-path", type=Path, default=DB_PATH)
    parser.add_argument("--schema-path", type=Path, default=SCHEMA_PATH)
    args = parser.parse_args()

    args.db_path.parent.mkdir(parents=True, exist_ok=True)
    if args.db_path.exists():
        args.db_path.unlink()

    conn = sqlite3.connect(args.db_path)
    try:
        conn.executescript(args.schema_path.read_text(encoding="utf-8"))
        counts = {}
        for table, file_name in TABLE_FILES.items():
            counts[table] = load_csv(conn, table, args.processed_dir / file_name)
        conn.commit()
    finally:
        conn.close()

    print(f"SQLite database written to {args.db_path}")
    for table, count in counts.items():
        print(f"{table}: {count:,} rows")


if __name__ == "__main__":
    main()
