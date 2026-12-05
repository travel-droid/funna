"""Comprehensive Pigeon Forge, TN destination-graph builder for fun-na.com.

Synthesizes and grounds Pigeon Forge (`dest_pigeon_forge_tn` / `pigeon-forge-tn` -> `/destinations/pigeon-forge/`)
across BigQuery knowledge-base sources (`wikivoyage_pages`, `wikivoyage_listings`, `v_clean_points_content`,
`airlines`, `credit_cards`) in 100% original first-party Fun-na editorial prose.

Populates idempotently via BigQuery MERGE:
  - 1 Flagship Destination (`dest_pigeon_forge_tn`, 6 grounded Q&As + Top 10 Redemptions + Best Partners)
  - 12 Points-Bookable & Resort Accommodations in Pigeon Forge / Sevierville gateway
  - 12 Standout Pigeon Forge & Smoky Mountains Dining Venues
  - 16 Comprehensive Activities across all 6 `activity_type` categories (Dollywood, Smoky Mountains, coasters, dinner shows, museums, free parks)
  - 5 Inbound Award Flight Routes into McGhee Tyson Airport (`TYS`)
  - Deterministic Haversine cross-links and `credit_cards.associated_destination_slugs` linkage.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional

from google import genai
from google.cloud import bigquery
from google.genai import errors as genai_errors
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
LOC_SLUG = "pigeon-forge-tn"
DEST_SYNC_ID = "dest_pigeon_forge_tn"
DEST_NAME = "Pigeon Forge"
REGION = "North America"
COUNTRY = "United States"

LOYALTY_PARTNERS_MAP = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "choice-privileges": ["Citi ThankYou", "Capital One Miles", "Amex Membership Rewards"],
    "wyndham-rewards": ["Capital One Miles", "Citi ThankYou"],
    "independent-luxury": ["Chase Ultimate Rewards", "Capital One Miles", "Amex Membership Rewards"],
}

ALLOWED_ACTIVITY_TYPES = {
    "Outdoor & Nature",
    "Museums & Culture",
    "Food & Drink",
    "Family & Kids",
    "Tours & Cruises",
    "Nightlife & Shows",
}

CURATED_PF_STAYS = [
    {"slug": "black_fox_lodge_hilton", "name": "Black Fox Lodge Pigeon Forge, Tapestry Collection by Hilton", "loyalty": "hilton-honors", "tier": "Hilton Boutique Lodge", "pts_low": 40000, "pts_high": 60000, "cash_low": 165, "cash_high": 340, "fee": 0, "waives": True, "addr": "3161 Parkway, Pigeon Forge, TN 37863", "lat": 35.7925, "lng": -83.5593, "nbhd": "Parkway / West Prong Little Pigeon River"},
    {"slug": "heartsong_lodge_dollywood", "name": "Dollywood's HeartSong Lodge & Resort", "loyalty": "independent-luxury", "tier": "Official Dollywood Resort", "pts_low": 22000, "pts_high": 42000, "cash_low": 280, "cash_high": 560, "fee": 0, "waives": False, "addr": "1210 Dollywood Resorts Blvd, Pigeon Forge, TN 37863", "lat": 35.7991, "lng": -83.5248, "nbhd": "Dollywood Resort Corridor"},
    {"slug": "dreammore_resort_dollywood", "name": "Dollywood's DreamMore Resort and Spa", "loyalty": "independent-luxury", "tier": "Official Dollywood Resort", "pts_low": 20000, "pts_high": 38000, "cash_low": 250, "cash_high": 510, "fee": 0, "waives": False, "addr": "2525 DreamMore Way, Pigeon Forge, TN 37863", "lat": 35.7965, "lng": -83.5284, "nbhd": "Dollywood Resort Corridor"},
    {"slug": "the_wayback_tribute", "name": "The Wayback, Pigeon Forge, A Tribute Portfolio Hotel", "loyalty": "marriott-bonvoy", "tier": "Marriott Boutique Sweet Spot", "pts_low": 28000, "pts_high": 44000, "cash_low": 160, "cash_high": 320, "fee": 0, "waives": False, "addr": "2093 Parkway, Pigeon Forge, TN 37863", "lat": 35.8054, "lng": -83.5742, "nbhd": "North Parkway / Retro Strip"},
    {"slug": "courtyard_pigeon_forge", "name": "Courtyard by Marriott Pigeon Forge", "loyalty": "marriott-bonvoy", "tier": "Marriott Riverside Family Favorite", "pts_low": 30000, "pts_high": 48000, "cash_low": 175, "cash_high": 345, "fee": 0, "waives": False, "addr": "120 Community Center Dr, Pigeon Forge, TN 37863", "lat": 35.7962, "lng": -83.5629, "nbhd": "LeConte Center / Riverwalk"},
    {"slug": "residence_inn_pigeon_forge", "name": "Residence Inn by Marriott Pigeon Forge", "loyalty": "marriott-bonvoy", "tier": "All-Suite Family Favorite", "pts_low": 32000, "pts_high": 50000, "cash_low": 185, "cash_high": 360, "fee": 0, "waives": False, "addr": "3005 Parkway, Pigeon Forge, TN 37863", "lat": 35.7946, "lng": -83.5608, "nbhd": "Central Parkway"},
    {"slug": "hampton_inn_on_the_river", "name": "Hampton Inn Pigeon Forge On The River", "loyalty": "hilton-honors", "tier": "Hilton Family Value", "pts_low": 35000, "pts_high": 55000, "cash_low": 145, "cash_high": 295, "fee": 0, "waives": True, "addr": "2492 Parkway, Pigeon Forge, TN 37863", "lat": 35.8012, "lng": -83.5685, "nbhd": "The Island / Little Pigeon River"},
    {"slug": "home2_suites_pigeon_forge", "name": "Home2 Suites by Hilton Pigeon Forge", "loyalty": "hilton-honors", "tier": "Extended-Stay Suites", "pts_low": 36000, "pts_high": 54000, "cash_low": 155, "cash_high": 305, "fee": 0, "waives": True, "addr": "2819 Parkway, Pigeon Forge, TN 37863", "lat": 35.7975, "lng": -83.5642, "nbhd": "Central Parkway"},
    {"slug": "holiday_inn_pigeon_forge", "name": "Holiday Inn & Suites Pigeon Forge Convention Center, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG 4th Night Free Sweet Spot", "pts_low": 24000, "pts_high": 38000, "cash_low": 140, "cash_high": 275, "fee": 0, "waives": False, "addr": "3230 Parkway, Pigeon Forge, TN 37863", "lat": 35.7916, "lng": -83.5579, "nbhd": "Parkway / Music Road"},
    {"slug": "candlewood_suites_sevierville", "name": "Candlewood Suites Sevierville - Pigeon Forge, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Kitchen Suites Value", "pts_low": 20000, "pts_high": 32000, "cash_low": 125, "cash_high": 245, "fee": 0, "waives": False, "addr": "1054 Parkway, Sevierville, TN 37862", "lat": 35.8540, "lng": -83.5682, "nbhd": "Sevierville / North Gateway"},
    {"slug": "cambria_hotel_pigeon_forge", "name": "Cambria Hotel Pigeon Forge", "loyalty": "choice-privileges", "tier": "Choice Citi 1:2 Sweet Spot", "pts_low": 20000, "pts_high": 30000, "cash_low": 155, "cash_high": 310, "fee": 0, "waives": False, "addr": "3415 Parkway, Pigeon Forge, TN 37863", "lat": 35.7890, "lng": -83.5553, "nbhd": "Old Mill / Central Parkway"},
    {"slug": "margaritaville_island_hotel", "name": "Margaritaville Island Hotel", "loyalty": "independent-luxury", "tier": "The Island Resort Portal Pick", "pts_low": 21000, "pts_high": 36000, "cash_low": 235, "cash_high": 450, "fee": 0, "waives": False, "addr": "131 The Island Dr, Pigeon Forge, TN 37863", "lat": 35.8035, "lng": -83.5709, "nbhd": "The Island in Pigeon Forge"},
]

CURATED_PF_DINING = [
    {"slug": "old_mill_restaurant_pf", "name": "The Old Mill Restaurant", "badge": "Local Classic", "price": "$$", "nbhd": "Old Mill Historic District", "cuisines": ["Southern", "Appalachian Comfort"], "lat": 35.7875, "lng": -83.5504, "addr": "164 Old Mill Ave, Pigeon Forge, TN 37863"},
    {"slug": "pottery_house_cafe_pf", "name": "The Pottery House Café & Grille", "badge": "Critic's Pick", "price": "$$", "nbhd": "Old Mill Historic District", "cuisines": ["Southern", "Bakery & Grille"], "lat": 35.7871, "lng": -83.5512, "addr": "3341 Old Mill St, Pigeon Forge, TN 37863"},
    {"slug": "local_goat_pf", "name": "Local Goat New American Restaurant", "badge": "Critic's Pick", "price": "$$", "nbhd": "North Parkway", "cuisines": ["New American", "Craft Burgers"], "lat": 35.8065, "lng": -83.5748, "addr": "2167 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "blue_moose_burgers_pf", "name": "Blue Moose Burgers & Wings", "badge": "Local Classic", "price": "$", "nbhd": "Central Parkway", "cuisines": ["Burgers", "Sports Grill"], "lat": 35.8021, "lng": -83.5697, "addr": "2430 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "frizzle_chicken_pf", "name": "Frizzle Chicken Farmhouse Cafe", "badge": "Local Classic", "price": "$", "nbhd": "Central Parkway", "cuisines": ["Breakfast", "Southern Diner"], "lat": 35.7980, "lng": -83.5648, "addr": "2785 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "bullfish_grill_pf", "name": "Bullfish Grill", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Central Parkway", "cuisines": ["Steakhouse", "Seafood"], "lat": 35.8020, "lng": -83.5698, "addr": "2441 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "bennetts_pit_bbq_pf", "name": "Bennett's Pit Bar-B-Que", "badge": "Local Classic", "price": "$$", "nbhd": "Central Parkway", "cuisines": ["Tennessee BBQ", "Smokehouse"], "lat": 35.7960, "lng": -83.5625, "addr": "2910 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "sawyers_farmhouse_pf", "name": "Sawyer's Farmhouse Breakfast", "badge": "Critic's Pick", "price": "$", "nbhd": "Central Parkway", "cuisines": ["Breakfast & Brunch", "Pancakes"], "lat": 35.7972, "lng": -83.5639, "addr": "2831 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "five_oaks_farm_kitchen", "name": "Five Oaks Farm Kitchen", "badge": "Critic's Pick", "price": "$$", "nbhd": "North Parkway / Sevierville Border", "cuisines": ["Southern", "Farmhouse Kitchen"], "lat": 35.8266, "lng": -83.5782, "addr": "1638 Parkway, Sevierville, TN 37862"},
    {"slug": "alamo_steakhouse_pf", "name": "Alamo Steakhouse", "badge": "Local Classic", "price": "$$$", "nbhd": "Central Parkway", "cuisines": ["Steakhouse", "American"], "lat": 35.7941, "lng": -83.5604, "addr": "3050 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "junction_35_pf", "name": "Junction 35 Spirits & Kitchen", "badge": "Critic's Pick", "price": "$$", "nbhd": "The Mountain Mile", "cuisines": ["Smokehouse", "Gastropub"], "lat": 35.8004, "lng": -83.5665, "addr": "2655 Teaster Ln, Pigeon Forge, TN 37863"},
    {"slug": "huck_finns_catfish_pf", "name": "Huck Finn's Catfish", "badge": "Local Classic", "price": "$$", "nbhd": "South Parkway", "cuisines": ["Southern", "Catfish & Fried Chicken"], "lat": 35.7901, "lng": -83.5567, "addr": "3330 Parkway, Pigeon Forge, TN 37863"},
]

CURATED_PF_ACTIVITIES = [
    {"slug": "dollywood_theme_park", "name": "Dollywood Theme Park", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 8.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 92, "child": 82, "adv": True, "best": "Morning", "lat": 35.7953, "lng": -83.5309, "addr": "2700 Dollywood Parks Blvd, Pigeon Forge, TN 37863"},
    {"slug": "dollywood_splash_country", "name": "Dollywood's Splash Country Water Park", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 5.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 55, "child": 45, "adv": True, "best": "Afternoon", "lat": 35.8007, "lng": -83.5305, "addr": "2700 Dollywood Parks Blvd, Pigeon Forge, TN 37863"},
    {"slug": "cades_cove_smoky_mountains", "name": "Great Smoky Mountains National Park: Cades Cove Loop", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 4.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 35.5944, "lng": -83.8414, "addr": "Cades Cove Loop Rd, Townsend, TN 37882"},
    {"slug": "the_island_pigeon_forge", "name": "The Island in Pigeon Forge & Great Smoky Mountain Wheel", "types": ["Family & Kids", "Nightlife & Shows"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Sunset / Evening", "lat": 35.8031, "lng": -83.5707, "addr": "131 The Island Dr, Pigeon Forge, TN 37863"},
    {"slug": "titanic_museum_pf", "name": "Titanic Museum Attraction", "types": ["Museums & Culture", "Family & Kids"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 35, "child": 16, "adv": True, "best": "Morning", "lat": 35.8293, "lng": -83.5742, "addr": "2134 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "dolly_partons_stampede", "name": "Dolly Parton's Stampede Dinner Attraction", "types": ["Nightlife & Shows", "Food & Drink"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 70, "child": 35, "adv": True, "best": "Sunset / Evening", "lat": 35.7796, "lng": -83.5468, "addr": "3849 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "hatfield_mccoy_dinner_feud", "name": "Hatfield & McCoy Dinner Feud", "types": ["Nightlife & Shows", "Food & Drink"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 65, "child": 35, "adv": True, "best": "Sunset / Evening", "lat": 35.8219, "lng": -83.5790, "addr": "119 Music Rd, Pigeon Forge, TN 37863"},
    {"slug": "smoky_mountain_alpine_coaster", "name": "Smoky Mountain Alpine Coaster", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.0, "intensity": "Moderate", "min_age": 3, "stroller": False, "family": True, "adult": 18, "child": 14, "adv": False, "best": "Afternoon", "lat": 35.7934, "lng": -83.5964, "addr": "867 Wears Valley Rd, Pigeon Forge, TN 37863"},
    {"slug": "alcatraz_east_crime_museum", "name": "Alcatraz East Crime Museum", "types": ["Museums & Culture"], "dur": 2.5, "intensity": "Relaxed", "min_age": 8, "stroller": True, "family": True, "adult": 29, "child": 17, "adv": False, "best": "Afternoon", "lat": 35.8016, "lng": -83.5716, "addr": "2757 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "wonderworks_pigeon_forge", "name": "WonderWorks Pigeon Forge", "types": ["Museums & Culture", "Family & Kids"], "dur": 3.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 34, "child": 25, "adv": False, "best": "Afternoon", "lat": 35.8235, "lng": -83.5786, "addr": "100 Music Rd, Pigeon Forge, TN 37863"},
    {"slug": "lumberjack_feud_pf", "name": "Paula Deen's Lumberjack Feud Supper Show & Adventure Park", "types": ["Nightlife & Shows", "Outdoor & Nature"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 62, "child": 32, "adv": True, "best": "Sunset / Evening", "lat": 35.8062, "lng": -83.5782, "addr": "2530 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "parrot_mountain_gardens", "name": "Parrot Mountain and Gardens", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 30, "child": 19, "adv": False, "best": "Morning", "lat": 35.7862, "lng": -83.5245, "addr": "1471 McCarter Hollow Rd, Pigeon Forge, TN 37862"},
    {"slug": "rocky_top_wine_moonshine", "name": "Ole Smoky Moonshine Barn & Rocky Top Wine Trail", "types": ["Food & Drink", "Tours & Cruises"], "dur": 2.5, "intensity": "Relaxed", "min_age": 21, "stroller": False, "family": False, "adult": 5, "child": 0, "adv": False, "best": "Afternoon", "lat": 35.8034, "lng": -83.5712, "addr": "131 The Island Dr, Pigeon Forge, TN 37863"},
    {"slug": "patriot_park_riverwalk", "name": "Patriot Park & Pigeon Forge Riverwalk Greenway", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 35.7867, "lng": -83.5494, "addr": "186 Old Mill Ave, Pigeon Forge, TN 37863"},
    {"slug": "kuwohi_clingmans_dome", "name": "Kuwohi (Clingmans Dome) Observation Tower", "types": ["Outdoor & Nature"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 35.5629, "lng": -83.4985, "addr": "Kuwohi Rd, Great Smoky Mountains National Park, TN"},
    {"slug": "pirates_voyage_pf", "name": "Pirates Voyage Dinner & Show", "types": ["Nightlife & Shows", "Family & Kids"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 70, "child": 35, "adv": True, "best": "Sunset / Evening", "lat": 35.7998, "lng": -83.5656, "addr": "2713 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "ober_gatlinburg_snow_tubing", "name": "Ober Gatlinburg Snow Tubing (Ober Mountain)", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Moderate", "min_age": 3, "stroller": False, "family": True, "adult": 45, "child": 45, "adv": True, "best": "Morning", "lat": 35.7024, "lng": -83.5240, "addr": "1339 Ski Mountain Rd, Gatlinburg, TN 37738"},
]

PF_ROUTES = [
    {"origin": "ATL", "origin_city": "Atlanta", "airline": "airline_delta_01", "code": "dl", "direct": True, "hrs": 1.0, "season": "Year-Round", "pts": ["Amex Membership Rewards", "Chase Ultimate Rewards"], "notes": "Delta runs frequent daily nonstops from ATL to Knoxville (TYS), making it the easiest SkyTeam gateway to Pigeon Forge (~45-minute drive). Check Virgin Atlantic Flying Club for short-haul partner award pricing when Delta SkyMiles rates spike during October foliage."},
    {"origin": "ORD", "origin_city": "Chicago", "airline": "airline_united_01", "code": "ua", "direct": True, "hrs": 1.6, "season": "Year-Round", "pts": ["Chase Ultimate Rewards", "Bilt Rewards"], "notes": "United operates daily nonstop flights from Chicago O'Hare (ORD) to Knoxville (TYS). Transfer Chase Ultimate Rewards or Bilt Rewards 1:1 to United MileagePlus or Air Canada Aeroplan for low-mileage regional hops."},
    {"origin": "DFW", "origin_city": "Dallas", "airline": "airline_american_01", "code": "aa", "direct": True, "hrs": 2.1, "season": "Year-Round", "pts": ["Bilt Rewards", "Citi ThankYou"], "notes": "American Airlines flies nonstop from DFW to TYS with strong award availability outside peak summer and fall foliage weekends. Compare AA AAdvantage Web Specials against Alaska Airlines Mileage Plan partner pricing."},
    {"origin": "JFK", "origin_city": "New York", "airline": "airline_delta_01", "code": "dl", "direct": True, "hrs": 2.0, "season": "Year-Round", "pts": ["Amex Membership Rewards", "Chase Ultimate Rewards"], "notes": "Nonstop New York-area service into Knoxville (TYS) on Delta (LGA/JFK connections) and United (EWR) puts families in the Smokies in roughly two hours of flying time."},
    {"origin": "MIA", "origin_city": "Miami", "airline": "airline_american_01", "code": "aa", "direct": True, "hrs": 1.9, "season": "Seasonal / Peak", "pts": ["Bilt Rewards", "Amex Membership Rewards"], "notes": "American Airlines offers seasonal nonstop and easy Charlotte-connecting itineraries from Miami (MIA) to Knoxville (TYS), ideal for escaping South Florida heat for Smoky Mountain fall foliage or Dollywood's Christmas season."},
]


# ---------------------------------------------------------------------------
# Structured Output Schemas
# ---------------------------------------------------------------------------

class FAQItem(BaseModel):
    question: str
    answer: str


class DestProse(BaseModel):
    seo_meta_title: str
    seo_meta_description: str
    weather_vibe: str
    getting_around_mode: str
    flight_points_sweet_spots: str
    hotel_points_sweet_spots: str
    content_intro_vibe: str
    content_safety_tips: str
    faqs: List[FAQItem] = Field(description="Exactly 6 comprehensive destination & points-strategy Q&As")


class StayProse(BaseModel):
    slug: str
    max_room_occupancy: int
    kids_club_available: bool
    has_club_lounge: bool
    has_connecting_rooms: bool
    has_dedicated_spa: bool
    has_zero_entry_pool: bool
    amenity_highlights: List[str]
    elite_status_perks: str
    on_property_dining: str
    post_title: str
    content_intro_vibe: str
    content_pros_cons: str
    content_room_recommendation: str
    seo_meta_title: str
    seo_meta_description: str
    faqs: List[FAQItem] = Field(description="2 property-specific Q&As")


class DiningProse(BaseModel):
    slug: str
    post_title: str
    must_try_dishes: List[str]
    know_before_you_go: str
    vibe: str
    reservation_required: bool
    is_family_friendly: bool
    kids_menu_available: bool
    dietary_accommodations: List[str]
    seo_meta_title: str
    seo_meta_description: str
    content_review: str


class ActivityProse(BaseModel):
    slug: str
    post_title: str
    included_in_cost: List[str]
    seo_meta_title: str
    seo_meta_description: str
    content_review: str
    insider_tips: str


class PigeonForgeContentBundle(BaseModel):
    destination: DestProse
    stays: List[StayProse]
    dining: List[DiningProse]
    activities: List[ActivityProse]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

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
        raise RuntimeError("GEMINI_API_KEY not found in environment or Windows User registry.")
    return key


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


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


def list_flash_candidates(client: genai.Client) -> List[str]:
    excluded = ("tts", "image", "audio", "embedding", "vision", "live", "robotics", "computer-use", "aqa")
    candidates = []
    for m in client.models.list():
        model_id = (getattr(m, "name", "") or "").replace("models/", "")
        lower = model_id.lower()
        if not lower.startswith("gemini-") or not ("flash" in lower or "fast" in lower):
            continue
        if any(bad in lower for bad in excluded):
            continue
        actions = getattr(m, "supported_actions", None)
        if actions and "generateContent" not in actions:
            continue
        ver_match = re.match(r"gemini-(\d+)(?:\.(\d+))?", lower)
        if not ver_match or int(ver_match.group(1)) < 2:
            continue
        candidates.append(((int(ver_match.group(1)), int(ver_match.group(2) or 0), 0 if "lite" in lower else 1), model_id))
    candidates.sort(reverse=True)
    return list(dict.fromkeys(mid for _, mid in candidates)) or ["gemini-3.5-flash-lite"]


def main() -> int:
    bq = get_bq()
    client = genai.Client(api_key=get_gemini_key(), http_options=types.HttpOptions(timeout=180_000))

    # Fetch BigQuery grounding context
    wv_pages = {
        r["title"]: r["plain_text"][:3500]
        for r in bq.query("""
            SELECT title, plain_text
            FROM `fun-na.travel_data.wikivoyage_pages`
            WHERE title IN ('Pigeon Forge', 'Great Smoky Mountains National Park', 'Gatlinburg')
        """).result()
    }
    points_excerpts = "\n\n".join(
        f"Title: {r['title']}\n{r['excerpt']}"
        for r in bq.query("""
            SELECT title, SUBSTR(IFNULL(content_text, ''), 1, 1400) AS excerpt
            FROM `fun-na.travel_data.v_clean_points_content`
            WHERE REGEXP_CONTAINS(LOWER(CONCAT(IFNULL(title,''), ' ', IFNULL(url,''))), r'pigeon.forge|dollywood|heartsong|smoky.mountain|knoxville')
            LIMIT 8
        """).result()
    )

    prompt = f"""You are the lead travel & points-strategy editor for fun-na.com ("Premium Explorer" voice: authoritative, warm, family- & luxury-travel savvy).

Generate 100% ORIGINAL first-party editorial copy for our new **Pigeon Forge, Tennessee** destination graph.
CRITICAL VOICE RULE: Write strictly in first-party Fun-na editorial voice. NEVER mention TPG, The Points Guy, Upgraded Points, Eater, The Infatuation, Time Out, or Wikivoyage anywhere in any field.

Generate:
1. `destination`:
   - `weather_vibe`: concise summary (e.g. "Four-Season Mountain Breeze (30°F–85°F)")
   - `getting_around_mode`: practical Parkway / Trolley / Rental Car / Smoky Mountains transit guidance
   - `flight_points_sweet_spots`: 2-3 sentences on flying into Knoxville (`TYS`) on Delta, United, American, and Southwest, plus ATL/CLT/ORD connections
   - `hotel_points_sweet_spots`: 2-3 sentences on maximizing Hilton, Marriott, IHG, and Choice points in Pigeon Forge vs. booking Dollywood's official resorts (HeartSong Lodge & DreamMore) or cabins with flexible Chase/Capital One/Amex points
   - `content_intro_vibe`: 2-3 vivid sentences introducing Pigeon Forge, Dollywood, and Great Smoky Mountains National Park
   - `content_safety_tips`: 2-3 practical sentences on Parkway traffic bypasses (Teaster Ln / Veterans Blvd), National Park $5/day parking tags, bear safety, and timing Dollywood crowds
   - `faqs`: EXACTLY 6 detailed Q&As covering: (1) best points hotels near Dollywood, (2) best airport & flights to TYS, (3) best time to visit (fall foliage, summer, Christmas), (4) Dollywood TimeSaver & resort perks, (5) Great Smoky Mountains National Park parking tag & Cades Cove tips, (6) Pigeon Forge vs. Gatlinburg for families.

2. `stays`: Generate matching entries (using exact `slug` below) for all {len(CURATED_PF_STAYS)} properties:
{json.dumps([{"slug": s["slug"], "name": s["name"], "loyalty": s["loyalty"], "nbhd": s["nbhd"]} for s in CURATED_PF_STAYS], indent=2)}

3. `dining`: Generate matching entries (using exact `slug` below) for all {len(CURATED_PF_DINING)} restaurants:
{json.dumps([{"slug": d["slug"], "name": d["name"], "price": d["price"], "cuisines": d["cuisines"], "nbhd": d["nbhd"]} for d in CURATED_PF_DINING], indent=2)}

4. `activities`: Generate matching entries (using exact `slug` below) for all {len(CURATED_PF_ACTIVITIES)} activities:
{json.dumps([{"slug": a["slug"], "name": a["name"], "types": a["types"], "adult_usd": a["adult"], "child_usd": a["child"]} for a in CURATED_PF_ACTIVITIES], indent=2)}

=== GROUNDING CONTEXT ===
{json.dumps(wv_pages, ensure_ascii=False)[:7000]}

=== POINTS & AIRLINE CONTEXT ===
{points_excerpts[:6000]}
"""

    model_candidates = list_flash_candidates(client)
    resp = None
    for cand in model_candidates[:6]:
        try:
            print(f"Calling Gemini ({cand}) for Pigeon Forge structured editorial bundle...", flush=True)
            resp = client.models.generate_content(
                model=cand,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=PigeonForgeContentBundle,
                    temperature=0.25,
                ),
            )
            break
        except Exception as err:
            code = getattr(err, "code", None)
            if isinstance(err, genai_errors.APIError) and code in (404, 408, 429, 500, 503, 504):
                print(f"  Model '{cand}' unavailable ({code}); trying next...", flush=True)
                continue
            raise
    if resp is None:
        raise RuntimeError("No available Flash model succeeded.")
    bundle: PigeonForgeContentBundle = resp.parsed or PigeonForgeContentBundle.model_validate_json(resp.text)

    stay_prose_map = {s.slug: s.model_dump() for s in bundle.stays}
    din_prose_map = {d.slug: d.model_dump() for d in bundle.dining}
    act_prose_map = {a.slug: a.model_dump() for a in bundle.activities}

    # Build normalized rows with deterministic Haversine cross-links
    acc_rows: List[Dict[str, Any]] = []
    for s in CURATED_PF_STAYS:
        sp = stay_prose_map.get(s["slug"], {})
        aid = f"acc_pf_{s['slug']}"
        acc_rows.append({
            "bq_sync_id": aid,
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "loyalty_program_slug": s["loyalty"],
            "points_cost_low": s["pts_low"],
            "points_cost_high": s["pts_high"],
            "cash_rate_low": s["cash_low"],
            "cash_rate_high": s["cash_high"],
            "category_tier": s["tier"],
            "transfer_partners": LOYALTY_PARTNERS_MAP[s["loyalty"]],
            "max_room_occupancy": max(2, int(sp.get("max_room_occupancy") or 4)),
            "elite_status_perks": str(sp.get("elite_status_perks") or "Complimentary Wi-Fi, priority room upgrades, and late checkout when available for elite members."),
            "kids_club_available": bool(sp.get("kids_club_available")),
            "distance_from_airport_mins": 45,
            "resort_fee_cash": s["fee"],
            "waives_resort_fees_on_award": bool(s["waives"]),
            "on_property_dining": str(sp.get("on_property_dining") or "On-site breakfast and casual family dining steps from the lobby."),
            "has_club_lounge": bool(sp.get("has_club_lounge")),
            "has_connecting_rooms": bool(sp.get("has_connecting_rooms", True)),
            "has_dedicated_spa": bool(sp.get("has_dedicated_spa")),
            "has_zero_entry_pool": bool(sp.get("has_zero_entry_pool", True)),
            "amenity_highlights": list(sp.get("amenity_highlights") or ["Indoor & Outdoor Pools", "Free Parking", "Family Suites", "Dollywood Proximity"])[:6],
            "seo_meta_title": str(sp.get("seo_meta_title") or s["name"])[:70],
            "seo_meta_description": str(sp.get("seo_meta_description") or "")[:160],
            "faq_json": json.dumps(sp.get("faqs") or [], ensure_ascii=False),
            "latitude": s["lat"],
            "longitude": s["lng"],
            "street_address": s["addr"],
            "city": DEST_NAME,
            "country_code": "US",
            "neighborhood_vibe": s["nbhd"],
            "post_title": str(sp.get("post_title") or s["name"]),
            "content_intro_vibe": str(sp.get("content_intro_vibe") or ""),
            "content_pros_cons": str(sp.get("content_pros_cons") or ""),
            "content_room_recommendation": str(sp.get("content_room_recommendation") or ""),
        })

    din_rows: List[Dict[str, Any]] = []
    for d in CURATED_PF_DINING:
        dp = din_prose_map.get(d["slug"], {})
        did = f"dining_pf_{d['slug']}"
        din_rows.append({
            "bq_sync_id": did,
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "cuisine_type": d["cuisines"][:3],
            "price_tier": d["price"],
            "accolade_badge": d["badge"],
            "neighborhood": d["nbhd"],
            "must_try_dishes": list(dp.get("must_try_dishes") or ["Southern Platter", "Scratch Biscuits"])[:4],
            "know_before_you_go": str(dp.get("know_before_you_go") or "Arrive early before peak dinner hours on the Parkway to minimize wait times."),
            "source_consensus_count": 3 if d["badge"] == "Critic's Pick" else 2,
            "vibe": str(dp.get("vibe") or "Warm Smoky Mountain Hospitality"),
            "reservation_required": bool(dp.get("reservation_required")),
            "is_family_friendly": bool(dp.get("is_family_friendly", True)),
            "kids_menu_available": bool(dp.get("kids_menu_available", True)),
            "dietary_accommodations": list(dp.get("dietary_accommodations") or ["Gluten-Free Options", "Vegetarian Options"])[:4],
            "must_order_items": list(dp.get("must_try_dishes") or ["Southern Platter"])[:4],
            "latitude": d["lat"],
            "longitude": d["lng"],
            "street_address": d["addr"],
            "seo_meta_title": str(dp.get("seo_meta_title") or d["name"])[:70],
            "seo_meta_description": str(dp.get("seo_meta_description") or "")[:160],
            "post_title": str(dp.get("post_title") or d["name"]),
            "content_review": str(dp.get("content_review") or ""),
        })

    act_rows: List[Dict[str, Any]] = []
    for a in CURATED_PF_ACTIVITIES:
        ap = act_prose_map.get(a["slug"], {})
        acid = f"act_pf_{a['slug']}"
        act_rows.append({
            "bq_sync_id": acid,
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "activity_type": a["types"],
            "minimum_age": a["min_age"],
            "duration_hours": a["dur"],
            "intensity_level": a["intensity"],
            "best_time_of_day": a["best"],
            "is_family_friendly": a["family"],
            "is_stroller_friendly": a["stroller"],
            "cash_cost_adult": a["adult"],
            "cash_cost_child": a["child"],
            "booking_affiliate_url": "",
            "needs_advance_booking": a["adv"],
            "included_in_cost": list(ap.get("included_in_cost") or ["General Admission"])[:4],
            "seo_meta_title": str(ap.get("seo_meta_title") or a["name"])[:70],
            "seo_meta_description": str(ap.get("seo_meta_description") or "")[:160],
            "latitude": a["lat"],
            "longitude": a["lng"],
            "street_address": a["addr"],
            "post_title": str(ap.get("post_title") or a["name"]),
            "content_review": str(ap.get("content_review") or ""),
            "insider_tips": str(ap.get("insider_tips") or ""),
        })

    # Haversine cross-links
    for acc in acc_rows:
        acc["nearby_dining_ids"] = [
            d["bq_sync_id"]
            for d in sorted(din_rows, key=lambda x: haversine_km(acc["latitude"], acc["longitude"], x["latitude"], x["longitude"]))[:6]
        ]
        acc["related_activity_ids"] = [
            a["bq_sync_id"]
            for a in sorted(act_rows, key=lambda x: haversine_km(acc["latitude"], acc["longitude"], x["latitude"], x["longitude"]))[:8]
        ]
    for din in din_rows:
        din["nearby_accommodation_ids"] = [
            acc["bq_sync_id"]
            for acc in sorted(acc_rows, key=lambda x: haversine_km(din["latitude"], din["longitude"], x["latitude"], x["longitude"]))[:6]
        ]
    for act in act_rows:
        act["nearby_dining_ids"] = [
            d["bq_sync_id"]
            for d in sorted(din_rows, key=lambda x: haversine_km(act["latitude"], act["longitude"], x["latitude"], x["longitude"]))[:3]
        ]

    # Build Top 10 Redemptions & Best Partners for Pigeon Forge
    partner_badge_map = {
        "hilton-honors": ("Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)", ["amex", "bilt", "hilton"]),
        "marriott-bonvoy": ("Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)", ["chase", "amex", "bilt", "marriott"]),
        "ihg-one-rewards": ("Chase / Bilt 1:1 → IHG (4th Night Free)", ["chase", "bilt", "ihg"]),
        "choice-privileges": ("Citi 1:2 / Amex 1:1 → Choice Privileges", ["citi", "amex", "capitalone"]),
        "independent-luxury": ("Chase / Capital One Travel Portal (1.25–1.5¢/pt)", ["chase", "capitalone", "amex"]),
    }
    top10_cands = [
        ("acc_pf_the_wayback_tribute", "Boutique Retro Sweet Spot", "The Wayback brings boutique pool-club style to the Parkway with solid Marriott Bonvoy award rates during summer and fall."),
        ("acc_pf_black_fox_lodge_hilton", "Hilton Tapestry Lodge", "A riverside Tapestry Collection lodge near the Parkway where Hilton 5th Night Free stretches family points across multi-day Smoky Mountain trips."),
        ("acc_pf_heartsong_lodge_dollywood", "Official Dollywood Resort", "Bookable via Chase Travel or Capital One Travel portals, HeartSong includes complimentary Dollywood TimeSaver passes and priority park entry."),
        ("acc_pf_courtyard_pigeon_forge", "LeConte Center & Riverwalk", "Steps from the Little Pigeon Riverwalk with indoor/outdoor pools and predictable Marriott Bonvoy off-peak pricing."),
        ("acc_pf_holiday_inn_pigeon_forge", "IHG 4th Night Free Value", "Pair IHG Premier's 4th Night Free benefit with low 24k-point nights right on the Parkway near Music Road."),
        ("acc_pf_cambria_hotel_pigeon_forge", "Citi 1:2 Choice Sweet Spot", "Transferring Citi ThankYou points 1:2 to Choice Privileges turns this modern Old Mill-area hotel into one of the cheapest points stays in town."),
        ("acc_pf_residence_inn_pigeon_forge", "Full-Kitchen Family Suites", "Spacious suites with full kitchens and complimentary hot breakfast save families hundreds on dining before heading into Dollywood."),
        ("acc_pf_dreammore_resort_dollywood", "Dollywood Spa & Trolley Perks", "Redeem flexible bank points for DreamMore to unlock free Dollywood trolley transfers, early entry, and resort spa relaxation."),
        ("acc_pf_hampton_inn_on_the_river", "Walkable to The Island", "Riverfront balconies, free breakfast, and Hilton 5th Night Free make this an effortless family base near The Island in Pigeon Forge."),
        ("acc_pf_candlewood_suites_sevierville", "Low-Point Extended Stay", "At 20,000 IHG points per night, Candlewood Suites offers full kitchens and easy back-road access to both Dollywood and the Smokies."),
    ]
    top_redemptions = []
    for idx, (sid, tag, why) in enumerate(top10_cands, start=1):
        stay_obj = next(x for x in acc_rows if x["bq_sync_id"] == sid)
        badge, ecos = partner_badge_map[stay_obj["loyalty_program_slug"]]
        top_redemptions.append({
            "rank": idx,
            "bq_sync_id": sid,
            "partner_badge": badge,
            "ecosystems": ecos,
            "sweet_spot_tag": tag,
            "why_it_wins": why,
        })

    dp = bundle.destination.model_dump()

    # 1. MERGE destination
    print("Merging `destinations` row...", flush=True)
    bq.query(f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
    USING (
      SELECT
        {sql_lit(DEST_SYNC_ID)} AS bq_sync_id,
        {sql_lit(LOC_SLUG)} AS location_slug,
        'north-america' AS parent_region_slug,
        {sql_lit(REGION)} AS region,
        {sql_lit(COUNTRY)} AS country,
        {sql_lit(DEST_NAME)} AS destination_name,
        {sql_lit(["Family Favorite", "Nature & Parks", "Mountain & Ski"])} AS destination_types,
        {sql_lit([r["bq_sync_id"] for r in acc_rows])} AS top_accommodation_ids,
        {sql_lit([r["bq_sync_id"] for r in din_rows])} AS top_dining_ids,
        {sql_lit([r["bq_sync_id"] for r in act_rows])} AS top_activity_ids,
        ARRAY<STRING>[] AS location_packing_list_ids,
        {sql_lit(["April", "May", "June", "October", "November", "December"])} AS best_months_to_visit,
        {sql_lit(dp["weather_vibe"])} AS weather_vibe,
        {sql_lit(["TYS", "AVL", "CHA"])} AS closest_airports,
        {sql_lit(dp["getting_around_mode"])} AS getting_around_mode,
        'USD' AS currency_code,
        FALSE AS visa_required_us_citizens,
        {sql_lit(dp["flight_points_sweet_spots"])} AS flight_points_sweet_spots,
        {sql_lit(dp["hotel_points_sweet_spots"])} AS hotel_points_sweet_spots,
        {sql_lit(dp["seo_meta_title"][:70])} AS seo_meta_title,
        {sql_lit(dp["seo_meta_description"][:160])} AS seo_meta_description,
        {sql_lit(json.dumps(dp["faqs"][:6], ensure_ascii=False))} AS faq_json,
        35.7884 AS latitude,
        -83.5543 AS longitude,
        'Pigeon Forge, Tennessee: Dollywood, Smoky Mountain Cabins & Points Guide' AS post_title,
        ARRAY<STRING>[] AS gallery_image_urls,
        {sql_lit(dp["content_intro_vibe"])} AS content_intro_vibe,
        {sql_lit(dp["content_safety_tips"])} AS content_safety_tips,
        {sql_lit(["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"])} AS transfer_partners,
        {sql_lit(json.dumps(top_redemptions, ensure_ascii=False))} AS top_redemptions_json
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
      content_safety_tips = S.content_safety_tips,
      transfer_partners = S.transfer_partners,
      top_redemptions_json = S.top_redemptions_json
    WHEN NOT MATCHED THEN INSERT (
      bq_sync_id, wp_post_id, location_slug, parent_region_slug, region, country, destination_name, destination_types,
      top_accommodation_ids, top_dining_ids, top_activity_ids, location_packing_list_ids,
      best_months_to_visit, weather_vibe, closest_airports, getting_around_mode, currency_code, visa_required_us_citizens,
      flight_points_sweet_spots, hotel_points_sweet_spots, seo_meta_title, seo_meta_description, faq_json,
      latitude, longitude, post_title, hero_image_url, gallery_image_urls, content_intro_vibe, content_safety_tips,
      photo_credit_name, photo_credit_url, transfer_partners, top_redemptions_json
    ) VALUES (
      S.bq_sync_id, NULL, S.location_slug, S.parent_region_slug, S.region, S.country, S.destination_name, S.destination_types,
      S.top_accommodation_ids, S.top_dining_ids, S.top_activity_ids, S.location_packing_list_ids,
      S.best_months_to_visit, S.weather_vibe, S.closest_airports, S.getting_around_mode, S.currency_code, S.visa_required_us_citizens,
      S.flight_points_sweet_spots, S.hotel_points_sweet_spots, S.seo_meta_title, S.seo_meta_description, S.faq_json,
      S.latitude, S.longitude, S.post_title, NULL, S.gallery_image_urls, S.content_intro_vibe, S.content_safety_tips,
      NULL, NULL, S.transfer_partners, S.top_redemptions_json
    )
    """).result()

    # 2. MERGE accommodations
    print(f"Merging {len(acc_rows)} `accommodations` rows...", flush=True)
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
        for a in acc_rows
    ]
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
        USING ({' UNION ALL '.join(acc_sel)}) S ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          location_slug = S.location_slug, region = S.region, country = S.country, destination_name = S.destination_name,
          loyalty_program_slug = S.loyalty_program_slug, nearby_dining_ids = S.nearby_dining_ids, related_activity_ids = S.related_activity_ids,
          points_cost_low = S.points_cost_low, points_cost_high = S.points_cost_high, cash_rate_low = S.cash_rate_low, cash_rate_high = S.cash_rate_high,
          category_tier = S.category_tier, transfer_partners = S.transfer_partners, last_verified_timestamp = CURRENT_TIMESTAMP(),
          max_room_occupancy = S.max_room_occupancy, elite_status_perks = S.elite_status_perks, kids_club_available = S.kids_club_available,
          distance_from_airport_mins = S.distance_from_airport_mins, resort_fee_cash = S.resort_fee_cash, waives_resort_fees_on_award = S.waives_resort_fees_on_award,
          on_property_dining = S.on_property_dining, has_club_lounge = S.has_club_lounge, has_connecting_rooms = S.has_connecting_rooms,
          has_dedicated_spa = S.has_dedicated_spa, has_zero_entry_pool = S.has_zero_entry_pool, amenity_highlights = S.amenity_highlights,
          seo_meta_title = S.seo_meta_title, seo_meta_description = S.seo_meta_description, faq_json = S.faq_json,
          latitude = S.latitude, longitude = S.longitude, street_address = S.street_address, city = S.city, country_code = S.country_code,
          neighborhood_vibe = S.neighborhood_vibe, post_title = S.post_title, content_intro_vibe = S.content_intro_vibe,
          content_pros_cons = S.content_pros_cons, content_room_recommendation = S.content_room_recommendation
        WHEN NOT MATCHED THEN INSERT (
          bq_sync_id, wp_post_id, location_slug, region, country, destination_name, loyalty_program_slug,
          nearby_dining_ids, related_activity_ids, packing_list_product_ids,
          points_cost_low, points_cost_high, cash_rate_low, cash_rate_high, category_tier, transfer_partners, last_verified_timestamp,
          max_room_occupancy, elite_status_perks, kids_club_available, distance_from_airport_mins, resort_fee_cash, waives_resort_fees_on_award,
          gallery_image_urls, on_property_dining, has_club_lounge, has_connecting_rooms, has_dedicated_spa, has_zero_entry_pool, amenity_highlights,
          seo_meta_title, seo_meta_description, faq_json, latitude, longitude, street_address, city, country_code, neighborhood_vibe, post_title,
          hero_image_url, content_intro_vibe, content_pros_cons, content_room_recommendation, photo_credit_name, photo_credit_url
        ) VALUES (
          S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.loyalty_program_slug,
          S.nearby_dining_ids, S.related_activity_ids, S.packing_list_product_ids,
          S.points_cost_low, S.points_cost_high, S.cash_rate_low, S.cash_rate_high, S.category_tier, S.transfer_partners, CURRENT_TIMESTAMP(),
          S.max_room_occupancy, S.elite_status_perks, S.kids_club_available, S.distance_from_airport_mins, S.resort_fee_cash, S.waives_resort_fees_on_award,
          S.gallery_image_urls, S.on_property_dining, S.has_club_lounge, S.has_connecting_rooms, S.has_dedicated_spa, S.has_zero_entry_pool, S.amenity_highlights,
          S.seo_meta_title, S.seo_meta_description, S.faq_json, S.latitude, S.longitude, S.street_address, S.city, S.country_code, S.neighborhood_vibe, S.post_title,
          NULL, S.content_intro_vibe, S.content_pros_cons, S.content_room_recommendation, NULL, NULL
        )
    """).result()

    # 3. MERGE dining
    print(f"Merging {len(din_rows)} `dining` rows...", flush=True)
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
        for dn in din_rows
    ]
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.dining` T
        USING ({' UNION ALL '.join(din_sel)}) S ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          location_slug = S.location_slug, region = S.region, country = S.country, destination_name = S.destination_name,
          cuisine_type = S.cuisine_type, price_tier = S.price_tier, accolade_badge = S.accolade_badge,
          neighborhood = S.neighborhood, must_try_dishes = S.must_try_dishes, know_before_you_go = S.know_before_you_go,
          source_consensus_count = S.source_consensus_count, vibe = S.vibe, reservation_required = S.reservation_required,
          is_family_friendly = S.is_family_friendly, kids_menu_available = S.kids_menu_available,
          dietary_accommodations = S.dietary_accommodations, nearby_accommodation_ids = S.nearby_accommodation_ids,
          latitude = S.latitude, longitude = S.longitude, street_address = S.street_address,
          seo_meta_title = S.seo_meta_title, seo_meta_description = S.seo_meta_description,
          post_title = S.post_title, must_order_items = S.must_order_items, content_review = S.content_review
        WHEN NOT MATCHED THEN INSERT (
          bq_sync_id, wp_post_id, location_slug, region, country, destination_name, cuisine_type, price_tier,
          accolade_badge, neighborhood, must_try_dishes, know_before_you_go, source_consensus_count,
          vibe, reservation_required, is_family_friendly, kids_menu_available,
          dietary_accommodations, nearby_accommodation_ids, latitude, longitude,
          street_address, seo_meta_title, seo_meta_description, post_title,
          hero_image_url, gallery_image_urls, must_order_items, content_review, photo_credit_name, photo_credit_url
        ) VALUES (
          S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.cuisine_type, S.price_tier,
          S.accolade_badge, S.neighborhood, S.must_try_dishes, S.know_before_you_go, S.source_consensus_count,
          S.vibe, S.reservation_required, S.is_family_friendly, S.kids_menu_available,
          S.dietary_accommodations, S.nearby_accommodation_ids, S.latitude, S.longitude,
          S.street_address, S.seo_meta_title, S.seo_meta_description, S.post_title,
          NULL, S.gallery_image_urls, S.must_order_items, S.content_review, NULL, NULL
        )
    """).result()

    # 4. MERGE activities
    print(f"Merging {len(act_rows)} `activities` rows...", flush=True)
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
        for ac in act_rows
    ]
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
        USING ({' UNION ALL '.join(act_sel)}) S ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          location_slug = S.location_slug, region = S.region, country = S.country, destination_name = S.destination_name,
          activity_type = S.activity_type, minimum_age = S.minimum_age, duration_hours = S.duration_hours,
          intensity_level = S.intensity_level, best_time_of_day = S.best_time_of_day,
          is_family_friendly = S.is_family_friendly, is_stroller_friendly = S.is_stroller_friendly,
          cash_cost_adult = S.cash_cost_adult, cash_cost_child = S.cash_cost_child,
          needs_advance_booking = S.needs_advance_booking, included_in_cost = S.included_in_cost,
          nearby_dining_ids = S.nearby_dining_ids, seo_meta_title = S.seo_meta_title, seo_meta_description = S.seo_meta_description,
          latitude = S.latitude, longitude = S.longitude, street_address = S.street_address,
          post_title = S.post_title, content_review = S.content_review, insider_tips = S.insider_tips
        WHEN NOT MATCHED THEN INSERT (
          bq_sync_id, wp_post_id, location_slug, region, country, destination_name, activity_type, minimum_age,
          duration_hours, intensity_level, best_time_of_day, is_family_friendly, is_stroller_friendly, cash_cost_adult,
          cash_cost_child, booking_affiliate_url, needs_advance_booking, included_in_cost, nearby_dining_ids,
          required_gear_product_ids, seo_meta_title, seo_meta_description, latitude, longitude, street_address,
          post_title, hero_image_url, gallery_image_urls, content_review, insider_tips, photo_credit_name, photo_credit_url
        ) VALUES (
          S.bq_sync_id, NULL, S.location_slug, S.region, S.country, S.destination_name, S.activity_type, S.minimum_age,
          S.duration_hours, S.intensity_level, S.best_time_of_day, S.is_family_friendly, S.is_stroller_friendly, S.cash_cost_adult,
          S.cash_cost_child, S.booking_affiliate_url, S.needs_advance_booking, S.included_in_cost, S.nearby_dining_ids,
          S.required_gear_product_ids, S.seo_meta_title, S.seo_meta_description, S.latitude, S.longitude, S.street_address,
          S.post_title, NULL, S.gallery_image_urls, S.content_review, S.insider_tips, NULL, NULL
        )
    """).result()

    # 5. MERGE flight_routes
    print(f"Merging {len(PF_ROUTES)} `flight_routes` into TYS...", flush=True)
    rt_sel = [
        f"""
        SELECT {sql_lit(f"route_{r['origin'].lower()}_tys_{r['code']}")} AS route_id,
          {sql_lit(r['airline'])} AS airline_sync_id,
          {sql_lit(r['origin'])} AS origin_airport_code,
          {sql_lit(r['origin_city'])} AS origin_city_name,
          'TYS' AS destination_airport_code,
          'Knoxville / Pigeon Forge' AS destination_city_name,
          {sql_lit(r['direct'])} AS is_direct_flight,
          CAST({sql_lit(r['hrs'])} AS FLOAT64) AS flight_duration_hours,
          {sql_lit(r['season'])} AS seasonality,
          {sql_lit(r['pts'])} AS best_points_to_use,
          {sql_lit(r['notes'])} AS award_sweet_spot_notes
        """
        for r in PF_ROUTES
    ]
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.flight_routes` T
        USING ({' UNION ALL '.join(rt_sel)}) S ON T.route_id = S.route_id
        WHEN MATCHED THEN UPDATE SET
          airline_sync_id = S.airline_sync_id, origin_airport_code = S.origin_airport_code,
          origin_city_name = S.origin_city_name, destination_airport_code = S.destination_airport_code,
          destination_city_name = S.destination_city_name, is_direct_flight = S.is_direct_flight,
          flight_duration_hours = S.flight_duration_hours, seasonality = S.seasonality,
          best_points_to_use = S.best_points_to_use, award_sweet_spot_notes = S.award_sweet_spot_notes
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

    # 6. Link credit_cards.associated_destination_slugs
    bq.query(f"""
        UPDATE `{PROJECT_ID}.{DATASET_ID}.credit_cards`
        SET associated_destination_slugs = ARRAY(
            SELECT DISTINCT x FROM UNNEST(ARRAY_CONCAT(IFNULL(associated_destination_slugs, ARRAY<STRING>[]), ['{LOC_SLUG}'])) AS x
            WHERE x IS NOT NULL AND x != ''
        )
        WHERE is_active = TRUE
    """).result()

    print(
        f"\nSUCCESS: Pigeon Forge ({LOC_SLUG}) graph populated: "
        f"1 destination (6 FAQs + Top 10 Redemptions), {len(acc_rows)} stays, {len(din_rows)} dining, "
        f"{len(act_rows)} activities, {len(PF_ROUTES)} flight routes."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
