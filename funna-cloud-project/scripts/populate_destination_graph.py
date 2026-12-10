"""Grounded destination-graph populator v2 for fun-na.com.

Scales fun-na.com's travel & points catalog by combining BigQuery hygiene &
priority views (`v_destination_priority`, `v_clean_dining_candidates`,
`v_clean_activity_candidates`, `v_clean_points_content`) with Wikivoyage,
airlines, and credit_cards records.

Modes:
  1. Priority ranking report:
       python populate_destination_graph.py --priority-report --top 25
  2. Dry-run synthesis (no BigQuery writes):
       python populate_destination_graph.py --auto-top 2 --dry-run
       python populate_destination_graph.py --cities "Bangkok,San Francisco" --tier 1 --dry-run
  3. Live idempotent BigQuery MERGE:
       python populate_destination_graph.py --auto-top 2
       python populate_destination_graph.py --cities "Paris" --enrich-existing
"""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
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
    "EWR": "Newark / New York",
    "BOS": "Boston",
    "MIA": "Miami",
    "IAD": "Washington, D.C.",
    "ORD": "Chicago",
    "DFW": "Dallas",
    "IAH": "Houston",
    "DEN": "Denver",
    "LAX": "Los Angeles",
    "SFO": "San Francisco",
    "SEA": "Seattle",
}

from audit_points_accuracy import CHAIN_TRANSFER_PARTNERS, classify_accommodation
from backfill_taxonomies import (
    infer_accommodation_flags_and_styles,
    infer_destination_travel_styles,
    normalize_activity_types,
)

LOYALTY_ECOSYSTEM_MAP = {
    **CHAIN_TRANSFER_PARTNERS,
    "independent-cash": [],
}


def resolve_loyalty_program(post_title: str, claimed_slug: str) -> str:
    """Deterministically enforce real hotel-brand to loyalty-program alignment (chain-only allowlist)."""
    slug, _ = classify_accommodation(post_title)
    return slug

ALLOWED_ECOSYSTEMS = {
    "Chase Ultimate Rewards",
    "Amex Membership Rewards",
    "Capital One Miles",
    "Citi ThankYou",
    "Bilt Rewards",
}

# Deterministic 2026 Airline-to-Bank Transfer Rules (source of truth for airlines + flight_routes)
AIRLINE_TRANSFER_RULES: Dict[str, List[str]] = {
    "DL": ["Amex Membership Rewards"],
    "AA": ["Citi ThankYou"],
    "UA": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "WN": ["Chase Ultimate Rewards"],
    "AS": ["Bilt Rewards"],
    "HA": ["Bilt Rewards"],
    "B6": ["Chase Ultimate Rewards", "Citi ThankYou", "Amex Membership Rewards"],
    "AC": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles"],
    "AF": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"],
    "KL": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"],
    "VS": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"],
    "BA": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles"],
    "IB": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "NH": ["Amex Membership Rewards"],
    "JL": ["Bilt Rewards", "Capital One Miles"],
    "CX": ["Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "SQ": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Citi ThankYou"],
    "QR": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"],
    "EK": ["Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "QF": ["Amex Membership Rewards", "Citi ThankYou", "Capital One Miles"],
    "NZ": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles"],
    "TN": ["Bilt Rewards", "Citi ThankYou"],
}

AIRLINE_SHORT_LABELS: Dict[str, str] = {
    "DL": "Delta",
    "AA": "American",
    "UA": "United",
    "WN": "Southwest",
    "AS": "Alaska (Atmos Rewards)",
    "HA": "Hawaiian (Atmos Rewards)",
    "B6": "JetBlue",
    "AC": "Air Canada",
    "AF": "Air France",
    "KL": "KLM",
    "VS": "Virgin Atlantic",
    "BA": "British Airways",
    "IB": "Iberia",
    "NH": "ANA",
    "JL": "Japan Airlines",
    "CX": "Cathay Pacific",
    "SQ": "Singapore Airlines",
    "QR": "Qatar Airways",
    "EK": "Emirates",
    "QF": "Qantas",
    "NZ": "Air New Zealand",
    "TN": "Air Tahiti Nui",
}


def resolve_airline_transfer_partners(airline_code: str, fallback: Optional[List[str]] = None) -> List[str]:
    """Deterministically return valid bank transfer ecosystems for an IATA carrier code."""
    code = str(airline_code or "").upper().strip()
    if code in AIRLINE_TRANSFER_RULES:
        return list(AIRLINE_TRANSFER_RULES[code])
    cleaned = [p for p in (fallback or []) if p in ALLOWED_ECOSYSTEMS]
    return cleaned if cleaned else ["Chase Ultimate Rewards", "Amex Membership Rewards"]


def build_route_editorial_title(
    origin_city: str,
    origin_code: str,
    dest_city: str,
    dest_code: str,
    airline_code: str = "",
    airline_name: str = "",
) -> str:
    """Build canonical editorial route title: '{Origin City} ({ORIGIN}) to {Destination City} ({DEST}) {Airline} Award Flight Guide'."""
    orig_c = re.sub(r"\s*\(.*$", "", str(origin_city or origin_code or "")).strip() or str(origin_code).upper()
    dest_c = re.sub(r"\s*\(.*$", "", str(dest_city or dest_code or "")).strip() or str(dest_code).upper()
    code_up = str(airline_code or "").upper().strip()
    carrier = AIRLINE_SHORT_LABELS.get(code_up) or re.sub(r"\s+(Airlines|Airways|Air Lines)$", "", str(airline_name or ""), flags=re.I).strip()
    carrier_seg = f" {carrier}" if carrier else ""
    return f"{orig_c} ({str(origin_code).upper()}) to {dest_c} ({str(dest_code).upper()}){carrier_seg} Award Flight Guide"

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

ALLOWED_ACCOLADES = {
    "Michelin 3-Star",
    "Michelin 2-Star",
    "Michelin 1-Star",
    "Bib Gourmand",
    "Michelin Selected",
    "Critic's Pick",
    "Local Classic",
    "",
}

TIER_CONFIGS = {
    1: {"label": "Tier 1 - Flagship", "stays": 8, "dining": 12, "activities": 8, "routes": 8},
    2: {"label": "Tier 2 - Core", "stays": 5, "dining": 7, "activities": 5, "routes": 6},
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
        description="Integer index from the provided [EAT #index] candidates if matched, else null",
    )
    venue_short_slug: str = Field(description="Short snake_case venue slug, e.g. 'dishoom_covent_garden'")
    post_title: str = Field(description="Editorial restaurant title, e.g. 'Dishoom Covent Garden: Bombay Comfort in West End'")
    cuisine_type: List[str] = Field(description="1 to 3 cuisine labels, e.g. ['Italian', 'Roman Trattoria']")
    price_tier: str = Field(description="Strictly one of: '$', '$$', '$$$', '$$$$'")
    accolade_badge: str = Field(
        default="Local Classic",
        description="One of: 'Michelin 3-Star', 'Michelin 2-Star', 'Michelin 1-Star', 'Bib Gourmand', 'Critic\\'s Pick', 'Local Classic'",
    )
    neighborhood: str = Field(default="", description="Specific city neighborhood, e.g. 'Mission District', 'West Loop', 'Silom'")
    vibe: str = Field(description="Short atmosphere summary, e.g. 'Bustling Heritage Brasserie'")
    reservation_required: bool = Field(description="True if advance reservations are recommended")
    is_family_friendly: bool = Field(description="True if welcoming for families/kids")
    kids_menu_available: bool = Field(description="True if dedicated kids options are available")
    dietary_accommodations: List[str] = Field(description="Dietary tags, e.g. ['Vegetarian Friendly', 'Gluten-Free Options']")
    must_order_items: List[str] = Field(description="2 to 4 signature dishes to order")
    must_try_dishes: List[str] = Field(description="2 to 4 standout must-try dishes (concise dish names)")
    know_before_you_go: str = Field(description="1-2 sentence practical booking, timing, dress code, or ordering insider tip")
    source_consensus_count: int = Field(default=1, description="Number of distinct editorial sources corroborating this venue (1-4)")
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
    activity_type: List[str] = Field(
        description="1 or 2 standardized categories strictly from: 'Active & Adventure', 'Kids & Family', 'Wellness & Relaxation', 'Culture & History', 'Food & Nightlife', 'Classes & Lessons'"
    )
    minimum_age: int = Field(description="Minimum recommended age in years (0 for all ages)")
    duration_hours: float = Field(description="Typical duration in hours, e.g. 2.5")
    intensity_level: str = Field(description="Strictly one of: 'Relaxed', 'Moderate', 'Active'")
    best_time_of_day: str = Field(default="Morning", description="Strictly one of: 'Morning', 'Afternoon', 'Sunset / Evening', 'Anytime'")
    is_family_friendly: bool = Field(default=True, description="True if welcoming and suitable for families with children")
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
    accommodations: List[ExtractedAccommodation] = Field(description="Points-friendly accommodations matching the requested tier count (8 for Tier 1, 5 for Tier 2)")
    dining: List[ExtractedDining] = Field(description="Real local restaurants matching the requested tier count (12 for Tier 1, 7 for Tier 2)")
    activities: List[ExtractedActivity] = Field(description="Real local sights/activities matching the requested tier count (8 for Tier 1, 5 for Tier 2)")
    flight_routes: List[ExtractedFlightRoute] = Field(description="US-hub flight routes from distinct origins among ATL, JFK, ORD, LAX, DFW (5 for Tier 1, 3 for Tier 2)")


class DiningEnrichmentBundle(BaseModel):
    accommodations: List[ExtractedAccommodation] = Field(default_factory=list, description="Newly added points-friendly stays to reach target depth (empty list if 0 needed)")
    dining: List[ExtractedDining] = Field(default_factory=list, description="Newly added Michelin/Eater/Infatuation/local dining picks to reach target depth (empty list if 0 needed)")
    activities: List[ExtractedActivity] = Field(default_factory=list, description="Newly added GPS-anchored activities to reach target depth (empty list if 0 needed)")
    flight_routes: List[ExtractedFlightRoute] = Field(default_factory=list, description="Newly added US-hub flight routes if below 3 routes (empty list if 0 needed)")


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
# Permanent Normalized-Name + Tight-GPS Venue Deduplication Guard
# ---------------------------------------------------------------------------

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

BARE_CHAIN_CORES = {
    "hyatt", "parkhyatt", "grandhyatt", "hyattregency", "hyattplace", "hyattcentric", "hyatthouse", "hyattziva", "hyattzilara", "andaz", "alila", "thompson",
    "marriott", "jwmarriott", "ritzcarlton", "stregis", "westin", "sheraton", "whotel", "edition", "courtyard", "moxy", "achotel", "renaissance", "lemeridien", "fairfieldinn", "fairfieldinnandsuites", "residenceinn",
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


def _ascii_fold(val: str) -> str:
    norm = unicodedata.normalize("NFKD", str(val or ""))
    return norm.encode("ascii", "ignore").decode("ascii")


def _detect_distinct_brand(title: str) -> str:
    low = _ascii_fold(title).lower()
    low = re.split(r"\s*[:|]\s*|\s+[-–—]\s+", low)[0]
    for label, pat in DISTINCT_BRAND_PATTERNS:
        if re.search(pat, low):
            return label
    return ""


def normalize_venue_name(name: str, city_hint: str = "") -> str:
    """Normalize a venue title into a deterministic base-name key (stripping subtitles, punctuation, and generic suffixes)."""
    s = _ascii_fold(name).strip()
    s = re.split(r"\s*[:|]\s*|\s+[-–—]\s+", s)[0].strip()
    s_low = s.lower()
    for pat in COLLECTION_SUFFIX_PATTERNS:
        s_low = re.sub(pat, "", s_low, flags=re.IGNORECASE).strip()
    s_low = s_low.replace("&", " and ")
    s_low = re.sub(r"['’ʻ`]", "", s_low)
    s_low = re.sub(r"[^a-z0-9]+", " ", s_low).strip()
    s_low = re.sub(r"^the\s+", "", s_low).strip()

    changed = True
    while changed:
        changed = False
        for pat in TRAILING_NOISE_PATTERNS:
            nxt = re.sub(pat, "", s_low).strip()
            if nxt != s_low and len(re.sub(r"\s+", "", nxt)) >= 4:
                s_low = nxt
                changed = True
        nxt2 = re.sub(r"\s+(?:hotel|resort|spa)$", "", s_low).strip()
        if nxt2 != s_low and len(re.sub(r"\s+", "", nxt2)) >= 5:
            s_low = nxt2
            changed = True

    compact = re.sub(r"\s+", "", s_low)
    if city_hint:
        c_fold = re.sub(r"[^a-z0-9]+", " ", _ascii_fold(city_hint).lower()).strip()
        if c_fold and s_low.endswith(" " + c_fold):
            cand = re.sub(r"\s+(?:at|in|on|of)$", "", s_low[: -(len(c_fold) + 1)].strip()).strip()
            cand_compact = re.sub(r"\s+", "", cand)
            if len(cand_compact) >= 5 and cand_compact not in BARE_CHAIN_CORES:
                return cand_compact
    return compact


def _has_valid_gps(lat: Any, lng: Any) -> bool:
    if lat is None or lng is None:
        return False
    try:
        laf, lnf = float(lat), float(lng)
    except (TypeError, ValueError):
        return False
    return not (laf == 0.0 and lnf == 0.0) and abs(laf) <= 90.0 and abs(lnf) <= 180.0


def _haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def find_existing_venue_match(
    cand_title: str,
    cand_lat: Any,
    cand_lng: Any,
    existing_rows: List[Dict[str, Any]],
    city_hint: str = "",
) -> Optional[Dict[str, Any]]:
    """Return matching row from `existing_rows` if `cand_title` matches by normalized base-name OR tight GPS (<150m) + fuzzy."""
    b_cand = _detect_distinct_brand(cand_title)
    k_cand_raw = normalize_venue_name(cand_title)
    k_cand_city = normalize_venue_name(cand_title, city_hint)

    for ex in existing_rows:
        ex_title = str(ex.get("post_title") or "")
        b_ex = _detect_distinct_brand(ex_title)
        if b_cand and b_ex and b_cand != b_ex:
            continue

        k_ex_raw = normalize_venue_name(ex_title)
        k_ex_city = normalize_venue_name(ex_title, city_hint or str(ex.get("destination_name") or ""))

        if len(k_cand_raw) >= 3 and k_cand_raw == k_ex_raw:
            return ex
        if len(k_cand_city) >= 5 and k_cand_city == k_ex_city and k_cand_city not in BARE_CHAIN_CORES:
            return ex

        if _has_valid_gps(cand_lat, cand_lng) and _has_valid_gps(ex.get("latitude"), ex.get("longitude")):
            dist_m = _haversine_meters(float(cand_lat), float(cand_lng), float(ex["latitude"]), float(ex["longitude"]))
            if dist_m < 150.0:
                sim = max(
                    SequenceMatcher(None, k_cand_raw, k_ex_raw).ratio(),
                    SequenceMatcher(None, k_cand_city, k_ex_city).ratio(),
                )
                if sim >= 0.84:
                    return ex
                shorter, longer = (k_cand_raw, k_ex_raw) if len(k_cand_raw) <= len(k_ex_raw) else (k_ex_raw, k_cand_raw)
                if len(shorter) >= 8 and longer.startswith(shorter):
                    return ex
    return None


def fetch_existing_venues_for_slug(bq: bigquery.Client, loc_slug: str) -> Dict[str, List[Dict[str, Any]]]:
    """Query all existing (bq_sync_id, post_title, latitude, longitude, destination_name) rows for `loc_slug`."""
    out: Dict[str, List[Dict[str, Any]]] = {"accommodations": [], "dining": [], "activities": []}
    if not loc_slug:
        return out
    for tbl in ("accommodations", "dining", "activities"):
        out[tbl] = [
            dict(r)
            for r in bq.query(
                f"SELECT bq_sync_id, post_title, latitude, longitude, destination_name "
                f"FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}` WHERE location_slug = @slug",
                job_config=bigquery.QueryJobConfig(
                    query_parameters=[bigquery.ScalarQueryParameter("slug", "STRING", loc_slug)]
                ),
            ).result()
        ]
    return out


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


def fetch_priority_report(bq: bigquery.Client, top_n: int = 25, only_unbuilt: bool = False) -> List[Dict[str, Any]]:
    """Query v_destination_priority for ranked flagship/core destination candidates."""
    where_sql = "WHERE is_already_live = FALSE" if only_unbuilt else ""
    sql = f"""
    SELECT
      priority_rank,
      city,
      city_norm,
      priority_score,
      priority_tier,
      is_already_live,
      michelin_count,
      dining_count,
      consensus_dining_count,
      points_hotels_count,
      activity_count,
      points_guide_mentions
    FROM `{PROJECT_ID}.{DATASET_ID}.v_destination_priority`
    {where_sql}
    ORDER BY priority_rank ASC
    LIMIT {int(top_n)}
    """
    return [dict(r) for r in bq.query(sql).result()]


def print_priority_table(rows: List[Dict[str, Any]]) -> None:
    print(
        f"\n{'Rank':>4} | {'City':<20} | {'Score':>5} | {'Tier':<17} | {'Live':<4} | "
        f"{'Mich':>4} | {'Dining':>6} | {'PtsHtl':>6} | {'Acts':>4}"
    )
    print("-" * 92)
    for r in rows:
        print(
            f"{int(r['priority_rank']):>4} | {str(r['city'])[:20]:<20} | {float(r['priority_score']):>5.1f} | "
            f"{str(r['priority_tier']):<17} | {'YES' if r['is_already_live'] else 'no':<4} | "
            f"{int(r['michelin_count']):>4} | {int(r['dining_count']):>6} | "
            f"{int(r['points_hotels_count']):>6} | {int(r['activity_count']):>4}"
        )


# ---------------------------------------------------------------------------
# Per-City Grounding Context Fetcher (v2: Hygiene Views + Wikivoyage)
# ---------------------------------------------------------------------------

def fetch_city_grounding(bq: bigquery.Client, city_title: str, tier_override: Optional[int] = None) -> Dict[str, Any]:
    clean_city = re.sub(r"\s*\(.*\)$", "", city_title).strip()
    city_norm = re.sub(r"[-_]+", " ", clean_city.lower()).strip()

    # Auto-detect priority tier from v_destination_priority
    detected_tier = 2
    prio_rows = [
        dict(r)
        for r in bq.query(
            f"""
            SELECT priority_rank, priority_score, priority_tier
            FROM `{PROJECT_ID}.{DATASET_ID}.v_destination_priority`
            WHERE city_norm = @city_norm
            LIMIT 1
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("city_norm", "STRING", city_norm)]
            ),
        ).result()
    ]
    if prio_rows and "Tier 1" in str(prio_rows[0].get("priority_tier") or ""):
        detected_tier = 1
    tier = tier_override if tier_override in (1, 2) else detected_tier

    wv_aliases = [city_title, clean_city]
    if city_norm in ("new york", "new york city"):
        city_norm = "new york"
        wv_aliases.extend(["New York City", "New York"])
    elif city_norm == "washington":
        wv_aliases.append("Washington, D.C.")

    page_q = bq.query(
        f"""
        SELECT title, url, SUBSTR(plain_text, 1, 12000) AS excerpt
        FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_pages`
        WHERE LOWER(title) IN UNNEST(@aliases)
        ORDER BY LENGTH(plain_text) DESC
        LIMIT 1
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ArrayQueryParameter("aliases", "STRING", [a.lower() for a in wv_aliases]),
            ]
        ),
    ).result()
    pages = [dict(r) for r in page_q]
    if not pages:
        raise ValueError(f"No wikivoyage_pages row found for '{city_title}'")
    wv_title = pages[0]["title"]

    wv_roots = [wv_title]
    if city_norm == "new york":
        wv_roots = ["New York City", "Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]

    # 1. Sleep listings from wikivoyage_listings (rolled up across city districts)
    sleep_q = bq.query(
        f"""
        SELECT
          'sleep' AS bucket,
          listing_type,
          name,
          address,
          latitude,
          longitude,
          price,
          SUBSTR(IFNULL(content, ''), 1, 380) AS content,
          destination_title
        FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_listings`
        WHERE SPLIT(destination_title, '/')[OFFSET(0)] IN UNNEST(@wv_roots)
          AND LOWER(listing_type) = 'sleep'
          AND name IS NOT NULL AND TRIM(name) != ''
        ORDER BY
          CASE
            WHEN REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(name,''), ' ', IFNULL(content,''))), r'hyatt|marriott|ritz-carlton|st\\. regis|westin|sheraton|jw |autograph|edition|hilton|waldorf|conrad|curio|intercontinental|kimpton|regent') THEN 0
            ELSE 1
          END,
          CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL AND address IS NOT NULL AND address != '' THEN 0
               WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN 1
               WHEN address IS NOT NULL AND address != '' THEN 2
               ELSE 3
          END,
          LENGTH(IFNULL(content, '')) DESC
        LIMIT 28
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ArrayQueryParameter("wv_roots", "STRING", wv_roots)]
        ),
    ).result()
    sleep_list = [dict(r) for r in sleep_q]

    # 2. Clean dining candidates from v_clean_dining_candidates (balanced Michelin + Critic's Pick + Local Classic)
    dining_q = bq.query(
        f"""
        WITH scoped AS (
          SELECT
            venue_name AS name,
            street_address AS address,
            neighborhood,
            latitude,
            longitude,
            price_tier AS price,
            cuisine_type,
            accolade_badge,
            max_accolade_rank,
            source_consensus_count,
            sources,
            must_try_hint,
            know_before_hint,
            SUBSTR(IFNULL(editorial_notes, ''), 1, 360) AS content,
            CASE
              WHEN max_accolade_rank >= 70 THEN 'michelin'
              WHEN max_accolade_rank >= 50 OR source_consensus_count >= 2 THEN 'critic'
              ELSE 'classic'
            END AS tier_bucket
          FROM `{PROJECT_ID}.{DATASET_ID}.v_clean_dining_candidates`
          WHERE city_norm = @city_norm
        ),
        ranked AS (
          SELECT *,
            ROW_NUMBER() OVER (
              PARTITION BY tier_bucket
              ORDER BY source_consensus_count DESC,
                       max_accolade_rank DESC,
                       IF(latitude IS NOT NULL AND longitude IS NOT NULL, 0, 1),
                       LENGTH(IFNULL(content, '')) DESC
            ) AS rn
          FROM scoped
        )
        SELECT * EXCEPT (rn)
        FROM ranked
        WHERE (tier_bucket = 'michelin' AND rn <= 8)
           OR (tier_bucket = 'critic' AND rn <= 10)
           OR (tier_bucket = 'classic' AND rn <= 8)
        ORDER BY source_consensus_count DESC, max_accolade_rank DESC
        LIMIT 26
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("city_norm", "STRING", city_norm)]
        ),
    ).result()
    eat_list = [dict(r) for r in dining_q]

    # 3. Clean activity candidates from v_clean_activity_candidates (GPS-anchored first)
    act_q = bq.query(
        f"""
        SELECT
          activity_name AS name,
          listing_type,
          street_address AS address,
          latitude,
          longitude,
          price_text AS price,
          SUBSTR(IFNULL(description, ''), 1, 360) AS content,
          has_gps,
          secondary_city_context
        FROM `{PROJECT_ID}.{DATASET_ID}.v_clean_activity_candidates`
        WHERE city_norm = @city_norm
        ORDER BY
          IF(has_gps, 0, 1),
          IF(street_address IS NOT NULL, 0, 1),
          LENGTH(IFNULL(description, '')) DESC
        LIMIT 16
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("city_norm", "STRING", city_norm)]
        ),
    ).result()
    seedo_list = [dict(r) for r in act_q]

    # 4. Evergreen points content from v_clean_points_content
    articles_q = bq.query(
        f"""
        SELECT
          UPPER(source) AS src,
          title,
          url,
          CAST(content_timestamp AS STRING) AS mod_at,
          SUBSTR(IFNULL(content_text, ''), 1, 3500) AS excerpt
        FROM `{PROJECT_ID}.{DATASET_ID}.v_clean_points_content`
        WHERE STRPOS(LOWER(IFNULL(title, '')), @city_norm) > 0
           OR STRPOS(LOWER(IFNULL(url, '')), REPLACE(@city_norm, ' ', '-')) > 0
        ORDER BY
          IF(STRPOS(LOWER(IFNULL(title, '')), @city_norm) > 0, 0, 1),
          IF(REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(title, ''), ' ', IFNULL(url, ''))), r'points|miles|hotel|hyatt|marriott|hilton|review|best|guide|award'), 0, 1),
          content_timestamp DESC
        LIMIT 6
        """,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("city_norm", "STRING", city_norm)]
        ),
    ).result()
    articles = [dict(r) for r in articles_q]

    # 5. Preload any existing destination + venue rows in BigQuery for permanent dedupe guard
    existing_dest_rows = [
        dict(r)
        for r in bq.query(
            f"""
            SELECT bq_sync_id, location_slug, destination_name
            FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
            WHERE LOWER(TRIM(IFNULL(destination_name, ''))) = @city_norm
               OR LOWER(TRIM(location_slug)) = REPLACE(@city_norm, ' ', '-')
               OR LOWER(TRIM(location_slug)) LIKE CONCAT(REPLACE(@city_norm, ' ', '-'), '-%')
            LIMIT 1
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("city_norm", "STRING", city_norm)]
            ),
        ).result()
    ]
    existing_dest = existing_dest_rows[0] if existing_dest_rows else None
    existing_venues = (
        fetch_existing_venues_for_slug(bq, str(existing_dest["location_slug"]))
        if existing_dest
        else {"accommodations": [], "dining": [], "activities": []}
    )

    return {
        "wv_page": pages[0],
        "sleep_list": sleep_list,
        "eat_list": eat_list,
        "seedo_list": seedo_list,
        "articles": articles,
        "clean_city": clean_city,
        "city_norm": city_norm,
        "tier": tier,
        "priority_info": prio_rows[0] if prio_rows else None,
        "existing_dest": existing_dest,
        "existing_venues": existing_venues,
    }


# ---------------------------------------------------------------------------
# Synthesis & Post-Processing Normalization
# ---------------------------------------------------------------------------

def apply_listing_grounding(
    item_dict: Dict[str, Any],
    bucket_listings: List[Dict[str, Any]],
    title_field: str = "post_title",
    is_dining: bool = False,
) -> bool:
    """Overwrite lat/lng/address (and dining accolade/neighborhood/consensus) from matched grounding row."""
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
        return False
    has_gps = False
    if matched.get("latitude") is not None and matched.get("longitude") is not None:
        lat = float(matched["latitude"])
        lng = float(matched["longitude"])
        if lat != 0.0 or lng != 0.0:
            item_dict["latitude"] = lat
            item_dict["longitude"] = lng
            has_gps = True
    addr = (matched.get("address") or "").strip()
    if addr:
        item_dict["street_address"] = addr

    if is_dining:
        if matched.get("accolade_badge"):
            item_dict["accolade_badge"] = str(matched["accolade_badge"]).strip()
        if matched.get("neighborhood") and not (item_dict.get("neighborhood") or "").strip():
            item_dict["neighborhood"] = str(matched["neighborhood"]).strip()
        if matched.get("source_consensus_count") is not None:
            item_dict["source_consensus_count"] = max(1, int(matched["source_consensus_count"]))
    return has_gps


def synthesize_city_bundle(
    genai_client: genai.Client,
    model_candidates: List[str],
    force_model: bool,
    grounding: Dict[str, Any],
    airlines: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], str, int, int]:
    wv_page = grounding["wv_page"]
    clean_city = grounding["clean_city"]
    sleep_list = grounding["sleep_list"]
    eat_list = grounding["eat_list"]
    seedo_list = grounding["seedo_list"]
    tier = grounding["tier"]
    cfg = TIER_CONFIGS[tier]

    def fmt_sleep(rows: List[Dict[str, Any]]) -> str:
        lines = []
        for i, r in enumerate(rows):
            lines.append(
                f"[SLEEP #{i}] name={json.dumps(r['name'])} | address={json.dumps(r.get('address') or '')} "
                f"| lat={r.get('latitude')} | lng={r.get('longitude')} | price={json.dumps(r.get('price') or '')} "
                f"| notes={json.dumps(r.get('content') or '')}"
            )
        return "\n".join(lines) if lines else "(No SLEEP rows)"

    def fmt_eat(rows: List[Dict[str, Any]]) -> str:
        lines = []
        for i, r in enumerate(rows):
            lines.append(
                f"[EAT #{i}] name={json.dumps(r['name'])} | accolade={json.dumps(r.get('accolade_badge') or '')} "
                f"| consensus={r.get('source_consensus_count', 1)} | neighborhood={json.dumps(r.get('neighborhood') or '')} "
                f"| address={json.dumps(r.get('address') or '')} | lat={r.get('latitude')} | lng={r.get('longitude')} "
                f"| price={json.dumps(r.get('price') or '')} | cuisine={json.dumps(r.get('cuisine_type') or '')} "
                f"| must_try={json.dumps(r.get('must_try_hint') or '')} | tip={json.dumps(r.get('know_before_hint') or '')} "
                f"| notes={json.dumps(r.get('content') or '')}"
            )
        return "\n".join(lines) if lines else "(No EAT rows)"

    def fmt_act(rows: List[Dict[str, Any]]) -> str:
        lines = []
        for i, r in enumerate(rows):
            lines.append(
                f"[SEE_DO #{i}] name={json.dumps(r['name'])} | address={json.dumps(r.get('address') or '')} "
                f"| lat={r.get('latitude')} | lng={r.get('longitude')} | price={json.dumps(r.get('price') or '')} "
                f"| notes={json.dumps(r.get('content') or '')}"
            )
        return "\n".join(lines) if lines else "(No SEE_DO rows)"

    timeout_ctx = ""
    for r in seedo_list:
        if r.get("secondary_city_context"):
            timeout_ctx = str(r["secondary_city_context"])
            break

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

    dining_mix_rule = (
        "Balance the 12 restaurants cleanly: 2-3 Michelin/Splurge (Michelin 1/2/3-Star or Bib Gourmand), "
        "5-6 Mid-Range Critic's Pick (high-consensus standout), and 3-4 Casual/Family-Friendly Local Classics."
        if tier == 1
        else "Balance the 7 restaurants cleanly across Michelin/Bib Gourmand (1-2), Critic's Pick (3), and Casual/Family-Friendly Local Classics (2-3)."
    )

    ex_venues = grounding.get("existing_venues") or {"accommodations": [], "dining": [], "activities": []}
    ex_prompt_note = ""
    if any(ex_venues.get(k) for k in ("accommodations", "dining", "activities")):
        ex_stays_fmt = [f"{r['post_title']} [{normalize_venue_name(r['post_title'], clean_city)}]" for r in ex_venues.get("accommodations", [])]
        ex_din_fmt = [f"{r['post_title']} [{normalize_venue_name(r['post_title'], clean_city)}]" for r in ex_venues.get("dining", [])]
        ex_act_fmt = [f"{r['post_title']} [{normalize_venue_name(r['post_title'], clean_city)}]" for r in ex_venues.get("activities", [])]
        ex_prompt_note = (
            "\nEXISTING VENUE DEDUPE CONTEXT (if reusing an existing venue, keep its canonical name cleanly; NEVER generate two variations of the same venue):\n"
            f"- Existing stays (normalized keys): {json.dumps(ex_stays_fmt)}\n"
            f"- Existing dining (normalized keys): {json.dumps(ex_din_fmt)}\n"
            f"- Existing activities (normalized keys): {json.dumps(ex_act_fmt)}\n"
        )

    prompt = f"""You are the lead travel & points-strategy editor for fun-na.com ("Premium Explorer" voice: authoritative, warm, family- & luxury-travel savvy).

Generate a complete, grounded **{cfg['label']}** destination graph bundle for **{clean_city}** using the BigQuery hygiene views and reference material below.

STRICT EDITORIAL & GROUNDING RULES:
1. Write 100% ORIGINAL first-party Fun-na prose. NEVER copy-paste paragraphs verbatim from source excerpts, NEVER include external affiliate links, and NEVER reference third-party blogs or publications (e.g., TPG, The Points Guy, Upgraded Points, Eater, The Infatuation, Time Out, or Wikivoyage).{ex_prompt_note}
2. **Accommodations (EXACTLY {cfg['stays']} rows):**
   - Prioritize real points-bookable luxury/upscale hotels in {clean_city} from World of Hyatt ('world-of-hyatt'), Marriott Bonvoy ('marriott-bonvoy'), Hilton Honors ('hilton-honors'), or IHG One Rewards ('ihg-one-rewards') grounded in [SLEEP] and points guides.
   - Whenever a hotel matches a [SLEEP #i] listing, set `source_listing_index` to `i` and preserve its real address and coordinates.
   - Use realistic 2026 standard room points rates (`points_cost_low` / `points_cost_high`) and USD cash rates (`cash_rate_low` / `cash_rate_high` > 0).
3. **Dining (EXACTLY {cfg['dining']} rows):**
   - Ground EVERY restaurant in the [EAT #i] candidates below (setting `source_listing_index` to `i`).
   - {dining_mix_rule}
   - Populate `accolade_badge` strictly from: 'Michelin 3-Star', 'Michelin 2-Star', 'Michelin 1-Star', 'Bib Gourmand', "Critic's Pick", 'Local Classic'.
   - Populate `neighborhood`, `must_try_dishes` (2-4 concise signature dish names), `know_before_you_go` (1-2 sentence practical booking/timing/ordering tip), and `source_consensus_count`.
   - `price_tier` must be '$', '$$', '$$$', or '$$$$'.
4. **Activities (EXACTLY {cfg['activities']} rows):**
   - Select {cfg['activities']} real sights/experiences from the [SEE_DO #i] candidates (setting `source_listing_index` to `i`). `intensity_level` must be 'Low', 'Medium', or 'High'.
5. **Flight Routes (EXACTLY {cfg['routes']} rows):**
   - Create {cfg['routes']} key routes from DISTINCT US hubs chosen strictly from `['ATL', 'JFK', 'ORD', 'LAX', 'DFW']` into {clean_city}'s primary IATA airport code (`closest_airports[0]`).
   - `airline_sync_id` MUST be chosen strictly from this allowed airlines list:
     {json.dumps(airlines_ref, indent=2)}
   - `best_points_to_use` MUST use values from: {json.dumps(sorted(ALLOWED_ECOSYSTEMS))}

=== WIKIVOYAGE PAGE ({wv_page['title']}) ===
{wv_page['excerpt']}

=== WIKIVOYAGE SLEEP LISTINGS ===
{fmt_sleep(sleep_list)}

=== CLEAN DINING CANDIDATES (v_clean_dining_candidates: Michelin + Eater + Infatuation + Wikivoyage) ===
{fmt_eat(eat_list)}

=== CLEAN ACTIVITY CANDIDATES (v_clean_activity_candidates) ===
{fmt_act(seedo_list)}
{f"Secondary city context: {timeout_ctx}" if timeout_ctx else ""}

=== EVERGREEN POINTS GUIDES (v_clean_points_content) ===
{articles_text or '(No matching articles)'}
"""

    response = None
    used_model = model_candidates[0]
    last_err = None
    for candidate in model_candidates[:8]:
        for attempt in range(2):
            try:
                used_model = candidate
                print(f"  Calling Gemini ({candidate}) for '{clean_city}' [{cfg['label']}]...", flush=True)
                response = genai_client.models.generate_content(
                    model=candidate,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=DestinationBundle,
                        temperature=0.25,
                    ),
                )
                break
            except Exception as err:
                last_err = err
                code = getattr(err, "code", None)
                is_transient = isinstance(err, genai_errors.APIError) and code in (404, 408, 429, 500, 503, 504)
                is_timeout = "timeout" in str(err).lower() or "timed out" in str(err).lower()
                if not (is_transient or is_timeout):
                    raise
                if attempt == 0 and code in (503, 504):
                    import time
                    time.sleep(3)
                    continue
                if force_model:
                    raise
                print(f"  Model '{candidate}' unavailable ({code or type(err).__name__}); trying next Flash model...", flush=True)
                break
        if response is not None:
            break
    if response is None and last_err is not None:
        raise last_err

    parsed: Optional[DestinationBundle] = response.parsed
    if parsed is None:
        parsed = DestinationBundle.model_validate_json(response.text)

    usage = getattr(response, "usage_metadata", None)
    in_tok = getattr(usage, "prompt_token_count", 0) or 0
    out_tok = getattr(usage, "candidates_token_count", 0) or 0

    normalized = normalize_bundle(
        parsed,
        clean_city,
        sleep_list,
        eat_list,
        seedo_list,
        airlines,
        tier,
        existing_dest=grounding.get("existing_dest"),
        existing_venues=grounding.get("existing_venues"),
    )
    return normalized, used_model, in_tok, out_tok


def normalize_bundle(
    bundle: DestinationBundle,
    clean_city: str,
    sleep_list: List[Dict[str, Any]],
    eat_list: List[Dict[str, Any]],
    seedo_list: List[Dict[str, Any]],
    airlines: List[Dict[str, Any]],
    tier: int = 2,
    existing_dest: Optional[Dict[str, Any]] = None,
    existing_venues: Optional[Dict[str, List[Dict[str, Any]]]] = None,
) -> Dict[str, Any]:
    cfg = TIER_CONFIGS.get(tier, TIER_CONFIGS[2])
    city_snake = clean_snake(clean_city, 24)
    dest_sync_id = str(existing_dest["bq_sync_id"]) if existing_dest and existing_dest.get("bq_sync_id") else f"dest_{city_snake}"

    d = bundle.destination.model_dump()
    loc_slug = (
        str(existing_dest["location_slug"])
        if existing_dest and existing_dest.get("location_slug")
        else clean_kebab(d["location_slug"] or clean_city)
    )
    ex_v = existing_venues or {"accommodations": [], "dining": [], "activities": []}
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
    for idx, acc_model in enumerate(bundle.accommodations[:cfg["stays"]], start=1):
        a = acc_model.model_dump()
        apply_listing_grounding(a, sleep_list)
        cand_title = str(a.get("post_title") or "")
        cand_lat = float(a.get("latitude") or d["latitude"])
        cand_lng = float(a.get("longitude") or d["longitude"])
        if find_existing_venue_match(cand_title, cand_lat, cand_lng, acc_rows, dest_name):
            print(f"  [DEDUPE-GUARD] Skipping intra-bundle duplicate stay '{cand_title}'.", flush=True)
            continue
        ex_match = find_existing_venue_match(cand_title, cand_lat, cand_lng, ex_v.get("accommodations", []), dest_name)
        short = clean_snake(a.get("property_short_slug") or cand_title or f"hotel_{idx}", 28)
        if ex_match:
            aid = str(ex_match["bq_sync_id"])
            print(f"  [DEDUPE-GUARD] Reusing existing stay bq_sync_id='{aid}' for '{cand_title}'.", flush=True)
        else:
            aid = f"acc_{city_snake}_{short}" if not short.startswith(f"acc_{city_snake}") else short
            if aid in seen_acc_ids:
                aid = f"{aid}_{idx}"
        if aid in seen_acc_ids:
            continue
        seen_acc_ids.add(aid)

        loyalty = resolve_loyalty_program(
            str(a.get("post_title") or short),
            str(a.get("loyalty_program_slug") or ""),
        )
        partners = list(LOYALTY_ECOSYSTEM_MAP.get(loyalty) or [])

        if loyalty == "independent-cash":
            pts_low = None
            pts_high = None
            waives_award = False
        else:
            pts_low = max(5000, int(a.get("points_cost_low") or 25000))
            pts_high = max(pts_low, int(a.get("points_cost_high") or pts_low))
            waives_award = bool(a.get("waives_resort_fees_on_award"))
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
            "waives_resort_fees_on_award": waives_award,
            "on_property_dining": str(a.get("on_property_dining") or ""),
            "has_club_lounge": bool(a.get("has_club_lounge")),
            "has_connecting_rooms": bool(a.get("has_connecting_rooms")),
            "has_dedicated_spa": bool(a.get("has_dedicated_spa")),
            "has_zero_entry_pool": bool(a.get("has_zero_entry_pool")),
            "amenity_highlights": [str(x).strip() for x in (a.get("amenity_highlights") or []) if str(x).strip()][:6],
            "seo_meta_title": str(a.get("seo_meta_title") or a["post_title"])[:70],
            "seo_meta_description": str(a.get("seo_meta_description") or "")[:160],
            "faq_json": json.dumps(a.get("faqs") or [], ensure_ascii=False),
            "latitude": cand_lat,
            "longitude": cand_lng,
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
    for idx, din_model in enumerate(bundle.dining[:cfg["dining"]], start=1):
        dn = din_model.model_dump()
        apply_listing_grounding(dn, eat_list, is_dining=True)
        cand_title = str(dn.get("post_title") or "")
        cand_lat = float(dn.get("latitude") or d["latitude"])
        cand_lng = float(dn.get("longitude") or d["longitude"])
        if find_existing_venue_match(cand_title, cand_lat, cand_lng, din_rows, dest_name):
            print(f"  [DEDUPE-GUARD] Skipping intra-bundle duplicate dining '{cand_title}'.", flush=True)
            continue
        ex_match = find_existing_venue_match(cand_title, cand_lat, cand_lng, ex_v.get("dining", []), dest_name)
        short = clean_snake(dn.get("venue_short_slug") or cand_title or f"dining_{idx}", 28)
        if ex_match:
            did = str(ex_match["bq_sync_id"])
            print(f"  [DEDUPE-GUARD] Reusing existing dining bq_sync_id='{did}' for '{cand_title}'.", flush=True)
        else:
            did = f"dining_{city_snake}_{short}" if not short.startswith(f"dining_{city_snake}") else short
            if did in seen_din_ids:
                did = f"{did}_{idx}"
        if did in seen_din_ids:
            continue
        seen_din_ids.add(did)

        pt = str(dn.get("price_tier") or "$$").strip()
        if pt not in ("$", "$$", "$$$", "$$$$"):
            pt = "$$$"

        accolade = str(dn.get("accolade_badge") or "Local Classic").strip()
        if accolade not in ALLOWED_ACCOLADES:
            accolade = "Local Classic"
        must_order = [str(x).strip() for x in (dn.get("must_order_items") or []) if str(x).strip()][:4]
        must_try = [str(x).strip() for x in (dn.get("must_try_dishes") or must_order) if str(x).strip()][:4]
        if not must_order:
            must_order = must_try

        din_rows.append({
            "bq_sync_id": did,
            "location_slug": loc_slug,
            "cuisine_type": [str(x).strip() for x in (dn.get("cuisine_type") or ["Local Cuisine"]) if str(x).strip()][:3],
            "price_tier": pt,
            "accolade_badge": accolade,
            "neighborhood": str(dn.get("neighborhood") or "").strip(),
            "must_try_dishes": must_try,
            "know_before_you_go": str(dn.get("know_before_you_go") or "").strip(),
            "source_consensus_count": max(1, int(dn.get("source_consensus_count") or 1)),
            "vibe": str(dn.get("vibe") or ""),
            "reservation_required": bool(dn.get("reservation_required")),
            "is_family_friendly": bool(dn.get("is_family_friendly")),
            "kids_menu_available": bool(dn.get("kids_menu_available")),
            "dietary_accommodations": [str(x).strip() for x in (dn.get("dietary_accommodations") or []) if str(x).strip()][:4],
            "must_order_items": must_order,
            "latitude": cand_lat,
            "longitude": cand_lng,
            "street_address": str(dn.get("street_address") or clean_city),
            "seo_meta_title": str(dn.get("seo_meta_title") or dn["post_title"])[:70],
            "seo_meta_description": str(dn.get("seo_meta_description") or "")[:160],
            "post_title": str(dn.get("post_title") or short),
            "content_review": str(dn.get("content_review") or ""),
        })

    act_rows = []
    seen_act_ids = set()
    for idx, act_model in enumerate(bundle.activities[:cfg["activities"]], start=1):
        ac = act_model.model_dump()
        apply_listing_grounding(ac, seedo_list)
        cand_title = str(ac.get("post_title") or "")
        cand_lat = float(ac.get("latitude") or d["latitude"])
        cand_lng = float(ac.get("longitude") or d["longitude"])
        if find_existing_venue_match(cand_title, cand_lat, cand_lng, act_rows, dest_name):
            print(f"  [DEDUPE-GUARD] Skipping intra-bundle duplicate activity '{cand_title}'.", flush=True)
            continue
        ex_match = find_existing_venue_match(cand_title, cand_lat, cand_lng, ex_v.get("activities", []), dest_name)
        short = clean_snake(ac.get("activity_short_slug") or cand_title or f"act_{idx}", 28)
        if ex_match:
            acid = str(ex_match["bq_sync_id"])
            print(f"  [DEDUPE-GUARD] Reusing existing activity bq_sync_id='{acid}' for '{cand_title}'.", flush=True)
        else:
            acid = f"act_{city_snake}_{short}" if not short.startswith(f"act_{city_snake}") else short
            if acid in seen_act_ids:
                acid = f"{acid}_{idx}"
        if acid in seen_act_ids:
            continue
        seen_act_ids.add(acid)

        intensity = str(ac.get("intensity_level") or "Relaxed").strip().title()
        if intensity == "Low":
            intensity = "Relaxed"
        elif intensity == "Medium":
            intensity = "Moderate"
        elif intensity == "High":
            intensity = "Active"
        if intensity not in ("Relaxed", "Moderate", "Active"):
            intensity = "Relaxed"

        clean_act_types = normalize_activity_types(
            {
                **ac,
                "intensity_level": intensity,
            }
        )
        best_time = str(ac.get("best_time_of_day") or "Morning").strip()
        if best_time not in ("Morning", "Afternoon", "Sunset / Evening", "Anytime"):
            best_time = "Morning"

        act_rows.append({
            "bq_sync_id": acid,
            "location_slug": loc_slug,
            "activity_type": clean_act_types,
            "minimum_age": max(0, int(ac.get("minimum_age") or 0)),
            "duration_hours": round(max(0.5, float(ac.get("duration_hours") or 2.0)), 1),
            "intensity_level": intensity,
            "best_time_of_day": best_time,
            "is_family_friendly": bool(ac.get("is_family_friendly", True)),
            "is_stroller_friendly": bool(ac.get("is_stroller_friendly")),
            "cash_cost_adult": max(0, int(ac.get("cash_cost_adult") or 0)),
            "cash_cost_child": max(0, int(ac.get("cash_cost_child") or 0)),
            "booking_affiliate_url": "",
            "needs_advance_booking": bool(ac.get("needs_advance_booking")),
            "included_in_cost": [str(x).strip() for x in (ac.get("included_in_cost") or []) if str(x).strip()][:4],
            "seo_meta_title": str(ac.get("seo_meta_title") or ac["post_title"])[:70],
            "seo_meta_description": str(ac.get("seo_meta_description") or "")[:160],
            "latitude": cand_lat,
            "longitude": cand_lng,
            "street_address": str(ac.get("street_address") or clean_city),
            "post_title": str(ac.get("post_title") or short),
            "content_review": str(ac.get("content_review") or ""),
            "insider_tips": str(ac.get("insider_tips") or ""),
        })

    acc_ids = [r["bq_sync_id"] for r in acc_rows]
    din_ids = [r["bq_sync_id"] for r in din_rows]
    act_ids = [r["bq_sync_id"] for r in act_rows]

    # Populate relational cross-link arrays, geography & deterministic travel_styles across child entities
    stay_style_union: set[str] = set()
    dtypes_map_local = {loc_slug: dest_types}
    for r in acc_rows:
        r["nearby_dining_ids"] = din_ids
        r["related_activity_ids"] = act_ids
        r["region"] = region
        r["country"] = country
        r["destination_name"] = dest_name
        r["destination_types"] = dest_types
        is_fam_a, is_all_inc_a, acc_styles = infer_accommodation_flags_and_styles(r, dtypes_map_local)
        r["is_family_friendly"] = is_fam_a
        r["is_all_inclusive"] = is_all_inc_a
        r["travel_styles"] = acc_styles
        stay_style_union.update(acc_styles)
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
    for idx, rt_model in enumerate(bundle.flight_routes[:cfg["routes"]], start=1):
        rt = rt_model.model_dump()
        origin = str(rt.get("origin_airport_code") or "").upper().strip()
        if origin not in US_HUB_CITIES or origin in used_origins or origin == primary_iata:
            origin = next((h for h in US_HUB_CITIES if h not in used_origins and h != primary_iata), "JFK")
        used_origins.add(origin)

        air_id = str(rt.get("airline_sync_id") or "").strip()
        if air_id not in valid_airline_map:
            air_id = fallback_airline_id
        air_code = (valid_airline_map[air_id].get("airline_code") or "ua").lower()
        air_name = str(valid_airline_map[air_id].get("airline_name") or "")

        rid = f"route_{origin.lower()}_{primary_iata.lower()}_{air_code}"
        if rid in seen_route_ids:
            rid = f"{rid}_{idx}"
        seen_route_ids.add(rid)

        best_pts = resolve_airline_transfer_partners(air_code.upper(), rt.get("best_points_to_use") or [])
        route_title = build_route_editorial_title(
            US_HUB_CITIES[origin],
            origin,
            clean_city,
            primary_iata,
            air_code.upper(),
            air_name,
        )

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
            "post_title": route_title,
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
    dest_row["travel_styles"] = infer_destination_travel_styles(dest_row, stay_style_union)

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
    live_existing = fetch_existing_venues_for_slug(bq, str(d["location_slug"]))
    remap: Dict[str, str] = {}
    for tbl in ("accommodations", "dining", "activities"):
        deduped_tbl = []
        seen_sids = set()
        for row in bundle[tbl]:
            m = find_existing_venue_match(
                str(row.get("post_title") or ""),
                row.get("latitude"),
                row.get("longitude"),
                live_existing.get(tbl, []),
                str(d.get("destination_name") or ""),
            )
            if m and str(m["bq_sync_id"]) != str(row["bq_sync_id"]):
                remap[str(row["bq_sync_id"])] = str(m["bq_sync_id"])
                row["bq_sync_id"] = str(m["bq_sync_id"])
            if row["bq_sync_id"] in seen_sids:
                continue
            seen_sids.add(row["bq_sync_id"])
            deduped_tbl.append(row)
        bundle[tbl] = deduped_tbl

    if remap:
        d["top_accommodation_ids"] = list(dict.fromkeys(remap.get(x, x) for x in d["top_accommodation_ids"]))
        d["top_dining_ids"] = list(dict.fromkeys(remap.get(x, x) for x in d["top_dining_ids"]))
        d["top_activity_ids"] = list(dict.fromkeys(remap.get(x, x) for x in d["top_activity_ids"]))
        for r in bundle["accommodations"]:
            r["nearby_dining_ids"] = list(dict.fromkeys(remap.get(x, x) for x in r["nearby_dining_ids"]))
            r["related_activity_ids"] = list(dict.fromkeys(remap.get(x, x) for x in r["related_activity_ids"]))
        for r in bundle["dining"]:
            r["nearby_accommodation_ids"] = list(dict.fromkeys(remap.get(x, x) for x in r["nearby_accommodation_ids"]))
        for r in bundle["activities"]:
            r["nearby_dining_ids"] = list(dict.fromkeys(remap.get(x, x) for x in r["nearby_dining_ids"]))

    # Union any existing destination top_*_ids in Python (BigQuery forbids correlated subqueries inside MERGE UPDATE SET)
    ex_dest_arrs = list(
        bq.query(
            f"SELECT top_accommodation_ids, top_dining_ids, top_activity_ids "
            f"FROM `{PROJECT_ID}.{DATASET_ID}.destinations` WHERE bq_sync_id = @sid LIMIT 1",
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", str(d["bq_sync_id"]))]
            ),
        ).result()
    )
    if ex_dest_arrs:
        ed = dict(ex_dest_arrs[0])
        d["top_accommodation_ids"] = list(dict.fromkeys([x for x in (ed.get("top_accommodation_ids") or []) if x] + d["top_accommodation_ids"]))
        d["top_dining_ids"] = list(dict.fromkeys([x for x in (ed.get("top_dining_ids") or []) if x] + d["top_dining_ids"]))
        d["top_activity_ids"] = list(dict.fromkeys([x for x in (ed.get("top_activity_ids") or []) if x] + d["top_activity_ids"]))

    # 1. MERGE destinations (including deterministic travel_styles)
    bq.query(f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.destinations` ADD COLUMN IF NOT EXISTS travel_styles ARRAY<STRING>").result()
    bq.query(f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.accommodations` ADD COLUMN IF NOT EXISTS travel_styles ARRAY<STRING>").result()
    bq.query(f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.accommodations` ADD COLUMN IF NOT EXISTS is_family_friendly BOOL").result()
    bq.query(f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.accommodations` ADD COLUMN IF NOT EXISTS is_all_inclusive BOOL").result()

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
        {sql_lit(d.get('travel_styles') or [])} AS travel_styles,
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
      travel_styles = S.travel_styles,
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
      region, country, destination_name, destination_types, travel_styles,
      top_accommodation_ids, top_dining_ids, top_activity_ids, location_packing_list_ids,
      best_months_to_visit, weather_vibe, closest_airports, getting_around_mode,
      currency_code, visa_required_us_citizens, flight_points_sweet_spots, hotel_points_sweet_spots,
      seo_meta_title, seo_meta_description, faq_json, latitude, longitude,
      post_title, hero_image_url, gallery_image_urls, content_intro_vibe, content_safety_tips,
      photo_credit_name, photo_credit_url
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.parent_region_slug,
      S.region, S.country, S.destination_name, S.destination_types, S.travel_styles,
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
          {sql_lit(a['content_room_recommendation'])} AS content_room_recommendation,
          {sql_lit(bool(a.get('is_family_friendly')))} AS is_family_friendly,
          {sql_lit(bool(a.get('is_all_inclusive')))} AS is_all_inclusive,
          {sql_lit(a.get('travel_styles') or [])} AS travel_styles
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
      is_family_friendly = S.is_family_friendly,
      is_all_inclusive = S.is_all_inclusive,
      travel_styles = S.travel_styles,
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
      is_family_friendly, is_all_inclusive, travel_styles,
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
      S.is_family_friendly, S.is_all_inclusive, S.travel_styles,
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
          {sql_lit(dn.get('accolade_badge') or 'Local Classic')} AS accolade_badge,
          {sql_lit(dn.get('neighborhood') or '')} AS neighborhood,
          {sql_lit(dn.get('must_try_dishes') or dn.get('must_order_items') or [])} AS must_try_dishes,
          {sql_lit(dn.get('know_before_you_go') or '')} AS know_before_you_go,
          CAST({sql_lit(int(dn.get('source_consensus_count') or 1))} AS INT64) AS source_consensus_count,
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
      accolade_badge = S.accolade_badge,
      neighborhood = S.neighborhood,
      must_try_dishes = S.must_try_dishes,
      know_before_you_go = S.know_before_you_go,
      source_consensus_count = S.source_consensus_count,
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
      bq_sync_id, wp_post_id, location_slug, region, country, destination_name, cuisine_type, price_tier,
      accolade_badge, neighborhood, must_try_dishes, know_before_you_go, source_consensus_count,
      vibe, reservation_required, is_family_friendly, kids_menu_available,
      dietary_accommodations, nearby_accommodation_ids, latitude, longitude,
      street_address, seo_meta_title, seo_meta_description, post_title,
      hero_image_url, gallery_image_urls, must_order_items, content_review,
      photo_credit_name, photo_credit_url
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.cuisine_type, S.price_tier,
      S.accolade_badge, S.neighborhood, S.must_try_dishes, S.know_before_you_go, S.source_consensus_count,
      S.vibe, S.reservation_required, S.is_family_friendly, S.kids_menu_available,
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
          {sql_lit(ac['best_time_of_day'])} AS best_time_of_day,
          {sql_lit(ac['is_family_friendly'])} AS is_family_friendly,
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
      best_time_of_day = S.best_time_of_day,
      is_family_friendly = S.is_family_friendly,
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
      duration_hours, intensity_level, best_time_of_day, is_family_friendly, is_stroller_friendly, cash_cost_adult,
      cash_cost_child, booking_affiliate_url, needs_advance_booking,
      included_in_cost, nearby_dining_ids, required_gear_product_ids,
      seo_meta_title, seo_meta_description, latitude, longitude, street_address,
      post_title, hero_image_url, gallery_image_urls, content_review, insider_tips,
      photo_credit_name, photo_credit_url
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.activity_type, S.minimum_age,
      S.duration_hours, S.intensity_level, S.best_time_of_day, S.is_family_friendly, S.is_stroller_friendly, S.cash_cost_adult,
      S.cash_cost_child, S.booking_affiliate_url, S.needs_advance_booking,
      S.included_in_cost, S.nearby_dining_ids, S.required_gear_product_ids,
      S.seo_meta_title, S.seo_meta_description, S.latitude, S.longitude, S.street_address,
      S.post_title, NULL, S.gallery_image_urls, S.content_review, S.insider_tips,
      NULL, NULL
    )
    """
    bq.query(act_sql).result()

    # 5. MERGE flight_routes (keyed on route_id, enforcing AIRLINE_TRANSFER_RULES + editorial post_title)
    bq.query(f"ALTER TABLE `{PROJECT_ID}.{DATASET_ID}.flight_routes` ADD COLUMN IF NOT EXISTS post_title STRING").result()
    air_code_by_id = {
        str(r["bq_sync_id"]): (str(r["airline_code"] or ""), str(r["airline_name"] or ""))
        for r in bq.query(f"SELECT bq_sync_id, airline_code, airline_name FROM `{PROJECT_ID}.{DATASET_ID}.airlines`").result()
    }
    rt_selects = []
    for rt in bundle["flight_routes"]:
        acode, aname = air_code_by_id.get(str(rt.get("airline_sync_id") or ""), ("", ""))
        enforced_pts = resolve_airline_transfer_partners(acode, rt.get("best_points_to_use") or [])
        r_title = str(rt.get("post_title") or "").strip() or build_route_editorial_title(
            rt["origin_city_name"],
            rt["origin_airport_code"],
            rt["destination_city_name"],
            rt["destination_airport_code"],
            acode,
            aname,
        )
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
          {sql_lit(enforced_pts)} AS best_points_to_use,
          {sql_lit(rt['award_sweet_spot_notes'])} AS award_sweet_spot_notes,
          {sql_lit(r_title)} AS post_title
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
      award_sweet_spot_notes = S.award_sweet_spot_notes,
      post_title = S.post_title
    WHEN NOT MATCHED THEN INSERT (
      route_id, airline_sync_id, origin_airport_code, origin_city_name,
      destination_airport_code, destination_city_name, is_direct_flight,
      flight_duration_hours, seasonality, best_points_to_use, award_sweet_spot_notes, post_title
    ) VALUES (
      S.route_id, S.airline_sync_id, S.origin_airport_code, S.origin_city_name,
      S.destination_airport_code, S.destination_city_name, S.is_direct_flight,
      S.flight_duration_hours, S.seasonality, S.best_points_to_use, S.award_sweet_spot_notes, S.post_title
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


def fetch_under_depth_destinations(bq: bigquery.Client) -> List[Dict[str, Any]]:
    """Return live destinations below target depth (<6 stays, <8 dining, or <6 activities)."""
    sql = f"""
    WITH d AS (
      SELECT bq_sync_id, location_slug, destination_name, region, country, latitude, longitude, closest_airports,
             top_accommodation_ids, top_dining_ids, top_activity_ids
      FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
    ),
    a AS (SELECT location_slug, COUNT(*) AS stays FROM `{PROJECT_ID}.{DATASET_ID}.accommodations` GROUP BY location_slug),
    dn AS (SELECT location_slug, COUNT(*) AS dining FROM `{PROJECT_ID}.{DATASET_ID}.dining` GROUP BY location_slug),
    ac AS (SELECT location_slug, COUNT(*) AS acts FROM `{PROJECT_ID}.{DATASET_ID}.activities` GROUP BY location_slug),
    fr AS (
      SELECT d.location_slug, COUNT(DISTINCT r.route_id) AS routes
      FROM d
      LEFT JOIN `{PROJECT_ID}.{DATASET_ID}.flight_routes` r
        ON UPPER(r.destination_airport_code) IN UNNEST(d.closest_airports)
      GROUP BY d.location_slug
    )
    SELECT
      d.*,
      COALESCE(a.stays, 0) AS stays_cnt,
      COALESCE(dn.dining, 0) AS dining_cnt,
      COALESCE(ac.acts, 0) AS acts_cnt,
      COALESCE(fr.routes, 0) AS routes_cnt
    FROM d
    LEFT JOIN a USING (location_slug)
    LEFT JOIN dn USING (location_slug)
    LEFT JOIN ac USING (location_slug)
    LEFT JOIN fr USING (location_slug)
    WHERE COALESCE(a.stays, 0) < 6 OR COALESCE(dn.dining, 0) < 8 OR COALESCE(ac.acts, 0) < 6
    ORDER BY stays_cnt ASC, dining_cnt ASC, d.location_slug ASC
    """
    return [dict(r) for r in bq.query(sql).result()]


def enrich_existing_destination(
    bq: bigquery.Client,
    genai_client: genai.Client,
    model_candidates: List[str],
    force_model: bool,
    city: str,
    airlines: List[Dict[str, Any]],
    cards: List[Dict[str, Any]],
    dry_run: bool,
) -> Tuple[int, int, float, int]:
    """Deepen an already-live destination to >=6 stays, >=8 dining, >=6 activities, >=3 routes without overwriting existing rows."""
    clean_city = re.sub(r"\s*\(.*\)$", "", city).strip()
    city_norm = re.sub(r"[-_]+", " ", clean_city.lower()).strip()

    dest_rows = [
        dict(r)
        for r in bq.query(
            f"""
            SELECT bq_sync_id, location_slug, region, country, destination_name, latitude, longitude,
                   closest_airports, top_accommodation_ids, top_dining_ids, top_activity_ids
            FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
            WHERE LOWER(TRIM(IFNULL(destination_name, ''))) = @city_norm
               OR LOWER(TRIM(location_slug)) = REPLACE(@city_norm, ' ', '-')
               OR LOWER(TRIM(location_slug)) LIKE CONCAT(REPLACE(@city_norm, ' ', '-'), '-%')
            LIMIT 1
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("city_norm", "STRING", city_norm)]
            ),
        ).result()
    ]
    if not dest_rows:
        print(f"  Skipping --enrich-existing for '{city}': not found in live destinations table.", flush=True)
        return 0, 0, 0.0, 0
    dest = dest_rows[0]
    loc_slug = dest["location_slug"]
    dest_name = dest.get("destination_name") or clean_city
    airports = list(dest.get("closest_airports") or [])
    primary_iata = airports[0] if airports else "JFK"

    ex_venues_map = fetch_existing_venues_for_slug(bq, loc_slug)
    ex_acc = ex_venues_map["accommodations"]
    ex_din = ex_venues_map["dining"]
    ex_act = ex_venues_map["activities"]
    ex_rt = [
        dict(r)
        for r in bq.query(
            f"SELECT route_id, origin_airport_code FROM `{PROJECT_ID}.{DATASET_ID}.flight_routes` "
            f"WHERE UPPER(destination_airport_code) IN UNNEST(@codes)",
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ArrayQueryParameter("codes", "STRING", airports or [primary_iata])]
            ),
        ).result()
    ]

    need_acc = max(0, 6 - len(ex_acc))
    need_din = max(0, 8 - len(ex_din))
    need_act = max(0, 6 - len(ex_act))
    need_rt = max(0, 3 - len(ex_rt))

    if need_acc == 0 and need_din == 0 and need_act == 0 and need_rt == 0:
        print(f"  [SKIP] {dest_name} ({loc_slug}) already meets target depth ({len(ex_acc)} stays, {len(ex_din)} dining, {len(ex_act)} acts, {len(ex_rt)} routes).", flush=True)
        return 0, 0, 0.0, 0

    try:
        grounding = fetch_city_grounding(bq, dest_name)
    except ValueError:
        grounding = {
            "wv_page": {"title": dest_name, "excerpt": ""},
            "sleep_list": [],
            "eat_list": [],
            "seedo_list": [],
            "articles": [],
            "clean_city": dest_name,
        }

    sleep_list = grounding["sleep_list"]
    eat_list = grounding["eat_list"]
    seedo_list = grounding["seedo_list"]

    sleep_lines = "\n".join(
        f"[SLEEP #{i}] name={json.dumps(r['name'])} | address={json.dumps(r.get('address') or '')} | lat={r.get('latitude')} | lng={r.get('longitude')} | notes={json.dumps(r.get('content') or '')}"
        for i, r in enumerate(sleep_list)
    ) or "(Use real verified points-chain luxury hotels in this destination)"
    eat_lines = "\n".join(
        f"[EAT #{i}] name={json.dumps(r['name'])} | accolade={json.dumps(r.get('accolade_badge') or '')} "
        f"| consensus={r.get('source_consensus_count', 1)} | neighborhood={json.dumps(r.get('neighborhood') or '')} "
        f"| address={json.dumps(r.get('address') or '')} | lat={r.get('latitude')} | lng={r.get('longitude')} "
        f"| price={json.dumps(r.get('price') or '')} | cuisine={json.dumps(r.get('cuisine_type') or '')} "
        f"| must_try={json.dumps(r.get('must_try_hint') or '')} | tip={json.dumps(r.get('know_before_hint') or '')} "
        f"| notes={json.dumps(r.get('content') or '')}"
        for i, r in enumerate(eat_list)
    ) or "(Use real standout local restaurants in this destination)"
    act_lines = "\n".join(
        f"[SEE_DO #{i}] name={json.dumps(r['name'])} | address={json.dumps(r.get('address') or '')} | lat={r.get('latitude')} | lng={r.get('longitude')} | notes={json.dumps(r.get('content') or '')}"
        for i, r in enumerate(seedo_list)
    ) or "(Use real iconic landmarks & activities in this destination)"

    airlines_ref = [
        {"bq_sync_id": a["bq_sync_id"], "airline_name": a["airline_name"], "airline_code": a["airline_code"]}
        for a in airlines
    ]
    used_origins = {r["origin_airport_code"] for r in ex_rt if r.get("origin_airport_code")}

    ex_acc_excl = [f"{r['post_title']} (key={normalize_venue_name(r['post_title'], dest_name)})" for r in ex_acc]
    ex_din_excl = [f"{r['post_title']} (key={normalize_venue_name(r['post_title'], dest_name)})" for r in ex_din]
    ex_act_excl = [f"{r['post_title']} (key={normalize_venue_name(r['post_title'], dest_name)})" for r in ex_act]

    prompt = f"""You are the lead travel & points-strategy editor for fun-na.com.
Deepen our live destination **{dest_name}** ({dest.get('country')}, {dest.get('region')}) by generating ONLY the exact missing delta below without duplicating any already-live records (including subtitle or chain-suffix variations of any venue listed in `Already live`).

EXACT COUNTS TO GENERATE:
- `accommodations`: EXACTLY {need_acc} NEW points-bookable luxury/upscale stays (World of Hyatt, Marriott Bonvoy, Hilton Honors, or IHG One Rewards; do NOT mislabel Four Seasons/Anantara/independent hotels as Hilton/Marriott/Hyatt). Already live (DO NOT DUPLICATE): {json.dumps(ex_acc_excl)}
- `dining`: EXACTLY {need_din} NEW standout restaurants (prioritize Michelin/Bib Gourmand & Critic's Pick from [EAT #i], plus family-friendly classics). Already live (DO NOT DUPLICATE): {json.dumps(ex_din_excl)}
- `activities`: EXACTLY {need_act} NEW real sights/experiences with accurate coordinates. Already live (DO NOT DUPLICATE): {json.dumps(ex_act_excl)}
- `flight_routes`: EXACTLY {need_rt} NEW routes into `{primary_iata}` from US hubs NOT in {json.dumps(sorted(used_origins))} (choose strictly from ATL, JFK, ORD, LAX, DFW and airline_sync_id from {json.dumps(airlines_ref)}).

Set `source_listing_index` whenever matching a [SLEEP #i], [EAT #i], or [SEE_DO #i] row, and write 100% original first-party Fun-na prose (NEVER reference third-party blogs or publications like TPG, The Points Guy, Upgraded Points, Eater, The Infatuation, Time Out, or Wikivoyage).

=== SLEEP CANDIDATES ===
{sleep_lines}

=== CLEAN DINING CANDIDATES ===
{eat_lines}

=== CLEAN ACTIVITY CANDIDATES ===
{act_lines}
"""
    response = None
    used_model = model_candidates[0]
    for candidate in model_candidates[:8]:
        for attempt in range(2):
            try:
                used_model = candidate
                response = genai_client.models.generate_content(
                    model=candidate,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=DiningEnrichmentBundle,
                        temperature=0.25,
                    ),
                )
                break
            except Exception as err:
                code = getattr(err, "code", None)
                is_transient = isinstance(err, genai_errors.APIError) and code in (404, 408, 429, 500, 503, 504)
                is_timeout = "timeout" in str(err).lower() or "timed out" in str(err).lower()
                if not (is_transient or is_timeout):
                    raise
                if attempt == 0 and code in (429, 503):
                    import time
                    time.sleep(3)
                    continue
                if force_model:
                    raise
                print(f"  Model '{candidate}' unavailable ({code or type(err).__name__}); trying next Flash model...", flush=True)
                break
        if response is not None:
            break
    if response is None:
        return 0, 0, 0.0, 0
    if not force_model and used_model in model_candidates and model_candidates[0] != used_model:
        model_candidates.remove(used_model)
        model_candidates.insert(0, used_model)

    parsed: DiningEnrichmentBundle = response.parsed or DiningEnrichmentBundle.model_validate_json(response.text)
    usage = getattr(response, "usage_metadata", None)
    in_tok = getattr(usage, "prompt_token_count", 0) or 0
    out_tok = getattr(usage, "candidates_token_count", 0) or 0
    est_cost = (in_tok / 1_000_000) * 0.15 + (out_tok / 1_000_000) * 0.60

    city_snake = clean_snake(dest_name, 24)
    region = dest.get("region") or ""
    country = dest.get("country") or ""
    base_lat = float(dest.get("latitude") or 0.0)
    base_lng = float(dest.get("longitude") or 0.0)

    ex_acc_ids = {r["bq_sync_id"] for r in ex_acc}
    ex_din_ids = {r["bq_sync_id"] for r in ex_din}
    ex_act_ids = {r["bq_sync_id"] for r in ex_act}
    ex_rt_ids = {r["route_id"] for r in ex_rt}

    new_accs, new_dins, new_acts, new_rts = [], [], [], []

    for idx, am in enumerate(parsed.accommodations[:need_acc], start=1):
        a = am.model_dump()
        apply_listing_grounding(a, sleep_list)
        cand_title = str(a.get("post_title") or "")
        cand_lat = float(a.get("latitude") or base_lat)
        cand_lng = float(a.get("longitude") or base_lng)
        dup = find_existing_venue_match(cand_title, cand_lat, cand_lng, ex_acc + new_accs, dest_name)
        if dup:
            print(f"  [DEDUPE-GUARD] Skipping duplicate stay '{cand_title}' (matches existing '{dup.get('post_title')}' [{dup.get('bq_sync_id')}]).", flush=True)
            continue
        short = clean_snake(a.get("property_short_slug") or cand_title or f"hotel_{idx}", 28)
        aid = f"acc_{city_snake}_{short}" if not short.startswith(f"acc_{city_snake}") else short
        if aid in ex_acc_ids:
            aid = f"{aid}_{idx}"
        if aid in ex_acc_ids:
            continue
        ex_acc_ids.add(aid)
        loyalty = resolve_loyalty_program(str(a.get("post_title") or short), str(a.get("loyalty_program_slug") or ""))
        if loyalty == "independent-cash":
            pts_low = None
            pts_high = None
            waives_award = False
        else:
            pts_low = max(5000, int(a.get("points_cost_low") or 25000))
            pts_high = max(pts_low, int(a.get("points_cost_high") or pts_low))
            waives_award = bool(a.get("waives_resort_fees_on_award"))
        cash_low = max(120, int(a.get("cash_rate_low") or 350))
        cash_high = max(cash_low, int(a.get("cash_rate_high") or cash_low))
        new_accs.append({
            "bq_sync_id": aid, "location_slug": loc_slug, "region": region, "country": country, "destination_name": dest_name,
            "loyalty_program_slug": loyalty, "points_cost_low": pts_low, "points_cost_high": pts_high,
            "cash_rate_low": cash_low, "cash_rate_high": cash_high,
            "category_tier": str(a.get("category_tier") or "Luxury Tier"),
            "transfer_partners": list(LOYALTY_ECOSYSTEM_MAP.get(loyalty) or []),
            "max_room_occupancy": max(2, int(a.get("max_room_occupancy") or 3)),
            "elite_status_perks": str(a.get("elite_status_perks") or ""),
            "kids_club_available": bool(a.get("kids_club_available")),
            "distance_from_airport_mins": max(5, int(a.get("distance_from_airport_mins") or 30)),
            "resort_fee_cash": max(0, int(a.get("resort_fee_cash") or 0)),
            "waives_resort_fees_on_award": waives_award,
            "on_property_dining": str(a.get("on_property_dining") or ""),
            "has_club_lounge": bool(a.get("has_club_lounge")),
            "has_connecting_rooms": bool(a.get("has_connecting_rooms")),
            "has_dedicated_spa": bool(a.get("has_dedicated_spa")),
            "has_zero_entry_pool": bool(a.get("has_zero_entry_pool")),
            "amenity_highlights": [str(x).strip() for x in (a.get("amenity_highlights") or []) if str(x).strip()][:6],
            "seo_meta_title": str(a.get("seo_meta_title") or a["post_title"])[:70],
            "seo_meta_description": str(a.get("seo_meta_description") or "")[:160],
            "faq_json": json.dumps(a.get("faqs") or [], ensure_ascii=False),
            "latitude": cand_lat,
            "longitude": cand_lng,
            "street_address": str(a.get("street_address") or dest_name),
            "city": str(a.get("city") or dest_name),
            "country_code": str(a.get("country_code") or "US").upper()[:2],
            "neighborhood_vibe": str(a.get("neighborhood_vibe") or ""),
            "post_title": str(a.get("post_title") or short),
            "content_intro_vibe": str(a.get("content_intro_vibe") or ""),
            "content_pros_cons": str(a.get("content_pros_cons") or ""),
            "content_room_recommendation": str(a.get("content_room_recommendation") or ""),
            "nearby_dining_ids": list(ex_din_ids)[:8],
            "related_activity_ids": list(ex_act_ids)[:8],
        })

    for idx, dm in enumerate(parsed.dining[:need_din], start=1):
        dn = dm.model_dump()
        apply_listing_grounding(dn, eat_list, is_dining=True)
        cand_title = str(dn.get("post_title") or "")
        cand_lat = float(dn.get("latitude") or base_lat)
        cand_lng = float(dn.get("longitude") or base_lng)
        dup = find_existing_venue_match(cand_title, cand_lat, cand_lng, ex_din + new_dins, dest_name)
        if dup:
            print(f"  [DEDUPE-GUARD] Skipping duplicate dining '{cand_title}' (matches existing '{dup.get('post_title')}' [{dup.get('bq_sync_id')}]).", flush=True)
            continue
        short = clean_snake(dn.get("venue_short_slug") or cand_title or f"dining_{idx}", 28)
        did = f"dining_{city_snake}_{short}" if not short.startswith(f"dining_{city_snake}") else short
        if did in ex_din_ids:
            did = f"{did}_{idx}"
        if did in ex_din_ids:
            continue
        ex_din_ids.add(did)
        pt = str(dn.get("price_tier") or "$$").strip()
        if pt not in ("$", "$$", "$$$", "$$$$"):
            pt = "$$$"
        accolade = str(dn.get("accolade_badge") or "Local Classic").strip()
        if accolade not in ALLOWED_ACCOLADES:
            accolade = "Local Classic"
        must_try = [str(x).strip() for x in (dn.get("must_try_dishes") or dn.get("must_order_items") or []) if str(x).strip()][:4]
        new_dins.append({
            "bq_sync_id": did, "location_slug": loc_slug, "region": region, "country": country, "destination_name": dest_name,
            "cuisine_type": [str(x).strip() for x in (dn.get("cuisine_type") or ["Local Cuisine"]) if str(x).strip()][:3],
            "price_tier": pt, "accolade_badge": accolade,
            "neighborhood": str(dn.get("neighborhood") or "").strip(),
            "must_try_dishes": must_try,
            "know_before_you_go": str(dn.get("know_before_you_go") or "").strip(),
            "source_consensus_count": max(1, int(dn.get("source_consensus_count") or 1)),
            "vibe": str(dn.get("vibe") or ""),
            "reservation_required": bool(dn.get("reservation_required")),
            "is_family_friendly": bool(dn.get("is_family_friendly")),
            "kids_menu_available": bool(dn.get("kids_menu_available")),
            "dietary_accommodations": [str(x).strip() for x in (dn.get("dietary_accommodations") or []) if str(x).strip()][:4],
            "must_order_items": must_try,
            "nearby_accommodation_ids": list(ex_acc_ids)[:8],
            "latitude": cand_lat,
            "longitude": cand_lng,
            "street_address": str(dn.get("street_address") or dest_name),
            "seo_meta_title": str(dn.get("seo_meta_title") or dn["post_title"])[:70],
            "seo_meta_description": str(dn.get("seo_meta_description") or "")[:160],
            "post_title": str(dn.get("post_title") or short),
            "content_review": str(dn.get("content_review") or ""),
        })

    for idx, actm in enumerate(parsed.activities[:need_act], start=1):
        ac = actm.model_dump()
        apply_listing_grounding(ac, seedo_list)
        cand_title = str(ac.get("post_title") or "")
        cand_lat = float(ac.get("latitude") or base_lat)
        cand_lng = float(ac.get("longitude") or base_lng)
        dup = find_existing_venue_match(cand_title, cand_lat, cand_lng, ex_act + new_acts, dest_name)
        if dup:
            print(f"  [DEDUPE-GUARD] Skipping duplicate activity '{cand_title}' (matches existing '{dup.get('post_title')}' [{dup.get('bq_sync_id')}]).", flush=True)
            continue
        short = clean_snake(ac.get("activity_short_slug") or cand_title or f"act_{idx}", 28)
        acid = f"act_{city_snake}_{short}" if not short.startswith(f"act_{city_snake}") else short
        if acid in ex_act_ids:
            acid = f"{acid}_{idx}"
        if acid in ex_act_ids:
            continue
        ex_act_ids.add(acid)
        intensity = str(ac.get("intensity_level") or "Relaxed").strip().title()
        if intensity == "Low":
            intensity = "Relaxed"
        elif intensity == "Medium":
            intensity = "Moderate"
        elif intensity == "High":
            intensity = "Active"
        if intensity not in ("Relaxed", "Moderate", "Active"):
            intensity = "Relaxed"
        clean_act_types = normalize_activity_types(
            {
                **ac,
                "intensity_level": intensity,
            }
        )
        best_time = str(ac.get("best_time_of_day") or "Morning").strip()
        if best_time not in ("Morning", "Afternoon", "Sunset / Evening", "Anytime"):
            best_time = "Morning"
        new_acts.append({
            "bq_sync_id": acid, "location_slug": loc_slug, "region": region, "country": country, "destination_name": dest_name,
            "activity_type": clean_act_types,
            "minimum_age": max(0, int(ac.get("minimum_age") or 0)),
            "duration_hours": round(max(0.5, float(ac.get("duration_hours") or 2.0)), 1),
            "intensity_level": intensity,
            "best_time_of_day": best_time,
            "is_family_friendly": bool(ac.get("is_family_friendly", True)),
            "is_stroller_friendly": bool(ac.get("is_stroller_friendly")),
            "cash_cost_adult": max(0, int(ac.get("cash_cost_adult") or 0)),
            "cash_cost_child": max(0, int(ac.get("cash_cost_child") or 0)),
            "booking_affiliate_url": "",
            "needs_advance_booking": bool(ac.get("needs_advance_booking")),
            "included_in_cost": [str(x).strip() for x in (ac.get("included_in_cost") or []) if str(x).strip()][:4],
            "nearby_dining_ids": list(ex_din_ids)[:8],
            "seo_meta_title": str(ac.get("seo_meta_title") or ac["post_title"])[:70],
            "seo_meta_description": str(ac.get("seo_meta_description") or "")[:160],
            "latitude": cand_lat,
            "longitude": cand_lng,
            "street_address": str(ac.get("street_address") or dest_name),
            "post_title": str(ac.get("post_title") or short),
            "content_review": str(ac.get("content_review") or ""),
            "insider_tips": str(ac.get("insider_tips") or ""),
        })

    valid_airline_map = {a["bq_sync_id"]: a for a in airlines}
    fallback_air = "airline_united_01" if "airline_united_01" in valid_airline_map else airlines[0]["bq_sync_id"]
    for idx, rtm in enumerate(parsed.flight_routes[:need_rt], start=1):
        rt = rtm.model_dump()
        origin = str(rt.get("origin_airport_code") or "").upper().strip()
        if origin not in US_HUB_CITIES or origin in used_origins or origin == primary_iata:
            origin = next((h for h in US_HUB_CITIES if h not in used_origins and h != primary_iata), "JFK")
        used_origins.add(origin)
        air_id = str(rt.get("airline_sync_id") or "").strip()
        if air_id not in valid_airline_map:
            air_id = fallback_air
        air_code = (valid_airline_map[air_id].get("airline_code") or "ua").lower()
        rid = f"route_{origin.lower()}_{primary_iata.lower()}_{air_code}"
        if rid in ex_rt_ids:
            rid = f"{rid}_{idx}"
        ex_rt_ids.add(rid)
        best_pts = [p for p in (rt.get("best_points_to_use") or []) if p in ALLOWED_ECOSYSTEMS] or ["Chase Ultimate Rewards", "Amex Membership Rewards"]
        new_rts.append({
            "route_id": rid, "airline_sync_id": air_id,
            "origin_airport_code": origin, "origin_city_name": US_HUB_CITIES[origin],
            "destination_airport_code": primary_iata, "destination_city_name": dest_name,
            "is_direct_flight": bool(rt.get("is_direct_flight")),
            "flight_duration_hours": round(max(1.0, float(rt.get("flight_duration_hours") or 6.0)), 1),
            "seasonality": str(rt.get("seasonality") or "Year-Round"),
            "best_points_to_use": best_pts,
            "award_sweet_spot_notes": str(rt.get("award_sweet_spot_notes") or ""),
        })

    added_total = len(new_accs) + len(new_dins) + len(new_acts) + len(new_rts)
    print(
        f"  [ENRICH] {dest_name} ({loc_slug}): +{len(new_accs)} stays, +{len(new_dins)} dining, "
        f"+{len(new_acts)} acts, +{len(new_rts)} routes | model={used_model} | est=${est_cost:.4f}",
        flush=True,
    )
    if dry_run or added_total == 0:
        return in_tok, out_tok, est_cost, added_total

    # Insert-only MERGEs so existing rows are never overwritten
    if new_accs:
        acc_sel = [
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
            for a in new_accs
        ]
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
            USING ({' UNION ALL '.join(acc_sel)}) S ON T.bq_sync_id = S.bq_sync_id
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

    if new_dins:
        din_sel = [
            f"""
            SELECT {sql_lit(dn['bq_sync_id'])} AS bq_sync_id, {sql_lit(dn['location_slug'])} AS location_slug,
              {sql_lit(dn['region'])} AS region, {sql_lit(dn['country'])} AS country, {sql_lit(dn['destination_name'])} AS destination_name,
              {sql_lit(dn['cuisine_type'])} AS cuisine_type, {sql_lit(dn['price_tier'])} AS price_tier,
              {sql_lit(dn['accolade_badge'])} AS accolade_badge, {sql_lit(dn['neighborhood'])} AS neighborhood,
              {sql_lit(dn['must_try_dishes'])} AS must_try_dishes, {sql_lit(dn['know_before_you_go'])} AS know_before_you_go,
              CAST({sql_lit(dn['source_consensus_count'])} AS INT64) AS source_consensus_count,
              {sql_lit(dn['vibe'])} AS vibe, {sql_lit(dn['reservation_required'])} AS reservation_required,
              {sql_lit(dn['is_family_friendly'])} AS is_family_friendly, {sql_lit(dn['kids_menu_available'])} AS kids_menu_available,
              {sql_lit(dn['dietary_accommodations'])} AS dietary_accommodations, {sql_lit(dn['nearby_accommodation_ids'])} AS nearby_accommodation_ids,
              CAST({sql_lit(dn['latitude'])} AS FLOAT64) AS latitude, CAST({sql_lit(dn['longitude'])} AS FLOAT64) AS longitude,
              {sql_lit(dn['street_address'])} AS street_address, {sql_lit(dn['seo_meta_title'])} AS seo_meta_title,
              {sql_lit(dn['seo_meta_description'])} AS seo_meta_description, {sql_lit(dn['post_title'])} AS post_title,
              ARRAY<STRING>[] AS gallery_image_urls, {sql_lit(dn['must_order_items'])} AS must_order_items,
              {sql_lit(dn['content_review'])} AS content_review
            """
            for dn in new_dins
        ]
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.dining` T
            USING ({' UNION ALL '.join(din_sel)}) S ON T.bq_sync_id = S.bq_sync_id
            WHEN NOT MATCHED THEN INSERT (
              bq_sync_id, wp_post_id, location_slug, region, country, destination_name, cuisine_type, price_tier,
              accolade_badge, neighborhood, must_try_dishes, know_before_you_go, source_consensus_count,
              vibe, reservation_required, is_family_friendly, kids_menu_available,
              dietary_accommodations, nearby_accommodation_ids, latitude, longitude,
              street_address, seo_meta_title, seo_meta_description, post_title,
              hero_image_url, gallery_image_urls, must_order_items, content_review,
              photo_credit_name, photo_credit_url
            ) VALUES (
              S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.cuisine_type, S.price_tier,
              S.accolade_badge, S.neighborhood, S.must_try_dishes, S.know_before_you_go, S.source_consensus_count,
              S.vibe, S.reservation_required, S.is_family_friendly, S.kids_menu_available,
              S.dietary_accommodations, S.nearby_accommodation_ids, S.latitude, S.longitude,
              S.street_address, S.seo_meta_title, S.seo_meta_description, S.post_title,
              NULL, S.gallery_image_urls, S.must_order_items, S.content_review,
              NULL, NULL
            )
        """).result()

    if new_acts:
        act_sel = [
            f"""
            SELECT {sql_lit(ac['bq_sync_id'])} AS bq_sync_id, {sql_lit(ac['location_slug'])} AS location_slug,
              {sql_lit(ac['region'])} AS region, {sql_lit(ac['country'])} AS country, {sql_lit(ac['destination_name'])} AS destination_name,
              {sql_lit(ac['activity_type'])} AS activity_type, CAST({sql_lit(ac['minimum_age'])} AS INT64) AS minimum_age,
              CAST({sql_lit(ac['duration_hours'])} AS FLOAT64) AS duration_hours, {sql_lit(ac['intensity_level'])} AS intensity_level,
              {sql_lit(ac['best_time_of_day'])} AS best_time_of_day, {sql_lit(ac['is_family_friendly'])} AS is_family_friendly,
              {sql_lit(ac['is_stroller_friendly'])} AS is_stroller_friendly, CAST({sql_lit(ac['cash_cost_adult'])} AS INT64) AS cash_cost_adult,
              CAST({sql_lit(ac['cash_cost_child'])} AS INT64) AS cash_cost_child, {sql_lit(ac['booking_affiliate_url'])} AS booking_affiliate_url,
              {sql_lit(ac['needs_advance_booking'])} AS needs_advance_booking, {sql_lit(ac['included_in_cost'])} AS included_in_cost,
              {sql_lit(ac['nearby_dining_ids'])} AS nearby_dining_ids, ARRAY<STRING>[] AS required_gear_product_ids,
              {sql_lit(ac['seo_meta_title'])} AS seo_meta_title, {sql_lit(ac['seo_meta_description'])} AS seo_meta_description,
              CAST({sql_lit(ac['latitude'])} AS FLOAT64) AS latitude, CAST({sql_lit(ac['longitude'])} AS FLOAT64) AS longitude,
              {sql_lit(ac['street_address'])} AS street_address, {sql_lit(ac['post_title'])} AS post_title,
              ARRAY<STRING>[] AS gallery_image_urls, {sql_lit(ac['content_review'])} AS content_review,
              {sql_lit(ac['insider_tips'])} AS insider_tips
            """
            for ac in new_acts
        ]
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
            USING ({' UNION ALL '.join(act_sel)}) S ON T.bq_sync_id = S.bq_sync_id
            WHEN NOT MATCHED THEN INSERT (
              bq_sync_id, wp_post_id, location_slug, region, country, destination_name, activity_type, minimum_age,
              duration_hours, intensity_level, best_time_of_day, is_family_friendly, is_stroller_friendly, cash_cost_adult,
              cash_cost_child, booking_affiliate_url, needs_advance_booking,
              included_in_cost, nearby_dining_ids, required_gear_product_ids,
              seo_meta_title, seo_meta_description, latitude, longitude, street_address,
              post_title, hero_image_url, gallery_image_urls, content_review, insider_tips,
              photo_credit_name, photo_credit_url
            ) VALUES (
              S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.activity_type, S.minimum_age,
              S.duration_hours, S.intensity_level, S.best_time_of_day, S.is_family_friendly, S.is_stroller_friendly, S.cash_cost_adult,
              S.cash_cost_child, S.booking_affiliate_url, S.needs_advance_booking,
              S.included_in_cost, S.nearby_dining_ids, S.required_gear_product_ids,
              S.seo_meta_title, S.seo_meta_description, S.latitude, S.longitude, S.street_address,
              S.post_title, NULL, S.gallery_image_urls, S.content_review, S.insider_tips,
              NULL, NULL
            )
        """).result()

    if new_rts:
        rt_sel = [
            f"""
            SELECT {sql_lit(rt['route_id'])} AS route_id, {sql_lit(rt['airline_sync_id'])} AS airline_sync_id,
              {sql_lit(rt['origin_airport_code'])} AS origin_airport_code, {sql_lit(rt['origin_city_name'])} AS origin_city_name,
              {sql_lit(rt['destination_airport_code'])} AS destination_airport_code, {sql_lit(rt['destination_city_name'])} AS destination_city_name,
              {sql_lit(rt['is_direct_flight'])} AS is_direct_flight, CAST({sql_lit(rt['flight_duration_hours'])} AS FLOAT64) AS flight_duration_hours,
              {sql_lit(rt['seasonality'])} AS seasonality, {sql_lit(rt['best_points_to_use'])} AS best_points_to_use,
              {sql_lit(rt['award_sweet_spot_notes'])} AS award_sweet_spot_notes
            """
            for rt in new_rts
        ]
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.flight_routes` T
            USING ({' UNION ALL '.join(rt_sel)}) S ON T.route_id = S.route_id
            WHEN NOT MATCHED THEN INSERT (
              route_id, airline_sync_id, origin_airport_code, origin_city_name,
              destination_airport_code, destination_city_name, is_direct_flight,
              flight_duration_hours, seasonality, best_points_to_use, award_sweet_spot_notes
            ) VALUES (
              S.route_id, S.airline_sync_id, S.origin_airport_code, S.origin_city_name,
              S.destination_airport_code, S.destination_city_name, S.is_direct_flight,
              S.flight_duration_hours, S.seasonality, S.best_points_to_use, S.award_sweet_spot_notes
            )
        """).result()

    # Union + dedupe parent destination arrays and child accommodation arrays
    new_acc_ids = [r["bq_sync_id"] for r in new_accs]
    new_din_ids = [r["bq_sync_id"] for r in new_dins]
    new_act_ids = [r["bq_sync_id"] for r in new_acts]
    bq.query(f"""
        UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations`
        SET top_accommodation_ids = ARRAY(SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(top_accommodation_ids, ARRAY<STRING>[]), {sql_lit(new_acc_ids)})) AS x WHERE x IS NOT NULL AND x != ''),
            top_dining_ids = ARRAY(SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(top_dining_ids, ARRAY<STRING>[]), {sql_lit(new_din_ids)})) AS x WHERE x IS NOT NULL AND x != ''),
            top_activity_ids = ARRAY(SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(top_activity_ids, ARRAY<STRING>[]), {sql_lit(new_act_ids)})) AS x WHERE x IS NOT NULL AND x != '')
        WHERE location_slug = {sql_lit(loc_slug)}
    """).result()

    if new_din_ids or new_act_ids:
        bq.query(f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.accommodations`
            SET nearby_dining_ids = ARRAY(SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(nearby_dining_ids, ARRAY<STRING>[]), {sql_lit(new_din_ids)})) AS x WHERE x IS NOT NULL AND x != ''),
                related_activity_ids = ARRAY(SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(related_activity_ids, ARRAY<STRING>[]), {sql_lit(new_act_ids)})) AS x WHERE x IS NOT NULL AND x != '')
            WHERE location_slug = {sql_lit(loc_slug)}
        """).result()

    # Link location_slug to matching credit_cards
    ecos = set()
    for a in new_accs:
        ecos.update(a["transfer_partners"])
    for rt in new_rts:
        ecos.update(rt["best_points_to_use"])
    loyalty_slugs = {a["loyalty_program_slug"] for a in new_accs}
    matched_cards = [
        c["bq_sync_id"] for c in cards
        if (c.get("points_ecosystem") or "").strip() in ecos or bool(loyalty_slugs & set(c.get("transfer_partners") or []))
    ]
    if matched_cards:
        bq.query(f"""
            UPDATE `{PROJECT_ID}.{DATASET_ID}.credit_cards`
            SET associated_destination_slugs = ARRAY(
              SELECT DISTINCT slug FROM UNNEST(ARRAY_CONCAT(IFNULL(associated_destination_slugs, ARRAY<STRING>[]), ARRAY<STRING>[{sql_lit(loc_slug)}])) AS slug
              WHERE slug IS NOT NULL AND slug != '' ORDER BY slug
            )
            WHERE bq_sync_id IN ({', '.join(sql_lit(cid) for cid in matched_cards)})
        """).result()

    return in_tok, out_tok, est_cost, added_total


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

    pts_lows = [int(a["points_cost_low"]) for a in accs if a.get("points_cost_low")]
    pts_highs = [int(a["points_cost_high"]) for a in accs if a.get("points_cost_high")]
    cash_lows = [int(a["cash_rate_low"]) for a in accs if a.get("cash_rate_low")]
    cash_highs = [int(a["cash_rate_high"]) for a in accs if a.get("cash_rate_high")]
    pts_min = min(pts_lows) if pts_lows else 0
    pts_max = max(pts_highs) if pts_highs else 0
    cash_min = min(cash_lows) if cash_lows else 0
    cash_max = max(cash_highs) if cash_highs else 0

    accolade_counts: Dict[str, int] = {}
    for x in dins:
        b = x.get("accolade_badge") or "Unbadged"
        accolade_counts[b] = accolade_counts.get(b, 0) + 1

    all_geo_items = accs + dins + acts
    gps_ok = sum(1 for item in all_geo_items if item.get("latitude") and item.get("longitude"))
    gps_pct = (gps_ok / len(all_geo_items) * 100.0) if all_geo_items else 0.0

    print(f"\n--- Bundle: {d['post_title']} ({d['bq_sync_id']} | slug={d['location_slug']}) ---", flush=True)
    print(f"  Geography         : {d['region']} > {d['country']} > {d['destination_name']} | types={d['destination_types']}", flush=True)
    print(f"  Coords & Gateways : ({d['latitude']:.4f}, {d['longitude']:.4f}) | airports={d['closest_airports']} | GPS coverage={gps_ok}/{len(all_geo_items)} ({gps_pct:.0f}%)", flush=True)
    print(f"  Accommodations ({len(accs)}): {[a['bq_sync_id'] for a in accs]}", flush=True)
    print(f"    Loyalty & Rates : {pts_min:,}-{pts_max:,} pts | ${cash_min:,}-${cash_max:,}/nt", flush=True)
    print(f"  Dining ({len(dins)})        : accolades={accolade_counts}", flush=True)
    print(f"    Dining IDs      : {[x['bq_sync_id'] for x in dins]}", flush=True)
    print(f"  Activities ({len(acts)})    : {[x['bq_sync_id'] for x in acts]}", flush=True)
    route_labels = [f"{r['route_id']} ({r['origin_airport_code']}->{r['destination_airport_code']})" for r in rts]
    print(f"  Flight Routes ({len(rts)}) : {route_labels}", flush=True)
    print(f"  Model & Tokens    : {model_id} | in={in_tok:,}, out={out_tok:,} | est. cost=${est_cost:.4f}", flush=True)
    return est_cost


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale fun-na.com destination graph v2 from BigQuery hygiene & priority views.")
    parser.add_argument("--priority-report", action="store_true", help="Print ranked priority table from v_destination_priority.")
    parser.add_argument("--discover", action="store_true", help="Legacy alias for --priority-report (unbuilt candidates).")
    parser.add_argument("--top", type=int, default=25, help="Number of candidates to display with --priority-report (default: 25).")
    parser.add_argument("--cities", type=str, default="", help="Comma-separated city names to process.")
    parser.add_argument("--auto-top", type=int, default=0, help="Automatically pick top N unbuilt cities from v_destination_priority.")
    parser.add_argument("--tier", type=int, choices=[1, 2], default=None, help="Override bundle tier (1=Flagship, 2=Core; defaults to auto-detect).")
    parser.add_argument("--enrich-existing", action="store_true", help="Deepen already-live destinations with new Michelin/Eater/Infatuation dining picks.")
    parser.add_argument("--dry-run", action="store_true", help="Synthesize and validate bundles without writing to BigQuery.")
    parser.add_argument("--model", type=str, default=None, help="Override Gemini model ID (defaults to newest Flash model).")
    args = parser.parse_args()

    bq = get_bigquery_client()

    if args.priority_report or args.discover:
        rows = fetch_priority_report(bq, top_n=args.top, only_unbuilt=bool(args.discover and not args.priority_report))
        print_priority_table(rows)
        if not args.cities and not args.auto_top:
            return

    target_cities: List[str] = []
    if args.cities:
        target_cities = [c.strip() for c in args.cities.split(",") if c.strip()]
    elif args.enrich_existing:
        under_depth = fetch_under_depth_destinations(bq)
        target_cities = [str(r.get("destination_name") or r["location_slug"]) for r in under_depth]
        print(f"Auto-selected {len(target_cities)} under-depth live destinations for enrichment: {target_cities}", flush=True)
    elif args.auto_top > 0:
        unbuilt = fetch_priority_report(bq, top_n=args.auto_top, only_unbuilt=True)
        target_cities = [str(r["city"]) for r in unbuilt]
        print(f"Auto-selected top {len(target_cities)} unbuilt priority cities: {target_cities}", flush=True)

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
            timeout=180_000,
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

    total_in, total_out, total_cost, total_entities = 0, 0, 0.0, 0
    processed = 0

    for idx, city in enumerate(target_cities, start=1):
        if args.enrich_existing:
            print(f"\n[{idx}/{len(target_cities)}] Enriching existing destination '{city}'...", flush=True)
            in_tok, out_tok, cost, added = enrich_existing_destination(
                bq, genai_client, model_candidates, bool(args.model), city, airlines, cards, args.dry_run
            )
            total_in += in_tok
            total_out += out_tok
            total_cost += cost
            total_entities += added
            processed += 1
            continue

        print(f"\n[{idx}/{len(target_cities)}] Fetching v2 hygiene grounding for '{city}'...", flush=True)
        grounding = fetch_city_grounding(bq, city, tier_override=args.tier)
        print(
            f"  Found Wikivoyage '{grounding['wv_page']['title']}' (Tier {grounding['tier']}) | "
            f"sleep={len(grounding['sleep_list'])}, clean_dining={len(grounding['eat_list'])}, "
            f"clean_activities={len(grounding['seedo_list'])}, points_guides={len(grounding['articles'])}.",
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
        entity_count = 1 + len(bundle["accommodations"]) + len(bundle["dining"]) + len(bundle["activities"]) + len(bundle["flight_routes"])
        total_entities += entity_count

        if args.dry_run:
            print(f"  [DRY RUN] Skipping BigQuery MERGE for '{city}'.", flush=True)
        else:
            print(f"  [LIVE] Merging '{city}' bundle ({entity_count} entities + credit_cards link) into BigQuery...", flush=True)
            merge_bundle_to_bigquery(bq, bundle, cards)
            print(f"  [LIVE] Merged '{city}' cleanly.", flush=True)
        processed += 1

    mode_str = "DRY RUN" if args.dry_run else "LIVE MERGE"
    print(
        f"\n=== {mode_str} COMPLETE: {processed} cities "
        f"({total_entities} entities) | tokens in={total_in:,}, out={total_out:,} | est. cost=${total_cost:.4f} ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
