"""Grounded destination-graph populator for fun-na.com.

Scales fun-na.com's travel & points catalog by combining 4 BigQuery grounding
tables (wikivoyage_pages, wikivoyage_listings, tpg_raw, upgradedpoints_raw)
with existing airlines and credit_cards records.

Modes:
  1. Candidate discovery:
       python populate_destination_graph.py --discover --top 20
  2. Dry-run synthesis (no BigQuery writes):
       python populate_destination_graph.py --cities "London,Rome,Honolulu,Lisbon,Puerto Vallarta" --dry-run
  3. Live idempotent BigQuery MERGE:
       python populate_destination_graph.py --cities "London,Rome,Honolulu,Lisbon,Puerto Vallarta"
       python populate_destination_graph.py --auto-top 5
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

import google.auth
from google import genai
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery
from google.genai import errors as genai_errors
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"

US_HUB_CITIES = {
    "ATL": "Atlanta",
    "JFK": "New York",
    "ORD": "Chicago",
    "LAX": "Los Angeles",
    "DFW": "Dallas",
}

LOYALTY_ECOSYSTEM_MAP = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards"],
    "hilton-honors": ["Amex Membership Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
}

ALLOWED_ECOSYSTEMS = {
    "Chase Ultimate Rewards",
    "Amex Membership Rewards",
    "Capital One Miles",
    "Citi ThankYou",
    "Bilt Rewards",
}

ALLOWED_REGIONS = {
    "North America",
    "Europe",
    "Asia",
    "Caribbean & Latin America",
    "South Pacific",
    "Middle East & Africa",
}

ALLOWED_DESTINATION_TYPES = {
    "Beach & Island",
    "Major City",
    "Mountain & Ski",
    "Nature & Parks",
    "Cultural & Historic",
    "Resort & Wellness",
    "Family Favorite",
    "Food & Wine",
}


# ---------------------------------------------------------------------------
# Pydantic Structured Output Schema (One Gemini call per city)
# ---------------------------------------------------------------------------

class FAQItem(BaseModel):
    q: str = Field(description="High-intent traveler question in plain English")
    a: str = Field(description="Concise, accurate, original Fun-na editorial answer (1-3 sentences)")


class ExtractedDestination(BaseModel):
    location_slug: str = Field(description="Deterministic lowercase kebab-case slug, e.g. 'london-uk', 'rome-italy', 'puerto-vallarta-mexico'")
    parent_region_slug: str = Field(description="Region slug: 'europe', 'north-america', 'latin-america', 'caribbean', 'asia', or 'oceania'")
    region: str = Field(description="Standardized region: 'North America', 'Europe', 'Asia', 'Caribbean & Latin America', 'South Pacific', or 'Middle East & Africa'")
    country: str = Field(description="Full English country name, e.g. 'United States', 'France', 'Japan', 'Mexico'")
    destination_name: str = Field(description="Clean short city or destination name, e.g. 'Paris', 'London', 'Maui', 'Los Cabos'")
    destination_types: List[str] = Field(description="1 to 3 types strictly from: 'Beach & Island', 'Major City', 'Mountain & Ski', 'Nature & Parks', 'Cultural & Historic', 'Resort & Wellness', 'Family Favorite', 'Food & Wine'")
    post_title: str = Field(description="Engaging Fun-na editorial guide title, e.g. 'London on Points: Royal Stays & Sweet-Spot Flights'")
    latitude: float = Field(description="City center latitude in decimal degrees")
    longitude: float = Field(description="City center longitude in decimal degrees")
    closest_airports: List[str] = Field(description="1 to 3 uppercase 3-letter IATA airport codes, primary international gateway FIRST, e.g. ['LHR', 'LGW']")
    best_months_to_visit: List[str] = Field(description="3 to 5 best calendar months to visit, e.g. ['April', 'May', 'September', 'October']")
    weather_vibe: str = Field(description="Short climate summary with typical temps, e.g. 'Breezy Coastal Sun (72°F–85°F)'")
    getting_around_mode: str = Field(description="Practical transit note, e.g. 'Contactless Tube, Express Rail & Walkable Districts'")
    currency_code: str = Field(description="3-letter ISO currency code, e.g. 'GBP', 'EUR', 'MXN', 'USD'")
    visa_required_us_citizens: bool = Field(description="True only if US passport holders require an advance visa for short tourist stays")
    flight_points_sweet_spots: str = Field(description="Original 2-3 sentence points strategy for booking economy/business flights to this city")
    hotel_points_sweet_spots: str = Field(description="Original 2-3 sentence points strategy for maximizing Hyatt, Marriott, Hilton, or IHG points here")
    content_intro_vibe: str = Field(description="Original 2-3 sentence editorial introduction capturing why travelers love this destination")
    content_safety_tips: str = Field(description="Original 2-3 sentence practical logistics, neighborhood, and family travel tips")
    seo_meta_title: str = Field(description="SEO title under 65 characters")
    seo_meta_description: str = Field(description="SEO meta description under 155 characters")
    faqs: List[FAQItem] = Field(description="3 to 4 high-intent destination & points strategy Q&As")


class ExtractedAccommodation(BaseModel):
    source_listing_index: Optional[int] = Field(
        default=None,
        description="Integer index from the provided [SLEEP #index] Wikivoyage listings if matched to a specific listing, else null",
    )
    property_short_slug: str = Field(description="Short snake_case identifier for this hotel, e.g. 'park_hyatt_london' or 'gritti_palace'")
    post_title: str = Field(description="Editorial hotel title, e.g. 'Park Hyatt London River Thames: Modern Luxury on Points'")
    loyalty_program_slug: str = Field(description="One of: 'world-of-hyatt', 'marriott-bonvoy', 'hilton-honors', 'ihg-one-rewards'")
    category_tier: str = Field(description="Award tier or positioning label, e.g. 'Category 7', 'Luxury Tier', 'Upper Upscale'")
    points_cost_low: int = Field(description="Typical off-peak standard room award rate per night in points (integer > 0)")
    points_cost_high: int = Field(description="Typical peak standard room award rate per night in points (integer >= points_cost_low)")
    cash_rate_low: int = Field(description="Typical off-peak nightly cash rate in USD integer (integer > 0)")
    cash_rate_high: int = Field(description="Typical peak nightly cash rate in USD integer (integer >= cash_rate_low)")
    resort_fee_cash: int = Field(description="Nightly resort/destination fee in USD integer (0 if none)")
    waives_resort_fees_on_award: bool = Field(description="True if loyalty program waives resort fees on award stays (true for Hyatt and Hilton)")
    max_room_occupancy: int = Field(description="Typical standard room max occupancy, e.g. 2, 3, or 4")
    kids_club_available: bool = Field(description="True if property offers a kids club or dedicated family programming (is_family_friendly signal)")
    distance_from_airport_mins: int = Field(description="Approximate transfer time in minutes from primary airport")
    has_club_lounge: bool = Field(description="True if hotel has an executive/club lounge")
    has_connecting_rooms: bool = Field(description="True if connecting family rooms are available")
    has_dedicated_spa: bool = Field(description="True if hotel has a full-service spa")
    has_zero_entry_pool: bool = Field(description="True if hotel has a zero-entry or family resort pool")
    amenity_highlights: List[str] = Field(description="3 to 5 standout property amenities")
    elite_status_perks: str = Field(description="Original 1-2 sentence summary of Globalist, Platinum, or Diamond elite perks at this property")
    on_property_dining: str = Field(description="1 sentence describing signature on-site restaurants or breakfast experience")
    street_address: str = Field(description="Real street address of the property")
    city: str = Field(description="City name")
    country_code: str = Field(description="2-letter ISO country code, e.g. 'GB', 'IT', 'MX', 'US', 'PT'")
    latitude: float = Field(description="Property latitude")
    longitude: float = Field(description="Property longitude")
    neighborhood_vibe: str = Field(description="Short neighborhood vibe label, e.g. 'Mayfair Elegance' or 'Romantic Zone Beachfront'")
    content_intro_vibe: str = Field(description="Original 2-3 sentence editorial review of the hotel vibe and points value")
    content_pros_cons: str = Field(description="Concise pros and trade-offs for award travelers")
    content_room_recommendation: str = Field(description="Specific standard award room or suite upgrade tip")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO meta description under 155 chars")
    faqs: List[FAQItem] = Field(description="2 concise property-specific Q&As")


class ExtractedDining(BaseModel):
    source_listing_index: Optional[int] = Field(
        default=None,
        description="Integer index from the provided [EAT #index] Wikivoyage listings if matched, else null",
    )
    venue_short_slug: str = Field(description="Short snake_case venue slug, e.g. 'dishoom_covent_garden'")
    post_title: str = Field(description="Editorial restaurant title, e.g. 'Dishoom Covent Garden: Bombay Comfort in West End'")
    cuisine_type: List[str] = Field(description="1 to 3 cuisine labels, e.g. ['Italian', 'Roman Trattoria']")
    price_tier: str = Field(description="Strictly one of: '$', '$$', '$$$', '$$$$'")
    vibe: str = Field(description="Short atmosphere summary, e.g. 'Bustling Heritage Brasserie'")
    reservation_required: bool = Field(description="True if advance reservations are recommended")
    is_family_friendly: bool = Field(description="True if welcoming for families/kids")
    kids_menu_available: bool = Field(description="True if dedicated kids options are available")
    dietary_accommodations: List[str] = Field(description="Dietary tags, e.g. ['Vegetarian Friendly', 'Gluten-Free Options']")
    must_order_items: List[str] = Field(description="2 to 4 signature dishes to order")
    street_address: str = Field(description="Real street address")
    latitude: float = Field(description="Restaurant latitude")
    longitude: float = Field(description="Restaurant longitude")
    content_review: str = Field(description="Original 2-3 sentence Fun-na culinary review")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO meta description under 155 chars")


class ExtractedActivity(BaseModel):
    source_listing_index: Optional[int] = Field(
        default=None,
        description="Integer index from the provided [SEE_DO #index] Wikivoyage listings if matched, else null",
    )
    activity_short_slug: str = Field(description="Short snake_case slug, e.g. 'colosseum_underground'")
    post_title: str = Field(description="Editorial activity title")
    activity_type: List[str] = Field(description="1 to 3 category tags, e.g. ['Cultural', 'Guided Tour']")
    minimum_age: int = Field(description="Minimum recommended age in years (0 for all ages)")
    duration_hours: float = Field(description="Typical duration in hours, e.g. 2.5")
    intensity_level: str = Field(description="Strictly one of: 'Low', 'Medium', 'High'")
    is_stroller_friendly: bool = Field(description="True if accessible with a stroller / easy for young families")
    cash_cost_adult: int = Field(description="Approximate adult ticket/tour cost in USD integer (0 if free)")
    cash_cost_child: int = Field(description="Approximate child cost in USD integer (0 if free)")
    needs_advance_booking: bool = Field(description="True if advance timed-entry or tour booking is needed")
    included_in_cost: List[str] = Field(description="2 to 4 items included, e.g. ['Timed Entry Ticket', 'Audio Guide']")
    street_address: str = Field(description="Real address or landmark location")
    latitude: float = Field(description="Activity latitude")
    longitude: float = Field(description="Activity longitude")
    content_review: str = Field(description="Original 2-3 sentence editorial overview")
    insider_tips: str = Field(description="Original 1-2 sentence timing, crowd-skipping, or family tip")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO meta description under 155 chars")


class ExtractedFlightRoute(BaseModel):
    airline_sync_id: str = Field(description="Strictly one of the allowed airlines.bq_sync_id values")
    origin_airport_code: str = Field(description="Strictly one of: 'ATL', 'JFK', 'ORD', 'LAX', 'DFW'")
    is_direct_flight: bool = Field(description="True if nonstop flight operates on this corridor, false if 1-stop alliance routing")
    flight_duration_hours: float = Field(description="Approximate total flight time in hours, e.g. 8.0")
    seasonality: str = Field(description="'Year-Round' or seasonal note like 'Peak Summer & Holidays'")
    best_points_to_use: List[str] = Field(description="1 to 3 transferable points ecosystems from allowed list")
    award_sweet_spot_notes: str = Field(description="Original 1-2 sentence sweet-spot booking tip")


class DestinationBundle(BaseModel):
    destination: ExtractedDestination
    accommodations: List[ExtractedAccommodation] = Field(description="Exactly 4 points-friendly accommodations")
    dining: List[ExtractedDining] = Field(description="Exactly 4 real local restaurants")
    activities: List[ExtractedActivity] = Field(description="Exactly 4 real local sights/activities")
    flight_routes: List[ExtractedFlightRoute] = Field(description="Exactly 3 US-hub flight routes from distinct origins among ATL, JFK, ORD, LAX, DFW")


# ---------------------------------------------------------------------------
# Auth & Client Helpers
# ---------------------------------------------------------------------------

def get_gemini_api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                key = str(winreg.QueryValueEx(reg, "GEMINI_API_KEY")[0]).strip()
        except OSError:
            key = ""
    return key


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


def list_flash_candidates(client: genai.Client) -> List[str]:
    excluded = ("tts", "image", "audio", "embedding", "vision", "live", "robotics", "computer-use", "aqa")
    candidates = []
    for m in client.models.list():
        raw_name = getattr(m, "name", "") or ""
        model_id = raw_name.replace("models/", "")
        lower = model_id.lower()
        if not lower.startswith("gemini-"):
            continue
        if not ("flash" in lower or "fast" in lower):
            continue
        if any(bad in lower for bad in excluded):
            continue
        actions = getattr(m, "supported_actions", None)
        if actions and "generateContent" not in actions:
            continue
        ver_match = re.match(r"gemini-(\d+)(?:\.(\d+))?", lower)
        if not ver_match:
            continue
        major = int(ver_match.group(1))
        minor = int(ver_match.group(2) or 0)
        if major < 2:
            continue
        is_full_flash = 0 if "lite" in lower else 1
        is_clean_alias = 1 if not re.search(r"-\d{2}-\d{2}|-00\d$", lower) else 0
        candidates.append(((major, minor, is_full_flash, is_clean_alias), model_id))

    if not candidates:
        return ["gemini-2.5-flash"]
    candidates.sort(reverse=True)
    ordered = []
    for _, mid in candidates:
        if mid not in ordered:
            ordered.append(mid)
    print(f"Discovered Flash models on key (top candidates): {ordered[:6]} -> primary '{ordered[0]}'", flush=True)
    return ordered


def clean_snake(val: str, max_len: int = 36) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (val or "").lower()).strip("_")
    return s[:max_len].strip("_") or "item"


def clean_kebab(val: str, max_len: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (val or "").lower()).strip("-")
    return s[:max_len].strip("-") or "destination"


# ---------------------------------------------------------------------------
# Catalog & Candidate Discovery Queries
# ---------------------------------------------------------------------------

def fetch_existing_catalog(bq: bigquery.Client) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    dest_rows = [
        dict(r)
        for r in bq.query(
            f"SELECT bq_sync_id, location_slug, post_title FROM `{PROJECT_ID}.{DATASET_ID}.destinations`"
        ).result()
    ]
    airline_rows = [
        dict(r)
        for r in bq.query(
            f"SELECT bq_sync_id, airline_name, airline_code, points_program_name, transfer_partners, hub_airports "
            f"FROM `{PROJECT_ID}.{DATASET_ID}.airlines` ORDER BY bq_sync_id"
        ).result()
    ]
    card_rows = [
        dict(r)
        for r in bq.query(
            f"SELECT bq_sync_id, card_name, points_ecosystem, transfer_partners, associated_destination_slugs "
            f"FROM `{PROJECT_ID}.{DATASET_ID}.credit_cards` WHERE is_active = TRUE ORDER BY bq_sync_id"
        ).result()
    ]
    return dest_rows, airline_rows, card_rows


def discover_candidates(bq: bigquery.Client, top_n: int = 20) -> List[Dict[str, Any]]:
    """Find top N candidate cities in Wikivoyage + TPG/UpgradedPoints not yet in destinations."""
    existing_q = bq.query(
        f"SELECT location_slug, post_title FROM `{PROJECT_ID}.{DATASET_ID}.destinations`"
    ).result()
    excluded_exact = {"cabo san lucas", "los cabos", "cancun", "cancún", "tahiti", "malé", "male"}
    excluded_prefixes = []
    for row in existing_q:
        slug = (row["location_slug"] or "").lower().strip()
        title = re.split(r"[:\-–]", (row["post_title"] or "").lower())[0].strip()
        if title:
            excluded_exact.add(title)
            if title.startswith("the "):
                excluded_exact.add(title[4:].strip())
        if slug:
            excluded_exact.add(slug.replace("-", " "))
            first_word = slug.split("-")[0]
            if len(first_word) >= 4:
                excluded_exact.add(first_word)
                excluded_prefixes.append(first_word)

    not_in_sql = ", ".join(sql_lit(x) for x in sorted(excluded_exact) if x)

    sql = f"""
    WITH wv_ListingAgg AS (
      SELECT
        SPLIT(destination_title, '/')[OFFSET(0)] AS city_title,
        COUNTIF(listing_type = 'sleep') AS sleep_cnt,
        COUNTIF(listing_type = 'eat') AS eat_cnt,
        COUNTIF(listing_type IN ('see', 'do')) AS see_do_cnt,
        COUNTIF(latitude IS NOT NULL AND longitude IS NOT NULL) AS geocoded_cnt,
        COUNTIF(listing_type = 'sleep' AND REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(name,''), ' ', IFNULL(content,''))), r'hyatt|marriott|ritz-carlton|st\\. regis|westin|sheraton|w hotel|jw |autograph|hilton|waldorf|conrad|curio|intercontinental|kimpton|regent|ihg')) AS chain_hotel_cnt
      FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_listings`
      GROUP BY city_title
      HAVING sleep_cnt >= 3 AND eat_cnt >= 3 AND see_do_cnt >= 3
    ),
    wv_Candidates AS (
      SELECT
        p.title AS city_title,
        p.page_id,
        LENGTH(p.plain_text) AS page_chars,
        a.sleep_cnt,
        a.eat_cnt,
        a.see_do_cnt,
        a.geocoded_cnt,
        a.chain_hotel_cnt
      FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_pages` p
      JOIN wv_ListingAgg a ON p.title = a.city_title
      WHERE NOT CONTAINS_SUBSTR(p.title, '/')
        AND NOT ENDS_WITH(LOWER(p.title), 'airport')
        AND NOT CONTAINS_SUBSTR(LOWER(p.title), 'national park')
        AND LENGTH(p.title) >= 4
        AND LENGTH(p.plain_text) >= 2500
        AND LOWER(p.title) NOT IN ({not_in_sql})
      ORDER BY (a.chain_hotel_cnt * 15 + LEAST(a.sleep_cnt, 80) + LEAST(a.eat_cnt, 80) + LEAST(a.see_do_cnt, 80)) DESC
      LIMIT 350
    ),
    article_corpus AS (
      SELECT 'tpg' AS src, LOWER(CONCAT(IFNULL(title, ''), ' ', IFNULL(url, ''))) AS hay
      FROM `{PROJECT_ID}.{DATASET_ID}.tpg_raw`
      UNION ALL
      SELECT 'up' AS src, LOWER(CONCAT(IFNULL(title, ''), ' ', IFNULL(url, ''))) AS hay
      FROM `{PROJECT_ID}.{DATASET_ID}.upgradedpoints_raw`
    ),
    article_matches AS (
      SELECT
        c.city_title,
        COUNTIF(ac.src = 'tpg') AS tpg_cnt,
        COUNTIF(ac.src = 'up') AS up_cnt
      FROM wv_Candidates c
      CROSS JOIN article_corpus ac
      WHERE STRPOS(ac.hay, LOWER(REGEXP_REPLACE(c.city_title, r'\\s*\\(.*\\)$', ''))) > 0
        AND REGEXP_CONTAINS(
          ac.hay,
          CONCAT(r'(^|[^a-z])', REGEXP_REPLACE(LOWER(REGEXP_REPLACE(c.city_title, r'\\s*\\(.*\\)$', '')), r'([.^$*+?()\\[\\]{{}}\\\\|])', r'\\\\\\1'), r'([^a-z]|$)')
        )
      GROUP BY c.city_title
    )
    SELECT
      c.city_title,
      c.sleep_cnt,
      c.eat_cnt,
      c.see_do_cnt,
      c.geocoded_cnt,
      c.chain_hotel_cnt,
      m.tpg_cnt,
      m.up_cnt,
      (m.tpg_cnt + m.up_cnt) AS total_articles,
      ROUND(
        LEAST(m.tpg_cnt, 120) * 1.2
        + LEAST(m.up_cnt, 80) * 1.8
        + c.chain_hotel_cnt * 8.0
        + LEAST(c.geocoded_cnt, 150) * 0.4,
        1
      ) AS rank_score
    FROM wv_Candidates c
    JOIN article_matches m USING (city_title)
    WHERE (m.tpg_cnt + m.up_cnt) >= 1
    ORDER BY rank_score DESC, total_articles DESC
    LIMIT {int(top_n) + 15}
    """
    raw_rows = [dict(r) for r in bq.query(sql).result()]
    filtered = []
    for r in raw_rows:
        low = str(r["city_title"]).lower()
        if low in excluded_exact or any(low.startswith(p + " ") for p in excluded_prefixes):
            continue
        filtered.append(r)
        if len(filtered) >= top_n:
            break
    return filtered


def print_discovery_table(rows: List[Dict[str, Any]]) -> None:
    print(f"\n{'Rank':<5} {'City':<24} {'Sleep':>6} {'Eat':>6} {'See/Do':>7} {'Chains':>7} {'Geo':>6} {'TPG':>6} {'UP':>5} {'Score':>7}")
    print("-" * 88)
    for idx, r in enumerate(rows, start=1):
        print(
            f"{idx:<5} {str(r['city_title'])[:23]:<24} "
            f"{r['sleep_cnt']:>6} {r['eat_cnt']:>6} {r['see_do_cnt']:>7} "
            f"{r['chain_hotel_cnt']:>7} {r['geocoded_cnt']:>6} "
            f"{r['tpg_cnt']:>6} {r['up_cnt']:>5} {r['rank_score']:>7}"
        )


# ---------------------------------------------------------------------------
# Per-City Grounding Context Fetcher
# ---------------------------------------------------------------------------

def fetch_city_grounding(bq: bigquery.Client, city_title: str) -> Dict[str, Any]:
    clean_city = re.sub(r"\s*\(.*\)$", "", city_title).strip()

    page_q = bq.query(
        f"""
        SELECT title, url, SUBSTR(plain_text, 1, 14000) AS excerpt
        FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_pages`
        WHERE LOWER(title) = LOWER(@city) OR LOWER(title) = LOWER(@clean_city)
        ORDER BY LENGTH(plain_text) DESC
        LIMIT 1
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("city", "STRING", city_title),
                bigquery.ScalarQueryParameter("clean_city", "STRING", clean_city),
            ]
        ),
    ).result()
    pages = [dict(r) for r in page_q]
    if not pages:
        raise ValueError(f"No wikivoyage_pages row found for '{city_title}'")
    wv_title = pages[0]["title"]

    # Fetch top listings grouped across sleep (8), eat (6), see/do (6) = 20 total
    # Prioritize points-chain hotels for sleep, and rows with non-null lat/lng + address
    listings_q = bq.query(
        f"""
        WITH scoped AS (
          SELECT
            CASE WHEN listing_type IN ('see', 'do') THEN 'see_do' ELSE listing_type END AS bucket,
            listing_type,
            name,
            address,
            latitude,
            longitude,
            price,
            SUBSTR(IFNULL(content, ''), 1, 420) AS content,
            destination_title,
            ROW_NUMBER() OVER (
              PARTITION BY CASE WHEN listing_type IN ('see', 'do') THEN 'see_do' ELSE listing_type END
              ORDER BY
                CASE
                  WHEN listing_type = 'sleep' AND REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(name,''), ' ', IFNULL(content,''))), r'hyatt|marriott|ritz-carlton|st\\. regis|westin|sheraton|jw |autograph|edition|hilton|waldorf|conrad|curio|intercontinental|kimpton|regent') THEN 0
                  ELSE 1
                END,
                CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL AND address IS NOT NULL AND address != '' THEN 0
                     WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN 1
                     WHEN address IS NOT NULL AND address != '' THEN 2
                     ELSE 3
                END,
                LENGTH(IFNULL(content, '')) DESC
            ) AS rn
          FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_listings`
          WHERE (destination_title = @wv_title OR STARTS_WITH(destination_title, CONCAT(@wv_title, '/')))
            AND listing_type IN ('sleep', 'eat', 'see', 'do')
            AND name IS NOT NULL AND TRIM(name) != ''
        )
        SELECT bucket, listing_type, name, address, latitude, longitude, price, content, destination_title
        FROM scoped
        WHERE (bucket = 'sleep' AND rn <= 8)
           OR (bucket = 'eat' AND rn <= 6)
           OR (bucket = 'see_do' AND rn <= 6)
        ORDER BY bucket, rn
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("wv_title", "STRING", wv_title)]
        ),
    ).result()
    listings = [dict(r) for r in listings_q]

    # Fetch up to 5 relevant TPG + Upgraded Points articles mentioning the city
    articles_q = bq.query(
        f"""
        WITH combined AS (
          SELECT 'TPG' AS src, title, url, CAST(modified_at AS STRING) AS mod_at, SUBSTR(content_text, 1, 4500) AS excerpt,
                 CASE WHEN STRPOS(LOWER(title), LOWER(@clean_city)) > 0 THEN 0 ELSE 1 END AS title_prio,
                 CASE WHEN REGEXP_CONTAINS(LOWER(CONCAT(title, ' ', url)), r'points|miles|hotel|hyatt|marriott|hilton|review|best|guide|award') THEN 0 ELSE 1 END AS pts_prio
          FROM `{PROJECT_ID}.{DATASET_ID}.tpg_raw`
          WHERE STRPOS(LOWER(title), LOWER(@clean_city)) > 0
             OR STRPOS(LOWER(url), LOWER(REPLACE(@clean_city, ' ', '-'))) > 0
          UNION ALL
          SELECT 'UP' AS src, title, url, CAST(modified_at AS STRING) AS mod_at, SUBSTR(content_text, 1, 4500) AS excerpt,
                 CASE WHEN STRPOS(LOWER(title), LOWER(@clean_city)) > 0 THEN 0 ELSE 1 END AS title_prio,
                 CASE WHEN REGEXP_CONTAINS(LOWER(CONCAT(title, ' ', url)), r'points|miles|hotel|hyatt|marriott|hilton|review|best|guide|award') THEN 0 ELSE 1 END AS pts_prio
          FROM `{PROJECT_ID}.{DATASET_ID}.upgradedpoints_raw`
          WHERE STRPOS(LOWER(title), LOWER(@clean_city)) > 0
             OR STRPOS(LOWER(url), LOWER(REPLACE(@clean_city, ' ', '-'))) > 0
        )
        SELECT src, title, url, mod_at, excerpt
        FROM combined
        ORDER BY title_prio, pts_prio, mod_at DESC
        LIMIT 5
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("clean_city", "STRING", clean_city)]
        ),
    ).result()
    articles = [dict(r) for r in articles_q]

    return {
        "wv_page": pages[0],
        "listings": listings,
        "articles": articles,
        "clean_city": clean_city,
    }


# ---------------------------------------------------------------------------
# Synthesis & Post-Processing Normalization
# ---------------------------------------------------------------------------

def apply_listing_grounding(item_dict: Dict[str, Any], bucket_listings: List[Dict[str, Any]], title_field: str = "post_title") -> None:
    """Overwrite latitude, longitude, and street_address from exact Wikivoyage listing when matched."""
    matched = None
    idx = item_dict.get("source_listing_index")
    if isinstance(idx, int) and 0 <= idx < len(bucket_listings):
        matched = bucket_listings[idx]
    else:
        title_low = (item_dict.get(title_field) or "").lower()
        for cand in bucket_listings:
            cname = (cand.get("name") or "").strip().lower()
            if len(cname) >= 4 and cname in title_low:
                matched = cand
                break

    if not matched:
        return
    if matched.get("latitude") is not None and matched.get("longitude") is not None:
        item_dict["latitude"] = float(matched["latitude"])
        item_dict["longitude"] = float(matched["longitude"])
    addr = (matched.get("address") or "").strip()
    if addr:
        item_dict["street_address"] = addr


def synthesize_city_bundle(
    genai_client: genai.Client,
    model_candidates: List[str],
    force_model: bool,
    grounding: Dict[str, Any],
    airlines: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], str, int, int]:
    wv_page = grounding["wv_page"]
    clean_city = grounding["clean_city"]
    listings = grounding["listings"]

    sleep_list = [x for x in listings if x["bucket"] == "sleep"]
    eat_list = [x for x in listings if x["bucket"] == "eat"]
    seedo_list = [x for x in listings if x["bucket"] == "see_do"]

    def fmt_listings(tag: str, rows: List[Dict[str, Any]]) -> str:
        lines = []
        for i, r in enumerate(rows):
            lines.append(
                f"[{tag} #{i}] name={json.dumps(r['name'])} | address={json.dumps(r.get('address') or '')} "
                f"| lat={r.get('latitude')} | lng={r.get('longitude')} | price={json.dumps(r.get('price') or '')} "
                f"| notes={json.dumps(r.get('content') or '')}"
            )
        return "\n".join(lines) if lines else f"(No {tag} rows)"

    airlines_ref = [
        {
            "bq_sync_id": a["bq_sync_id"],
            "airline_name": a["airline_name"],
            "airline_code": a["airline_code"],
            "program": a["points_program_name"],
            "transfer_partners": list(a.get("transfer_partners") or []),
            "hubs": list(a.get("hub_airports") or []),
        }
        for a in airlines
    ]

    articles_text = "\n\n".join(
        f"[{a['src']} | {a['mod_at']} | {a['url']}]\nTitle: {a['title']}\n{a['excerpt']}"
        for a in grounding["articles"]
    )

    prompt = f"""You are the lead travel & points-strategy editor for fun-na.com ("Premium Explorer" voice: authoritative, warm, family- & luxury-travel savvy).

Generate a complete, grounded destination graph bundle for **{clean_city}** using the Wikivoyage and TPG/Upgraded Points reference material below.

STRICT EDITORIAL & GROUNDING RULES:
1. Write 100% ORIGINAL Fun-na prose. NEVER copy-paste paragraphs verbatim from Wikivoyage, TPG, or Upgraded Points, and NEVER include external affiliate links.
2. **Accommodations (4 rows):**
   - Prioritize real points-bookable luxury/upscale hotels in {clean_city} from World of Hyatt ('world-of-hyatt'), Marriott Bonvoy ('marriott-bonvoy'), Hilton Honors ('hilton-honors'), or IHG One Rewards ('ihg-one-rewards') grounded in the [SLEEP] listings and TPG/UP articles.
   - Whenever a hotel matches one of the [SLEEP #i] listings, set `source_listing_index` to `i` and preserve its real address and coordinates.
   - Use realistic 2026 standard room points rates (`points_cost_low` / `points_cost_high`) and USD cash rates (`cash_rate_low` / `cash_rate_high` > 0).
3. **Dining (4 rows):**
   - Select 4 real restaurants from the [EAT #i] listings (setting `source_listing_index` to `i`) and/or TPG/UP coverage. `price_tier` must be '$', '$$', '$$$', or '$$$$'.
4. **Activities (4 rows):**
   - Select 4 real sights/experiences from the [SEE_DO #i] listings (setting `source_listing_index` to `i`). `intensity_level` must be 'Low', 'Medium', or 'High'.
5. **Flight Routes (3 rows):**
   - Create 3 key routes from DISTINCT US hubs chosen strictly from `['ATL', 'JFK', 'ORD', 'LAX', 'DFW']` into {clean_city}'s primary IATA airport code (`closest_airports[0]`).
   - `airline_sync_id` MUST be chosen strictly from this allowed airlines list:
     {json.dumps(airlines_ref, indent=2)}
   - `best_points_to_use` MUST use values from: {json.dumps(sorted(ALLOWED_ECOSYSTEMS))}

=== WIKIVOYAGE PAGE ({wv_page['title']}) ===
{wv_page['excerpt']}

=== WIKIVOYAGE SLEEP LISTINGS ===
{fmt_listings('SLEEP', sleep_list)}

=== WIKIVOYAGE EAT LISTINGS ===
{fmt_listings('EAT', eat_list)}

=== WIKIVOYAGE SEE/DO LISTINGS ===
{fmt_listings('SEE_DO', seedo_list)}

=== TPG & UPGRADED POINTS ARTICLES ===
{articles_text}
"""

    response = None
    used_model = model_candidates[0]
    last_err = None
    for candidate in model_candidates[:6]:
        try:
            used_model = candidate
            response = genai_client.models.generate_content(
                model=candidate,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=DestinationBundle,
                    temperature=0.15,
                ),
            )
            break
        except Exception as err:
            last_err = err
            code = getattr(err, "code", None)
            is_transient = isinstance(err, genai_errors.APIError) and code in (404, 408, 429, 500, 503, 504)
            is_timeout = "timeout" in str(err).lower() or "timed out" in str(err).lower()
            if force_model or not (is_transient or is_timeout):
                raise
            print(f"  Model '{candidate}' unavailable ({code or type(err).__name__}); trying next Flash model...", flush=True)
    if response is None and last_err is not None:
        raise last_err

    parsed: Optional[DestinationBundle] = response.parsed
    if parsed is None:
        parsed = DestinationBundle.model_validate_json(response.text)

    usage = getattr(response, "usage_metadata", None)
    in_tok = getattr(usage, "prompt_token_count", 0) or 0
    out_tok = getattr(usage, "candidates_token_count", 0) or 0

    normalized = normalize_bundle(parsed, clean_city, sleep_list, eat_list, seedo_list, airlines)
    return normalized, used_model, in_tok, out_tok


def normalize_bundle(
    bundle: DestinationBundle,
    clean_city: str,
    sleep_list: List[Dict[str, Any]],
    eat_list: List[Dict[str, Any]],
    seedo_list: List[Dict[str, Any]],
    airlines: List[Dict[str, Any]],
) -> Dict[str, Any]:
    city_snake = clean_snake(clean_city, 24)
    dest_sync_id = f"dest_{city_snake}"

    d = bundle.destination.model_dump()
    loc_slug = clean_kebab(d["location_slug"] or clean_city)
    region = str(d.get("region") or "").strip()
    if region not in ALLOWED_REGIONS:
        region_fallback = {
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
        region = region_fallback.get(clean_kebab(d.get("parent_region_slug") or ""), "North America")
    country = str(d.get("country") or clean_city).strip()
    dest_name = str(d.get("destination_name") or clean_city).strip()
    dest_types = [
        str(t).strip()
        for t in (d.get("destination_types") or [])
        if str(t).strip() in ALLOWED_DESTINATION_TYPES
    ][:3]
    if not dest_types:
        dest_types = ["Major City"]

    airports = [
        re.sub(r"[^A-Z]", "", a.upper())[:3]
        for a in (d.get("closest_airports") or [])
        if len(re.sub(r"[^A-Z]", "", a.upper())) == 3
    ]
    airports = list(dict.fromkeys(airports)) or ["JFK"]
    primary_iata = airports[0]

    valid_airline_map = {a["bq_sync_id"]: a for a in airlines}
    fallback_airline_id = "airline_united_01" if "airline_united_01" in valid_airline_map else airlines[0]["bq_sync_id"]

    # Normalize accommodations, dining, activities IDs first so cross-links are 100% exact
    acc_rows = []
    seen_acc_ids = set()
    for idx, acc_model in enumerate(bundle.accommodations[:4], start=1):
        a = acc_model.model_dump()
        apply_listing_grounding(a, sleep_list)
        short = clean_snake(a.get("property_short_slug") or a.get("post_title") or f"hotel_{idx}", 28)
        aid = f"acc_{city_snake}_{short}" if not short.startswith(f"acc_{city_snake}") else short
        if aid in seen_acc_ids:
            aid = f"{aid}_{idx}"
        seen_acc_ids.add(aid)

        loyalty = clean_kebab(a.get("loyalty_program_slug") or "world-of-hyatt")
        if loyalty not in LOYALTY_ECOSYSTEM_MAP:
            loyalty = "world-of-hyatt"
        partners = LOYALTY_ECOSYSTEM_MAP[loyalty]

        pts_low = max(5000, int(a.get("points_cost_low") or 25000))
        pts_high = max(pts_low, int(a.get("points_cost_high") or pts_low))
        cash_low = max(120, int(a.get("cash_rate_low") or 350))
        cash_high = max(cash_low, int(a.get("cash_rate_high") or cash_low))

        acc_rows.append({
            "bq_sync_id": aid,
            "location_slug": loc_slug,
            "loyalty_program_slug": loyalty,
            "points_cost_low": pts_low,
            "points_cost_high": pts_high,
            "cash_rate_low": cash_low,
            "cash_rate_high": cash_high,
            "category_tier": str(a.get("category_tier") or "Luxury Tier"),
            "transfer_partners": partners,
            "max_room_occupancy": max(2, int(a.get("max_room_occupancy") or 3)),
            "elite_status_perks": str(a.get("elite_status_perks") or ""),
            "kids_club_available": bool(a.get("kids_club_available")),
            "distance_from_airport_mins": max(5, int(a.get("distance_from_airport_mins") or 30)),
            "resort_fee_cash": max(0, int(a.get("resort_fee_cash") or 0)),
            "waives_resort_fees_on_award": bool(a.get("waives_resort_fees_on_award")),
            "on_property_dining": str(a.get("on_property_dining") or ""),
            "has_club_lounge": bool(a.get("has_club_lounge")),
            "has_connecting_rooms": bool(a.get("has_connecting_rooms")),
            "has_dedicated_spa": bool(a.get("has_dedicated_spa")),
            "has_zero_entry_pool": bool(a.get("has_zero_entry_pool")),
            "amenity_highlights": [str(x).strip() for x in (a.get("amenity_highlights") or []) if str(x).strip()][:6],
            "seo_meta_title": str(a.get("seo_meta_title") or a["post_title"])[:70],
            "seo_meta_description": str(a.get("seo_meta_description") or "")[:160],
            "faq_json": json.dumps(a.get("faqs") or [], ensure_ascii=False),
            "latitude": float(a.get("latitude") or d["latitude"]),
            "longitude": float(a.get("longitude") or d["longitude"]),
            "street_address": str(a.get("street_address") or clean_city),
            "city": str(a.get("city") or clean_city),
            "country_code": str(a.get("country_code") or "US").upper()[:2],
            "neighborhood_vibe": str(a.get("neighborhood_vibe") or ""),
            "post_title": str(a.get("post_title") or short),
            "content_intro_vibe": str(a.get("content_intro_vibe") or ""),
            "content_pros_cons": str(a.get("content_pros_cons") or ""),
            "content_room_recommendation": str(a.get("content_room_recommendation") or ""),
        })

    din_rows = []
    seen_din_ids = set()
    for idx, din_model in enumerate(bundle.dining[:4], start=1):
        dn = din_model.model_dump()
        apply_listing_grounding(dn, eat_list)
        short = clean_snake(dn.get("venue_short_slug") or dn.get("post_title") or f"dining_{idx}", 28)
        did = f"dining_{city_snake}_{short}" if not short.startswith(f"dining_{city_snake}") else short
        if did in seen_din_ids:
            did = f"{did}_{idx}"
        seen_din_ids.add(did)

        pt = str(dn.get("price_tier") or "$$").strip()
        if pt not in ("$", "$$", "$$$", "$$$$"):
            pt = "$$$"

        din_rows.append({
            "bq_sync_id": did,
            "location_slug": loc_slug,
            "cuisine_type": [str(x).strip() for x in (dn.get("cuisine_type") or ["Local Cuisine"]) if str(x).strip()][:3],
            "price_tier": pt,
            "vibe": str(dn.get("vibe") or ""),
            "reservation_required": bool(dn.get("reservation_required")),
            "is_family_friendly": bool(dn.get("is_family_friendly")),
            "kids_menu_available": bool(dn.get("kids_menu_available")),
            "dietary_accommodations": [str(x).strip() for x in (dn.get("dietary_accommodations") or []) if str(x).strip()][:4],
            "must_order_items": [str(x).strip() for x in (dn.get("must_order_items") or []) if str(x).strip()][:4],
            "latitude": float(dn.get("latitude") or d["latitude"]),
            "longitude": float(dn.get("longitude") or d["longitude"]),
            "street_address": str(dn.get("street_address") or clean_city),
            "seo_meta_title": str(dn.get("seo_meta_title") or dn["post_title"])[:70],
            "seo_meta_description": str(dn.get("seo_meta_description") or "")[:160],
            "post_title": str(dn.get("post_title") or short),
            "content_review": str(dn.get("content_review") or ""),
        })

    act_rows = []
    seen_act_ids = set()
    for idx, act_model in enumerate(bundle.activities[:4], start=1):
        ac = act_model.model_dump()
        apply_listing_grounding(ac, seedo_list)
        short = clean_snake(ac.get("activity_short_slug") or ac.get("post_title") or f"act_{idx}", 28)
        acid = f"act_{city_snake}_{short}" if not short.startswith(f"act_{city_snake}") else short
        if acid in seen_act_ids:
            acid = f"{acid}_{idx}"
        seen_act_ids.add(acid)

        intensity = str(ac.get("intensity_level") or "Low").strip().title()
        if intensity not in ("Low", "Medium", "High"):
            intensity = "Low"

        act_rows.append({
            "bq_sync_id": acid,
            "location_slug": loc_slug,
            "activity_type": [str(x).strip() for x in (ac.get("activity_type") or ["Sightseeing"]) if str(x).strip()][:3],
            "minimum_age": max(0, int(ac.get("minimum_age") or 0)),
            "duration_hours": round(max(0.5, float(ac.get("duration_hours") or 2.0)), 1),
            "intensity_level": intensity,
            "is_stroller_friendly": bool(ac.get("is_stroller_friendly")),
            "cash_cost_adult": max(0, int(ac.get("cash_cost_adult") or 0)),
            "cash_cost_child": max(0, int(ac.get("cash_cost_child") or 0)),
            "booking_affiliate_url": "",
            "needs_advance_booking": bool(ac.get("needs_advance_booking")),
            "included_in_cost": [str(x).strip() for x in (ac.get("included_in_cost") or []) if str(x).strip()][:4],
            "seo_meta_title": str(ac.get("seo_meta_title") or ac["post_title"])[:70],
            "seo_meta_description": str(ac.get("seo_meta_description") or "")[:160],
            "latitude": float(ac.get("latitude") or d["latitude"]),
            "longitude": float(ac.get("longitude") or d["longitude"]),
            "street_address": str(ac.get("street_address") or clean_city),
            "post_title": str(ac.get("post_title") or short),
            "content_review": str(ac.get("content_review") or ""),
            "insider_tips": str(ac.get("insider_tips") or ""),
        })

    acc_ids = [r["bq_sync_id"] for r in acc_rows]
    din_ids = [r["bq_sync_id"] for r in din_rows]
    act_ids = [r["bq_sync_id"] for r in act_rows]

    # Populate relational cross-link arrays and geography across child entities
    for r in acc_rows:
        r["nearby_dining_ids"] = din_ids
        r["related_activity_ids"] = act_ids
        r["region"] = region
        r["country"] = country
        r["destination_name"] = dest_name
    for r in din_rows:
        r["nearby_accommodation_ids"] = acc_ids
        r["region"] = region
        r["country"] = country
        r["destination_name"] = dest_name
    for r in act_rows:
        r["nearby_dining_ids"] = din_ids
        r["region"] = region
        r["country"] = country
        r["destination_name"] = dest_name

    # Normalize flight routes
    route_rows = []
    seen_route_ids = set()
    used_origins = set()
    for idx, rt_model in enumerate(bundle.flight_routes[:3], start=1):
        rt = rt_model.model_dump()
        origin = str(rt.get("origin_airport_code") or "").upper().strip()
        if origin not in US_HUB_CITIES or origin in used_origins:
            origin = next((h for h in US_HUB_CITIES if h not in used_origins), "JFK")
        used_origins.add(origin)

        air_id = str(rt.get("airline_sync_id") or "").strip()
        if air_id not in valid_airline_map:
            air_id = fallback_airline_id
        air_code = (valid_airline_map[air_id].get("airline_code") or "ua").lower()

        rid = f"route_{origin.lower()}_{primary_iata.lower()}_{air_code}"
        if rid in seen_route_ids:
            rid = f"{rid}_{idx}"
        seen_route_ids.add(rid)

        best_pts = [p for p in (rt.get("best_points_to_use") or []) if p in ALLOWED_ECOSYSTEMS]
        if not best_pts:
            best_pts = ["Chase Ultimate Rewards", "Amex Membership Rewards"]

        route_rows.append({
            "route_id": rid,
            "airline_sync_id": air_id,
            "origin_airport_code": origin,
            "origin_city_name": US_HUB_CITIES[origin],
            "destination_airport_code": primary_iata,
            "destination_city_name": clean_city,
            "is_direct_flight": bool(rt.get("is_direct_flight")),
            "flight_duration_hours": round(max(1.0, float(rt.get("flight_duration_hours") or 6.0)), 1),
            "seasonality": str(rt.get("seasonality") or "Year-Round"),
            "best_points_to_use": best_pts,
            "award_sweet_spot_notes": str(rt.get("award_sweet_spot_notes") or ""),
        })

    dest_row = {
        "bq_sync_id": dest_sync_id,
        "location_slug": loc_slug,
        "parent_region_slug": clean_kebab(d.get("parent_region_slug") or "world"),
        "region": region,
        "country": country,
        "destination_name": dest_name,
        "destination_types": dest_types,
        "top_accommodation_ids": acc_ids,
        "top_dining_ids": din_ids,
        "top_activity_ids": act_ids,
        "best_months_to_visit": [str(m).strip() for m in (d.get("best_months_to_visit") or []) if str(m).strip()][:6],
        "weather_vibe": str(d.get("weather_vibe") or ""),
        "closest_airports": airports,
        "getting_around_mode": str(d.get("getting_around_mode") or ""),
        "currency_code": str(d.get("currency_code") or "USD").upper()[:3],
        "visa_required_us_citizens": bool(d.get("visa_required_us_citizens")),
        "flight_points_sweet_spots": str(d.get("flight_points_sweet_spots") or ""),
        "hotel_points_sweet_spots": str(d.get("hotel_points_sweet_spots") or ""),
        "seo_meta_title": str(d.get("seo_meta_title") or d["post_title"])[:70],
        "seo_meta_description": str(d.get("seo_meta_description") or "")[:160],
        "faq_json": json.dumps(d.get("faqs") or [], ensure_ascii=False),
        "latitude": float(d["latitude"]),
        "longitude": float(d["longitude"]),
        "post_title": str(d["post_title"]),
        "content_intro_vibe": str(d.get("content_intro_vibe") or ""),
        "content_safety_tips": str(d.get("content_safety_tips") or ""),
    }

    return {
        "destination": dest_row,
        "accommodations": acc_rows,
        "dining": din_rows,
        "activities": act_rows,
        "flight_routes": route_rows,
    }


# ---------------------------------------------------------------------------
# Idempotent BigQuery MERGE Helpers
# ---------------------------------------------------------------------------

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


def merge_bundle_to_bigquery(bq: bigquery.Client, bundle: Dict[str, Any], cards: List[Dict[str, Any]]) -> None:
    d = bundle["destination"]

    # 1. MERGE destinations
    dest_sql = f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
    USING (
      SELECT
        {sql_lit(d['bq_sync_id'])} AS bq_sync_id,
        {sql_lit(d['location_slug'])} AS location_slug,
        {sql_lit(d['parent_region_slug'])} AS parent_region_slug,
        {sql_lit(d['region'])} AS region,
        {sql_lit(d['country'])} AS country,
        {sql_lit(d['destination_name'])} AS destination_name,
        {sql_lit(d['destination_types'])} AS destination_types,
        {sql_lit(d['top_accommodation_ids'])} AS top_accommodation_ids,
        {sql_lit(d['top_dining_ids'])} AS top_dining_ids,
        {sql_lit(d['top_activity_ids'])} AS top_activity_ids,
        ARRAY<STRING>[] AS location_packing_list_ids,
        {sql_lit(d['best_months_to_visit'])} AS best_months_to_visit,
        {sql_lit(d['weather_vibe'])} AS weather_vibe,
        {sql_lit(d['closest_airports'])} AS closest_airports,
        {sql_lit(d['getting_around_mode'])} AS getting_around_mode,
        {sql_lit(d['currency_code'])} AS currency_code,
        {sql_lit(d['visa_required_us_citizens'])} AS visa_required_us_citizens,
        {sql_lit(d['flight_points_sweet_spots'])} AS flight_points_sweet_spots,
        {sql_lit(d['hotel_points_sweet_spots'])} AS hotel_points_sweet_spots,
        {sql_lit(d['seo_meta_title'])} AS seo_meta_title,
        {sql_lit(d['seo_meta_description'])} AS seo_meta_description,
        {sql_lit(d['faq_json'])} AS faq_json,
        CAST({sql_lit(d['latitude'])} AS FLOAT64) AS latitude,
        CAST({sql_lit(d['longitude'])} AS FLOAT64) AS longitude,
        {sql_lit(d['post_title'])} AS post_title,
        ARRAY<STRING>[] AS gallery_image_urls,
        {sql_lit(d['content_intro_vibe'])} AS content_intro_vibe,
        {sql_lit(d['content_safety_tips'])} AS content_safety_tips
    ) S
    ON T.bq_sync_id = S.bq_sync_id
    WHEN MATCHED THEN UPDATE SET
      location_slug = S.location_slug,
      parent_region_slug = S.parent_region_slug,
      region = S.region,
      country = S.country,
      destination_name = S.destination_name,
      destination_types = S.destination_types,
      top_accommodation_ids = S.top_accommodation_ids,
      top_dining_ids = S.top_dining_ids,
      top_activity_ids = S.top_activity_ids,
      best_months_to_visit = S.best_months_to_visit,
      weather_vibe = S.weather_vibe,
      closest_airports = S.closest_airports,
      getting_around_mode = S.getting_around_mode,
      currency_code = S.currency_code,
      visa_required_us_citizens = S.visa_required_us_citizens,
      flight_points_sweet_spots = S.flight_points_sweet_spots,
      hotel_points_sweet_spots = S.hotel_points_sweet_spots,
      seo_meta_title = S.seo_meta_title,
      seo_meta_description = S.seo_meta_description,
      faq_json = S.faq_json,
      latitude = S.latitude,
      longitude = S.longitude,
      post_title = S.post_title,
      content_intro_vibe = S.content_intro_vibe,
      content_safety_tips = S.content_safety_tips
    WHEN NOT MATCHED THEN INSERT (
      bq_sync_id, wp_post_id, location_slug, parent_region_slug,
      region, country, destination_name, destination_types,
      top_accommodation_ids, top_dining_ids, top_activity_ids, location_packing_list_ids,
      best_months_to_visit, weather_vibe, closest_airports, getting_around_mode,
      currency_code, visa_required_us_citizens, flight_points_sweet_spots, hotel_points_sweet_spots,
      seo_meta_title, seo_meta_description, faq_json, latitude, longitude,
      post_title, hero_image_url, gallery_image_urls, content_intro_vibe, content_safety_tips,
      photo_credit_name, photo_credit_url
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.parent_region_slug,
      S.region, S.country, S.destination_name, S.destination_types,
      S.top_accommodation_ids, S.top_dining_ids, S.top_activity_ids, S.location_packing_list_ids,
      S.best_months_to_visit, S.weather_vibe, S.closest_airports, S.getting_around_mode,
      S.currency_code, S.visa_required_us_citizens, S.flight_points_sweet_spots, S.hotel_points_sweet_spots,
      S.seo_meta_title, S.seo_meta_description, S.faq_json, S.latitude, S.longitude,
      S.post_title, NULL, S.gallery_image_urls, S.content_intro_vibe, S.content_safety_tips,
      NULL, NULL
    )
    """
    bq.query(dest_sql).result()

    # 2. MERGE accommodations
    acc_selects = []
    for a in bundle["accommodations"]:
        acc_selects.append(f"""
        SELECT
          {sql_lit(a['bq_sync_id'])} AS bq_sync_id,
          {sql_lit(a['location_slug'])} AS location_slug,
          {sql_lit(a['region'])} AS region,
          {sql_lit(a['country'])} AS country,
          {sql_lit(a['destination_name'])} AS destination_name,
          {sql_lit(a['loyalty_program_slug'])} AS loyalty_program_slug,
          {sql_lit(a['nearby_dining_ids'])} AS nearby_dining_ids,
          {sql_lit(a['related_activity_ids'])} AS related_activity_ids,
          ARRAY<STRING>[] AS packing_list_product_ids,
          CAST({sql_lit(a['points_cost_low'])} AS INT64) AS points_cost_low,
          CAST({sql_lit(a['points_cost_high'])} AS INT64) AS points_cost_high,
          CAST({sql_lit(a['cash_rate_low'])} AS INT64) AS cash_rate_low,
          CAST({sql_lit(a['cash_rate_high'])} AS INT64) AS cash_rate_high,
          {sql_lit(a['category_tier'])} AS category_tier,
          {sql_lit(a['transfer_partners'])} AS transfer_partners,
          CAST({sql_lit(a['max_room_occupancy'])} AS INT64) AS max_room_occupancy,
          {sql_lit(a['elite_status_perks'])} AS elite_status_perks,
          {sql_lit(a['kids_club_available'])} AS kids_club_available,
          CAST({sql_lit(a['distance_from_airport_mins'])} AS INT64) AS distance_from_airport_mins,
          CAST({sql_lit(a['resort_fee_cash'])} AS INT64) AS resort_fee_cash,
          {sql_lit(a['waives_resort_fees_on_award'])} AS waives_resort_fees_on_award,
          ARRAY<STRING>[] AS gallery_image_urls,
          {sql_lit(a['on_property_dining'])} AS on_property_dining,
          {sql_lit(a['has_club_lounge'])} AS has_club_lounge,
          {sql_lit(a['has_connecting_rooms'])} AS has_connecting_rooms,
          {sql_lit(a['has_dedicated_spa'])} AS has_dedicated_spa,
          {sql_lit(a['has_zero_entry_pool'])} AS has_zero_entry_pool,
          {sql_lit(a['amenity_highlights'])} AS amenity_highlights,
          {sql_lit(a['seo_meta_title'])} AS seo_meta_title,
          {sql_lit(a['seo_meta_description'])} AS seo_meta_description,
          {sql_lit(a['faq_json'])} AS faq_json,
          CAST({sql_lit(a['latitude'])} AS FLOAT64) AS latitude,
          CAST({sql_lit(a['longitude'])} AS FLOAT64) AS longitude,
          {sql_lit(a['street_address'])} AS street_address,
          {sql_lit(a['city'])} AS city,
          {sql_lit(a['country_code'])} AS country_code,
          {sql_lit(a['neighborhood_vibe'])} AS neighborhood_vibe,
          {sql_lit(a['post_title'])} AS post_title,
          {sql_lit(a['content_intro_vibe'])} AS content_intro_vibe,
          {sql_lit(a['content_pros_cons'])} AS content_pros_cons,
          {sql_lit(a['content_room_recommendation'])} AS content_room_recommendation
        """)
    acc_sql = f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
    USING ({' UNION ALL '.join(acc_selects)}) S
    ON T.bq_sync_id = S.bq_sync_id
    WHEN MATCHED THEN UPDATE SET
      location_slug = S.location_slug,
      region = S.region,
      country = S.country,
      destination_name = S.destination_name,
      loyalty_program_slug = S.loyalty_program_slug,
      nearby_dining_ids = S.nearby_dining_ids,
      related_activity_ids = S.related_activity_ids,
      points_cost_low = S.points_cost_low,
      points_cost_high = S.points_cost_high,
      cash_rate_low = S.cash_rate_low,
      cash_rate_high = S.cash_rate_high,
      category_tier = S.category_tier,
      transfer_partners = S.transfer_partners,
      last_verified_timestamp = CURRENT_TIMESTAMP(),
      max_room_occupancy = S.max_room_occupancy,
      elite_status_perks = S.elite_status_perks,
      kids_club_available = S.kids_club_available,
      distance_from_airport_mins = S.distance_from_airport_mins,
      resort_fee_cash = S.resort_fee_cash,
      waives_resort_fees_on_award = S.waives_resort_fees_on_award,
      on_property_dining = S.on_property_dining,
      has_club_lounge = S.has_club_lounge,
      has_connecting_rooms = S.has_connecting_rooms,
      has_dedicated_spa = S.has_dedicated_spa,
      has_zero_entry_pool = S.has_zero_entry_pool,
      amenity_highlights = S.amenity_highlights,
      seo_meta_title = S.seo_meta_title,
      seo_meta_description = S.seo_meta_description,
      faq_json = S.faq_json,
      latitude = S.latitude,
      longitude = S.longitude,
      street_address = S.street_address,
      city = S.city,
      country_code = S.country_code,
      neighborhood_vibe = S.neighborhood_vibe,
      post_title = S.post_title,
      content_intro_vibe = S.content_intro_vibe,
      content_pros_cons = S.content_pros_cons,
      content_room_recommendation = S.content_room_recommendation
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
    """
    bq.query(acc_sql).result()

    # 3. MERGE dining
    din_selects = []
    for dn in bundle["dining"]:
        din_selects.append(f"""
        SELECT
          {sql_lit(dn['bq_sync_id'])} AS bq_sync_id,
          {sql_lit(dn['location_slug'])} AS location_slug,
          {sql_lit(dn['region'])} AS region,
          {sql_lit(dn['country'])} AS country,
          {sql_lit(dn['destination_name'])} AS destination_name,
          {sql_lit(dn['cuisine_type'])} AS cuisine_type,
          {sql_lit(dn['price_tier'])} AS price_tier,
          {sql_lit(dn['vibe'])} AS vibe,
          {sql_lit(dn['reservation_required'])} AS reservation_required,
          {sql_lit(dn['is_family_friendly'])} AS is_family_friendly,
          {sql_lit(dn['kids_menu_available'])} AS kids_menu_available,
          {sql_lit(dn['dietary_accommodations'])} AS dietary_accommodations,
          {sql_lit(dn['nearby_accommodation_ids'])} AS nearby_accommodation_ids,
          CAST({sql_lit(dn['latitude'])} AS FLOAT64) AS latitude,
          CAST({sql_lit(dn['longitude'])} AS FLOAT64) AS longitude,
          {sql_lit(dn['street_address'])} AS street_address,
          {sql_lit(dn['seo_meta_title'])} AS seo_meta_title,
          {sql_lit(dn['seo_meta_description'])} AS seo_meta_description,
          {sql_lit(dn['post_title'])} AS post_title,
          ARRAY<STRING>[] AS gallery_image_urls,
          {sql_lit(dn['must_order_items'])} AS must_order_items,
          {sql_lit(dn['content_review'])} AS content_review
        """)
    din_sql = f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.dining` T
    USING ({' UNION ALL '.join(din_selects)}) S
    ON T.bq_sync_id = S.bq_sync_id
    WHEN MATCHED THEN UPDATE SET
      location_slug = S.location_slug,
      region = S.region,
      country = S.country,
      destination_name = S.destination_name,
      cuisine_type = S.cuisine_type,
      price_tier = S.price_tier,
      vibe = S.vibe,
      reservation_required = S.reservation_required,
      is_family_friendly = S.is_family_friendly,
      kids_menu_available = S.kids_menu_available,
      dietary_accommodations = S.dietary_accommodations,
      nearby_accommodation_ids = S.nearby_accommodation_ids,
      latitude = S.latitude,
      longitude = S.longitude,
      street_address = S.street_address,
      seo_meta_title = S.seo_meta_title,
      seo_meta_description = S.seo_meta_description,
      post_title = S.post_title,
      must_order_items = S.must_order_items,
      content_review = S.content_review
    WHEN NOT MATCHED THEN INSERT (
      bq_sync_id, wp_post_id, location_slug, region, country, destination_name, cuisine_type, price_tier, vibe,
      reservation_required, is_family_friendly, kids_menu_available,
      dietary_accommodations, nearby_accommodation_ids, latitude, longitude,
      street_address, seo_meta_title, seo_meta_description, post_title,
      hero_image_url, gallery_image_urls, must_order_items, content_review,
      photo_credit_name, photo_credit_url
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.cuisine_type, S.price_tier, S.vibe,
      S.reservation_required, S.is_family_friendly, S.kids_menu_available,
      S.dietary_accommodations, S.nearby_accommodation_ids, S.latitude, S.longitude,
      S.street_address, S.seo_meta_title, S.seo_meta_description, S.post_title,
      NULL, S.gallery_image_urls, S.must_order_items, S.content_review,
      NULL, NULL
    )
    """
    bq.query(din_sql).result()

    # 4. MERGE activities
    act_selects = []
    for ac in bundle["activities"]:
        act_selects.append(f"""
        SELECT
          {sql_lit(ac['bq_sync_id'])} AS bq_sync_id,
          {sql_lit(ac['location_slug'])} AS location_slug,
          {sql_lit(ac['region'])} AS region,
          {sql_lit(ac['country'])} AS country,
          {sql_lit(ac['destination_name'])} AS destination_name,
          {sql_lit(ac['activity_type'])} AS activity_type,
          CAST({sql_lit(ac['minimum_age'])} AS INT64) AS minimum_age,
          CAST({sql_lit(ac['duration_hours'])} AS FLOAT64) AS duration_hours,
          {sql_lit(ac['intensity_level'])} AS intensity_level,
          {sql_lit(ac['is_stroller_friendly'])} AS is_stroller_friendly,
          CAST({sql_lit(ac['cash_cost_adult'])} AS INT64) AS cash_cost_adult,
          CAST({sql_lit(ac['cash_cost_child'])} AS INT64) AS cash_cost_child,
          {sql_lit(ac['booking_affiliate_url'])} AS booking_affiliate_url,
          {sql_lit(ac['needs_advance_booking'])} AS needs_advance_booking,
          {sql_lit(ac['included_in_cost'])} AS included_in_cost,
          {sql_lit(ac['nearby_dining_ids'])} AS nearby_dining_ids,
          ARRAY<STRING>[] AS required_gear_product_ids,
          {sql_lit(ac['seo_meta_title'])} AS seo_meta_title,
          {sql_lit(ac['seo_meta_description'])} AS seo_meta_description,
          CAST({sql_lit(ac['latitude'])} AS FLOAT64) AS latitude,
          CAST({sql_lit(ac['longitude'])} AS FLOAT64) AS longitude,
          {sql_lit(ac['street_address'])} AS street_address,
          {sql_lit(ac['post_title'])} AS post_title,
          ARRAY<STRING>[] AS gallery_image_urls,
          {sql_lit(ac['content_review'])} AS content_review,
          {sql_lit(ac['insider_tips'])} AS insider_tips
        """)
    act_sql = f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
    USING ({' UNION ALL '.join(act_selects)}) S
    ON T.bq_sync_id = S.bq_sync_id
    WHEN MATCHED THEN UPDATE SET
      location_slug = S.location_slug,
      region = S.region,
      country = S.country,
      destination_name = S.destination_name,
      activity_type = S.activity_type,
      minimum_age = S.minimum_age,
      duration_hours = S.duration_hours,
      intensity_level = S.intensity_level,
      is_stroller_friendly = S.is_stroller_friendly,
      cash_cost_adult = S.cash_cost_adult,
      cash_cost_child = S.cash_cost_child,
      booking_affiliate_url = S.booking_affiliate_url,
      needs_advance_booking = S.needs_advance_booking,
      included_in_cost = S.included_in_cost,
      nearby_dining_ids = S.nearby_dining_ids,
      seo_meta_title = S.seo_meta_title,
      seo_meta_description = S.seo_meta_description,
      latitude = S.latitude,
      longitude = S.longitude,
      street_address = S.street_address,
      post_title = S.post_title,
      content_review = S.content_review,
      insider_tips = S.insider_tips
    WHEN NOT MATCHED THEN INSERT (
      bq_sync_id, wp_post_id, location_slug, region, country, destination_name, activity_type, minimum_age,
      duration_hours, intensity_level, is_stroller_friendly, cash_cost_adult,
      cash_cost_child, booking_affiliate_url, needs_advance_booking,
      included_in_cost, nearby_dining_ids, required_gear_product_ids,
      seo_meta_title, seo_meta_description, latitude, longitude, street_address,
      post_title, hero_image_url, gallery_image_urls, content_review, insider_tips,
      photo_credit_name, photo_credit_url
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.activity_type, S.minimum_age,
      S.duration_hours, S.intensity_level, S.is_stroller_friendly, S.cash_cost_adult,
      S.cash_cost_child, S.booking_affiliate_url, S.needs_advance_booking,
      S.included_in_cost, S.nearby_dining_ids, S.required_gear_product_ids,
      S.seo_meta_title, S.seo_meta_description, S.latitude, S.longitude, S.street_address,
      S.post_title, NULL, S.gallery_image_urls, S.content_review, S.insider_tips,
      NULL, NULL
    )
    """
    bq.query(act_sql).result()

    # 5. MERGE flight_routes (keyed on route_id)
    rt_selects = []
    for rt in bundle["flight_routes"]:
        rt_selects.append(f"""
        SELECT
          {sql_lit(rt['route_id'])} AS route_id,
          {sql_lit(rt['airline_sync_id'])} AS airline_sync_id,
          {sql_lit(rt['origin_airport_code'])} AS origin_airport_code,
          {sql_lit(rt['origin_city_name'])} AS origin_city_name,
          {sql_lit(rt['destination_airport_code'])} AS destination_airport_code,
          {sql_lit(rt['destination_city_name'])} AS destination_city_name,
          {sql_lit(rt['is_direct_flight'])} AS is_direct_flight,
          CAST({sql_lit(rt['flight_duration_hours'])} AS FLOAT64) AS flight_duration_hours,
          {sql_lit(rt['seasonality'])} AS seasonality,
          {sql_lit(rt['best_points_to_use'])} AS best_points_to_use,
          {sql_lit(rt['award_sweet_spot_notes'])} AS award_sweet_spot_notes
        """)
    rt_sql = f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.flight_routes` T
    USING ({' UNION ALL '.join(rt_selects)}) S
    ON T.route_id = S.route_id
    WHEN MATCHED THEN UPDATE SET
      airline_sync_id = S.airline_sync_id,
      origin_airport_code = S.origin_airport_code,
      origin_city_name = S.origin_city_name,
      destination_airport_code = S.destination_airport_code,
      destination_city_name = S.destination_city_name,
      is_direct_flight = S.is_direct_flight,
      flight_duration_hours = S.flight_duration_hours,
      seasonality = S.seasonality,
      best_points_to_use = S.best_points_to_use,
      award_sweet_spot_notes = S.award_sweet_spot_notes
    WHEN NOT MATCHED THEN INSERT (
      route_id, airline_sync_id, origin_airport_code, origin_city_name,
      destination_airport_code, destination_city_name, is_direct_flight,
      flight_duration_hours, seasonality, best_points_to_use, award_sweet_spot_notes
    ) VALUES (
      S.route_id, S.airline_sync_id, S.origin_airport_code, S.origin_city_name,
      S.destination_airport_code, S.destination_city_name, S.is_direct_flight,
      S.flight_duration_hours, S.seasonality, S.best_points_to_use, S.award_sweet_spot_notes
    )
    """
    bq.query(rt_sql).result()

    # 6. Append destination slug to matching credit_cards.associated_destination_slugs (idempotent dedupe)
    loyalty_slugs = {a["loyalty_program_slug"] for a in bundle["accommodations"]}
    ecosystems = set()
    for a in bundle["accommodations"]:
        ecosystems.update(a["transfer_partners"])
    for rt in bundle["flight_routes"]:
        ecosystems.update(rt["best_points_to_use"])

    matched_card_ids = []
    for c in cards:
        c_eco = (c.get("points_ecosystem") or "").strip()
        c_partners = set(c.get("transfer_partners") or [])
        if c_eco in ecosystems or bool(loyalty_slugs & c_partners):
            matched_card_ids.append(c["bq_sync_id"])

    if matched_card_ids:
        card_update_sql = f"""
        UPDATE `{PROJECT_ID}.{DATASET_ID}.credit_cards`
        SET associated_destination_slugs = ARRAY(
          SELECT DISTINCT slug
          FROM UNNEST(ARRAY_CONCAT(IFNULL(associated_destination_slugs, ARRAY<STRING>[]), ARRAY<STRING>[{sql_lit(d['location_slug'])}])) AS slug
          WHERE slug IS NOT NULL AND slug != ''
          ORDER BY slug
        )
        WHERE bq_sync_id IN ({', '.join(sql_lit(cid) for cid in matched_card_ids)})
        """
        bq.query(card_update_sql).result()


# ---------------------------------------------------------------------------
# Summary Printer & CLI Entrypoint
# ---------------------------------------------------------------------------

def print_bundle_summary(bundle: Dict[str, Any], model_id: str, in_tok: int, out_tok: int) -> float:
    est_cost = (in_tok / 1_000_000) * 0.15 + (out_tok / 1_000_000) * 0.60
    d = bundle["destination"]
    accs = bundle["accommodations"]
    dins = bundle["dining"]
    acts = bundle["activities"]
    rts = bundle["flight_routes"]

    pts_min = min(a["points_cost_low"] for a in accs)
    pts_max = max(a["points_cost_high"] for a in accs)
    cash_min = min(a["cash_rate_low"] for a in accs)
    cash_max = max(a["cash_rate_high"] for a in accs)

    print(f"\n--- Bundle: {d['post_title']} ({d['bq_sync_id']} | slug={d['location_slug']}) ---", flush=True)
    print(f"  Coords & Gateways : ({d['latitude']:.4f}, {d['longitude']:.4f}) | airports={d['closest_airports']}", flush=True)
    print(f"  Accommodations (4): {[a['bq_sync_id'] for a in accs]}", flush=True)
    print(f"    Loyalty & Rates : {[a['loyalty_program_slug'] for a in accs]} | {pts_min:,}-{pts_max:,} pts | ${cash_min:,}-${cash_max:,}/nt", flush=True)
    print(f"  Dining (4)        : {[x['bq_sync_id'] for x in dins]}", flush=True)
    print(f"  Activities (4)    : {[x['bq_sync_id'] for x in acts]}", flush=True)
    route_labels = [f"{r['route_id']} ({r['origin_airport_code']}->{r['destination_airport_code']})" for r in rts]
    print(f"  Flight Routes (3) : {route_labels}", flush=True)
    print(f"  Model & Tokens    : {model_id} | in={in_tok:,}, out={out_tok:,} | est. cost=${est_cost:.4f}", flush=True)
    return est_cost


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale fun-na.com destination graph from BigQuery grounding tables.")
    parser.add_argument("--discover", action="store_true", help="Discover top candidate cities not yet in destinations.")
    parser.add_argument("--top", type=int, default=20, help="Number of candidates to display with --discover (default: 20).")
    parser.add_argument("--cities", type=str, default="", help="Comma-separated Wikivoyage city names to process.")
    parser.add_argument("--auto-top", type=int, default=0, help="Automatically discover and process top N candidate cities.")
    parser.add_argument("--dry-run", action="store_true", help="Synthesize and validate bundles without writing to BigQuery.")
    parser.add_argument("--model", type=str, default=None, help="Override Gemini model ID (defaults to newest Flash model).")
    args = parser.parse_args()

    bq = get_bigquery_client()

    if args.discover:
        candidates = discover_candidates(bq, top_n=args.top)
        print_discovery_table(candidates)
        if not args.cities and not args.auto_top:
            return

    target_cities: List[str] = []
    if args.cities:
        target_cities = [c.strip() for c in args.cities.split(",") if c.strip()]
    elif args.auto_top > 0:
        candidates = discover_candidates(bq, top_n=args.auto_top)
        target_cities = [str(c["city_title"]) for c in candidates]

    if not target_cities:
        parser.print_help()
        return

    api_key = get_gemini_api_key()
    if not api_key:
        print("ERROR: GEMINI_API_KEY is not set in environment or Windows User registry.", file=sys.stderr)
        sys.exit(1)

    genai_client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=90_000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    model_candidates = [args.model] if args.model else list_flash_candidates(genai_client)

    existing_dests, airlines, cards = fetch_existing_catalog(bq)
    print(
        f"Loaded catalog context: {len(existing_dests)} existing destinations, "
        f"{len(airlines)} airlines, {len(cards)} active credit cards.",
        flush=True,
    )

    total_in, total_out, total_cost = 0, 0, 0.0
    processed = 0

    for idx, city in enumerate(target_cities, start=1):
        print(f"\n[{idx}/{len(target_cities)}] Fetching grounding context for '{city}'...", flush=True)
        grounding = fetch_city_grounding(bq, city)
        print(
            f"  Found Wikivoyage page '{grounding['wv_page']['title']}', "
            f"{len(grounding['listings'])} listings, {len(grounding['articles'])} TPG/UP articles.",
            flush=True,
        )

        bundle, used_model, in_tok, out_tok = synthesize_city_bundle(
            genai_client=genai_client,
            model_candidates=model_candidates,
            force_model=bool(args.model),
            grounding=grounding,
            airlines=airlines,
        )
        if not args.model and used_model in model_candidates and model_candidates[0] != used_model:
            model_candidates = [used_model] + [m for m in model_candidates if m != used_model]
        cost = print_bundle_summary(bundle, used_model, in_tok, out_tok)
        total_in += in_tok
        total_out += out_tok
        total_cost += cost

        if args.dry_run:
            print(f"  [DRY RUN] Skipping BigQuery MERGE for '{city}'.", flush=True)
        else:
            print(f"  [LIVE] Merging '{city}' bundle (16 entities + credit_cards link) into BigQuery...", flush=True)
            merge_bundle_to_bigquery(bq, bundle, cards)
            print(f"  [LIVE] Merged '{city}' cleanly.", flush=True)
        processed += 1

    mode_str = "DRY RUN" if args.dry_run else "LIVE MERGE"
    print(
        f"\n=== {mode_str} COMPLETE: {processed} destination bundles "
        f"({processed * 16} entities) | tokens in={total_in:,}, out={total_out:,} | est. cost=${total_cost:.4f} ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
