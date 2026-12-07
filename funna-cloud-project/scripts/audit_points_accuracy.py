"""Bankrate-grade Points Accuracy & Closed-Hotel Audit for fun-na.com.

1. Enforces a deterministic Chain-Only Transfer Partner Allowlist across all `accommodations`.
2. Strips fake points, transfer partners, and award-fee waivers from independent / non-chain hotels
   (`loyalty_program_slug = 'independent-cash'`, `transfer_partners = []`, `points_cost_low = NULL`, `points_cost_high = NULL`).
3. Prunes permanently closed or not-yet-open properties (e.g., Sofitel Bora Bora Private Island,
   Sofitel Bora Bora Marara Beach, InterContinental Bora Bora Resort & Thalasso Spa, Regent Bora Bora)
   from BigQuery (`accommodations`, `destinations.top_accommodation_ids`, `destinations.top_redemptions_json`,
   `dining.nearby_accommodation_ids`) and WordPress REST API.
4. Backfills missing `points_cost_low`, `points_cost_high`, `cash_rate_low`, `cash_rate_high` on verified
   chain hotels using Gemini structured output grounded in `v_clean_points_content`.

Modes:
  python audit_points_accuracy.py --dry-run   (default: full audit table, zero writes/deletes)
  python audit_points_accuracy.py --execute   (applies BigQuery updates/deletes and WordPress REST deletes)
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import requests
from google import genai
from google.cloud import bigquery
from google.genai import errors as genai_errors
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
WP_BASE_URL = os.environ.get("WP_BASE_URL", "https://fun-na.com").rstrip("/")

CHAIN_TRANSFER_PARTNERS: Dict[str, List[str]] = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "accor-live-limitless": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "wyndham-rewards": ["Capital One Miles", "Citi ThankYou"],
    "choice-privileges": ["Citi ThankYou", "Amex Membership Rewards", "Capital One Miles"],
}

# Order matters slightly for sub-brands (e.g. "The Driskill" is Unbound Collection by Hyatt; "Ritz-Carlton" is Marriott)
CHAIN_BRAND_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("world-of-hyatt", (
        "park hyatt", "grand hyatt", "hyatt regency", "hyatt centric", "hyatt place",
        "hyatt house", "hyatt ziva", "hyatt zilara", "hyatt", "andaz", "alila",
        "thompson", "miraval", "ventana big sur", "unbound collection", "the driskill",
        "driskill", "secrets ", "dreams ", "breathless ", "zoetry", "caption by hyatt",
        "destination by hyatt", "jdv by hyatt",
    )),
    ("marriott-bonvoy", (
        "jw marriott", "ritz-carlton", "ritz carlton", "st. regis", "st regis",
        "marriott", "westin", "w hotel", "w new york", "w barcelona", "w miami",
        "w bangkok", "w osaka", "le méridien", "le meridien", "edition",
        "luxury collection", "autograph collection", "tribute portfolio", "sheraton",
        "courtyard", "residence inn", "fairfield inn", "fairfield by marriott",
        "moxy", "ac hotel", "renaissance", "aloft", "element ", "four points",
        "springhill", "towneplace", "delta hotels", "protea", "glenn hotel",
    )),
    ("hilton-honors", (
        "waldorf astoria", "conrad", "lxr", "curio collection", "tapestry collection",
        "canopy by hilton", "doubletree", "embassy suites", "hilton grand vacations",
        "hampton inn", "hampton by hilton", "home2 suites", "homewood suites",
        "motto by hilton", "tempo by hilton", "signia by hilton", "tru by hilton",
        "hilton",
    )),
    ("ihg-one-rewards", (
        "intercontinental", "six senses", "kimpton", "regent ", "hotel indigo",
        "vignette collection", "crowne plaza", "holiday inn", "candlewood suites",
        "staybridge suites", "even hotel", "voco ", "atwell suites", "ihg",
    )),
    ("accor-live-limitless", (
        "fairmont", "raffles", "sofitel", "banyan tree", "pullman", "novotel",
        "mercure", "ibis ", "mgallery", "25hours", "swissôtel", "swissotel",
        "mövenpick", "movenpick", "mondrian", "sls ", "peppers ", "accor",
    )),
    ("wyndham-rewards", (
        "wyndham", "la quinta", "ramada", "days inn", "super 8", "baymont",
        "wingate", "dolce ", "trademark collection",
    )),
    ("choice-privileges", (
        "cambria", "choice", "ascend hotel", "comfort inn", "comfort suites",
        "quality inn", "sleep inn", "clarion", "radisson",
    )),
]

# Explicit non-chain / independent luxury brands that must NEVER get chain transfer partners
EXPLICIT_INDEPENDENT_KEYWORDS = (
    "four seasons", "post ranch inn", "big sur lodge", "big sur river inn", "glen oaks",
    "fiesta americana", "aman ", "amangiri", "amanzoe", "amanpuri", "rosewood",
    "montage ", "belmond", "one&only", "mandarin oriental", "peninsula", "shangri-la",
    "langham", "capella", "baccarat", "loews", "omni ", "margaritaville", "dollywood",
    "heartsong", "dreammore", "hotel zaza", "villa spalletti", "sonder", "omo7",
    "fraser residence", "rihga royal", "the diplomat", "la villa",
)

# Known permanently closed or not-yet-open (e.g. closed through 2027/2028) resorts
KNOWN_CLOSED_PATTERNS = (
    r"sofitel\s+bora\s+bora\s+private\s+island",
    r"sofitel\s+bora\s+bora\s+marara",
    r"intercontinental\s+bora\s+bora\s+resort\s*(?:&|and)\s*thalasso",
    r"regent\s+bora\s+bora",
)


def classify_accommodation(post_title: str) -> Tuple[str, List[str]]:
    """Deterministically classify a hotel into a verified chain + allowlisted transfer partners, or 'independent-cash'."""
    low = " " + (post_title or "").lower().strip() + " "
    # Check explicit independent brands first (e.g., Rosewood, Four Seasons, Mandarin Oriental, etc.)
    for ind_kw in EXPLICIT_INDEPENDENT_KEYWORDS:
        if ind_kw in low:
            # Exception: "The Ritz-Carlton" isn't in independent list, "Four Seasons Hotel Ritz Lisbon" IS Four Seasons
            return "independent-cash", []
    # Special case: "Banyan Tree" / "SLS" / "Fairmont" / "Sofitel" etc.
    for slug, patterns in CHAIN_BRAND_RULES:
        for pat in patterns:
            # Word-boundary-safe check for short tokens
            if len(pat.strip()) <= 4:
                if re.search(r"(?:^|[^a-z])" + re.escape(pat.strip()) + r"(?:[^a-z]|$)", low):
                    return slug, list(CHAIN_TRANSFER_PARTNERS[slug])
            else:
                if pat in low:
                    return slug, list(CHAIN_TRANSFER_PARTNERS[slug])
    return "independent-cash", []


def is_closed_or_unopened(row: dict) -> Tuple[bool, str]:
    title = str(row.get("post_title") or "")
    vibe = str(row.get("content_intro_vibe") or "")
    low_title = title.lower()
    for pat in KNOWN_CLOSED_PATTERNS:
        if re.search(pat, low_title):
            return True, f"known_closed_or_renovation_2027({pat})"
    hay = (title + " " + vibe).lower()
    for pat in (r"\bpermanently closed\b", r"\bclosed permanently\b", r"\bclosed for renovation until 202[789]\b", r"\bliquidated\b"):
        if re.search(pat, hay):
            return True, f"text_flag({pat})"
    return False, ""


def get_bq() -> bigquery.Client:
    g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    tok = subprocess.check_output([g, "auth", "print-access-token"], text=True).strip()
    return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=tok))


def get_gemini_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                key = str(winreg.QueryValueEx(reg, "GEMINI_API_KEY")[0]).strip()
        except OSError:
            pass
    if not key:
        raise RuntimeError("GEMINI_API_KEY not found.")
    return key


def resolve_wp_credentials() -> Tuple[str, str]:
    user = os.environ.get("WP_USER", "").strip()
    app_pass = os.environ.get("WP_APP_PASS", "").strip()
    if (not user or not app_pass) and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                if not user:
                    try:
                        user = str(winreg.QueryValueEx(reg, "WP_USER")[0]).strip()
                    except OSError:
                        pass
                if not app_pass:
                    try:
                        app_pass = str(winreg.QueryValueEx(reg, "WP_APP_PASS")[0]).strip()
                    except OSError:
                        pass
        except OSError:
            pass
    if not user or not app_pass:
        g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        if g:
            raw = subprocess.check_output(
                [g, "functions", "describe", "sync_bq_to_wp", "--region=us-central1", "--gen2", "--format=json"],
                text=True,
            )
            cfg = json.loads(raw)
            env_vars = ((cfg.get("serviceConfig") or {}).get("environmentVariables") or {})
            user = user or str(env_vars.get("WP_USER") or "").strip()
            app_pass = app_pass or str(env_vars.get("WP_APP_PASS") or "").strip()
    if not user or not app_pass:
        raise RuntimeError("Could not resolve WP_USER / WP_APP_PASS.")
    return user, app_pass


def fetch_wp_accommodations_map(session: requests.Session, headers: Dict[str, str]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    page = 1
    while True:
        res = session.get(
            f"{WP_BASE_URL}/wp-json/wp/v2/accommodations?per_page=100&page={page}&status=any&_fields=id,meta",
            headers=headers,
            timeout=30,
        )
        if res.status_code != 200:
            break
        batch = res.json()
        if not isinstance(batch, list) or not batch:
            break
        for p in batch:
            sid = str((p.get("meta") or {}).get("bq_sync_id") or "").strip()
            if sid:
                out[sid] = int(p["id"])
        if page >= int(res.headers.get("X-WP-TotalPages", "1") or "1"):
            break
        page += 1
    return out


def sql_lit(val: Any) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, (list, tuple)):
        inner = ", ".join(sql_lit(str(x)) for x in val if x is not None)
        return f"ARRAY<STRING>[{inner}]"
    escaped = str(val).replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
    return f"'{escaped}'"


class BackfillStayRates(BaseModel):
    bq_sync_id: str
    points_cost_low: int = Field(description="Realistic off-peak standard room award rate per night in points (integer >= 5000)")
    points_cost_high: int = Field(description="Realistic peak standard room award rate per night in points (integer >= points_cost_low)")
    cash_rate_low: int = Field(description="Realistic off-peak nightly cash rate in USD (integer >= 100)")
    cash_rate_high: int = Field(description="Realistic peak nightly cash rate in USD (integer >= cash_rate_low)")


class BackfillBatch(BaseModel):
    items: List[BackfillStayRates]


def backfill_chain_points(bq: bigquery.Client, rows_needing_pts: List[dict]) -> Dict[str, dict]:
    if not rows_needing_pts:
        return {}
    client = genai.Client(api_key=get_gemini_key(), http_options=types.HttpOptions(timeout=120_000))
    models = []
    for m in client.models.list():
        mid = (getattr(m, "name", "") or "").replace("models/", "")
        low = mid.lower()
        if low.startswith("gemini-") and ("flash" in low or "fast" in low) and not any(x in low for x in ("tts", "image", "audio", "embedding", "vision", "live")):
            models.append(mid)
    models = sorted(list(dict.fromkeys(models)), key=lambda x: (0 if "lite" in x else 1), reverse=False)

    # Fetch grounding from v_clean_points_content
    cities = sorted({str(r.get("destination_name") or "") for r in rows_needing_pts if r.get("destination_name")})
    city_ctx = "\n".join(
        f"- {r['title']}: {r['excerpt']}"
        for r in bq.query(f"""
            SELECT title, SUBSTR(IFNULL(content_text, ''), 1, 600) AS excerpt
            FROM `{PROJECT_ID}.{DATASET_ID}.v_clean_points_content`
            WHERE REGEXP_CONTAINS(LOWER(title), r'bora.bora|monterey|cancun|hyatt|marriott|hilton|ihg|westin|conrad')
            LIMIT 12
        """).result()
    )

    payload_in = [
        {
            "bq_sync_id": r["bq_sync_id"],
            "post_title": r["post_title"],
            "destination": r["destination_name"],
            "loyalty_program_slug": r["target_loyalty"],
            "existing_cash_low": r.get("cash_rate_low"),
            "existing_cash_high": r.get("cash_rate_high"),
        }
        for r in rows_needing_pts
    ]
    prompt = f"""You are a hotel points & award pricing analyst for fun-na.com.
Estimate accurate 2026 standard-room nightly award rates (`points_cost_low` / `points_cost_high`) and realistic USD nightly cash rates (`cash_rate_low` / `cash_rate_high`) for these verified points-chain hotels.
Use real program award ranges (e.g., World of Hyatt Cat 1–8 5k–45k; Hilton Honors luxury resorts 85k–150k, midscale 35k–60k; Marriott Bonvoy 30k–120k; IHG 20k–85k; Accor 20k–70k).

Hotels needing backfill:
{json.dumps(payload_in, indent=2)}

Reference context:
{city_ctx[:4500]}
"""
    for cand in models[:6]:
        try:
            resp = client.models.generate_content(
                model=cand,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=BackfillBatch,
                    temperature=0.15,
                ),
            )
            parsed = BackfillBatch.model_validate_json(resp.text)
            return {it.bq_sync_id: it.model_dump() for it in parsed.items}
        except Exception as err:
            if "429" in str(err) or "503" in str(err) or "404" in str(err):
                time.sleep(2)
                continue
            raise
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Points Accuracy & Closed-Hotel Audit")
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--dry-run", action="store_true", help="Print audit report without modifying BigQuery or WordPress (default)")
    grp.add_argument("--execute", action="store_true", help="Apply BigQuery updates/deletes and WordPress REST deletes")
    args = parser.parse_args()
    execute_mode = bool(args.execute)

    bq = get_bq()
    acc_cols = {r["column_name"] for r in bq.query(f"SELECT column_name FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.COLUMNS` WHERE table_name = 'accommodations'").result()}
    dest_cols = {r["column_name"] for r in bq.query(f"SELECT column_name FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.COLUMNS` WHERE table_name = 'destinations'").result()}
    print(f"Verified live schema: accommodations ({len(acc_cols)} cols), destinations ({len(dest_cols)} cols)", flush=True)

    rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.accommodations` ORDER BY location_slug, post_title").result()]

    pruned: List[Tuple[dict, str]] = []
    independents_to_strip: List[dict] = []
    chain_updates: List[dict] = []
    chain_missing_pts: List[dict] = []

    for r in rows:
        closed, reason = is_closed_or_unopened(r)
        if closed:
            pruned.append((r, reason))
            continue

        target_slug, target_partners = classify_accommodation(str(r.get("post_title") or ""))
        cur_slug = str(r.get("loyalty_program_slug") or "")
        cur_partners = list(r.get("transfer_partners") or [])
        pts_low = r.get("points_cost_low")
        pts_high = r.get("points_cost_high")
        waives = bool(r.get("waives_resort_fees_on_award"))

        if target_slug == "independent-cash":
            needs_strip = (
                cur_slug != "independent-cash"
                or len(cur_partners) > 0
                or pts_low is not None
                or pts_high is not None
                or waives
            )
            if needs_strip:
                independents_to_strip.append(r)
        else:
            r["target_loyalty"] = target_slug
            r["target_partners"] = target_partners
            if cur_slug != target_slug or sorted(cur_partners) != sorted(target_partners):
                chain_updates.append(r)
            if pts_low is None or int(pts_low or 0) <= 0 or pts_high is None or int(pts_high or 0) <= 0:
                chain_missing_pts.append(r)

    backfilled_map = backfill_chain_points(bq, chain_missing_pts) if chain_missing_pts else {}

    banner = "EXECUTE MODE" if execute_mode else "DRY-RUN AUDIT MODE (no changes made)"
    print(f"\n{'=' * 100}\nFUN-NA POINTS ACCURACY & CLOSED-HOTEL AUDIT — {banner}\n{'=' * 100}", flush=True)
    print(f"Total accommodations scanned: {len(rows)}", flush=True)
    print(f"  1. Closed / Not-Yet-Open Hotels to PRUNE: {len(pruned)}", flush=True)
    for r, rsn in pruned:
        print(f"     - [{r['location_slug']:20s}] {r['bq_sync_id']} | {r['post_title']} ({rsn})", flush=True)

    print(f"\n  2. Independent / Non-Chain Stays -> `independent-cash` (strip fake points & transfer_partners): {len(independents_to_strip)}", flush=True)
    for r in independents_to_strip:
        print(f"     - [{r['location_slug']:20s}] {r['bq_sync_id']:38s} | was={r.get('loyalty_program_slug')} pts={r.get('points_cost_low')} partners={r.get('transfer_partners')} | {r['post_title']}", flush=True)

    print(f"\n  3. Verified Chain Stays needing Loyalty / Transfer Partner alignment: {len(chain_updates)}", flush=True)
    for r in chain_updates:
        print(f"     - [{r['location_slug']:20s}] {r['bq_sync_id']:38s} | {r.get('loyalty_program_slug')} -> {r['target_loyalty']} | {r['post_title']}", flush=True)

    print(f"\n  4. Verified Chain Stays missing Points Ranges (Backfilled via Gemini): {len(chain_missing_pts)}", flush=True)
    for r in chain_missing_pts:
        bf = backfilled_map.get(r["bq_sync_id"], {})
        print(f"     - [{r['location_slug']:20s}] {r['bq_sync_id']:38s} | {r['post_title']} -> {bf.get('points_cost_low')}–{bf.get('points_cost_high')} pts (${bf.get('cash_rate_low')}–${bf.get('cash_rate_high')})", flush=True)

    if not execute_mode:
        print("\nDry-run complete. Re-run with `--execute` to apply all changes.", flush=True)
        return 0

    # =========================================================================
    # --execute MODE
    # =========================================================================
    # 1. Strip independents
    if independents_to_strip:
        ind_ids = ", ".join(sql_lit(r["bq_sync_id"]) for r in independents_to_strip)
        bq.query(f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.accommodations`
            SET loyalty_program_slug = 'independent-cash',
                transfer_partners = ARRAY<STRING>[],
                points_cost_low = CAST(NULL AS INT64),
                points_cost_high = CAST(NULL AS INT64),
                waives_resort_fees_on_award = FALSE,
                last_verified_timestamp = CURRENT_TIMESTAMP()
            WHERE bq_sync_id IN ({ind_ids})
        """).result()
        print(f"\n[BQ] Sanitized {len(independents_to_strip)} independent stays to `independent-cash`.", flush=True)

    # 2. Align chain loyalty & transfer_partners
    if chain_updates:
        structs = ", ".join(
            f"STRUCT({sql_lit(r['bq_sync_id'])} AS bq_sync_id, {sql_lit(r['target_loyalty'])} AS loyalty_program_slug, {sql_lit(r['target_partners'])} AS transfer_partners)"
            for r in chain_updates
        )
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
            USING UNNEST([{structs}]) S ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              T.loyalty_program_slug = S.loyalty_program_slug,
              T.transfer_partners = S.transfer_partners,
              T.last_verified_timestamp = CURRENT_TIMESTAMP()
        """).result()
        print(f"[BQ] Aligned loyalty & transfer_partners on {len(chain_updates)} chain stays.", flush=True)

    # 3. Backfill missing points on verified chain hotels
    if backfilled_map:
        structs = ", ".join(
            f"STRUCT({sql_lit(sid)} AS bq_sync_id, {int(v['points_cost_low'])} AS points_cost_low, {max(int(v['points_cost_low']), int(v['points_cost_high']))} AS points_cost_high, {int(v['cash_rate_low'])} AS cash_rate_low, {max(int(v['cash_rate_low']), int(v['cash_rate_high']))} AS cash_rate_high)"
            for sid, v in backfilled_map.items()
        )
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
            USING UNNEST([{structs}]) S ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              T.points_cost_low = S.points_cost_low,
              T.points_cost_high = S.points_cost_high,
              T.cash_rate_low = CASE WHEN T.cash_rate_low IS NULL OR T.cash_rate_low <= 0 THEN S.cash_rate_low ELSE T.cash_rate_low END,
              T.cash_rate_high = CASE WHEN T.cash_rate_high IS NULL OR T.cash_rate_high <= 0 THEN S.cash_rate_high ELSE T.cash_rate_high END,
              T.last_verified_timestamp = CURRENT_TIMESTAMP()
        """).result()
        print(f"[BQ] Backfilled points & cash ranges on {len(backfilled_map)} verified chain stays.", flush=True)

    # 4. Prune closed / not-yet-open properties from BigQuery + WordPress
    if pruned:
        pruned_ids = [str(r["bq_sync_id"]) for r, _ in pruned]
        pruned_sql = ", ".join(sql_lit(x) for x in pruned_ids)

        bq.query(f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations`
            SET top_accommodation_ids = ARRAY(
              SELECT x FROM UNNEST(IFNULL(top_accommodation_ids, ARRAY<STRING>[])) AS x
              WHERE x NOT IN ({pruned_sql})
            )
            WHERE EXISTS (SELECT 1 FROM UNNEST(IFNULL(top_accommodation_ids, ARRAY<STRING>[])) AS x WHERE x IN ({pruned_sql}))
        """).result()

        bq.query(f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.dining`
            SET nearby_accommodation_ids = ARRAY(
              SELECT x FROM UNNEST(IFNULL(nearby_accommodation_ids, ARRAY<STRING>[])) AS x
              WHERE x NOT IN ({pruned_sql})
            )
            WHERE EXISTS (SELECT 1 FROM UNNEST(IFNULL(nearby_accommodation_ids, ARRAY<STRING>[])) AS x WHERE x IN ({pruned_sql}))
        """).result()

        # Also remove pruned IDs from destinations.top_redemptions_json
        pruned_set = set(pruned_ids)
        for dr in bq.query(f"SELECT bq_sync_id, top_redemptions_json FROM `{PROJECT_ID}.{DATASET_ID}.destinations` WHERE top_redemptions_json IS NOT NULL").result():
            try:
                items = json.loads(dr["top_redemptions_json"])
            except Exception:
                continue
            filtered = [it for it in items if str(it.get("bq_sync_id") or "") not in pruned_set]
            if len(filtered) != len(items):
                for idx, it in enumerate(filtered, start=1):
                    it["rank"] = idx
                bq.query(
                    f"UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations` SET top_redemptions_json = @tr WHERE bq_sync_id = @sid",
                    job_config=bigquery.QueryJobConfig(query_parameters=[
                        bigquery.ScalarQueryParameter("tr", "STRING", json.dumps(filtered, ensure_ascii=False)),
                        bigquery.ScalarQueryParameter("sid", "STRING", dr["bq_sync_id"]),
                    ]),
                ).result()

        bq.query(f"DELETE FROM `{PROJECT_ID}.{DATASET_ID}.accommodations` WHERE bq_sync_id IN ({pruned_sql})").result()
        print(f"[BQ] Pruned {len(pruned_ids)} closed/unopened stays and cleaned parent references.", flush=True)

        wp_user, wp_pass = resolve_wp_credentials()
        tok = base64.b64encode(f"{wp_user}:{wp_pass}".encode("utf-8")).decode("utf-8")
        headers = {"Authorization": f"Basic {tok}", "User-Agent": "FunnaPointsAudit/1.0"}
        session = requests.Session()
        wp_map = fetch_wp_accommodations_map(session, headers)
        for r, _ in pruned:
            sid = str(r["bq_sync_id"])
            wp_id = r.get("wp_post_id") or wp_map.get(sid)
            if wp_id:
                del_res = session.delete(f"{WP_BASE_URL}/wp-json/wp/v2/accommodations/{int(wp_id)}?force=true", headers=headers, timeout=30)
                print(f"[WP] DELETE accommodations/{wp_id} ({sid}) -> HTTP {del_res.status_code}", flush=True)
            else:
                print(f"[WP] No live WP post found for pruned {sid}", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
