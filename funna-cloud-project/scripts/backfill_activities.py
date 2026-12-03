"""Schema upgrade, Gemini logistics standardization/backfill, and ST_DISTANCE nearby dining linker for activities.

1. Ensures `activities` has all required columns (`is_family_friendly`, `best_time_of_day`, etc.).
2. Enriches & standardizes all `activities` rows in batches using the newest fast Gemini model on GEMINI_API_KEY,
   grounded in `content_review` + `wikivoyage_listings`:
     - `activity_type`: 1-2 values strictly from:
         'Outdoor & Nature', 'Museums & Culture', 'Food & Drink',
         'Family & Kids', 'Tours & Cruises', 'Nightlife & Shows'
     - `intensity_level`: 'Relaxed' | 'Moderate' | 'Active'
     - `best_time_of_day`: 'Morning' | 'Afternoon' | 'Sunset / Evening' | 'Anytime'
     - `is_family_friendly`, `is_stroller_friendly`, `needs_advance_booking`, `duration_hours`,
       `minimum_age`, `cash_cost_adult`, `cash_cost_child`, `included_in_cost`, `insider_tips`
3. Deterministically populates `nearby_dining_ids` via BigQuery ST_DISTANCE (closest 3 dining spots
   in same `location_slug` within 5 km, falling back to top 3 by `source_consensus_count`).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from typing import Dict, List, Literal

from google import genai
from google.cloud import bigquery
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"

ALLOWED_ACTIVITY_TYPES = (
    "Outdoor & Nature",
    "Museums & Culture",
    "Food & Drink",
    "Family & Kids",
    "Tours & Cruises",
    "Nightlife & Shows",
)
ALLOWED_INTENSITIES = ("Relaxed", "Moderate", "Active")
ALLOWED_TIMES = ("Morning", "Afternoon", "Sunset / Evening", "Anytime")


class ActivityEnrichmentItem(BaseModel):
    bq_sync_id: str = Field(description="Exact bq_sync_id from the input batch")
    activity_type: List[Literal[
        "Outdoor & Nature",
        "Museums & Culture",
        "Food & Drink",
        "Family & Kids",
        "Tours & Cruises",
        "Nightlife & Shows",
    ]] = Field(description="1 or 2 standardized categories that best fit this activity")
    intensity_level: Literal["Relaxed", "Moderate", "Active"] = Field(description="Physical pacing level")
    best_time_of_day: Literal["Morning", "Afternoon", "Sunset / Evening", "Anytime"] = Field(description="Ideal time of day to experience this activity")
    is_family_friendly: bool = Field(description="True if suitable and enjoyable for families with children")
    is_stroller_friendly: bool = Field(description="True if accessible with a stroller (paved/flat/elevators)")
    needs_advance_booking: bool = Field(description="True if timed tickets or advance reservations are recommended")
    duration_hours: float = Field(description="Typical duration in hours (e.g. 1.5, 2.5, 4.0)")
    minimum_age: int = Field(description="Minimum recommended age in years (0 for all ages)")
    cash_cost_adult: int = Field(description="Typical adult entry/ticket cost in USD integer (0 if free)")
    cash_cost_child: int = Field(description="Typical child entry/ticket cost in USD integer (0 if free)")
    included_in_cost: List[str] = Field(description="2 to 4 concise items included (e.g. 'General Admission', 'Audio Guide', 'Scenic Boat Ride')")
    insider_tips: str = Field(description="1-2 sentence practical timing, ticket, or crowd-skipping tip")


class ActivityBatchPayload(BaseModel):
    items: List[ActivityEnrichmentItem]


def log(msg: str) -> None:
    print(msg, flush=True)


def get_env_key(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if not val and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                val = str(winreg.QueryValueEx(reg, name)[0]).strip()
        except OSError:
            val = ""
    return val


def get_bq() -> bigquery.Client:
    g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    tok = subprocess.check_output([g, "auth", "print-access-token"], text=True).strip()
    return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=tok))


def sql_lit(v) -> str:
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(sql_lit(str(x)) for x in v) + "]"
    s = str(v or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
    return f"'{s}'"


def pick_models(client: genai.Client) -> List[str]:
    avail = []
    for m in client.models.list():
        name = (getattr(m, "name", "") or "").replace("models/", "")
        acts = getattr(m, "supported_actions", None) or []
        if "gemini" in name.lower() and (not acts or "generateContent" in acts):
            avail.append(name)
    preferred = [
        "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite",
        "gemini-2.5-flash", "gemini-2.0-flash",
    ]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m and m not in ordered:
            ordered.append(m)
    return ordered[:4] or ["gemini-2.5-flash"]


def ensure_schema(bq: bigquery.Client) -> None:
    alters = [
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS activity_type ARRAY<STRING>",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS duration_hours FLOAT64",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS intensity_level STRING",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS minimum_age INT64",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS is_stroller_friendly BOOL",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS is_family_friendly BOOL",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS cash_cost_adult INT64",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS cash_cost_child INT64",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS needs_advance_booking BOOL",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS included_in_cost ARRAY<STRING>",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS insider_tips STRING",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS best_time_of_day STRING",
        "ALTER TABLE `fun-na.travel_data.activities` ADD COLUMN IF NOT EXISTS nearby_dining_ids ARRAY<STRING>",
    ]
    for stmt in alters:
        bq.query(stmt).result()
    log("Verified/added all required columns on fun-na.travel_data.activities.")


def fetch_wv_lookup(bq: bigquery.Client) -> Dict[str, str]:
    """Load concise see/do notes by lowercase listing name for grounding."""
    lookup: Dict[str, str] = {}
    try:
        q = """
            SELECT LOWER(TRIM(name)) AS k, SUBSTR(content, 1, 240) AS note, price, hours
            FROM `fun-na.travel_data.wikivoyage_listings`
            WHERE listing_type IN ('see', 'do') AND name IS NOT NULL AND content IS NOT NULL
            LIMIT 4000
        """
        for r in bq.query(q).result():
            k = str(r["k"] or "")
            if k and k not in lookup:
                bits = [str(r["note"] or "")]
                if r["price"]:
                    bits.append(f"price={r['price']}")
                if r["hours"]:
                    bits.append(f"hours={r['hours']}")
                lookup[k] = " | ".join(bits)
    except Exception as e:
        log(f"Note: wikivoyage_listings lookup skipped ({e})")
    return lookup


def enrich_batch(client: genai.Client, models: List[str], batch: List[dict], wv_map: Dict[str, str]) -> Dict[str, ActivityEnrichmentItem]:
    lines = []
    for r in batch:
        title_short = str(r["post_title"] or "").split(":")[0].strip().lower()
        wv_note = wv_map.get(title_short, "")
        lines.append(
            f"- id={r['bq_sync_id']} | title={r['post_title']} | city={r['destination_name']} | "
            f"existing_types={r['activity_type']} | dur={r['duration_hours']} | intensity={r['intensity_level']} | "
            f"adult=${r['cash_cost_adult']} | child=${r['cash_cost_child']} | min_age={r['minimum_age']} | "
            f"stroller={r['is_stroller_friendly']} | adv_book={r['needs_advance_booking']} | "
            f"included={r['included_in_cost']} | review={str(r['content_review'] or '')[:220]} | "
            f"tips={str(r['insider_tips'] or '')[:160]}"
            + (f" | wikivoyage={wv_note}" if wv_note else "")
        )

    prompt = (
        "Standardize and enrich these travel activities for fun-na.com.\n"
        "Rules:\n"
        "1. activity_type: 1 or 2 values STRICTLY from ['Outdoor & Nature', 'Museums & Culture', 'Food & Drink', 'Family & Kids', 'Tours & Cruises', 'Nightlife & Shows'].\n"
        "2. intensity_level: STRICTLY 'Relaxed', 'Moderate', or 'Active'.\n"
        "3. best_time_of_day: STRICTLY 'Morning', 'Afternoon', 'Sunset / Evening', or 'Anytime'.\n"
        "4. Preserve accurate existing duration_hours, cash_cost_adult, cash_cost_child, included_in_cost, and insider_tips when already sensible; fill in realistic grounded values when missing/empty.\n\n"
        "Batch:\n" + "\n".join(lines)
    )

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.15,
                        response_mime_type="application/json",
                        response_schema=ActivityBatchPayload,
                    ),
                )
                parsed = ActivityBatchPayload.model_validate_json(resp.text)
                return {it.bq_sync_id: it for it in parsed.items}
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(3 * (attempt + 1))
                    continue
                break
    return {}


def main() -> int:
    api_key = get_env_key("GEMINI_API_KEY")
    if not api_key:
        log("ERROR: GEMINI_API_KEY missing")
        return 1

    bq = get_bq()
    ensure_schema(bq)

    client = genai.Client(api_key=api_key)
    models = pick_models(client)
    log(f"Using Gemini models: {models}")

    wv_map = fetch_wv_lookup(bq)
    rows = [dict(r) for r in bq.query(f"""
        SELECT bq_sync_id, post_title, destination_name, location_slug, activity_type,
               duration_hours, intensity_level, minimum_age, is_stroller_friendly,
               is_family_friendly, cash_cost_adult, cash_cost_child, needs_advance_booking,
               included_in_cost, insider_tips, best_time_of_day, content_review
        FROM `{PROJECT_ID}.{DATASET_ID}.activities`
        ORDER BY location_slug, bq_sync_id
    """).result()]

    # Filter rows needing standardization or missing any logistics field
    needs_work = []
    for r in rows:
        cur_types = list(r.get("activity_type") or [])
        types_ok = 1 <= len(cur_types) <= 2 and all(t in ALLOWED_ACTIVITY_TYPES for t in cur_types)
        inten_ok = r.get("intensity_level") in ALLOWED_INTENSITIES
        time_ok = r.get("best_time_of_day") in ALLOWED_TIMES
        fam_ok = r.get("is_family_friendly") is not None
        dur_ok = r.get("duration_hours") is not None and float(r.get("duration_hours") or 0) > 0
        cost_ok = r.get("cash_cost_adult") is not None
        book_ok = r.get("needs_advance_booking") is not None
        inc_ok = len(r.get("included_in_cost") or []) > 0
        tips_ok = bool(str(r.get("insider_tips") or "").strip())
        if not (types_ok and inten_ok and time_ok and fam_ok and dur_ok and cost_ok and book_ok and inc_ok and tips_ok):
            needs_work.append(r)

    log(f"Total activities: {len(rows)} | needing logistics standardization/backfill: {len(needs_work)}")

    updates = []
    batch_size = 15
    for start in range(0, len(needs_work), batch_size):
        batch = needs_work[start:start + batch_size]
        enriched_map = enrich_batch(client, models, batch, wv_map)
        for r in batch:
            sid = r["bq_sync_id"]
            it = enriched_map.get(sid)
            if it:
                act_types = [t for t in it.activity_type if t in ALLOWED_ACTIVITY_TYPES][:2] or ["Museums & Culture"]
                dur = float(r["duration_hours"]) if (r["duration_hours"] and float(r["duration_hours"]) > 0) else round(max(0.5, float(it.duration_hours)), 1)
                adult_cost = int(r["cash_cost_adult"]) if r["cash_cost_adult"] is not None else max(0, int(it.cash_cost_adult))
                child_cost = int(r["cash_cost_child"]) if r["cash_cost_child"] is not None else max(0, int(it.cash_cost_child))
                min_age = int(r["minimum_age"]) if r["minimum_age"] is not None else max(0, int(it.minimum_age))
                inc = list(r["included_in_cost"]) if (r["included_in_cost"] and len(r["included_in_cost"]) > 0) else [s.strip() for s in it.included_in_cost if s.strip()][:4]
                tips = str(r["insider_tips"]).strip() if str(r["insider_tips"] or "").strip() else it.insider_tips.strip()
                updates.append({
                    "bq_sync_id": sid,
                    "activity_type": act_types,
                    "duration_hours": dur,
                    "intensity_level": it.intensity_level,
                    "minimum_age": min_age,
                    "is_stroller_friendly": bool(r["is_stroller_friendly"]) if r["is_stroller_friendly"] is not None else bool(it.is_stroller_friendly),
                    "is_family_friendly": bool(it.is_family_friendly),
                    "cash_cost_adult": adult_cost,
                    "cash_cost_child": child_cost,
                    "needs_advance_booking": bool(r["needs_advance_booking"]) if r["needs_advance_booking"] is not None else bool(it.needs_advance_booking),
                    "included_in_cost": inc,
                    "insider_tips": tips,
                    "best_time_of_day": it.best_time_of_day,
                })
        log(f"  Processed {min(start + batch_size, len(needs_work))}/{len(needs_work)} activities (prepared={len(updates)})")

    for start in range(0, len(updates), 60):
        chunk = updates[start:start + 60]
        selects = [
            f"""SELECT
                {sql_lit(u['bq_sync_id'])} AS bq_sync_id,
                {sql_lit(u['activity_type'])} AS activity_type,
                CAST({u['duration_hours']} AS FLOAT64) AS duration_hours,
                {sql_lit(u['intensity_level'])} AS intensity_level,
                CAST({u['minimum_age']} AS INT64) AS minimum_age,
                {sql_lit(u['is_stroller_friendly'])} AS is_stroller_friendly,
                {sql_lit(u['is_family_friendly'])} AS is_family_friendly,
                CAST({u['cash_cost_adult']} AS INT64) AS cash_cost_adult,
                CAST({u['cash_cost_child']} AS INT64) AS cash_cost_child,
                {sql_lit(u['needs_advance_booking'])} AS needs_advance_booking,
                {sql_lit(u['included_in_cost'])} AS included_in_cost,
                {sql_lit(u['insider_tips'])} AS insider_tips,
                {sql_lit(u['best_time_of_day'])} AS best_time_of_day
            """
            for u in chunk
        ]
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
            USING ({' UNION ALL '.join(selects)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
                T.activity_type = S.activity_type,
                T.duration_hours = S.duration_hours,
                T.intensity_level = S.intensity_level,
                T.minimum_age = S.minimum_age,
                T.is_stroller_friendly = S.is_stroller_friendly,
                T.is_family_friendly = S.is_family_friendly,
                T.cash_cost_adult = S.cash_cost_adult,
                T.cash_cost_child = S.cash_cost_child,
                T.needs_advance_booking = S.needs_advance_booking,
                T.included_in_cost = S.included_in_cost,
                T.insider_tips = S.insider_tips,
                T.best_time_of_day = S.best_time_of_day
        """).result()
        log(f"  Merged enrichment chunk {start // 60 + 1} ({len(chunk)} rows)")

    # Deterministic ST_DISTANCE nearby_dining_ids (closest 3 within 5 km in same location_slug, fallback to top 3 by source_consensus_count)
    log("Computing deterministic ST_DISTANCE nearby_dining_ids (within 5 km, fallback to top consensus)...")
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
        USING (
            WITH geo_matches AS (
                SELECT
                    a.bq_sync_id,
                    ARRAY_AGG(d.bq_sync_id ORDER BY ST_DISTANCE(ST_GEOGPOINT(a.longitude, a.latitude), ST_GEOGPOINT(d.longitude, d.latitude)) ASC LIMIT 3) AS gps_ids
                FROM `{PROJECT_ID}.{DATASET_ID}.activities` a
                JOIN `{PROJECT_ID}.{DATASET_ID}.dining` d
                  ON a.location_slug = d.location_slug
                WHERE a.latitude IS NOT NULL AND a.longitude IS NOT NULL
                  AND d.latitude IS NOT NULL AND d.longitude IS NOT NULL
                  AND ABS(a.latitude) <= 90 AND ABS(a.longitude) <= 180
                  AND ABS(d.latitude) <= 90 AND ABS(d.longitude) <= 180
                  AND NOT (a.latitude = 0 AND a.longitude = 0)
                  AND NOT (d.latitude = 0 AND d.longitude = 0)
                  AND ST_DISTANCE(ST_GEOGPOINT(a.longitude, a.latitude), ST_GEOGPOINT(d.longitude, d.latitude)) <= 5000
                GROUP BY a.bq_sync_id
            ),
            fallback_matches AS (
                SELECT
                    a.bq_sync_id,
                    ARRAY_AGG(d.bq_sync_id ORDER BY IFNULL(d.source_consensus_count, 1) DESC, d.bq_sync_id ASC LIMIT 3) AS fb_ids
                FROM `{PROJECT_ID}.{DATASET_ID}.activities` a
                JOIN `{PROJECT_ID}.{DATASET_ID}.dining` d
                  ON a.location_slug = d.location_slug
                GROUP BY a.bq_sync_id
            )
            SELECT
                a.bq_sync_id,
                CASE
                    WHEN ARRAY_LENGTH(g.gps_ids) >= 1 THEN g.gps_ids
                    ELSE IFNULL(f.fb_ids, ARRAY<STRING>[])
                END AS best_dining_ids
            FROM `{PROJECT_ID}.{DATASET_ID}.activities` a
            LEFT JOIN geo_matches g ON a.bq_sync_id = g.bq_sync_id
            LEFT JOIN fallback_matches f ON a.bq_sync_id = f.bq_sync_id
        ) S
        ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET T.nearby_dining_ids = S.best_dining_ids
    """).result()

    # Final check
    summary = dict(list(bq.query(f"""
        SELECT
            COUNT(*) AS total,
            COUNTIF(ARRAY_LENGTH(activity_type) > 0) AS has_type,
            COUNTIF(intensity_level IN ('Relaxed', 'Moderate', 'Active')) AS std_intensity,
            COUNTIF(best_time_of_day IS NOT NULL) AS has_best_time,
            COUNTIF(is_family_friendly IS NOT NULL) AS has_family,
            COUNTIF(ARRAY_LENGTH(nearby_dining_ids) > 0) AS has_nearby_dining
        FROM `{PROJECT_ID}.{DATASET_ID}.activities`
    """).result())[0])
    log(f"BACKFILL COMPLETE: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
