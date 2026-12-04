"""Safe BigQuery + WordPress venue deduplicator for fun-na.com.

Detects and resolves duplicate rows across `accommodations`, `dining`, and `activities`
(plus orphaned or duplicate WordPress CPT posts) using normalized base-name keys and
tight GPS proximity (< 150m) without merging genuinely distinct properties.

Modes:
  python dedupe_venues.py --dry-run   (default: full audit report, zero writes/deletes)
  python dedupe_venues.py --execute   (rewrites relational arrays, deletes BQ losers & WP loser/orphan posts)
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime
from difflib import SequenceMatcher
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from typing import Any, Dict, List, Optional, Set, Tuple

import requests
from google.cloud import bigquery
from google.oauth2.credentials import Credentials

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
WP_BASE_URL = os.environ.get("WP_BASE_URL", "https://fun-na.com").rstrip("/")
VENUE_TABLES = ("accommodations", "dining", "activities")

COLLECTION_SUFFIX_PATTERNS = [
    r",\s*in\s+the\s+unbound\s+collection\s+by\s+hyatt\b.*$",
    r",\s*the\s+unbound\s+collection\s+by\s+hyatt\b.*$",
    r",\s*a\s+thompson\s+hotel\b.*$",
    r",\s*a\s+hyatt\s+hotel\b.*$",
    r",\s*jdv\s+by\s+hyatt\b.*$",
    r",\s*a\s+luxury\s+collection\s+(?:resort|hotel)(?:\s*&\s*spa)?\b.*$",
    r",\s*autograph\s+collection\b.*$",
    r",\s*tribute\s+portfolio\b.*$",
    r",\s*a\s+ritz-carlton\s+reserve\b.*$",
    r",\s*curio\s+collection\s+by\s+hilton\b.*$",
    r",\s*tapestry\s+collection\s+by\s+hilton\b.*$",
    r",\s*lxr\s+hotels\s*&\s*resorts\b.*$",
    r",\s*a\s+waldorf\s+astoria\s+resort\b.*$",
    r",\s*an\s+ihg\s+hotel\b.*$",
    r",\s*vignette\s+collection\b.*$",
    r",\s*an\s+all-inclusive\s+resort\b.*$",
    r",\s*a\s+four\s+seasons\s+resort\b.*$",
    r",\s*a\s+wyndham\s+hotel\b.*$",
    r",\s*ascend\s+(?:hotel|resort)\s+collection\b.*$",
]

TRAILING_NOISE_PATTERNS = [
    r"\s+restaurant\s*(?:&|and)\s*bar$",
    r"\s+bar\s*(?:&|and)\s*grill$",
    r"\s+bar\s*(?:&|and)\s*restaurant$",
    r"\s+cafe\s*(?:&|and)\s*bar$",
    r"\s+resort\s*,\s*golf\s*(?:&|and)\s*spa$",
    r"\s+resort\s*(?:&|and)\s*spa$",
    r"\s+hotel\s*(?:&|and)\s*spa$",
    r"\s+hotel\s*(?:&|and)\s*suites$",
    r"\s+resort\s*(?:&|and)\s*villas$",
    r"\s+beach\s+resort\s*(?:&|and)\s*spa$",
    r"\s+all-inclusive\s+resort$",
    r"\s+restaurant$",
    r"\s+steakhouse$",
    r"\s+delicatessen$",
]

# Bare hotel chain names that MUST retain their city/location qualifier so e.g.
# "Hilton Cancun" vs "Hilton Cancun Mar Caribe" remain distinct unless exact match
BARE_CHAIN_CORES = {
    "hyatt", "parkhyatt", "grandhyatt", "hyattregency", "hyattplace", "hyattcentric", "hyatthouse", "hyattziva", "hyattzilara", "andaz", "alila", "thompson",
    "marriott", "jwmarriott", "ritzcarlton", "stregis", "westin", "sheraton", "whotel", "edition", "courtyard", "moxy", "achotel", "renaissance", "lemeridien", "fairfieldinn", "fairfieldinnandsuites", "residencesinn", "residenceinn",
    "hilton", "waldorfastoria", "conrad", "doubletree", "embassysuites", "hamptoninn", "hiltongardeninn", "homewoodsuites", "mottobyhilton", "tempobyhilton", "lxr",
    "intercontinental", "kimpton", "hotelindigo", "holidayinn", "holidayinnexpress", "crowneplaza", "sixsenses", "regent", "vignette",
    "fourseasons", "mandarinoriental", "fairmont", "sofitel", "raffles", "pullman", "mercure", "novotel", "rosewood", "aman", "waldorf", "shangrila", "peninsula", "omni", "loews", "langham",
}

DISTINCT_BRAND_PATTERNS = [
    ("hyatt ziva", r"\bhyatt\s+ziva\b"),
    ("hyatt zilara", r"\bhyatt\s+zilara\b"),
    ("park hyatt", r"\bpark\s+hyatt\b"),
    ("grand hyatt", r"\bgrand\s+hyatt\b"),
    ("hyatt regency", r"\bhyatt\s+regency\b"),
    ("hyatt centric", r"\bhyatt\s+centric\b"),
    ("hyatt place", r"\bhyatt\s+place\b"),
    ("hyatt house", r"\bhyatt\s+house\b"),
    ("andaz", r"\bandaz\b"),
    ("alila", r"\balila\b"),
    ("jw marriott", r"\bjw\s+marriott\b"),
    ("ritz-carlton", r"\britz[\s-]*carlton\b"),
    ("st. regis", r"\bst\.?\s+regis\b"),
    ("westin", r"\bwestin\b"),
    ("sheraton", r"\bsheraton\b"),
    ("courtyard", r"\bcourtyard\b"),
    ("fairfield", r"\bfairfield\b"),
    ("residence inn", r"\bresidence\s+inn\b"),
    ("renaissance", r"\brenaissance\b"),
    ("moxy", r"\bmoxy\b"),
    ("waldorf astoria", r"\bwaldorf\s+astoria\b"),
    ("conrad", r"\bconrad\b"),
    ("doubletree", r"\bdoubletree\b"),
    ("embassy suites", r"\bembassy\s+suites\b"),
    ("hilton garden inn", r"\bhilton\s+garden\s+inn\b"),
    ("hampton inn", r"\bhampton\s+inn\b"),
    ("intercontinental", r"\bintercontinental\b"),
    ("kimpton", r"\bkimpton\b"),
    ("holiday inn express", r"\bholiday\s+inn\s+express\b"),
    ("holiday inn", r"\bholiday\s+inn(?!\s+express)\b"),
    ("crowne plaza", r"\bcrowne\s+plaza\b"),
    ("four seasons", r"\bfour\s+seasons\b"),
    ("mandarin oriental", r"\bmandarin\s+oriental\b"),
    ("shangri-la", r"\bshangri[\s-]*la\b"),
    ("peninsula", r"\bpeninsula\b"),
]


def detect_distinct_brand(title: str) -> str:
    low = ascii_fold(title).lower()
    low = re.split(r"\s*[:|]\s*|\s+[-–—]\s+", low)[0]
    for label, pat in DISTINCT_BRAND_PATTERNS:
        if re.search(pat, low):
            return label
    return ""


def log(msg: str) -> None:
    print(msg, flush=True)


def ascii_fold(val: str) -> str:
    norm = unicodedata.normalize("NFKD", str(val or ""))
    return norm.encode("ascii", "ignore").decode("ascii")


def normalize_venue_name(name: str, city_hint: str = "") -> str:
    """Normalize a venue title into a deterministic base-name key for duplicate detection."""
    s = ascii_fold(name).strip()
    # 1. Strip subtitles after ':', ' - ', ' – ', ' — ', or ' | '
    s = re.split(r"\s*[:|]\s*|\s+[-–—]\s+", s)[0].strip()
    s_low = s.lower()

    # 2. Strip collection suffixes (e.g. ', Curio Collection by Hilton', ', A Thompson Hotel')
    for pat in COLLECTION_SUFFIX_PATTERNS:
        s_low = re.sub(pat, "", s_low, flags=re.IGNORECASE).strip()

    # Replace '&' with 'and' then strip punctuation to spaces
    s_low = s_low.replace("&", " and ")
    s_low = re.sub(r"['’ʻ`]", "", s_low)
    s_low = re.sub(r"[^a-z0-9]+", " ", s_low).strip()

    # Strip leading 'the '
    s_low = re.sub(r"^the\s+", "", s_low).strip()

    # 3. Iteratively strip common trailing venue noise words (preserving >= 4 chars)
    changed = True
    while changed:
        changed = False
        for pat in TRAILING_NOISE_PATTERNS:
            nxt = re.sub(pat, "", s_low).strip()
            if nxt != s_low and len(re.sub(r"\s+", "", nxt)) >= 4:
                s_low = nxt
                changed = True
        # Strip trailing standalone 'hotel' or 'resort' ONLY if remaining core isn't tiny
        nxt2 = re.sub(r"\s+(?:hotel|resort|spa)$", "", s_low).strip()
        if nxt2 != s_low and len(re.sub(r"\s+", "", nxt2)) >= 5:
            s_low = nxt2
            changed = True

    compact = re.sub(r"\s+", "", s_low)

    # Optionally strip trailing city_hint ONLY if remaining core is NOT a bare hotel chain
    if city_hint:
        c_fold = re.sub(r"[^a-z0-9]+", " ", ascii_fold(city_hint).lower()).strip()
        if c_fold and s_low.endswith(" " + c_fold):
            cand = s_low[: -(len(c_fold) + 1)].strip()
            cand = re.sub(r"\s+(?:at|in|on|of)$", "", cand).strip()
            cand_compact = re.sub(r"\s+", "", cand)
            if len(cand_compact) >= 5 and cand_compact not in BARE_CHAIN_CORES:
                return cand_compact

    return compact


def has_valid_gps(row: dict) -> bool:
    lat = row.get("latitude")
    lng = row.get("longitude")
    if lat is None or lng is None:
        return False
    try:
        laf, lnf = float(lat), float(lng)
    except (TypeError, ValueError):
        return False
    return not (laf == 0.0 and lnf == 0.0) and abs(laf) <= 90.0 and abs(lnf) <= 180.0


def haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def are_rows_duplicate(r1: dict, r2: dict) -> Tuple[bool, str]:
    """Return (is_dup, reason) using strict normalized base-name match OR high fuzzy + GPS < 150m."""
    t1 = str(r1.get("post_title") or "")
    t2 = str(r2.get("post_title") or "")
    b1, b2 = detect_distinct_brand(t1), detect_distinct_brand(t2)
    if b1 and b2 and b1 != b2:
        return False, ""

    city1 = str(r1.get("destination_name") or "")
    k1_raw = normalize_venue_name(t1)
    k2_raw = normalize_venue_name(t2)
    k1_city = normalize_venue_name(t1, city1)
    k2_city = normalize_venue_name(t2, city1)

    if len(k1_raw) >= 3 and k1_raw == k2_raw:
        return True, f"exact_key:{k1_raw}"
    if len(k1_city) >= 5 and k1_city == k2_city and k1_city not in BARE_CHAIN_CORES:
        return True, f"exact_city_stripped:{k1_city}"

    # Check tight GPS (< 150m) + high name similarity
    if has_valid_gps(r1) and has_valid_gps(r2):
        dist_m = haversine_meters(float(r1["latitude"]), float(r1["longitude"]), float(r2["latitude"]), float(r2["longitude"]))
        if dist_m < 150.0:
            sim = max(
                SequenceMatcher(None, k1_raw, k2_raw).ratio(),
                SequenceMatcher(None, k1_city, k2_city).ratio(),
            )
            if sim >= 0.84:
                return True, f"fuzzy_gps({sim:.2f},{dist_m:.0f}m):{k1_raw}"
            # Also catch prefix containment at < 150m when >= 8 chars (e.g. 'andazmaui' vs 'andazmauiatwailea')
            shorter, longer = (k1_raw, k2_raw) if len(k1_raw) <= len(k2_raw) else (k2_raw, k1_raw)
            if len(shorter) >= 8 and longer.startswith(shorter):
                return True, f"prefix_gps({dist_m:.0f}m):{shorter}"

    return False, ""


def get_bq() -> bigquery.Client:
    g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    tok = subprocess.check_output([g, "auth", "print-access-token"], text=True).strip()
    return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=tok))


def resolve_wp_credentials() -> Tuple[str, str]:
    """Resolve WP_USER and WP_APP_PASS from env, Windows user env, or Cloud Function config (never hardcoded)."""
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
        raise RuntimeError("Could not resolve WP_USER / WP_APP_PASS from environment or gcloud config.")
    return user, app_pass


def build_wp_headers(user: str, app_pass: str) -> Dict[str, str]:
    tok = base64.b64encode(f"{user}:{app_pass}".encode("utf-8")).decode("utf-8")
    return {"Authorization": f"Basic {tok}", "Content-Type": "application/json", "User-Agent": "FunnaDeduplicator/1.0"}


def fetch_live_wp_posts(session: requests.Session, headers: Dict[str, str], cpt: str) -> List[dict]:
    posts = []
    page = 1
    while True:
        url = f"{WP_BASE_URL}/wp-json/wp/v2/{cpt}?per_page=100&page={page}&status=any&_fields=id,slug,link,status,title,meta"
        for attempt in range(3):
            res = session.get(url, headers=headers, timeout=30)
            if res.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                break
            time.sleep(1.5 * (attempt + 1))
        if res.status_code != 200:
            break
        batch = res.json()
        if not isinstance(batch, list) or not batch:
            break
        posts.extend(batch)
        total_pages = int(res.headers.get("X-WP-TotalPages", "1") or "1")
        if page >= total_pages:
            break
        page += 1
    return posts


def score_candidate(row: dict, wp_by_sid: Dict[str, List[dict]], pinned_top10_ids: Set[str]) -> Tuple[float, str]:
    sid = str(row["bq_sync_id"])
    score = 0.0

    # 1. Live wp_post_id (either in BigQuery column OR live in WordPress REST API)
    wp_posts = wp_by_sid.get(sid) or []
    live_wp_id = row.get("wp_post_id") or (wp_posts[0]["id"] if wp_posts else None)
    if live_wp_id:
        score += 1000.0

    # 2. Valid GPS coordinates
    if has_valid_gps(row):
        score += 300.0

    # 3. Non-null hero_image_url
    hero = str(row.get("hero_image_url") or "").strip()
    if hero:
        score += 250.0
        if "wikimedia.org" in hero.lower():
            score += 25.0

    # 4. Accolade badge or points_cost_low
    accolade = str(row.get("accolade_badge") or "").strip()
    pts_low = row.get("points_cost_low")
    if accolade and accolade.lower() != "local classic":
        score += 130.0
    elif accolade:
        score += 45.0
    if pts_low is not None and int(pts_low or 0) > 0:
        score += 130.0

    # Bonus if currently referenced in destinations.top_redemptions_json
    if sid in pinned_top10_ids:
        score += 60.0

    # 5. Longer review / description
    desc = str(row.get("content_intro_vibe") or row.get("content_review") or "")
    score += min(len(desc), 1500) * 0.08

    # Extra richness tiebreakers (FAQs, must_try_dishes, insider_tips)
    if str(row.get("faq_json") or "").strip() not in ("", "[]"):
        score += 25.0
    if row.get("must_try_dishes"):
        score += 20.0
    if str(row.get("insider_tips") or "").strip():
        score += 20.0

    # 6. Most recent last_verified_timestamp
    ts = row.get("last_verified_timestamp")
    if isinstance(ts, datetime):
        score += min(50.0, max(0.0, (ts.timestamp() - 1_700_000_000) / 10_000_000))

    return (round(score, 3), sid)


def sql_lit(val: str) -> str:
    escaped = str(val or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
    return f"'{escaped}'"


def inspect_live_columns(bq: bigquery.Client) -> Dict[str, Set[str]]:
    cols_map: Dict[str, Set[str]] = {}
    for tbl in ("destinations", "accommodations", "dining", "activities"):
        cols = {
            r["column_name"]
            for r in bq.query(f"""
                SELECT column_name
                FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.COLUMNS`
                WHERE table_name = '{tbl}'
            """).result()
        }
        cols_map[tbl] = cols
    return cols_map


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe BigQuery + WordPress venue deduplicator")
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--dry-run", action="store_true", help="Print audit report without modifying BigQuery or WordPress (default)")
    grp.add_argument("--execute", action="store_true", help="Rewrite relational arrays and delete BigQuery & WordPress duplicates/orphans")
    args = parser.parse_args()
    execute_mode = bool(args.execute)

    bq = get_bq()
    cols_map = inspect_live_columns(bq)
    log(
        "Live schema verified: "
        + ", ".join(f"{t} ({len(c)} cols)" for t, c in cols_map.items())
    )

    wp_user, wp_pass = resolve_wp_credentials()
    wp_headers = build_wp_headers(wp_user, wp_pass)
    session = requests.Session()

    # Fetch live WordPress CPT posts for accurate wp_post_id scoring + orphan/duplicate WP post detection
    wp_posts_by_tbl: Dict[str, List[dict]] = {}
    wp_by_sid_tbl: Dict[str, Dict[str, List[dict]]] = {}
    for tbl in VENUE_TABLES:
        wposts = fetch_live_wp_posts(session, wp_headers, tbl)
        wp_posts_by_tbl[tbl] = wposts
        smap: Dict[str, List[dict]] = {}
        for p in wposts:
            sid = str((p.get("meta") or {}).get("bq_sync_id") or "").strip()
            if sid:
                smap.setdefault(sid, []).append(p)
        wp_by_sid_tbl[tbl] = smap
        log(f"Loaded {len(wposts)} live WordPress `{tbl}` posts.")

    # Check destinations.top_redemptions_json for pinned IDs
    pinned_top10_ids: Set[str] = set()
    dest_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.destinations`").result()]
    for dr in dest_rows:
        raw_tr = dr.get("top_redemptions_json")
        if raw_tr:
            try:
                for it in json.loads(raw_tr):
                    if it.get("bq_sync_id"):
                        pinned_top10_ids.add(str(it["bq_sync_id"]))
            except Exception:
                pass

    # Detect duplicate groups across accommodations, dining, and activities
    dup_groups: List[dict] = []
    loser_to_winner: Dict[str, Dict[str, str]] = {t: {} for t in VENUE_TABLES}
    all_bq_sids_by_tbl: Dict[str, Set[str]] = {t: set() for t in VENUE_TABLES}

    for tbl in VENUE_TABLES:
        rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}`").result()]
        by_loc: Dict[str, List[dict]] = {}
        for r in rows:
            all_bq_sids_by_tbl[tbl].add(str(r["bq_sync_id"]))
            by_loc.setdefault(str(r.get("location_slug") or ""), []).append(r)

        for loc_slug, lrows in sorted(by_loc.items()):
            n = len(lrows)
            parent = list(range(n))

            def find(x: int) -> int:
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            reasons: Dict[int, str] = {}
            for i in range(n):
                for j in range(i + 1, n):
                    is_dup, reason = are_rows_duplicate(lrows[i], lrows[j])
                    if is_dup:
                        ri, rj = find(i), find(j)
                        if ri != rj:
                            parent[rj] = ri
                            reasons[ri] = reason

            comps: Dict[int, List[dict]] = {}
            for i in range(n):
                comps.setdefault(find(i), []).append(lrows[i])

            for root_idx, comp in comps.items():
                if len(comp) < 2:
                    continue
                scored = sorted(
                    comp,
                    key=lambda r: score_candidate(r, wp_by_sid_tbl[tbl], pinned_top10_ids),
                    reverse=True,
                )
                winner = scored[0]
                losers = scored[1:]
                norm_k = normalize_venue_name(winner.get("post_title") or "", str(winner.get("destination_name") or ""))
                dup_groups.append({
                    "table": tbl,
                    "location_slug": loc_slug,
                    "normalized_key": norm_k,
                    "match_reason": reasons.get(root_idx, f"exact_key:{norm_k}"),
                    "winner": winner,
                    "losers": losers,
                })
                for lrow in losers:
                    loser_to_winner[tbl][str(lrow["bq_sync_id"])] = str(winner["bq_sync_id"])

    # Also scan WordPress CPTs for:
    #   a) Orphaned WP posts whose bq_sync_id (or missing bq_sync_id) is NOT in BigQuery (excluding winners)
    #   b) Duplicate WP posts sharing the exact same winner bq_sync_id (keep highest/published ID, remove extra copy)
    surviving_bq_sids: Dict[str, Set[str]] = {
        t: (all_bq_sids_by_tbl[t] - set(loser_to_winner[t].keys()))
        for t in VENUE_TABLES
    }
    wp_loser_posts: List[Tuple[str, dict, str]] = []  # (tbl, wp_post, reason)

    for tbl in VENUE_TABLES:
        seen_winner_wp: Dict[str, dict] = {}
        for p in sorted(wp_posts_by_tbl[tbl], key=lambda x: (0 if x.get("status") == "publish" else 1, int(x["id"]))):
            sid = str((p.get("meta") or {}).get("bq_sync_id") or "").strip()
            if sid in loser_to_winner[tbl]:
                wp_loser_posts.append((tbl, p, f"loser_for->{loser_to_winner[tbl][sid]}"))
            elif not sid or sid not in surviving_bq_sids[tbl]:
                wp_loser_posts.append((tbl, p, f"orphan_not_in_bq(bq_sync_id={sid or 'EMPTY'})"))
            else:
                if sid in seen_winner_wp:
                    wp_loser_posts.append((tbl, p, f"duplicate_wp_post_same_sync_id({sid})"))
                else:
                    seen_winner_wp[sid] = p

    # Print clear audit report
    mode_banner = "EXECUTE MODE" if execute_mode else "DRY-RUN AUDIT MODE (no changes made)"
    log(f"\n{'=' * 100}\nFUN-NA VENUE DEDUPLICATION REPORT — {mode_banner}\n{'=' * 100}")
    log(f"BigQuery duplicate groups detected: {len(dup_groups)} (total loser BQ rows: {sum(len(g['losers']) for g in dup_groups)})")
    log(f"WordPress loser/orphan posts to delete: {len(wp_loser_posts)}\n")

    for idx, g in enumerate(dup_groups, start=1):
        tbl = g["table"]
        w = g["winner"]
        w_sid = str(w["bq_sync_id"])
        w_wps = wp_by_sid_tbl[tbl].get(w_sid) or []
        w_wpid = w.get("wp_post_id") or (w_wps[0]["id"] if w_wps else "None")
        w_score = score_candidate(w, wp_by_sid_tbl[tbl], pinned_top10_ids)[0]
        log(
            f"[{idx:02d}] {tbl:14s} | {g['location_slug']:20s} | key='{g['normalized_key']}' ({g['match_reason']})\n"
            f"     WINNER: bq={w_sid} | wp_id={w_wpid} | score={w_score} | title={w.get('post_title')}"
        )
        for lrow in g["losers"]:
            l_sid = str(lrow["bq_sync_id"])
            l_wps = wp_by_sid_tbl[tbl].get(l_sid) or []
            l_wpid = lrow.get("wp_post_id") or (l_wps[0]["id"] if l_wps else "None")
            l_url = l_wps[0].get("link") if l_wps else "(no WP post)"
            l_score = score_candidate(lrow, wp_by_sid_tbl[tbl], pinned_top10_ids)[0]
            log(f"     LOSER : bq={l_sid} | wp_id={l_wpid} | score={l_score} | title={lrow.get('post_title')} | url={l_url}")

    extra_orphans = [x for x in wp_loser_posts if not x[2].startswith("loser_for->")]
    if extra_orphans:
        log(f"\nAdditional Orphaned / Duplicate-Sync-ID WordPress Posts ({len(extra_orphans)}):")
        for tbl, p, rsn in extra_orphans:
            t_rend = (p.get("title") or {}).get("rendered") or p.get("slug")
            log(f"  - [{tbl}] wp_id={p['id']} | {rsn} | title={t_rend} | url={p.get('link')}")

    if not execute_mode:
        log("\nDry-run complete. Re-run with `--execute` to apply BigQuery rewrites/deletions and WordPress REST deletions.")
        return 0

    # =========================================================================
    # --execute MODE
    # =========================================================================
    log("\n--- STEP 1: Rewriting & deduplicating relational array columns in BigQuery ---")
    flat_map: Dict[str, str] = {}
    for m in loser_to_winner.values():
        flat_map.update(m)

    if flat_map:
        map_structs = ", ".join(
            f"STRUCT({sql_lit(k)} AS loser_id, {sql_lit(v)} AS winner_id)"
            for k, v in flat_map.items()
        )

        def rewrite_array_col(table: str, col: str) -> None:
            if col not in cols_map[table]:
                return
            sql = f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.{table}` T
            SET {col} = ARRAY(
              SELECT DISTINCT COALESCE(M.winner_id, elem)
              FROM UNNEST(IFNULL(T.{col}, ARRAY<STRING>[])) AS elem
              LEFT JOIN UNNEST([{map_structs}]) AS M ON elem = M.loser_id
              WHERE elem IS NOT NULL AND elem != ''
            )
            WHERE ARRAY_LENGTH(T.{col}) > 0
            """
            bq.query(sql).result()
            log(f"  Rewrote & deduplicated `{table}.{col}`")

        # Rewrite all relational array columns that exist in live schema
        for dc in ("top_accommodation_ids", "top_dining_ids", "nearby_dining_ids", "top_activity_ids", "related_activity_ids"):
            rewrite_array_col("destinations", dc)
        for ac in ("nearby_dining_ids", "related_activity_ids"):
            rewrite_array_col("accommodations", ac)
        for dnc in ("nearby_accommodation_ids",):
            rewrite_array_col("dining", dnc)
        for actc in ("nearby_dining_ids",):
            rewrite_array_col("activities", actc)

        # Also rewrite any loser accommodation IDs inside destinations.top_redemptions_json
        if "top_redemptions_json" in cols_map["destinations"]:
            dest_updates = []
            for dr in bq.query(f"SELECT bq_sync_id, top_redemptions_json FROM `{PROJECT_ID}.{DATASET_ID}.destinations` WHERE top_redemptions_json IS NOT NULL").result():
                try:
                    items = json.loads(dr["top_redemptions_json"])
                except Exception:
                    continue
                changed = False
                dedup_items = []
                seen_sids = set()
                for it in items:
                    old_sid = str(it.get("bq_sync_id") or "")
                    new_sid = flat_map.get(old_sid, old_sid)
                    if new_sid != old_sid:
                        it["bq_sync_id"] = new_sid
                        changed = True
                    if new_sid in seen_sids:
                        changed = True
                        continue
                    seen_sids.add(new_sid)
                    it["rank"] = len(dedup_items) + 1
                    dedup_items.append(it)
                if changed:
                    dest_updates.append(
                        f"STRUCT({sql_lit(dr['bq_sync_id'])} AS bq_sync_id, {sql_lit(json.dumps(dedup_items, ensure_ascii=False))} AS top_redemptions_json)"
                    )
            if dest_updates:
                bq.query(f"""
                    MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
                    USING UNNEST([{', '.join(dest_updates)}]) S
                    ON T.bq_sync_id = S.bq_sync_id
                    WHEN MATCHED THEN UPDATE SET T.top_redemptions_json = S.top_redemptions_json
                """).result()
                log(f"  Updated `destinations.top_redemptions_json` on {len(dest_updates)} destinations.")

    log("\n--- STEP 2: Deleting loser rows from BigQuery ---")
    for tbl in VENUE_TABLES:
        l_ids = sorted(loser_to_winner[tbl].keys())
        if not l_ids:
            log(f"  `{tbl}`: 0 loser rows to delete.")
            continue
        in_list = ", ".join(sql_lit(x) for x in l_ids)
        bq.query(f"DELETE FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}` WHERE bq_sync_id IN ({in_list})").result()
        log(f"  Deleted {len(l_ids)} loser rows from BigQuery `{tbl}`.")

    log("\n--- STEP 3: Deleting loser & orphaned WordPress posts via REST API ---")
    deleted_urls: List[str] = []
    failed_wp = 0
    for tbl, p, rsn in wp_loser_posts:
        wp_id = int(p["id"])
        link = str(p.get("link") or f"{WP_BASE_URL}/?p={wp_id}")
        del_url = f"{WP_BASE_URL}/wp-json/wp/v2/{tbl}/{wp_id}?force=true"
        ok = False
        for attempt in range(3):
            try:
                res = session.delete(del_url, headers=wp_headers, timeout=30)
                if res.status_code in (200, 202, 404, 410):
                    ok = True
                    break
            except requests.RequestException:
                pass
            time.sleep(1.5 * (attempt + 1))
        if ok:
            deleted_urls.append(link)
            log(f"  DELETED WP [{tbl} #{wp_id}] ({rsn}) -> {link}")
        else:
            failed_wp += 1
            log(f"  ERROR deleting WP [{tbl} #{wp_id}] -> {link}")

    log(f"\nSummary: Deleted {len(deleted_urls)} WordPress posts ({failed_wp} failed).")
    return 1 if failed_wp else 0


if __name__ == "__main__":
    raise SystemExit(main())
