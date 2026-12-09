#!/usr/bin/env python3
"""
Phase 1 Accuracy, Compliance & Legacy Data Cleanup for fun-na.com.

Reconciles BigQuery (`fun-na.travel_data`) and WordPress REST CPT posts across:
  1. Credit Card Offer Terms (preserving every live external personal `referral_url`).
  2. Outdated & Imminent Loyalty Transfer Claims (Atmos Rewards merger + Hyatt 2026/2027 ratios).
  3. Deterministic `AIRLINE_TRANSFER_RULES` & full editorial `post_title` on `airlines` + `flight_routes`.
  4. Pruning permanently closed venues, deduplicating normalized base names & orphaned WP posts,
     and enforcing the Independent Hotel (`independent-cash`) guardrail.
  5. Clean human-readable slugs & editorial titles across all WordPress CPT posts.

Usage:
  python reconcile_compliance_and_data.py --dry-run
  python reconcile_compliance_and_data.py --execute
"""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

import google.auth
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery
from google.oauth2.credentials import Credentials

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_points_accuracy import CHAIN_TRANSFER_PARTNERS, classify_accommodation
from populate_destination_graph import (
    AIRLINE_SHORT_LABELS,
    AIRLINE_TRANSFER_RULES,
    DATASET_ID,
    PROJECT_ID,
    build_route_editorial_title,
    resolve_airline_transfer_partners,
    sql_lit,
)
from update_card_referrals import (
    AMEX_TRANSFER_PARTNERS,
    BILT_TRANSFER_PARTNERS,
    CHASE_TRANSFER_PARTNERS,
    build_referral_cards,
)


AIRLINE_SLUG_NAMES: Dict[str, str] = {
    "UA": "united",
    "DL": "delta",
    "AA": "american",
    "WN": "southwest",
    "B6": "jetblue",
    "AS": "alaska",
    "HA": "hawaiian",
    "AC": "aircanada",
    "AF": "airfrance",
    "KL": "klm",
    "BA": "british",
    "VS": "virgin",
    "IB": "iberia",
    "NH": "ana",
    "JL": "jal",
    "CX": "cathay",
    "SQ": "singapore",
    "QR": "qatar",
    "EK": "emirates",
    "NZ": "airnz",
    "QF": "qantas",
    "TN": "airtahiti",
}

# Permanently closed or exited-chain starter-city venues verified in audit
CLOSED_VENUES_BY_TABLE: Dict[str, Dict[str, str]] = {
    "dining": {
        "dining_maui_lahaina_grill_lahaina": "Lahaina Grill (permanently closed after Aug 2023 Lahaina wildfire)",
        "dining_cancun_capt_morgans_seafood": "Captain's Cove Cancun (permanently closed July 2023)",
        "dining_cancun_tempus_cancun": "Tempo by Martin Berasategui Cancun (permanently closed)",
    },
    "accommodations": {
        "acc_cancun_four_seasons_resort_cancun": "Four Seasons Resort Cancun (non-existent / closed property)",
        "acc_paris_the_westin_paris_vendome": "The Westin Paris - Vendome (permanently closed April 2025 & exited Marriott)",
        "acc_kauai_st_regis_princeville_resort": "St. Regis Princeville Resort (closed & rebranded to independent 1 Hotel Hanalei Bay)",
        "acc_cancun_ritz_carlton_cancun_resort": "The Ritz-Carlton Cancun (exited Marriott & rebranded to Kempinski Hotel Cancun)",
    },
    "activities": {},
}

# Explicit duplicate pairs -> loser_sync_id: winner_sync_id
EXPLICIT_DUPLICATE_REMAP: Dict[str, Dict[str, str]] = {
    "accommodations": {
        "acc_orlando_doubletree_universal_orlando_7": "acc_orlando_doubletree_universal_orlando",
        "acc_intercontinental_willard_dc": "acc_washington_willard_intercontinental",
    },
    "dining": {},
    "activities": {
        "act_molokini_snorkel": "act_maui_molokini_crater_snorkeling",
    },
}

# Genuine chain properties whose brand name omitted "Hyatt" in short title
VERIFIED_CHAIN_RESTORES: Dict[str, Dict[str, Any]] = {
    "thompson_cape_01": {
        "post_title": "The Cape, a Thompson Hotel: Cabo Oceanfront Luxury on World of Hyatt Points",
        "seo_meta_title": "The Cape, a Thompson Hotel Review | Cabo Hyatt Points Guide",
        "loyalty_program_slug": "world-of-hyatt",
        "category_tier": "Category 7",
        "points_cost_low": 25000,
        "points_cost_high": 35000,
        "transfer_partners": ["Chase Ultimate Rewards", "Bilt Rewards"],
        "waives_resort_fees_on_award": True,
    },
    "acc_impression_isla_mujeres_secrets": {
        "post_title": "Impression Isla Mujeres by Secrets: All-Inclusive Island Sanctuary on Hyatt Points",
        "seo_meta_title": "Impression Isla Mujeres by Secrets | Hyatt All-Inclusive Guide",
        "loyalty_program_slug": "world-of-hyatt",
        "category_tier": "All-Inclusive Category F",
        "points_cost_low": 42000,
        "points_cost_high": 58000,
        "transfer_partners": ["Chase Ultimate Rewards", "Bilt Rewards"],
        "waives_resort_fees_on_award": True,
    },
    "alila_ventana_01": {
        "post_title": "Alila Ventana Big Sur: All-Inclusive Redwood Sanctuary on World of Hyatt Points",
        "seo_meta_title": "Alila Ventana Big Sur Review | All-Inclusive Hyatt Cat 8 Guide",
        "loyalty_program_slug": "world-of-hyatt",
        "category_tier": "Category 8 (All-Inclusive)",
        "points_cost_low": 35000,
        "points_cost_high": 45000,
        "transfer_partners": ["Chase Ultimate Rewards", "Bilt Rewards"],
        "waives_resort_fees_on_award": True,
    },
}

# All 19 flagship cards now carry verified external personal-referral or direct-issuer URLs via build_referral_cards()
INACTIVE_CARD_FIXES: Dict[str, Dict[str, Any]] = {}

# Clean destination flight & hotel sweet spot copy fixes
DESTINATION_TEXT_OVERRIDES: Dict[str, Dict[str, str]] = {
    "dest_maui_01": {
        "flight_points_sweet_spots": (
            "Transfer Bilt Rewards 1:1 to Atmos Rewards (the unified Alaska Airlines & Hawaiian Airlines loyalty program) "
            "for nonstop West Coast and East Coast flights into Kahului (OGG), or move Chase Ultimate Rewards and Bilt 1:1 "
            "to United MileagePlus for one-ticket mainland awards."
        ),
    },
    "dest_honolulu": {
        "flight_points_sweet_spots": (
            "Transfer Bilt Rewards 1:1 to Atmos Rewards (Alaska Airlines & Hawaiian Airlines) for nonstop flights into Honolulu (HNL), "
            "use British Airways Avios on American Airlines from the West Coast, or transfer Chase and Bilt 1:1 to United MileagePlus "
            "and Citi ThankYou 1:1 to American AAdvantage."
        ),
    },
    "dest_austin": {
        "hotel_points_sweet_spots": (
            "Austin is a standout city for World of Hyatt redemptions at Hyatt Regency Austin, Thompson Austin, and The Driskill—"
            "transfer Chase Sapphire Reserve® points 1:1 (Chase Sapphire Preferred® transfers at 4:3) or Bilt Rewards points 1:1 through "
            "Dec 31, 2026 (4:3 starting Jan 1, 2027), with destination fees waived on award stays. Marriott Bonvoy and Hilton Honors also "
            "offer strong downtown coverage for free night certificates."
        ),
    },
    "dest_chicago": {
        "hotel_points_sweet_spots": (
            "Maximize World of Hyatt points at Hyatt Regency Chicago, Thompson Chicago, or Park Hyatt Chicago along the Magnificent Mile. "
            "Chase Sapphire Reserve® transfers 1:1 to Hyatt (Sapphire Preferred® transfers at 4:3), and Bilt Rewards transfers 1:1 through "
            "Dec 31, 2026 (4:3 starting Jan 1, 2027), waiving destination fees during peak convention weeks."
        ),
    },
    "dest_christchurch_nz": {
        "flight_points_sweet_spots": (
            "Transfer Chase Ultimate Rewards or Bilt Rewards 1:1 to United MileagePlus—or move Chase, Amex, Bilt, or Capital One to Air Canada "
            "Aeroplan—for Star Alliance flights into Christchurch (CHC). For Oneworld and domestic hops, transfer Amex, Citi, or Capital One "
            "to Qantas Frequent Flyer, Citi 1:1 to American AAdvantage, or Bilt 1:1 to Atmos Rewards."
        ),
    },
    "dest_rotorua_nz": {
        "flight_points_sweet_spots": (
            "Fly into Auckland (AKL) on Star Alliance awards by transferring Chase or Bilt 1:1 to United MileagePlus, or Chase, Amex, Bilt, "
            "and Capital One to Air Canada Aeroplan. Connect south to Rotorua (ROT) via Air New Zealand regional service or Qantas/Oneworld "
            "awards using Amex, Citi, or Capital One to Qantas and Bilt 1:1 to Atmos Rewards."
        ),
    },
    "dest_queenstown_nz": {
        "flight_points_sweet_spots": (
            "Transfer Chase or Bilt 1:1 to United MileagePlus—or Chase, Amex, Bilt, and Capital One to Air Canada Aeroplan—for Star Alliance "
            "routings into Queenstown (ZQN) via Auckland or San Francisco. For trans-Tasman and Oneworld options, transfer Amex, Citi, or "
            "Capital One to Qantas, Citi 1:1 to American AAdvantage, or Bilt 1:1 to Atmos Rewards."
        ),
    },
    "dest_auckland_nz": {
        "flight_points_sweet_spots": (
            "Transfer Chase or Bilt 1:1 to United MileagePlus—or Chase, Amex, Bilt, and Capital One to Air Canada Aeroplan—for nonstop Star "
            "Alliance flights into Auckland (AKL). For Oneworld routings on Qantas and American, transfer Citi 1:1 to AAdvantage, Bilt 1:1 "
            "to Atmos Rewards, or Amex, Citi, and Capital One to Qantas Frequent Flyer."
        ),
    },
    "dest_wellington_nz": {
        "flight_points_sweet_spots": (
            "Book Star Alliance awards into Wellington (WLG) via Auckland by transferring Chase or Bilt 1:1 to United MileagePlus, or Chase, "
            "Amex, Bilt, and Capital One to Air Canada Aeroplan. Oneworld travelers can connect via Sydney or Auckland using Citi 1:1 to "
            "AAdvantage, Bilt 1:1 to Atmos Rewards, or Amex, Citi, and Capital One to Qantas."
        ),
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
        token = subprocess.check_output([gcloud_bin, "auth", "print-access-token"], text=True).strip()
        return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=token))


def get_wp_auth() -> Tuple[str, Dict[str, str]]:
    """Fetch WP REST credentials from env or sync_bq_to_wp Gen2 config (never prints secrets)."""
    wp_base = os.environ.get("WP_BASE_URL", "").strip()
    wp_user = os.environ.get("WP_USER", "").strip()
    wp_pass = os.environ.get("WP_APP_PASS", "").strip()

    if not (wp_base and wp_user and wp_pass):
        gcloud_bin = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        out = subprocess.check_output(
            [
                gcloud_bin,
                "functions",
                "describe",
                "sync_bq_to_wp",
                "--region=us-central1",
                "--gen2",
                f"--project={PROJECT_ID}",
                "--quiet",
                "--format=json",
            ],
            text=True,
        )
        env_vars = ((json.loads(out).get("serviceConfig") or {}).get("environmentVariables") or {})
        wp_base = (wp_base or env_vars.get("WP_BASE_URL") or "https://fun-na.com").rstrip("/")
        wp_user = wp_user or env_vars.get("WP_USER") or ""
        wp_pass = wp_pass or env_vars.get("WP_APP_PASS") or ""

    token = base64.b64encode(f"{wp_user}:{wp_pass}".encode("utf-8")).decode("utf-8")
    headers = {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json",
        "User-Agent": "FunnaComplianceReconciler/1.0",
    }
    return wp_base, headers


def is_external_referral_url(url: Optional[str]) -> bool:
    u = str(url or "").strip()
    if not u.lower().startswith("https://"):
        return False
    low = u.lower()
    if "fun-na.com" in low or "/contact" in low:
        return False
    return True


def clean_kebab(text: str) -> str:
    norm = unicodedata.normalize("NFKD", html.unescape(str(text or "")))
    ascii_text = norm.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    # Strip trailing -01 / -02 zero-padded numeric DB suffixes
    slug = re.sub(r"-0\d+$", "", slug).strip("-")
    return slug


def normalize_venue_base(title: str) -> str:
    t = html.unescape(re.sub(r"<[^>]+>", "", str(title or "")))
    t = re.split(r"\s*[:|–—]\s*|\s+-\s+", t)[0].strip().lower()
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"\b(the|a|an)\b", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    while True:
        nxt = re.sub(
            r"\s+(hotel|resort|spa|and spa|suites|and suites|inn|lodge|restaurant|bistro|cafe|bar|grill)$",
            "",
            t,
        ).strip()
        if nxt == t or not nxt:
            break
        t = nxt
    return t


def clean_independent_hotel_title(title: str) -> str:
    """Remove misleading 'on ... Points' claims from independent-cash hotel titles."""
    t = str(title or "").strip()
    if not t:
        return t
    cleaned = re.sub(
        r"\s+(?:on|for|via)\s+(?:World of Hyatt|Marriott Bonvoy|Marriott|Bonvoy|Hilton Honors|Hilton|IHG One Rewards|IHG|Accor|Independent FHR|Independent)?\s*Points\b",
        "",
        t,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -–—:|")
    return cleaned


def scrub_route_sweet_spot_notes(carrier_code: str, notes: str) -> str:
    """Scrub outdated Hawaiian/Amex, Alaska/Amex, Bilt/AA, and direct bank->airline claims from route notes."""
    code = str(carrier_code or "").upper().strip()
    out = str(notes or "").strip()
    if not out:
        return out

    # Replace stale Amex->Hawaiian / Amex->Alaska claims across ALL routes
    out = re.sub(
        r"book from ([\d.k–-]+) Alaska/Hawaiian miles via Amex or Bilt",
        r"book from \1 Atmos Rewards (Alaska & Hawaiian) points via Bilt 1:1",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"book Hawaiian/Alaska awards from ([\d.k–-]+) miles via Bilt or Amex",
        r"book Atmos Rewards (Hawaiian & Alaska) awards from \1 points via Bilt 1:1",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"transfer Amex MR or Bilt Rewards 1:1",
        "transfer Bilt Rewards 1:1 to Atmos Rewards",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"on Amex or Bilt points",
        "via Bilt 1:1 transfers to Atmos Rewards",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"using Amex or Bilt points",
        "using Bilt 1:1 transfers to Atmos Rewards or Star Alliance partners",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(r"\bAlaska Mileage Plan(?:\s+miles)?\b", "Atmos Rewards (Alaska & Hawaiian) points", out)
    out = re.sub(r"\bHawaiianMiles\b", "Atmos Rewards (Hawaiian & Alaska)", out)
    out = re.sub(r"\bAAdvantage/Alaska\b", "AAdvantage/Atmos", out)
    out = re.sub(r"\bAlaska/Avios\b", "Atmos/Avios", out)
    out = re.sub(r"\bAlaska miles\b", "Atmos Rewards points", out)
    out = re.sub(
        r"or Hawaiian via Alaska/JetBlue/Amex",
        "or Hawaiian/Alaska via Atmos Rewards (Bilt 1:1)",
        out,
        flags=re.IGNORECASE,
    )

    if code in ("HA", "AS"):
        # Ensure zero residual 'Amex' mentions remain on HA/AS routes
        out = re.sub(r"\bAmex(?:\s+Membership\s+Rewards|\s+MR)?\s*(?:or|&|/|,)\s*Bilt\b", "Bilt", out, flags=re.IGNORECASE)
        out = re.sub(r"\bBilt\s*(?:or|&|/|,)\s*Amex(?:\s+Membership\s+Rewards|\s+MR)?\b", "Bilt", out, flags=re.IGNORECASE)

    if code == "AA":
        # Clarify direct Citi ThankYou -> AAdvantage vs partner bookings
        if "Citi" not in out and ("Atmos" in out or "Avios" in out or "AAdvantage" in out or "Alaska" in out):
            punct = "!" if out.endswith("!") else "."
            out = out.rstrip(".!") + f" — or transfer Citi ThankYou 1:1 directly to American AAdvantage{punct}"

    return out


def scrub_destination_faq_json(raw_faq: Optional[str]) -> Tuple[Optional[str], bool]:
    """Scrub outdated Amex->Hawaiian claims and false independent-hotel award claims inside faq_json."""
    if not raw_faq or not str(raw_faq).strip():
        return raw_faq, False
    out = str(raw_faq)
    new_out = re.sub(
        r"transferring Amex points to Hawaiian Airlines",
        "transferring Bilt Rewards 1:1 to Atmos Rewards (the unified Alaska Airlines & Hawaiian Airlines loyalty program)",
        out,
        flags=re.IGNORECASE,
    )
    new_out = re.sub(
        r"and Big Sur Lodge are excellent choices that waive resort fees on award stays",
        "and Carmel Valley Ranch are excellent World of Hyatt choices that waive resort fees on award stays",
        new_out,
        flags=re.IGNORECASE,
    )
    if new_out != out:
        return new_out, True
    return raw_faq, False


def update_top_redemptions_json_hyatt(raw_json: Optional[str], pruned_ids: Set[str], remap: Dict[str, str]) -> Tuple[Optional[str], bool]:
    if not raw_json or not str(raw_json).strip():
        return raw_json, False
    try:
        items = json.loads(raw_json)
    except Exception:
        return raw_json, False
    if not isinstance(items, list):
        return raw_json, False

    changed = False
    cleaned_items = []
    seen_sids: Set[str] = set()

    for entry in items:
        if not isinstance(entry, dict):
            continue
        sid = str(entry.get("bq_sync_id") or "").strip()
        if sid in pruned_ids:
            changed = True
            continue
        if sid in remap:
            sid = remap[sid]
            entry["bq_sync_id"] = sid
            changed = True
        if sid and sid in seen_sids:
            changed = True
            continue
        if sid:
            seen_sids.add(sid)

        badge = str(entry.get("partner_badge") or "")
        why = str(entry.get("why_it_wins") or "")

        if "world of hyatt" in badge.lower() or "→ hyatt" in badge.lower():
            new_badge = "Chase (1:1 CSR / 4:3 CSP) & Bilt → World of Hyatt"
            if badge != new_badge:
                entry["partner_badge"] = new_badge
                changed = True

        new_why = re.sub(
            r"Transfer Chase (?:or|&|and) Bilt(?: points)? 1:1 to (?:World of )?Hyatt",
            "Transfer Chase (1:1 Reserve / 4:3 Preferred) or Bilt (1:1 through Dec 31, 2026; 4:3 Jan 1, 2027) points to World of Hyatt",
            why,
            flags=re.IGNORECASE,
        )
        new_why = re.sub(
            r"\b1:1 Chase (?:or|&) Bilt transfers\b",
            "Chase (1:1 Reserve / 4:3 Preferred) & Bilt transfers",
            new_why,
            flags=re.IGNORECASE,
        )
        new_why = re.sub(
            r"\bChase (?:or|&) Bilt 1:1 transfers\b",
            "Chase (1:1 Reserve / 4:3 Preferred) & Bilt transfers",
            new_why,
            flags=re.IGNORECASE,
        )
        if new_why != why:
            entry["why_it_wins"] = new_why
            changed = True

        entry["rank"] = len(cleaned_items) + 1
        cleaned_items.append(entry)

    if not changed:
        return raw_json, False
    return json.dumps(cleaned_items, ensure_ascii=False), True


def fetch_wp_all(wp_base: str, headers: Dict[str, str], rest_base: str) -> List[Dict[str, Any]]:
    import time
    posts: List[Dict[str, Any]] = []
    page = 1
    while True:
        url = f"{wp_base}/wp-json/wp/v2/{rest_base}?per_page=100&page={page}&status=any"
        batch = None
        total_pages = 1
        for attempt in range(4):
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=45) as resp:
                    batch = json.loads(resp.read().decode("utf-8"))
                    total_pages = int(resp.headers.get("X-WP-TotalPages", "1") or "1")
                break
            except urllib.error.HTTPError as e:
                if e.code == 400:
                    batch = []
                    break
                if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
            except Exception:
                if attempt < 3:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
        if not batch:
            break
        posts.extend(batch)
        if page >= total_pages:
            break
        page += 1
    return posts


def wp_request(url: str, headers: Dict[str, str], method: str = "POST", payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    import time
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    for attempt in range(4):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except Exception:
            if attempt < 3:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    return {}


def build_target_wp_slug(cpt: str, row: Dict[str, Any], air_code_by_id: Dict[str, str]) -> str:
    if cpt == "destinations":
        name = str(row.get("destination_name") or "").strip()
        if not name:
            name = re.split(r"[:|–—]", str(row.get("post_title") or ""))[0].strip()
        return clean_kebab(name)
    if cpt == "flight_routes":
        orig = str(row.get("origin_airport_code") or "").lower().strip()
        dest = str(row.get("destination_airport_code") or "").lower().strip()
        acode = air_code_by_id.get(str(row.get("airline_sync_id") or ""), "").upper()
        carrier_slug = AIRLINE_SLUG_NAMES.get(acode, acode.lower() or "flight")
        return clean_kebab(f"{orig}-to-{dest}-{carrier_slug}")
    if cpt == "airlines":
        return clean_kebab(str(row.get("airline_name") or ""))
    if cpt == "credit_cards":
        return clean_kebab(str(row.get("card_name") or ""))
    # accommodations, dining, activities
    raw_title = str(row.get("post_title") or "")
    venue_only = re.split(r"\s*[:|–—]\s*", raw_title)[0].strip() or raw_title.strip()
    city = str(row.get("destination_name") or row.get("city") or "").strip()
    s = clean_kebab(venue_only)
    c_slug = clean_kebab(city)
    if c_slug and c_slug not in s:
        s = f"{s}-{c_slug}"
    return s[:90].strip("-")


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 1 Accuracy, Compliance & Legacy Data Reconciler")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Print full reconciliation audit without writing")
    mode.add_argument("--execute", action="store_true", help="Apply BigQuery + WordPress REST updates")
    args = parser.parse_args()

    bq = get_bigquery_client()
    wp_base, wp_headers = get_wp_auth()
    mode_label = "EXECUTE" if args.execute else "DRY-RUN"
    print(f"=== FUN-NA PHASE 1 COMPLIANCE & DATA RECONCILIATION ({mode_label}) ===")

    # ------------------------------------------------------------------
    # Load all live BigQuery tables into memory for deterministic audit
    # ------------------------------------------------------------------
    dest_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.destinations`").result()]
    acc_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`").result()]
    din_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.dining`").result()]
    act_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.activities`").result()]
    air_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.airlines`").result()]
    route_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.flight_routes`").result()]
    card_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.credit_cards`").result()]

    all_dest_slugs = sorted({str(d["location_slug"]).strip() for d in dest_rows if d.get("location_slug")})
    hilton_dest_slugs = sorted(
        {
            str(a["location_slug"]).strip()
            for a in acc_rows
            if a.get("location_slug") and str(a.get("loyalty_program_slug") or "") == "hilton-honors"
        }
    )

    # ==================================================================
    # STEP 1: CREDIT CARDS RECONCILIATION (STRICT REFERRAL PRESERVATION)
    # ==================================================================
    print("\n[1] Credit Card Offer Terms Reconciliation:")
    existing_cards_by_id = {str(c["bq_sync_id"]): c for c in card_rows}
    target_active_cards = build_referral_cards(all_dest_slugs, hilton_dest_slugs)
    card_updates_to_apply: List[Dict[str, Any]] = []

    for spec in target_active_cards:
        sid = spec["bq_sync_id"]
        cur = existing_cards_by_id.get(sid)
        # STRICT GUARDRAIL: preserve any existing live external referral_url
        if cur and is_external_referral_url(cur.get("referral_url")):
            preserved_url = str(cur["referral_url"]).strip()
        else:
            preserved_url = spec["referral_url"]
        spec_copy = dict(spec)
        spec_copy["referral_url"] = preserved_url

        diffs = []
        if not cur:
            diffs.append("NEW CARD INSERT")
        else:
            for k in ("card_name", "current_bonus", "spend_requirement", "annual_fee", "highlight_perk", "best_for_tag", "is_active"):
                if cur.get(k) != spec_copy.get(k):
                    diffs.append(f"{k}: {cur.get(k)!r} -> {spec_copy.get(k)!r}")
            if list(cur.get("transfer_partners") or []) != list(spec_copy["transfer_partners"]):
                diffs.append(f"transfer_partners updated ({len(spec_copy['transfer_partners'])} partners)")
            if sorted(cur.get("associated_destination_slugs") or []) != sorted(spec_copy["associated_destination_slugs"]):
                diffs.append(f"associated_destination_slugs: {len(cur.get('associated_destination_slugs') or [])} -> {len(spec_copy['associated_destination_slugs'])}")
        print(f"  - {sid} ({spec_copy['card_name']}) | url_preserved={preserved_url} | changes={len(diffs)}")
        for df in diffs:
            print(f"      * {df}")
        card_updates_to_apply.append(spec_copy)

    for sid, fix in INACTIVE_CARD_FIXES.items():
        cur = existing_cards_by_id.get(sid)
        if not cur:
            continue
        print(f"  - [inactive] {sid} ({cur.get('card_name')}): refreshing terms + keeping is_active=FALSE")

    # ==================================================================
    # STEP 2 & 3: AIRLINES + FLIGHT ROUTES + DESTINATION LOYALTY CLAIMS
    # ==================================================================
    print("\n[2 & 3] Airlines, Flight Routes & Loyalty Transfer Claims (Atmos Rewards + Hyatt 2026/2027):")
    air_by_id = {str(a["bq_sync_id"]): a for a in air_rows}
    air_updates: List[Dict[str, Any]] = []

    # Ensure JAL exists in airlines
    if "airline_jal_01" not in air_by_id:
        jal_row = {
            "bq_sync_id": "airline_jal_01",
            "wp_post_id": None,
            "airline_name": "Japan Airlines",
            "airline_code": "JL",
            "points_program_name": "JAL Mileage Bank",
            "alliance": "Oneworld",
            "transfer_partners": ["Bilt Rewards", "Capital One Miles"],
            "hub_airports": ["HND", "NRT", "KIX"],
        }
        print("  - Inserting missing airline: airline_jal_01 (JL - Japan Airlines -> ['Bilt Rewards', 'Capital One Miles'])")
        air_updates.append(jal_row)
        air_by_id["airline_jal_01"] = jal_row

    for a in air_rows:
        sid = str(a["bq_sync_id"])
        code = str(a.get("airline_code") or "").upper().strip()
        target_tp = resolve_airline_transfer_partners(code, list(a.get("transfer_partners") or []))
        target_prog = str(a.get("points_program_name") or "")
        if code in ("AS", "HA"):
            target_prog = "Atmos Rewards (Alaska & Hawaiian)"
        elif code == "TN":
            target_prog = "Book via Atmos Rewards / AAdvantage"
        elif code == "NZ":
            target_prog = "Star Alliance (Book via Aeroplan / United)"

        cur_tp = list(a.get("transfer_partners") or [])
        if cur_tp != target_tp or str(a.get("points_program_name") or "") != target_prog:
            print(f"  - Airline {code} ({sid}): prog={a.get('points_program_name')!r}->{target_prog!r} | partners={cur_tp}->{target_tp}")
            upd = dict(a)
            upd["points_program_name"] = target_prog
            upd["transfer_partners"] = target_tp
            air_updates.append(upd)
            air_by_id[sid] = upd

    air_code_by_id = {sid: str(a.get("airline_code") or "").upper().strip() for sid, a in air_by_id.items()}
    air_name_by_id = {sid: str(a.get("airline_name") or "").strip() for sid, a in air_by_id.items()}

    route_updates: List[Dict[str, Any]] = []
    route_partner_fixes = 0
    route_note_fixes = 0
    route_title_fixes = 0

    for rt in route_rows:
        rid = str(rt["route_id"])
        asid = str(rt.get("airline_sync_id") or "")
        acode = air_code_by_id.get(asid, "")
        aname = air_name_by_id.get(asid, "")
        target_pts = resolve_airline_transfer_partners(acode, list(rt.get("best_points_to_use") or []))
        target_notes = scrub_route_sweet_spot_notes(acode, str(rt.get("award_sweet_spot_notes") or ""))
        target_title = build_route_editorial_title(
            str(rt.get("origin_city_name") or ""),
            str(rt.get("origin_airport_code") or ""),
            str(rt.get("destination_city_name") or ""),
            str(rt.get("destination_airport_code") or ""),
            acode,
            aname,
        )

        cur_pts = list(rt.get("best_points_to_use") or [])
        cur_notes = str(rt.get("award_sweet_spot_notes") or "")
        cur_title = str(rt.get("post_title") or "")

        if cur_pts != target_pts:
            route_partner_fixes += 1
        if cur_notes != target_notes:
            route_note_fixes += 1
            print(f"  - Route note fix [{rid}]: {cur_notes!r} -> {target_notes!r}")
        if cur_title != target_title:
            route_title_fixes += 1

        if cur_pts != target_pts or cur_notes != target_notes or cur_title != target_title:
            upd = dict(rt)
            upd["best_points_to_use"] = target_pts
            upd["award_sweet_spot_notes"] = target_notes
            upd["post_title"] = target_title
            route_updates.append(upd)

    print(
        f"  - Flight routes summary ({len(route_rows)} total): "
        f"{route_partner_fixes} partner array fixes, {route_note_fixes} note fixes, {route_title_fixes} editorial title updates"
    )

    # ==================================================================
    # STEP 4: CLOSED VENUES, DUPLICATES & INDEPENDENT HOTEL GUARDRAIL
    # ==================================================================
    print("\n[4] Closed Venues, Normalized Deduplication & Independent Hotel Guardrail:")
    pruned_ids_all: Set[str] = set()
    remap_all: Dict[str, str] = {}

    for tbl_name, rows_list in (("accommodations", acc_rows), ("dining", din_rows), ("activities", act_rows)):
        by_sid = {str(r["bq_sync_id"]): r for r in rows_list}
        # 4a. Closed venues
        for c_sid, reason in CLOSED_VENUES_BY_TABLE.get(tbl_name, {}).items():
            if c_sid in by_sid:
                print(f"  - [CLOSED PRUNE] {tbl_name}.{c_sid}: {reason}")
                pruned_ids_all.add(c_sid)

        # 4b. Explicit duplicates
        for loser, winner in EXPLICIT_DUPLICATE_REMAP.get(tbl_name, {}).items():
            if loser in by_sid and winner in by_sid and loser not in pruned_ids_all:
                print(f"  - [EXPLICIT DEDUP] {tbl_name}.{loser} -> winner {winner}")
                pruned_ids_all.add(loser)
                remap_all[loser] = winner

        # 4c. Normalized base-name deduplication within each location_slug
        groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        for r in rows_list:
            sid = str(r["bq_sync_id"])
            if sid in pruned_ids_all:
                continue
            loc = str(r.get("location_slug") or "").lower().strip()
            base = normalize_venue_base(str(r.get("post_title") or ""))
            if loc and base:
                groups.setdefault((loc, base), []).append(r)

        for (loc, base), grp in groups.items():
            if len(grp) <= 1:
                continue
            # Rank winner: has points_cost_low > 0, has wp_post_id, longer content/review, shorter/cleaner sync_id
            def score_row(item: Dict[str, Any]) -> Tuple[int, int, int, int]:
                has_pts = 1 if (item.get("points_cost_low") or 0) > 0 else 0
                has_img = 1 if str(item.get("hero_image_url") or "").startswith("https://") else 0
                prose_len = len(str(item.get("content_intro_vibe") or item.get("content_review") or ""))
                return (has_pts, has_img, prose_len, -len(str(item["bq_sync_id"])))

            ranked = sorted(grp, key=score_row, reverse=True)
            winner = ranked[0]
            w_sid = str(winner["bq_sync_id"])
            for loser in ranked[1:]:
                l_sid = str(loser["bq_sync_id"])
                print(f"  - [NORMALIZED DEDUP] {tbl_name} ({loc}): {l_sid} ({loser.get('post_title')!r}) -> winner {w_sid} ({winner.get('post_title')!r})")
                pruned_ids_all.add(l_sid)
                remap_all[l_sid] = w_sid

    # 4d. Independent hotel guardrail + verified chain restores
    acc_updates: List[Dict[str, Any]] = []
    for a in acc_rows:
        sid = str(a["bq_sync_id"])
        if sid in pruned_ids_all:
            continue

        orig_nearby_din = list(a.get("nearby_dining_ids") or [])
        orig_rel_act = list(a.get("related_activity_ids") or [])
        new_nearby_din = list(dict.fromkeys(remap_all.get(x, x) for x in orig_nearby_din if x not in pruned_ids_all))
        new_rel_act = list(dict.fromkeys(remap_all.get(x, x) for x in orig_rel_act if x not in pruned_ids_all))

        upd = dict(a)
        changed = (new_nearby_din != orig_nearby_din) or (new_rel_act != orig_rel_act)
        upd["nearby_dining_ids"] = new_nearby_din
        upd["related_activity_ids"] = new_rel_act

        if sid in VERIFIED_CHAIN_RESTORES:
            spec = VERIFIED_CHAIN_RESTORES[sid]
            for k, v in spec.items():
                if upd.get(k) != v:
                    print(f"  - [CHAIN VERIFY/RESTORE] {sid}.{k}: {upd.get(k)!r} -> {v!r}")
                    upd[k] = v
                    changed = True
        else:
            det_slug, _ = classify_accommodation(str(upd.get("post_title") or ""))
            cur_slug = str(upd.get("loyalty_program_slug") or "").strip()
            # Any property classified as independent-cash OR currently marked independent-cash
            if det_slug == "independent-cash" or cur_slug in ("", "independent-cash", "independent", "none"):
                clean_title = clean_independent_hotel_title(str(upd.get("post_title") or ""))
                clean_seo_title = clean_independent_hotel_title(str(upd.get("seo_meta_title") or ""))
                if (
                    cur_slug != "independent-cash"
                    or upd.get("points_cost_low") is not None
                    or upd.get("points_cost_high") is not None
                    or list(upd.get("transfer_partners") or []) != []
                    or bool(upd.get("waives_resort_fees_on_award"))
                    or clean_title != str(upd.get("post_title") or "")
                    or clean_seo_title != str(upd.get("seo_meta_title") or "")
                ):
                    print(
                        f"  - [INDEPENDENT GUARDRAIL] {sid}: prog={cur_slug!r}->'independent-cash', "
                        f"pts={upd.get('points_cost_low')}-{upd.get('points_cost_high')}->None, "
                        f"title={upd.get('post_title')!r}->{clean_title!r}"
                    )
                    upd["loyalty_program_slug"] = "independent-cash"
                    upd["points_cost_low"] = None
                    upd["points_cost_high"] = None
                    upd["transfer_partners"] = []
                    upd["waives_resort_fees_on_award"] = False
                    upd["post_title"] = clean_title
                    upd["seo_meta_title"] = clean_seo_title
                    if "category" in str(upd.get("category_tier") or "").lower() or "tier" in str(upd.get("category_tier") or "").lower():
                        upd["category_tier"] = "Boutique / Cash & Portal Stay"
                    changed = True
            else:
                # Chain property: ensure transfer_partners matches CHAIN_TRANSFER_PARTNERS
                expected_tp = CHAIN_TRANSFER_PARTNERS.get(cur_slug, list(upd.get("transfer_partners") or []))
                if list(upd.get("transfer_partners") or []) != expected_tp:
                    print(f"  - [CHAIN PARTNERS FIX] {sid} ({cur_slug}): {upd.get('transfer_partners')} -> {expected_tp}")
                    upd["transfer_partners"] = expected_tp
                    changed = True

        if changed:
            acc_updates.append(upd)

    # Relational array scrubbing on dining, activities & destinations
    din_updates: List[Dict[str, Any]] = []
    for dn in din_rows:
        sid = str(dn["bq_sync_id"])
        if sid in pruned_ids_all:
            continue
        orig_acc = list(dn.get("nearby_accommodation_ids") or [])
        new_acc = list(dict.fromkeys(remap_all.get(x, x) for x in orig_acc if x not in pruned_ids_all))
        if new_acc != orig_acc:
            upd = dict(dn)
            upd["nearby_accommodation_ids"] = new_acc
            din_updates.append(upd)

    act_updates: List[Dict[str, Any]] = []
    for ac in act_rows:
        sid = str(ac["bq_sync_id"])
        if sid in pruned_ids_all:
            continue
        orig_din = list(ac.get("nearby_dining_ids") or [])
        new_din = list(dict.fromkeys(remap_all.get(x, x) for x in orig_din if x not in pruned_ids_all))
        if new_din != orig_din:
            upd = dict(ac)
            upd["nearby_dining_ids"] = new_din
            act_updates.append(upd)

    acc_loyalty_by_sid: Dict[str, str] = {
        str(r["bq_sync_id"]): str(r.get("loyalty_program_slug") or "") for r in acc_rows
    }
    for u in acc_updates:
        acc_loyalty_by_sid[str(u["bq_sync_id"])] = str(u.get("loyalty_program_slug") or "")
    independent_acc_sids: Set[str] = {
        s for s, lslug in acc_loyalty_by_sid.items() if lslug in ("independent-cash", "independent-luxury", "")
    }

    dest_updates: List[Dict[str, Any]] = []
    for d in dest_rows:
        sid = str(d["bq_sync_id"])
        upd = dict(d)
        changed = False

        for arr_col in ("top_accommodation_ids", "top_dining_ids", "top_activity_ids"):
            orig_arr = list(d.get(arr_col) or [])
            new_arr = list(dict.fromkeys(remap_all.get(x, x) for x in orig_arr if x not in pruned_ids_all))
            if new_arr != orig_arr:
                upd[arr_col] = new_arr
                changed = True

        if sid in DESTINATION_TEXT_OVERRIDES:
            for col, new_text in DESTINATION_TEXT_OVERRIDES[sid].items():
                if str(upd.get(col) or "").strip() != new_text.strip():
                    print(f"  - [DEST COPY FIX] {sid}.{col} updated")
                    upd[col] = new_text
                    changed = True

        new_faq_json, faq_changed = scrub_destination_faq_json(d.get("faq_json"))
        if faq_changed:
            print(f"  - [DEST FAQ FIX] {sid}.faq_json scrubbed")
            upd["faq_json"] = new_faq_json
            changed = True

        new_top_json, json_changed = update_top_redemptions_json_hyatt(
            d.get("top_redemptions_json"),
            pruned_ids_all | independent_acc_sids,
            remap_all,
        )
        if json_changed:
            print(f"  - [DEST TOP REDEMPTIONS FIX] {sid}.top_redemptions_json scrubbed")
            upd["top_redemptions_json"] = new_top_json
            changed = True

        if changed:
            dest_updates.append(upd)

    print(
        f"  - Relational & guardrail updates queued: "
        f"{len(pruned_ids_all)} pruned rows, {len(acc_updates)} accommodations, "
        f"{len(din_updates)} dining, {len(act_updates)} activities, {len(dest_updates)} destinations"
    )

    # ==================================================================
    # STEP 5: WORDPRESS LIVE ORPHANS, DUPLICATES, SLUGS & ROUTE TITLES
    # ==================================================================
    print("\n[5] WordPress REST CPT Audit (Orphans, Duplicates, Slugs & Route Titles):")
    active_acc_map = {str(r["bq_sync_id"]): r for r in acc_rows if str(r["bq_sync_id"]) not in pruned_ids_all}
    for u in acc_updates:
        active_acc_map[str(u["bq_sync_id"])] = u
    active_din_map = {str(r["bq_sync_id"]): r for r in din_rows if str(r["bq_sync_id"]) not in pruned_ids_all}
    active_act_map = {str(r["bq_sync_id"]): r for r in act_rows if str(r["bq_sync_id"]) not in pruned_ids_all}
    active_dest_map = {str(r["bq_sync_id"]): r for r in dest_rows}
    for u in dest_updates:
        active_dest_map[str(u["bq_sync_id"])] = u
    active_route_map = {str(r["route_id"]): r for r in route_rows}
    for u in route_updates:
        active_route_map[str(u["route_id"])] = u
    active_air_map = dict(air_by_id)

    active_card_map = dict(existing_cards_by_id)
    for c in card_updates_to_apply:
        active_card_map[str(c["bq_sync_id"])] = c
    for sid, fix in INACTIVE_CARD_FIXES.items():
        if sid in active_card_map:
            merged_inact = dict(active_card_map[sid])
            merged_inact.update(fix)
            merged_inact["is_active"] = False
            active_card_map[sid] = merged_inact

    wp_deletes: List[Tuple[str, int, str]] = []
    wp_patches: List[Tuple[str, int, Dict[str, Any], str]] = []
    wp_creates: List[Tuple[str, Dict[str, Any], str]] = []

    cpt_maps: List[Tuple[str, str, Dict[str, Dict[str, Any]]]] = [
        ("credit_cards", "bq_sync_id", active_card_map),
        ("destinations", "bq_sync_id", active_dest_map),
        ("accommodations", "bq_sync_id", active_acc_map),
        ("dining", "bq_sync_id", active_din_map),
        ("activities", "bq_sync_id", active_act_map),
        ("flight_routes", "route_id", active_route_map),
        ("airlines", "bq_sync_id", active_air_map),
    ]

    for cpt, id_key, bq_map in cpt_maps:
        wp_posts = fetch_wp_all(wp_base, wp_headers, cpt)
        seen_sync_to_wp: Dict[str, Dict[str, Any]] = {}
        used_slugs: Set[str] = set()

        for p in wp_posts:
            pid = int(p["id"])
            meta = p.get("meta") or {}
            sid = str(meta.get(id_key) or meta.get("bq_sync_id") or "").strip()
            cur_slug = str(p.get("slug") or "").strip()
            cur_title = html.unescape(str((p.get("title") or {}).get("rendered") or "")).strip()

            if not sid or sid not in bq_map:
                wp_deletes.append((cpt, pid, f"orphan/pruned {sid or cur_slug} ({cur_title})"))
                continue

            if sid in seen_sync_to_wp:
                # Duplicate WP post for the same bq_sync_id! Keep older canonical ID, delete duplicate
                prev = seen_sync_to_wp[sid]
                if pid > int(prev["id"]):
                    wp_deletes.append((cpt, pid, f"duplicate WP post for {sid} (keeping id={prev['id']})"))
                    continue
                else:
                    wp_deletes.append((cpt, int(prev["id"]), f"duplicate WP post for {sid} (keeping id={pid})"))
            seen_sync_to_wp[sid] = p

        for sid, p in seen_sync_to_wp.items():
            pid = int(p["id"])
            row = bq_map[sid]
            cur_slug = str(p.get("slug") or "").strip()
            cur_title = html.unescape(str((p.get("title") or {}).get("rendered") or "")).strip()

            target_slug = build_target_wp_slug(cpt, row, air_code_by_id)
            if target_slug in used_slugs:
                suffix = 2
                while f"{target_slug}-{suffix}" in used_slugs:
                    suffix += 1
                target_slug = f"{target_slug}-{suffix}"
            used_slugs.add(target_slug)

            if cpt == "flight_routes":
                target_title = str(row.get("post_title") or cur_title).strip()
            elif cpt == "airlines":
                target_title = str(row.get("airline_name") or cur_title).strip()
            elif cpt == "credit_cards":
                target_title = str(row.get("card_name") or cur_title).strip()
            else:
                target_title = str(row.get("post_title") or cur_title).strip()

            patch: Dict[str, Any] = {}
            # Only migrate slug if current slug has raw DB prefix, underscore, or -01/-02 suffix, or on flight_routes/destinations
            needs_slug_fix = (
                "_" in cur_slug
                or bool(re.search(r"-0\d+$", cur_slug))
                or bool(re.match(r"^(dest|route|acc|din|dining|act|activity|airline)-", cur_slug))
                or (cpt in ("destinations", "flight_routes") and cur_slug != target_slug)
            )
            if needs_slug_fix and target_slug and cur_slug != target_slug:
                patch["slug"] = target_slug
            def _norm_typo(s: str) -> str:
                return (
                    s.replace("’", "'")
                    .replace("‘", "'")
                    .replace("“", '"')
                    .replace("”", '"')
                    .replace("–", "-")
                    .replace("—", "-")
                    .strip()
                )

            if target_title and _norm_typo(cur_title) != _norm_typo(target_title):
                patch["title"] = target_title

            def _ser_wp_meta(key: str, val: Any) -> Any:
                arr_keys = {
                    "transfer_partners",
                    "associated_destination_slugs",
                    "hub_airports",
                    "top_accommodation_ids",
                    "top_dining_ids",
                    "top_activity_ids",
                    "nearby_dining_ids",
                    "related_activity_ids",
                    "best_points_to_use",
                }
                bool_keys = {"is_active", "waives_resort_fees_on_award"}
                if val is None:
                    if key in arr_keys:
                        return []
                    if key in bool_keys:
                        return False
                    return ""
                if key in bool_keys or isinstance(val, bool):
                    return bool(val)
                if key in arr_keys or isinstance(val, (list, tuple)):
                    return [str(x) for x in val if x is not None]
                return str(val)

            meta_cur = p.get("meta") or {}
            meta_patch: Dict[str, Any] = {}
            if cpt == "credit_cards":
                for mk in ("card_name", "issuer", "points_ecosystem", "referral_url", "current_bonus", "spend_requirement", "annual_fee", "transfer_partners", "associated_destination_slugs", "highlight_perk", "best_for_tag", "is_active"):
                    if mk in row:
                        sv = _ser_wp_meta(mk, row.get(mk))
                        if meta_cur.get(mk) != sv:
                            meta_patch[mk] = sv
            elif cpt == "airlines":
                for mk in ("airline_name", "airline_code", "points_program_name", "alliance", "transfer_partners", "hub_airports"):
                    if mk in row:
                        sv = _ser_wp_meta(mk, row.get(mk))
                        if meta_cur.get(mk) != sv:
                            meta_patch[mk] = sv
            elif cpt == "destinations":
                for mk in ("flight_points_sweet_spots", "hotel_points_sweet_spots", "faq_json", "top_redemptions_json", "top_accommodation_ids", "top_dining_ids", "top_activity_ids"):
                    if mk in row:
                        sv = _ser_wp_meta(mk, row.get(mk))
                        if meta_cur.get(mk) != sv:
                            meta_patch[mk] = sv
            elif cpt == "accommodations":
                for mk in ("loyalty_program_slug", "points_cost_low", "points_cost_high", "category_tier", "transfer_partners", "waives_resort_fees_on_award", "seo_meta_title", "nearby_dining_ids", "related_activity_ids"):
                    if mk in row:
                        sv = _ser_wp_meta(mk, row.get(mk))
                        if meta_cur.get(mk) != sv:
                            meta_patch[mk] = sv
            elif cpt == "flight_routes":
                for mk in ("best_points_to_use", "award_sweet_spot_notes"):
                    if mk in row:
                        sv = _ser_wp_meta(mk, row.get(mk))
                        if meta_cur.get(mk) != sv:
                            meta_patch[mk] = sv

            if meta_patch:
                patch["meta"] = meta_patch

            if patch:
                wp_patches.append((cpt, pid, patch, f"{sid}: {list(patch.keys())}"))

        # Create any missing airlines (e.g. airline_jal_01) directly in WP
        if cpt == "airlines":
            for sid, row in bq_map.items():
                if sid not in seen_sync_to_wp:
                    t_slug = build_target_wp_slug(cpt, row, air_code_by_id)
                    wp_creates.append((
                        cpt,
                        {
                            "title": str(row.get("airline_name") or sid),
                            "slug": t_slug,
                            "status": "publish",
                            "meta": {
                                "bq_sync_id": sid,
                                "airline_name": str(row.get("airline_name") or ""),
                                "airline_code": str(row.get("airline_code") or ""),
                                "points_program_name": str(row.get("points_program_name") or ""),
                                "alliance": str(row.get("alliance") or ""),
                                "transfer_partners": list(row.get("transfer_partners") or []),
                                "hub_airports": list(row.get("hub_airports") or []),
                            },
                        },
                        sid,
                    ))

    print(f"  - WP REST force-deletes queued: {len(wp_deletes)}")
    for cpt, pid, reason in wp_deletes:
        print(f"      * DELETE {cpt}/{pid}: {reason}")
    print(f"  - WP REST title/slug/meta patches queued: {len(wp_patches)}")
    for cpt, pid, patch, desc in wp_patches[:15]:
        print(f"      * PATCH {cpt}/{pid} ({desc}): { {k: v for k, v in patch.items() if k != 'meta'} }")

    if args.dry_run:
        print("\n[DRY-RUN COMPLETE] Zero BigQuery or WordPress writes were executed.")
        return 0

    # ==================================================================
    # EXECUTE MODE: APPLY ALL BIGQUERY & WORDPRESS REST UPDATES
    # ==================================================================
    print("\n=== EXECUTING BIGQUERY UPDATES ===")

    # 1. Reconcile credit_cards in BigQuery (preserving external referral_url)
    for card in card_updates_to_apply:
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.credit_cards` T
            USING (
              SELECT
                {sql_lit(card['bq_sync_id'])} AS bq_sync_id,
                {sql_lit(card['card_name'])} AS card_name,
                {sql_lit(card['issuer'])} AS issuer,
                {sql_lit(card['points_ecosystem'])} AS points_ecosystem,
                {sql_lit(card['referral_url'])} AS referral_url,
                {sql_lit(card['current_bonus'])} AS current_bonus,
                {sql_lit(card['spend_requirement'])} AS spend_requirement,
                CAST({sql_lit(card['annual_fee'])} AS INT64) AS annual_fee,
                {sql_lit(card['transfer_partners'])} AS transfer_partners,
                {sql_lit(card['associated_destination_slugs'])} AS associated_destination_slugs,
                {sql_lit(card['highlight_perk'])} AS highlight_perk,
                {sql_lit(card['best_for_tag'])} AS best_for_tag,
                {sql_lit(card['is_active'])} AS is_active
            ) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              card_name = S.card_name,
              issuer = S.issuer,
              points_ecosystem = S.points_ecosystem,
              referral_url = CASE
                WHEN T.referral_url IS NOT NULL
                  AND STARTS_WITH(LOWER(TRIM(T.referral_url)), 'https://')
                  AND LOWER(T.referral_url) NOT LIKE '%fun-na.com%'
                  AND LOWER(T.referral_url) NOT LIKE '%/contact%'
                THEN T.referral_url
                ELSE S.referral_url
              END,
              current_bonus = S.current_bonus,
              spend_requirement = S.spend_requirement,
              annual_fee = S.annual_fee,
              transfer_partners = S.transfer_partners,
              associated_destination_slugs = S.associated_destination_slugs,
              highlight_perk = S.highlight_perk,
              best_for_tag = S.best_for_tag,
              is_active = S.is_active,
              last_verified_timestamp = CURRENT_TIMESTAMP()
            WHEN NOT MATCHED THEN INSERT (
              bq_sync_id, card_name, issuer, points_ecosystem, referral_url,
              current_bonus, spend_requirement, annual_fee, transfer_partners,
              associated_destination_slugs, highlight_perk, best_for_tag, is_active, last_verified_timestamp
            ) VALUES (
              S.bq_sync_id, S.card_name, S.issuer, S.points_ecosystem, S.referral_url,
              S.current_bonus, S.spend_requirement, S.annual_fee, S.transfer_partners,
              S.associated_destination_slugs, S.highlight_perk, S.best_for_tag, S.is_active, CURRENT_TIMESTAMP()
            )
            """
        ).result()

    for sid, fix in INACTIVE_CARD_FIXES.items():
        if sid in existing_cards_by_id:
            bq.query(
                f"""
                UPDATE `{PROJECT_ID}.{DATASET_ID}.credit_cards`
                SET
                  current_bonus = {sql_lit(fix['current_bonus'])},
                  spend_requirement = {sql_lit(fix['spend_requirement'])},
                  annual_fee = CAST({sql_lit(fix['annual_fee'])} AS INT64),
                  highlight_perk = {sql_lit(fix['highlight_perk'])},
                  is_active = FALSE,
                  last_verified_timestamp = CURRENT_TIMESTAMP()
                WHERE bq_sync_id = {sql_lit(sid)}
                """
            ).result()
    print(f"  [OK] Updated {len(card_updates_to_apply)} active cards + {len(INACTIVE_CARD_FIXES)} inactive cards in BigQuery.")

    # 2. Reconcile airlines in BigQuery
    if air_updates:
        air_sel = [
            f"""
            SELECT
              {sql_lit(a['bq_sync_id'])} AS bq_sync_id,
              {sql_lit(a['airline_name'])} AS airline_name,
              {sql_lit(a['airline_code'])} AS airline_code,
              {sql_lit(a['points_program_name'])} AS points_program_name,
              {sql_lit(a['alliance'])} AS alliance,
              {sql_lit(a['transfer_partners'])} AS transfer_partners,
              {sql_lit(list(a.get('hub_airports') or []))} AS hub_airports
            """
            for a in air_updates
        ]
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.airlines` T
            USING ({' UNION ALL '.join(air_sel)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              airline_name = S.airline_name,
              airline_code = S.airline_code,
              points_program_name = S.points_program_name,
              alliance = S.alliance,
              transfer_partners = S.transfer_partners,
              hub_airports = S.hub_airports
            WHEN NOT MATCHED THEN INSERT (
              bq_sync_id, airline_name, airline_code,
              points_program_name, alliance, transfer_partners, hub_airports
            ) VALUES (
              S.bq_sync_id, S.airline_name, S.airline_code,
              S.points_program_name, S.alliance, S.transfer_partners, S.hub_airports
            )
            """
        ).result()
    print(f"  [OK] Reconciled {len(air_updates)} airlines in BigQuery.")

    # 3. Add post_title column & reconcile flight_routes in BigQuery
    bq.query(f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.flight_routes` ADD COLUMN IF NOT EXISTS post_title STRING").result()
    if route_updates:
        for start in range(0, len(route_updates), 80):
            chunk = route_updates[start : start + 80]
            rt_sel = [
                f"""
                SELECT
                  {sql_lit(r['route_id'])} AS route_id,
                  {sql_lit(r['best_points_to_use'])} AS best_points_to_use,
                  {sql_lit(r['award_sweet_spot_notes'])} AS award_sweet_spot_notes,
                  {sql_lit(r['post_title'])} AS post_title
                """
                for r in chunk
            ]
            bq.query(
                f"""
                MERGE `{PROJECT_ID}.{DATASET_ID}.flight_routes` T
                USING ({' UNION ALL '.join(rt_sel)}) S
                ON T.route_id = S.route_id
                WHEN MATCHED THEN UPDATE SET
                  best_points_to_use = S.best_points_to_use,
                  award_sweet_spot_notes = S.award_sweet_spot_notes,
                  post_title = S.post_title
                """
            ).result()
    print(f"  [OK] Reconciled {len(route_updates)} flight_routes in BigQuery.")

    # 4. Delete pruned closed/duplicate rows from BigQuery
    if pruned_ids_all:
        id_list_sql = ", ".join(sql_lit(x) for x in sorted(pruned_ids_all))
        for tbl_name in ("accommodations", "dining", "activities"):
            bq.query(f"DELETE FROM `{PROJECT_ID}.{DATASET_ID}.{tbl_name}` WHERE bq_sync_id IN ({id_list_sql})").result()
        print(f"  [OK] Deleted {len(pruned_ids_all)} closed/duplicate rows from BigQuery.")

    # 5. Apply accommodations, dining, activities, and destinations updates in BigQuery
    if acc_updates:
        acc_sel = [
            f"""
            SELECT
              {sql_lit(a['bq_sync_id'])} AS bq_sync_id,
              {sql_lit(a['loyalty_program_slug'])} AS loyalty_program_slug,
              CAST({sql_lit(a['points_cost_low'])} AS INT64) AS points_cost_low,
              CAST({sql_lit(a['points_cost_high'])} AS INT64) AS points_cost_high,
              {sql_lit(a['category_tier'])} AS category_tier,
              {sql_lit(list(a.get('transfer_partners') or []))} AS transfer_partners,
              {sql_lit(bool(a.get('waives_resort_fees_on_award')))} AS waives_resort_fees_on_award,
              {sql_lit(a['post_title'])} AS post_title,
              {sql_lit(a['seo_meta_title'])} AS seo_meta_title,
              {sql_lit(list(a.get('nearby_dining_ids') or []))} AS nearby_dining_ids,
              {sql_lit(list(a.get('related_activity_ids') or []))} AS related_activity_ids
            """
            for a in acc_updates
        ]
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
            USING ({' UNION ALL '.join(acc_sel)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              loyalty_program_slug = S.loyalty_program_slug,
              points_cost_low = S.points_cost_low,
              points_cost_high = S.points_cost_high,
              category_tier = S.category_tier,
              transfer_partners = S.transfer_partners,
              waives_resort_fees_on_award = S.waives_resort_fees_on_award,
              post_title = S.post_title,
              seo_meta_title = S.seo_meta_title,
              nearby_dining_ids = S.nearby_dining_ids,
              related_activity_ids = S.related_activity_ids,
              last_verified_timestamp = CURRENT_TIMESTAMP()
            """
        ).result()
        print(f"  [OK] Updated {len(acc_updates)} accommodations in BigQuery.")

    if din_updates:
        din_sel = [
            f"SELECT {sql_lit(d['bq_sync_id'])} AS bq_sync_id, {sql_lit(d['nearby_accommodation_ids'])} AS nearby_accommodation_ids"
            for d in din_updates
        ]
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.dining` T
            USING ({' UNION ALL '.join(din_sel)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET nearby_accommodation_ids = S.nearby_accommodation_ids
            """
        ).result()
        print(f"  [OK] Updated {len(din_updates)} dining relational rows in BigQuery.")

    if act_updates:
        act_sel = [
            f"SELECT {sql_lit(a['bq_sync_id'])} AS bq_sync_id, {sql_lit(a['nearby_dining_ids'])} AS nearby_dining_ids"
            for a in act_updates
        ]
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
            USING ({' UNION ALL '.join(act_sel)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET nearby_dining_ids = S.nearby_dining_ids
            """
        ).result()
        print(f"  [OK] Updated {len(act_updates)} activities relational rows in BigQuery.")

    if dest_updates:
        dest_sel = [
            f"""
            SELECT
              {sql_lit(d['bq_sync_id'])} AS bq_sync_id,
              {sql_lit(list(d.get('top_accommodation_ids') or []))} AS top_accommodation_ids,
              {sql_lit(list(d.get('top_dining_ids') or []))} AS top_dining_ids,
              {sql_lit(list(d.get('top_activity_ids') or []))} AS top_activity_ids,
              {sql_lit(d.get('flight_points_sweet_spots'))} AS flight_points_sweet_spots,
              {sql_lit(d.get('hotel_points_sweet_spots'))} AS hotel_points_sweet_spots,
              {sql_lit(d.get('faq_json'))} AS faq_json,
              {sql_lit(d.get('top_redemptions_json'))} AS top_redemptions_json
            """
            for d in dest_updates
        ]
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
            USING ({' UNION ALL '.join(dest_sel)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              top_accommodation_ids = S.top_accommodation_ids,
              top_dining_ids = S.top_dining_ids,
              top_activity_ids = S.top_activity_ids,
              flight_points_sweet_spots = S.flight_points_sweet_spots,
              hotel_points_sweet_spots = S.hotel_points_sweet_spots,
              faq_json = S.faq_json,
              top_redemptions_json = S.top_redemptions_json
            """
        ).result()
        print(f"  [OK] Updated {len(dest_updates)} destinations in BigQuery.")

    # ==================================================================
    # EXECUTE WORDPRESS REST DELETES & PATCHES DIRECTLY
    # ==================================================================
    print("\n=== EXECUTING WORDPRESS REST DELETES & PATCHES ===")
    deleted_ok = 0
    for cpt, pid, reason in wp_deletes:
        try:
            wp_request(f"{wp_base}/wp-json/wp/v2/{cpt}/{pid}?force=true", wp_headers, method="DELETE")
            deleted_ok += 1
            print(f"  [DELETED] {cpt}/{pid}: {reason}")
        except Exception as e:
            print(f"  [WARN] Failed to delete {cpt}/{pid}: {e}")

    patched_ok = 0
    def _apply_patch(item: Tuple[str, int, Dict[str, Any], str]) -> Tuple[bool, str]:
        cpt, pid, payload, desc = item
        try:
            wp_request(f"{wp_base}/wp-json/wp/v2/{cpt}/{pid}", wp_headers, method="POST", payload=payload)
            return True, desc
        except Exception as e:
            return False, f"{cpt}/{pid} ({desc}): {e}"

    if wp_patches:
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(_apply_patch, it) for it in wp_patches]
            for fut in as_completed(futures):
                ok, msg = fut.result()
                if ok:
                    patched_ok += 1
                else:
                    print(f"  [WARN] Patch failed {msg}")

    created_ok = 0
    for cpt, payload, desc in wp_creates:
        try:
            wp_request(f"{wp_base}/wp-json/wp/v2/{cpt}", wp_headers, method="POST", payload=payload)
            created_ok += 1
            print(f"  [CREATED] {cpt}: {desc}")
        except Exception as e:
            print(f"  [WARN] Create failed {cpt} ({desc}): {e}")

    print(f"  [OK] WordPress REST: {deleted_ok}/{len(wp_deletes)} deleted, {created_ok}/{len(wp_creates)} created, {patched_ok}/{len(wp_patches)} patched.")

    try:
        flush_resp = wp_request(f"{wp_base}/wp-json/funna/v1/cache-flush", wp_headers, method="POST", payload={})
        print(f"  [OK] WordPress transient caches & rewrites flushed: {flush_resp}")
    except Exception as e:
        print(f"  [WARN] Cache flush call skipped: {e}")

    print("\n[RECONCILIATION COMPLETE]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
