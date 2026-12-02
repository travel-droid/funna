"""Deep points-hotel & redemption-options scaler for fun-na.com.

Discovers ALL remaining unbuilt points-bookable hotels across all 22 live destinations
from `wikivoyage_listings` (`sleep`) and `v_clean_points_content` (TPG + UpgradedPoints),
supports all 8 major hotel loyalty & portal ecosystems:
  - world-of-hyatt
  - marriott-bonvoy
  - hilton-honors
  - ihg-one-rewards
  - accor-live-limitless
  - choice-privileges
  - wyndham-rewards
  - independent-luxury (Amex FHR / Chase The Edit / Capital One Premier Collection)

Enforces deterministic brand-to-loyalty validation, preserves exact GPS coordinates,
and performs insert-only BigQuery MERGEs without overwriting existing accommodations.

Usage:
  python scale_hotels_and_redemptions.py --dry-run
  python scale_hotels_and_redemptions.py [--cities "Chicago,Paris"]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from google.cloud import bigquery
from google.genai import errors as genai_errors
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"

LOYALTY_ECOSYSTEM_MAP = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "accor-live-limitless": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "choice-privileges": ["Citi ThankYou", "Capital One Miles", "Amex Membership Rewards"],
    "wyndham-rewards": ["Capital One Miles", "Citi ThankYou"],
    "independent-luxury": ["Amex Membership Rewards", "Chase Ultimate Rewards", "Capital One Miles"],
}

CHAIN_REGEX_SQL = (
    r"hyatt|andaz|alila|thompson|park hyatt|grand hyatt|miraval|unbound|"
    r"marriott|ritz-carlton|st\.?\s*regis|westin|sheraton|w hotel|jw marriott|edition|autograph|courtyard|renaissance|le meridien|le méridien|ac hotel|moxy|aloft|four points|luxury collection|tribute portfolio|"
    r"hilton|waldorf|conrad|curio|lxr|canopy|doubletree|signia|embassy suites|hampton|tapestry|homewood|"
    r"intercontinental|kimpton|six senses|regent|hotel indigo|crowne plaza|holiday inn|vignette|ihg|"
    r"fairmont|sofitel|raffles|pullman|novotel|mgallery|swissotel|swissôtel|banyan tree|mercure|accor|"
    r"choice|cambria|clarion|ascend|comfort inn|radisson|"
    r"wyndham|dolce|registry collection|"
    r"four seasons|mandarin oriental|peninsula|aman |rosewood|belmond|anantara|shangri-la"
)


class FAQItem(BaseModel):
    q: str = Field(description="High-intent traveler question")
    a: str = Field(description="Concise, accurate, original Fun-na answer (1-2 sentences)")


class ScaledHotel(BaseModel):
    source_listing_index: Optional[int] = Field(default=None, description="0-based index from [SLEEP #i] if matched, else null")
    property_short_slug: str = Field(description="Short snake_case hotel slug, e.g. 'fairmont_chicago_millennium_park'")
    post_title: str = Field(description="Editorial hotel title, e.g. 'Fairmont Chicago Millennium Park: Accor Luxury Steps from the Park'")
    loyalty_program_slug: str = Field(
        description="Strictly one of: 'world-of-hyatt', 'marriott-bonvoy', 'hilton-honors', 'ihg-one-rewards', 'accor-live-limitless', 'choice-privileges', 'wyndham-rewards', 'independent-luxury'"
    )
    category_tier: str = Field(description="Award tier or positioning label, e.g. 'Category 5', 'Upper Upscale', 'Accor Luxury', 'Choice Sweet Spot', 'Luxury Portal / FHR'")
    points_cost_low: int = Field(description="Typical off-peak standard room award rate per night in points (integer > 0)")
    points_cost_high: int = Field(description="Typical peak standard room award rate per night in points (integer >= points_cost_low)")
    cash_rate_low: int = Field(description="Typical off-peak nightly cash rate in USD integer (> 0)")
    cash_rate_high: int = Field(description="Typical peak nightly cash rate in USD integer (>= cash_rate_low)")
    resort_fee_cash: int = Field(description="Nightly resort/destination fee in USD integer (0 if none)")
    waives_resort_fees_on_award: bool = Field(description="True for World of Hyatt and Hilton Honors; False otherwise")
    max_room_occupancy: int = Field(description="Standard room max occupancy (2, 3, or 4)")
    kids_club_available: bool = Field(description="True if family kids club/programming available")
    distance_from_airport_mins: int = Field(description="Transfer time in minutes from primary airport")
    has_club_lounge: bool = Field(description="True if executive/club lounge available")
    has_connecting_rooms: bool = Field(description="True if connecting rooms available")
    has_dedicated_spa: bool = Field(description="True if full-service spa available")
    has_zero_entry_pool: bool = Field(description="True if family/resort pool available")
    amenity_highlights: List[str] = Field(description="3 to 5 standout amenities")
    elite_status_perks: str = Field(description="1-2 sentence accurate summary of elite/portal perks for THIS hotel's true loyalty program")
    on_property_dining: str = Field(description="1 sentence describing signature on-site dining or breakfast")
    street_address: str = Field(description="Real street address")
    city: str = Field(description="City name")
    country_code: str = Field(description="2-letter ISO country code")
    latitude: float = Field(description="Property latitude")
    longitude: float = Field(description="Property longitude")
    neighborhood_vibe: str = Field(description="Short neighborhood vibe label")
    content_intro_vibe: str = Field(description="Original 2-3 sentence review of the property and its points redemption strategy")
    content_pros_cons: str = Field(description="Concise pros and trade-offs for award travelers")
    content_room_recommendation: str = Field(description="Specific award room or upgrade tip")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO description under 155 chars")
    faqs: List[FAQItem] = Field(description="2 concise property-specific Q&As")


class ScaledHotelBatch(BaseModel):
    accommodations: List[ScaledHotel]


def get_gemini_key() -> str:
    val = os.environ.get("GEMINI_API_KEY", "").strip()
    if not val and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                val = str(winreg.QueryValueEx(reg, "GEMINI_API_KEY")[0]).strip()
        except OSError:
            val = ""
    return val


def get_bq() -> bigquery.Client:
    g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    tok = subprocess.check_output([g, "auth", "print-access-token"], text=True).strip()
    return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=tok))


def clean_snake(val: str, max_len: int = 34) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (val or "").lower()).strip("_")
    return s[:max_len].strip("_") or "hotel"


def norm_name_key(val: str) -> str:
    base = re.split(r"[:–\-]", (val or ""))[0]
    return re.sub(r"[^a-z0-9]", "", base.lower())


def sql_lit(val: Any) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        return repr(round(val, 6))
    if isinstance(val, (list, tuple)):
        inner = ", ".join(sql_lit(str(x)) for x in val if x is not None)
        return f"ARRAY<STRING>[{inner}]"
    escaped = str(val).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\r", "")
    return f"'{escaped}'"


def resolve_loyalty_program(post_title: str, claimed_slug: str) -> str:
    """Deterministically map hotel brand names to their true loyalty program."""
    t = (post_title or "").lower()
    if any(k in t for k in ("fairmont", "sofitel", "raffles", "pullman", "novotel", "mgallery", "swissotel", "swissôtel", "banyan tree", "mercure", "ibis", "accor")):
        return "accor-live-limitless"
    if any(k in t for k in ("cambria", "clarion", "ascend", "comfort inn", "comfort suites", "quality inn", "radisson", "choice hotel")):
        return "choice-privileges"
    if any(k in t for k in ("wyndham", "dolce", "registry collection", "tryp by wyndham", "ramada", "la quinta")):
        return "wyndham-rewards"
    if any(k in t for k in ("four seasons", "anantara", "mandarin oriental", "peninsula", "aman ", "rosewood", "belmond", "one&only", "shangri-la", "langham", "capella", "bulgari hotel", "cheval blanc", "montage", "auberge", "soneva")):
        return "independent-luxury"
    if any(k in t for k in ("hyatt", "andaz", "alila", "thompson", "ventana", "miraval", "unbound collection", "caption by hyatt", "jdv")):
        return "world-of-hyatt"
    if any(k in t for k in ("marriott", "ritz-carlton", "ritz carlton", "st. regis", "st regis", "westin", "sheraton", "w hotel", "w ", "edition", "autograph", "courtyard", "ac hotel", "le meridien", "le méridien", "renaissance", "luxury collection", "moxy", "aloft", "four points", "tribute portfolio", "residence inn", "springhill", "fairfield")):
        return "marriott-bonvoy"
    if any(k in t for k in ("hilton", "waldorf", "conrad", "curio", "lxr", "canopy", "doubletree", "signia", "embassy suites", "hampton", "tapestry", "homewood", "tru by hilton")):
        return "hilton-honors"
    if any(k in t for k in ("intercontinental", "kimpton", "six senses", "regent", "hotel indigo", "crowne plaza", "holiday inn", "vignette", "even hotel", "voco", "avid hotel")):
        return "ihg-one-rewards"
    slug = re.sub(r"[^a-z0-9]+", "-", (claimed_slug or "").lower()).strip("-")
    return slug if slug in LOYALTY_ECOSYSTEM_MAP else "independent-luxury"


def fix_existing_accor_mismatches(bq: bigquery.Client, dry_run: bool) -> None:
    """Fix any existing accommodations (e.g. Novotel, Fairmont, Sofitel) to their true Accor Live Limitless program."""
    rows = list(bq.query(
        f"SELECT bq_sync_id, post_title, loyalty_program_slug FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`"
    ).result())
    for r in rows:
        true_prog = resolve_loyalty_program(r["post_title"], r["loyalty_program_slug"])
        if true_prog != r["loyalty_program_slug"] and true_prog in ("accor-live-limitless", "choice-privileges", "wyndham-rewards", "independent-luxury"):
            print(f"  [FIX EXISTING] {r['bq_sync_id']}: {r['loyalty_program_slug']} -> {true_prog} ({r['post_title']})", flush=True)
            if not dry_run:
                partners = LOYALTY_ECOSYSTEM_MAP[true_prog]
                bq.query(f"""
                    UPDATE `{PROJECT_ID}.{DATASET_ID}.accommodations`
                    SET loyalty_program_slug = {sql_lit(true_prog)},
                        transfer_partners = {sql_lit(partners)},
                        waives_resort_fees_on_award = FALSE,
                        last_verified_timestamp = CURRENT_TIMESTAMP()
                    WHERE bq_sync_id = {sql_lit(r['bq_sync_id'])}
                """).result()


def fetch_city_hotel_candidates(bq: bigquery.Client, dest: Dict[str, Any], existing_keys: set) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    dest_name = (dest.get("destination_name") or "").strip()
    wv_city = "Washington, D.C." if dest_name.lower() == "washington" else dest_name

    # Fetch ALL chain hotels from wikivoyage_listings (rolled up across districts)
    sleep_rows = [
        dict(r)
        for r in bq.query(
            f"""
            SELECT name, address, latitude, longitude, price, SUBSTR(IFNULL(content, ''), 1, 320) AS content, destination_title
            FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_listings`
            WHERE (LOWER(destination_title) = LOWER(@wv) OR STARTS_WITH(LOWER(destination_title), CONCAT(LOWER(@wv), '/')))
              AND LOWER(listing_type) = 'sleep'
              AND name IS NOT NULL AND TRIM(name) != ''
              AND REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(name, ''), ' ', IFNULL(content, ''))), @rx)
            ORDER BY
              IF(latitude IS NOT NULL AND longitude IS NOT NULL, 0, 1),
              LENGTH(IFNULL(content, '')) DESC
            LIMIT 45
            """,
            job_config=bigquery.QueryJobConfig(query_parameters=[
                bigquery.ScalarQueryParameter("wv", "STRING", wv_city),
                bigquery.ScalarQueryParameter("rx", "STRING", CHAIN_REGEX_SQL),
            ]),
        ).result()
    ]

    # Deduplicate against already-live hotels in this destination
    fresh_sleep = []
    seen_local = set()
    for r in sleep_rows:
        nk = norm_name_key(r["name"])
        if not nk or nk in existing_keys or nk in seen_local:
            continue
        if any(nk in ek or ek in nk for ek in existing_keys if len(ek) >= 7 and len(nk) >= 7):
            continue
        seen_local.add(nk)
        fresh_sleep.append(r)

    # Fetch evergreen TPG + UpgradedPoints hotel reviews/guides for this city
    city_low = dest_name.lower()
    pts_rows = [
        dict(r)
        for r in bq.query(
            f"""
            SELECT UPPER(source) AS src, title, SUBSTR(IFNULL(content_text, ''), 1, 2500) AS excerpt
            FROM `{PROJECT_ID}.{DATASET_ID}.v_clean_points_content`
            WHERE (STRPOS(LOWER(IFNULL(title, '')), @city) > 0 OR STRPOS(LOWER(IFNULL(url, '')), REPLACE(@city, ' ', '-')) > 0)
              AND REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(title, ''), ' ', IFNULL(url, ''))), r'hotel|resort|hyatt|marriott|hilton|ihg|accor|choice|wyndham|review|best|stay|points')
            ORDER BY content_timestamp DESC
            LIMIT 5
            """,
            job_config=bigquery.QueryJobConfig(query_parameters=[
                bigquery.ScalarQueryParameter("city", "STRING", city_low),
            ]),
        ).result()
    ]

    return fresh_sleep, pts_rows


def synthesize_hotel_batch(
    client: genai.Client,
    models: List[str],
    dest: Dict[str, Any],
    existing_titles: List[str],
    sleep_batch: List[Dict[str, Any]],
    pts_articles: List[Dict[str, Any]],
    target_count: int,
) -> Tuple[List[Dict[str, Any]], str, int, int]:
    dest_name = dest["destination_name"]
    sleep_lines = "\n".join(
        f"[SLEEP #{i}] name={json.dumps(r['name'])} | address={json.dumps(r.get('address') or '')} "
        f"| lat={r.get('latitude')} | lng={r.get('longitude')} | price={json.dumps(r.get('price') or '')} "
        f"| notes={json.dumps(r.get('content') or '')}"
        for i, r in enumerate(sleep_batch)
    ) or "(No Wikivoyage listings — use real, verified points-bookable hotels in this destination from the TPG/UP guides and major chains)"

    pts_text = "\n\n".join(
        f"[{a['src']}] {a['title']}\n{a['excerpt']}" for a in pts_articles
    ) or "(None)"

    prompt = f"""You are the lead hotel points-strategy editor for fun-na.com.
Generate EXACTLY {target_count} NEW, real, verified points-bookable hotels in **{dest_name}** ({dest.get('country')}, {dest.get('region')}) that do NOT duplicate any of our already-live hotels.

Already live in {dest_name} (DO NOT DUPLICATE): {json.dumps(existing_titles)}

STRICT RULES:
1. Ground hotels in the [SLEEP #i] listings below (setting `source_listing_index` to `i` and preserving real address & GPS) and the TPG/UpgradedPoints guides.
2. Cover the FULL spectrum of real redemption options available in {dest_name}:
   - `world-of-hyatt` (Hyatt, Park Hyatt, Grand Hyatt, Andaz, Alila, Thompson, Unbound)
   - `marriott-bonvoy` (Marriott, JW Marriott, Ritz-Carlton, St. Regis, Westin, Sheraton, W, EDITION, Autograph, Le Méridien, AC, Moxy, Courtyard, Renaissance)
   - `hilton-honors` (Hilton, Waldorf Astoria, Conrad, Curio, LXR, Canopy, DoubleTree, Signia, Embassy Suites, Tapestry)
   - `ihg-one-rewards` (InterContinental, Kimpton, Six Senses, Regent, Hotel Indigo, Crowne Plaza, Holiday Inn, Vignette)
   - `accor-live-limitless` (Fairmont, Sofitel, Raffles, Pullman, Novotel, MGallery, Swissôtel, Banyan Tree, Mercure)
   - `choice-privileges` (Cambria, Ascend, Clarion, Comfort, Radisson)
   - `wyndham-rewards` (Wyndham, Dolce, Registry Collection)
   - `independent-luxury` (Four Seasons, Mandarin Oriental, Peninsula, Aman, Rosewood, Belmond, Anantara — ONLY if iconic luxury portal/FHR property; NEVER mislabel these as Hilton/Marriott/Hyatt!)
3. Write 100% original Fun-na prose with realistic 2026 off-peak & peak points rates and USD cash rates.

=== [SLEEP] CHAIN HOTEL CANDIDATES ===
{sleep_lines}

=== TPG / UPGRADED POINTS GUIDES ===
{pts_text}
"""
    for mid in models[:6]:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=mid,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=ScaledHotelBatch,
                        temperature=0.25,
                    ),
                )
                parsed: ScaledHotelBatch = resp.parsed or ScaledHotelBatch.model_validate_json(resp.text)
                usage = getattr(resp, "usage_metadata", None)
                in_t = getattr(usage, "prompt_token_count", 0) or 0
                out_t = getattr(usage, "candidates_token_count", 0) or 0
                if models[0] != mid:
                    models.remove(mid)
                    models.insert(0, mid)
                return [m.model_dump() for m in parsed.accommodations[:target_count]], mid, in_t, out_t
            except Exception as err:
                code = getattr(err, "code", None)
                if attempt == 0 and code in (429, 503):
                    time.sleep(3)
                    continue
                print(f"    Model '{mid}' error ({code or type(err).__name__}); trying next...", flush=True)
                break
    return [], models[0], 0, 0


def merge_new_hotels(bq: bigquery.Client, dest: Dict[str, Any], rows: List[Dict[str, Any]], cards: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    loc_slug = dest["location_slug"]
    selects = [
        f"""
        SELECT {sql_lit(a['bq_sync_id'])} AS bq_sync_id, {sql_lit(a['location_slug'])} AS location_slug,
          {sql_lit(a['region'])} AS region, {sql_lit(a['country'])} AS country, {sql_lit(a['destination_name'])} AS destination_name,
          {sql_lit(a['loyalty_program_slug'])} AS loyalty_program_slug, {sql_lit(a['nearby_dining_ids'])} AS nearby_dining_ids,
          {sql_lit(a['related_activity_ids'])} AS related_activity_ids, ARRAY<STRING>[] AS packing_list_product_ids,
          CAST({sql_lit(a['points_cost_low'])} AS INT64) AS points_cost_low, CAST({sql_lit(a['points_cost_high'])} AS INT64) AS points_cost_high,
          CAST({sql_lit(a['cash_rate_low'])} AS INT64) AS cash_rate_low, CAST({sql_lit(a['cash_rate_high'])} AS INT64) AS cash_rate_high,
          {sql_lit(a['category_tier'])} AS category_tier, {sql_lit(a['transfer_partners'])} AS transfer_partners,
          CAST({sql_lit(a['max_room_occupancy'])} AS INT64) AS max_room_occupancy, {sql_lit(a['elite_status_perks'])} AS elite_status_perks,
          {sql_lit(a['kids_club_available'])} AS kids_club_available, CAST({sql_lit(a['distance_from_airport_mins'])} AS INT64) AS distance_from_airport_mins,
          CAST({sql_lit(a['resort_fee_cash'])} AS INT64) AS resort_fee_cash, {sql_lit(a['waives_resort_fees_on_award'])} AS waives_resort_fees_on_award,
          ARRAY<STRING>[] AS gallery_image_urls, {sql_lit(a['on_property_dining'])} AS on_property_dining,
          {sql_lit(a['has_club_lounge'])} AS has_club_lounge, {sql_lit(a['has_connecting_rooms'])} AS has_connecting_rooms,
          {sql_lit(a['has_dedicated_spa'])} AS has_dedicated_spa, {sql_lit(a['has_zero_entry_pool'])} AS has_zero_entry_pool,
          {sql_lit(a['amenity_highlights'])} AS amenity_highlights, {sql_lit(a['seo_meta_title'])} AS seo_meta_title,
          {sql_lit(a['seo_meta_description'])} AS seo_meta_description, {sql_lit(a['faq_json'])} AS faq_json,
          CAST({sql_lit(a['latitude'])} AS FLOAT64) AS latitude, CAST({sql_lit(a['longitude'])} AS FLOAT64) AS longitude,
          {sql_lit(a['street_address'])} AS street_address, {sql_lit(a['city'])} AS city, {sql_lit(a['country_code'])} AS country_code,
          {sql_lit(a['neighborhood_vibe'])} AS neighborhood_vibe, {sql_lit(a['post_title'])} AS post_title,
          {sql_lit(a['content_intro_vibe'])} AS content_intro_vibe, {sql_lit(a['content_pros_cons'])} AS content_pros_cons,
          {sql_lit(a['content_room_recommendation'])} AS content_room_recommendation
        """
        for a in rows
    ]
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
        USING ({' UNION ALL '.join(selects)}) S ON T.bq_sync_id = S.bq_sync_id
        WHEN NOT MATCHED THEN INSERT (
          bq_sync_id, wp_post_id, location_slug, region, country, destination_name, loyalty_program_slug,
          nearby_dining_ids, related_activity_ids, packing_list_product_ids,
          points_cost_low, points_cost_high, cash_rate_low, cash_rate_high,
          category_tier, transfer_partners, last_verified_timestamp,
          max_room_occupancy, elite_status_perks, kids_club_available,
          distance_from_airport_mins, resort_fee_cash, waives_resort_fees_on_award,
          gallery_image_urls, on_property_dining, has_club_lounge, has_connecting_rooms,
          has_dedicated_spa, has_zero_entry_pool, amenity_highlights,
          seo_meta_title, seo_meta_description, faq_json, latitude, longitude,
          street_address, city, country_code, neighborhood_vibe, post_title,
          hero_image_url, content_intro_vibe, content_pros_cons, content_room_recommendation,
          photo_credit_name, photo_credit_url
        ) VALUES (
          S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.loyalty_program_slug,
          S.nearby_dining_ids, S.related_activity_ids, S.packing_list_product_ids,
          S.points_cost_low, S.points_cost_high, S.cash_rate_low, S.cash_rate_high,
          S.category_tier, S.transfer_partners, CURRENT_TIMESTAMP(),
          S.max_room_occupancy, S.elite_status_perks, S.kids_club_available,
          S.distance_from_airport_mins, S.resort_fee_cash, S.waives_resort_fees_on_award,
          S.gallery_image_urls, S.on_property_dining, S.has_club_lounge, S.has_connecting_rooms,
          S.has_dedicated_spa, S.has_zero_entry_pool, S.amenity_highlights,
          S.seo_meta_title, S.seo_meta_description, S.faq_json, S.latitude, S.longitude,
          S.street_address, S.city, S.country_code, S.neighborhood_vibe, S.post_title,
          NULL, S.content_intro_vibe, S.content_pros_cons, S.content_room_recommendation,
          NULL, NULL
        )
    """).result()

    new_ids = [r["bq_sync_id"] for r in rows]
    bq.query(f"""
        UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations`
        SET top_accommodation_ids = ARRAY(
          SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(top_accommodation_ids, ARRAY<STRING>[]), {sql_lit(new_ids)})) AS x
          WHERE x IS NOT NULL AND x != ''
        )
        WHERE location_slug = {sql_lit(loc_slug)}
    """).result()

    ecos = set()
    for a in rows:
        ecos.update(a["transfer_partners"])
    matched_cards = [c["bq_sync_id"] for c in cards if (c.get("points_ecosystem") or "").strip() in ecos]
    if matched_cards:
        bq.query(f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.credit_cards`
            SET associated_destination_slugs = ARRAY(
              SELECT DISTINCT slug FROM UNNEST(ARRAY_CONCAT(IFNULL(associated_destination_slugs, ARRAY<STRING>[]), ARRAY<STRING>[{sql_lit(loc_slug)}])) AS slug
              WHERE slug IS NOT NULL AND slug != '' ORDER BY slug
            )
            WHERE bq_sync_id IN ({', '.join(sql_lit(cid) for cid in matched_cards)})
        """).result()


def main() -> int:
    parser = argparse.ArgumentParser(description="Scale points-bookable hotels across all live destinations.")
    parser.add_argument("--cities", type=str, default="", help="Optional comma-separated destination names")
    parser.add_argument("--max-per-city", type=int, default=16, help="Max NEW hotels to add per city (default 16)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    bq = get_bq()
    fix_existing_accor_mismatches(bq, args.dry_run)

    dests = [
        dict(r)
        for r in bq.query(
            f"SELECT bq_sync_id, location_slug, destination_name, region, country, latitude, longitude, "
            f"top_dining_ids, top_activity_ids FROM `{PROJECT_ID}.{DATASET_ID}.destinations` ORDER BY destination_name"
        ).result()
    ]
    if args.cities:
        wanted = {c.strip().lower() for c in args.cities.split(",") if c.strip()}
        dests = [d for d in dests if (d.get("destination_name") or "").lower() in wanted]

    cards = [
        dict(r)
        for r in bq.query(
            f"SELECT bq_sync_id, points_ecosystem, transfer_partners FROM `{PROJECT_ID}.{DATASET_ID}.credit_cards` WHERE is_active = TRUE"
        ).result()
    ]

    api_key = get_gemini_key()
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=180_000, retry_options=types.HttpRetryOptions(attempts=1)))
    models = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash"]

    grand_added = 0
    grand_in = grand_out = 0
    program_totals: Dict[str, int] = {}

    for idx, dest in enumerate(dests, start=1):
        loc_slug = dest["location_slug"]
        dest_name = dest["destination_name"]
        city_snake = clean_snake(dest_name, 22)

        ex_rows = [
            dict(r)
            for r in bq.query(
                f"SELECT bq_sync_id, post_title FROM `{PROJECT_ID}.{DATASET_ID}.accommodations` WHERE location_slug = {sql_lit(loc_slug)}"
            ).result()
        ]
        ex_ids = {r["bq_sync_id"] for r in ex_rows}
        ex_titles = [r["post_title"] for r in ex_rows]
        ex_keys = {norm_name_key(t) for t in ex_titles}

        fresh_sleep, pts_articles = fetch_city_hotel_candidates(bq, dest, ex_keys)

        # Target new hotels: all available Wikivoyage chain matches up to max_per_city,
        # or at least 6 curated points resorts for resort destinations without Wikivoyage sleep rows
        if len(fresh_sleep) > 0:
            target_new = min(args.max_per_city, max(6, len(fresh_sleep)))
        else:
            target_new = 6 if len(ex_rows) < 12 else 0

        if target_new == 0:
            print(f"[{idx}/{len(dests)}] {dest_name}: already deep ({len(ex_rows)} stays); skipping.", flush=True)
            continue

        print(f"\n[{idx}/{len(dests)}] {dest_name} (live={len(ex_rows)}, fresh_wv_chains={len(fresh_sleep)}, target=+{target_new})...", flush=True)

        city_new_rows: List[Dict[str, Any]] = []
        # Process in chunks of up to 8 hotels per Gemini call for crisp quality & fast JSON
        remaining = target_new
        offset = 0
        while remaining > 0:
            batch_n = min(8, remaining)
            slice_sleep = fresh_sleep[offset:offset + max(batch_n + 4, 12)]
            raw_hotels, used_model, in_t, out_t = synthesize_hotel_batch(
                client, models, dest, ex_titles + [r["post_title"] for r in city_new_rows],
                slice_sleep, pts_articles, batch_n,
            )
            grand_in += in_t
            grand_out += out_t
            if not raw_hotels:
                break

            for h_idx, h in enumerate(raw_hotels, start=1):
                # Apply exact Wikivoyage GPS & address when matched
                s_idx = h.get("source_listing_index")
                matched = slice_sleep[s_idx] if isinstance(s_idx, int) and 0 <= s_idx < len(slice_sleep) else None
                if matched:
                    if matched.get("latitude") is not None and matched.get("longitude") is not None:
                        h["latitude"] = float(matched["latitude"])
                        h["longitude"] = float(matched["longitude"])
                    if (matched.get("address") or "").strip():
                        h["street_address"] = str(matched["address"]).strip()

                title = str(h.get("post_title") or "").strip()
                nk = norm_name_key(title)
                if not nk or nk in ex_keys:
                    continue
                ex_keys.add(nk)

                short = clean_snake(h.get("property_short_slug") or title, 28)
                aid = f"acc_{city_snake}_{short}" if not short.startswith(f"acc_{city_snake}") else short
                if aid in ex_ids:
                    aid = f"{aid}_{len(ex_ids) + h_idx}"
                ex_ids.add(aid)

                loyalty = resolve_loyalty_program(title, str(h.get("loyalty_program_slug") or ""))
                pts_low = max(5000, int(h.get("points_cost_low") or 25000))
                pts_high = max(pts_low, int(h.get("points_cost_high") or pts_low))
                cash_low = max(90, int(h.get("cash_rate_low") or 250))
                cash_high = max(cash_low, int(h.get("cash_rate_high") or cash_low))

                program_totals[loyalty] = program_totals.get(loyalty, 0) + 1
                city_new_rows.append({
                    "bq_sync_id": aid,
                    "location_slug": loc_slug,
                    "region": dest.get("region") or "",
                    "country": dest.get("country") or "",
                    "destination_name": dest_name,
                    "loyalty_program_slug": loyalty,
                    "points_cost_low": pts_low,
                    "points_cost_high": pts_high,
                    "cash_rate_low": cash_low,
                    "cash_rate_high": cash_high,
                    "category_tier": str(h.get("category_tier") or "Upscale Tier"),
                    "transfer_partners": LOYALTY_ECOSYSTEM_MAP[loyalty],
                    "max_room_occupancy": max(2, int(h.get("max_room_occupancy") or 3)),
                    "elite_status_perks": str(h.get("elite_status_perks") or ""),
                    "kids_club_available": bool(h.get("kids_club_available")),
                    "distance_from_airport_mins": max(5, int(h.get("distance_from_airport_mins") or 30)),
                    "resort_fee_cash": max(0, int(h.get("resort_fee_cash") or 0)),
                    "waives_resort_fees_on_award": loyalty in ("world-of-hyatt", "hilton-honors"),
                    "on_property_dining": str(h.get("on_property_dining") or ""),
                    "has_club_lounge": bool(h.get("has_club_lounge")),
                    "has_connecting_rooms": bool(h.get("has_connecting_rooms")),
                    "has_dedicated_spa": bool(h.get("has_dedicated_spa")),
                    "has_zero_entry_pool": bool(h.get("has_zero_entry_pool")),
                    "amenity_highlights": [str(x).strip() for x in (h.get("amenity_highlights") or []) if str(x).strip()][:6],
                    "seo_meta_title": str(h.get("seo_meta_title") or title)[:70],
                    "seo_meta_description": str(h.get("seo_meta_description") or "")[:160],
                    "faq_json": json.dumps(h.get("faqs") or [], ensure_ascii=False),
                    "latitude": float(h.get("latitude") or dest.get("latitude") or 0.0),
                    "longitude": float(h.get("longitude") or dest.get("longitude") or 0.0),
                    "street_address": str(h.get("street_address") or dest_name),
                    "city": str(h.get("city") or dest_name),
                    "country_code": str(h.get("country_code") or "US").upper()[:2],
                    "neighborhood_vibe": str(h.get("neighborhood_vibe") or ""),
                    "post_title": title,
                    "content_intro_vibe": str(h.get("content_intro_vibe") or ""),
                    "content_pros_cons": str(h.get("content_pros_cons") or ""),
                    "content_room_recommendation": str(h.get("content_room_recommendation") or ""),
                    "nearby_dining_ids": list(dest.get("top_dining_ids") or [])[:8],
                    "related_activity_ids": list(dest.get("top_activity_ids") or [])[:8],
                })
            offset += batch_n
            remaining -= batch_n

        city_progs = {}
        for r in city_new_rows:
            city_progs[r["loyalty_program_slug"]] = city_progs.get(r["loyalty_program_slug"], 0) + 1
        print(f"  -> {dest_name}: +{len(city_new_rows)} new stays | programs={city_progs}", flush=True)
        if not args.dry_run and city_new_rows:
            merge_new_hotels(bq, dest, city_new_rows, cards)
        grand_added += len(city_new_rows)

    est_cost = (grand_in / 1_000_000) * 0.15 + (grand_out / 1_000_000) * 0.60
    mode = "DRY RUN" if args.dry_run else "LIVE MERGE"
    print(f"\n=== {mode} COMPLETE: +{grand_added} hotels across {len(dests)} cities | programs={program_totals} | est=${est_cost:.4f} ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
