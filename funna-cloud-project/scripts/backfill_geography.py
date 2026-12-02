"""Backfill unified geographic hierarchy and destination types in BigQuery.

Ensures `destinations`, `accommodations`, `dining`, and `activities` in
`fun-na.travel_data` have standardized `region`, `country`, `destination_name`,
and (on `destinations`) `destination_types` columns populated with 0 NULLs.

Usage:
  python backfill_geography.py --dry-run
  python backfill_geography.py
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Tuple

import google.auth
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery
from google.oauth2.credentials import Credentials

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"

ALLOWED_REGIONS = [
    "North America",
    "Europe",
    "Asia",
    "Caribbean & Latin America",
    "South Pacific",
    "Middle East & Africa",
]

ALLOWED_DESTINATION_TYPES = [
    "Beach & Island",
    "Major City",
    "Mountain & Ski",
    "Nature & Parks",
    "Cultural & Historic",
    "Resort & Wellness",
    "Family Favorite",
    "Food & Wine",
]

# Deterministic canonical mapping keyed by destinations.location_slug
KNOWN_DESTINATIONS: Dict[str, Dict[str, object]] = {
    "big-sur-california": {
        "region": "North America",
        "country": "United States",
        "destination_name": "Big Sur",
        "destination_types": ["Nature & Parks", "Resort & Wellness", "Beach & Island"],
    },
    "bora-bora": {
        "region": "South Pacific",
        "country": "French Polynesia",
        "destination_name": "Bora Bora",
        "destination_types": ["Beach & Island", "Resort & Wellness"],
    },
    "cabo-san-lucas": {
        "region": "Caribbean & Latin America",
        "country": "Mexico",
        "destination_name": "Los Cabos",
        "destination_types": ["Beach & Island", "Resort & Wellness", "Food & Wine"],
    },
    "cancun-mexico": {
        "region": "Caribbean & Latin America",
        "country": "Mexico",
        "destination_name": "Cancun",
        "destination_types": ["Beach & Island", "Family Favorite", "Resort & Wellness"],
    },
    "dubai-uae": {
        "region": "Middle East & Africa",
        "country": "United Arab Emirates",
        "destination_name": "Dubai",
        "destination_types": ["Major City", "Resort & Wellness", "Family Favorite"],
    },
    "kauai-hawaii": {
        "region": "North America",
        "country": "United States",
        "destination_name": "Kauai",
        "destination_types": ["Beach & Island", "Nature & Parks", "Family Favorite"],
    },
    "kyoto-japan": {
        "region": "Asia",
        "country": "Japan",
        "destination_name": "Kyoto",
        "destination_types": ["Cultural & Historic", "Food & Wine", "Major City"],
    },
    "london-uk": {
        "region": "Europe",
        "country": "United Kingdom",
        "destination_name": "London",
        "destination_types": ["Major City", "Cultural & Historic", "Family Favorite"],
    },
    "maldives": {
        "region": "Asia",
        "country": "Maldives",
        "destination_name": "Maldives",
        "destination_types": ["Beach & Island", "Resort & Wellness"],
    },
    "maui-hawaii": {
        "region": "North America",
        "country": "United States",
        "destination_name": "Maui",
        "destination_types": ["Beach & Island", "Family Favorite", "Resort & Wellness"],
    },
    "miami-florida": {
        "region": "North America",
        "country": "United States",
        "destination_name": "Miami",
        "destination_types": ["Beach & Island", "Major City", "Food & Wine"],
    },
    "orlando-florida": {
        "region": "North America",
        "country": "United States",
        "destination_name": "Orlando",
        "destination_types": ["Family Favorite", "Resort & Wellness"],
    },
    "paris-france": {
        "region": "Europe",
        "country": "France",
        "destination_name": "Paris",
        "destination_types": ["Major City", "Cultural & Historic", "Food & Wine"],
    },
    "singapore": {
        "region": "Asia",
        "country": "Singapore",
        "destination_name": "Singapore",
        "destination_types": ["Major City", "Food & Wine", "Family Favorite"],
    },
    "tokyo-japan": {
        "region": "Asia",
        "country": "Japan",
        "destination_name": "Tokyo",
        "destination_types": ["Major City", "Food & Wine", "Cultural & Historic"],
    },
}


def get_bigquery_client() -> bigquery.Client:
    try:
        creds, _ = google.auth.default()
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    except DefaultCredentialsError:
        gcloud_bin = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        if not gcloud_bin:
            raise
        token = subprocess.check_output(
            [gcloud_bin, "auth", "print-access-token"], text=True
        ).strip()
        return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=token))


def inspect_columns(bq: bigquery.Client) -> Dict[str, List[Tuple[str, str]]]:
    query = f"""
    SELECT table_name, column_name, data_type
    FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.COLUMNS`
    WHERE table_name IN ('destinations', 'accommodations', 'dining', 'activities')
    ORDER BY table_name, ordinal_position
    """
    cols: Dict[str, List[Tuple[str, str]]] = {}
    for row in bq.query(query).result():
        cols.setdefault(row["table_name"], []).append(
            (row["column_name"], row["data_type"])
        )
    return cols


def ensure_schema(bq: bigquery.Client, dry_run: bool) -> None:
    ddl_statements = [
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.destinations` ADD COLUMN IF NOT EXISTS region STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.destinations` ADD COLUMN IF NOT EXISTS country STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.destinations` ADD COLUMN IF NOT EXISTS destination_name STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.destinations` ADD COLUMN IF NOT EXISTS destination_types ARRAY<STRING>",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.accommodations` ADD COLUMN IF NOT EXISTS region STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.accommodations` ADD COLUMN IF NOT EXISTS country STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.accommodations` ADD COLUMN IF NOT EXISTS destination_name STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.dining` ADD COLUMN IF NOT EXISTS region STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.dining` ADD COLUMN IF NOT EXISTS country STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.dining` ADD COLUMN IF NOT EXISTS destination_name STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.activities` ADD COLUMN IF NOT EXISTS region STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.activities` ADD COLUMN IF NOT EXISTS country STRING",
        f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.activities` ADD COLUMN IF NOT EXISTS destination_name STRING",
    ]
    for stmt in ddl_statements:
        if dry_run:
            print(f"[DRY-RUN DDL] {stmt}")
        else:
            bq.query(stmt).result()
    if not dry_run:
        print("Schema columns ensured across destinations, accommodations, dining, and activities.")


def infer_fallback_geo(location_slug: str, post_title: str, parent_region_slug: str) -> Dict[str, object]:
    """Deterministic fallback for any new destination not in KNOWN_DESTINATIONS."""
    region_map = {
        "north-america": "North America",
        "europe": "Europe",
        "asia": "Asia",
        "latin-america": "Caribbean & Latin America",
        "caribbean": "Caribbean & Latin America",
        "oceania": "South Pacific",
        "south-pacific": "South Pacific",
        "middle-east": "Middle East & Africa",
        "africa": "Middle East & Africa",
    }
    region = region_map.get((parent_region_slug or "").strip().lower(), "North America")
    raw_name = (post_title or location_slug).split(":")[0].strip()
    raw_name = re.sub(r"^(The Ultimate Guide to|Guide to)\s+", "", raw_name, flags=re.I)
    raw_name = re.sub(r"\s+on Points$", "", raw_name, flags=re.I).strip()
    if not raw_name:
        raw_name = location_slug.replace("-", " ").title()
    return {
        "region": region,
        "country": raw_name,
        "destination_name": raw_name,
        "destination_types": ["Major City"],
    }


def backfill_destinations(bq: bigquery.Client, dry_run: bool) -> None:
    rows = list(
        bq.query(
            f"SELECT bq_sync_id, location_slug, post_title, parent_region_slug "
            f"FROM `{PROJECT_ID}.{DATASET_ID}.destinations` ORDER BY location_slug"
        ).result()
    )
    print(f"Found {len(rows)} destination rows to backfill.")

    for row in rows:
        bq_sync_id = row["bq_sync_id"]
        slug = (row["location_slug"] or "").strip().lower()
        meta = KNOWN_DESTINATIONS.get(slug)
        if not meta:
            meta = infer_fallback_geo(slug, row["post_title"] or "", row["parent_region_slug"] or "")
            print(f"  [FALLBACK] {slug} -> {meta}")

        region = str(meta["region"])
        country = str(meta["country"])
        destination_name = str(meta["destination_name"])
        destination_types = list(meta["destination_types"])

        assert region in ALLOWED_REGIONS, f"Invalid region {region}"
        for dt in destination_types:
            assert dt in ALLOWED_DESTINATION_TYPES, f"Invalid destination_type {dt}"

        print(f"  {slug:22s} | {region:25s} | {country:20s} | {destination_name:12s} | {destination_types}")
        if dry_run:
            continue

        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("bq_sync_id", "STRING", bq_sync_id),
                bigquery.ScalarQueryParameter("region", "STRING", region),
                bigquery.ScalarQueryParameter("country", "STRING", country),
                bigquery.ScalarQueryParameter("destination_name", "STRING", destination_name),
                bigquery.ArrayQueryParameter("destination_types", "STRING", destination_types),
            ]
        )
        bq.query(
            f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations`
            SET region = @region,
                country = @country,
                destination_name = @destination_name,
                destination_types = @destination_types
            WHERE bq_sync_id = @bq_sync_id
            """,
            job_config=job_config,
        ).result()


def propagate_to_children(bq: bigquery.Client, dry_run: bool) -> None:
    for table in ("accommodations", "dining", "activities"):
        sql = f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.{table}` AS target
        USING (
            SELECT LOWER(TRIM(location_slug)) AS norm_slug, region, country, destination_name
            FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
            WHERE location_slug IS NOT NULL
        ) AS src
        ON LOWER(TRIM(target.location_slug)) = src.norm_slug
        WHEN MATCHED THEN
            UPDATE SET
                target.region = src.region,
                target.country = src.country,
                target.destination_name = src.destination_name
        """
        if dry_run:
            print(f"[DRY-RUN MERGE] Propagate region/country/destination_name -> {table}")
        else:
            job = bq.query(sql)
            job.result()
            print(f"Propagated geography to {table} (affected rows: {job.num_dml_affected_rows}).")


def verify_zero_nulls(bq: bigquery.Client) -> bool:
    all_ok = True
    for table in ("destinations", "accommodations", "dining", "activities"):
        extra_check = (
            " OR ARRAY_LENGTH(destination_types) = 0" if table == "destinations" else ""
        )
        sql = f"""
        SELECT
            COUNT(*) AS total_rows,
            COUNTIF(region IS NULL OR TRIM(region) = '' OR country IS NULL OR TRIM(country) = '' OR destination_name IS NULL OR TRIM(destination_name) = ''{extra_check}) AS bad_rows
        FROM `{PROJECT_ID}.{DATASET_ID}.{table}`
        """
        res = list(bq.query(sql).result())[0]
        total, bad = res["total_rows"], res["bad_rows"]
        status = "OK" if bad == 0 else "FAIL"
        print(f"Verify {table:15s}: total={total:3d}, null_or_empty={bad:2d} [{status}]")
        if bad > 0:
            all_ok = False
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill BigQuery geographic hierarchy.")
    parser.add_argument("--dry-run", action="store_true", help="Print changes without writing to BigQuery")
    args = parser.parse_args()

    bq = get_bigquery_client()

    print("=== Current Schema Check ===")
    cols = inspect_columns(bq)
    for t, clist in cols.items():
        geo_cols = [f"{c}({dt})" for c, dt in clist if c in ("region", "country", "destination_name", "destination_types", "location_slug", "parent_region_slug")]
        print(f"  {t:15s}: {len(clist)} columns | geo={geo_cols}")

    print("\n=== Ensuring Geography Columns ===")
    ensure_schema(bq, args.dry_run)

    print("\n=== Backfilling Destinations ===")
    backfill_destinations(bq, args.dry_run)

    print("\n=== Propagating to Accommodations, Dining, Activities ===")
    propagate_to_children(bq, args.dry_run)

    if not args.dry_run:
        print("\n=== Verifying 0 NULL Geography Rows ===")
        ok = verify_zero_nulls(bq)
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
