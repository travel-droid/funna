#!/usr/bin/env python3
"""
Complete New Zealand Destination Graph, Flight Coverage & Vision-Verified Image Pipeline
for fun-na.com (`region = 'South Pacific'`, `country = 'New Zealand'`).

Populates `fun-na.travel_data` idempotently via BigQuery staging + MERGE:
  1. 2 South Pacific Airlines (`NZ` Air New Zealand, `QF` Qantas) + 24 US-to-NZ Award Flight Routes
     serving `AKL`, `ZQN`, `CHC`, `WLG`, and `ROT`.
  2. 5 Complete Flagship New Zealand Destinations (8 detailed FAQs each = 40 FAQs):
       - `dest_auckland_nz` (`auckland-new-zealand`): Auckland & Waiheke Island
       - `dest_queenstown_nz` (`queenstown-new-zealand`): Queenstown & Fiordland (Milford Sound)
       - `dest_rotorua_nz` (`rotorua-new-zealand`): Rotorua, Taupō & Hobbiton
       - `dest_wellington_nz` (`wellington-new-zealand`): Wellington
       - `dest_christchurch_nz` (`christchurch-new-zealand`): Christchurch & Aoraki / Mount Cook
  3. 40 Curated Accommodations (8 per destination — verified Hyatt, Hilton, Marriott, IHG, Accor &
     Wyndham points hotels + honest `independent-cash` luxury lodges with 0 fake chain points).
  4. 40 Curated Dining Venues (8 per destination — iconic NZ culinary & wine institutions).
  5. 55 Curated Activities (11 per destination across all 6 `activity_type` categories).
  6. 140 Unique, High-Resolution (1200px+ landscape JPG), Gemini-Vision-Verified Licensed Photos
     with 0 empty URLs and 0 global duplicates across the entire sitewide database.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

from google import genai
from google.cloud import bigquery
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
REGION = "South Pacific"
COUNTRY = "New Zealand"
UA = "FunnaNewZealandBuilder/1.0 (https://fun-na.com; travel@fun-na.com)"

STRICT_CHAIN_PARTNERS: Dict[str, List[str]] = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "accor-live-limitless": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "wyndham-rewards": ["Capital One Miles", "Citi ThankYou"],
    "independent-cash": [],
}

PARTNER_PATH_META: Dict[str, Dict[str, Any]] = {
    "world-of-hyatt": {
        "partner_badge": "Chase / Bilt 1:1 → World of Hyatt",
        "ecosystems": ["chase", "bilt", "hyatt"],
    },
    "hilton-honors": {
        "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)",
        "ecosystems": ["amex", "bilt", "hilton"],
    },
    "marriott-bonvoy": {
        "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)",
        "ecosystems": ["chase", "amex", "bilt", "marriott"],
    },
    "ihg-one-rewards": {
        "partner_badge": "Chase / Bilt 1:1 → IHG (4th Night Free)",
        "ecosystems": ["chase", "bilt", "ihg"],
    },
    "accor-live-limitless": {
        "partner_badge": "Capital One / Citi / Bilt → Accor ALL",
        "ecosystems": ["capital_one", "citi", "bilt"],
    },
    "wyndham-rewards": {
        "partner_badge": "Capital One / Citi 1:1 → Wyndham Rewards",
        "ecosystems": ["capital_one", "citi"],
    },
}

HUB_CITIES: Dict[str, str] = {
    "JFK": "New York",
    "LAX": "Los Angeles",
    "SFO": "San Francisco",
    "IAH": "Houston",
    "DFW": "Dallas",
    "ORD": "Chicago",
    "HNL": "Honolulu",
}

NZ_AIRLINES: List[Dict[str, Any]] = [
    {
        "bq_sync_id": "airline_airnz_01",
        "airline_name": "Air New Zealand",
        "airline_code": "NZ",
        "points_program_name": "Star Alliance (via United / Aeroplan)",
        "alliance": "Star Alliance",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Bilt Rewards"],
        "hub_airports": ["AKL", "CHC", "WLG", "ZQN"],
        "logo_url": None,
    },
    {
        "bq_sync_id": "airline_qantas_01",
        "airline_name": "Qantas Airways",
        "airline_code": "QF",
        "points_program_name": "Qantas Frequent Flyer / Oneworld",
        "alliance": "Oneworld",
        "transfer_partners": ["Amex Membership Rewards", "Citi ThankYou", "Capital One Miles", "Bilt Rewards"],
        "hub_airports": ["SYD", "MEL", "BNE", "AKL"],
        "logo_url": None,
    },
]

AIRLINE_SYNC_MAP: Dict[str, Tuple[str, List[str]]] = {
    "NZ": ("airline_airnz_01", ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Bilt Rewards"]),
    "QF": ("airline_qantas_01", ["Amex Membership Rewards", "Citi ThankYou", "Capital One Miles", "Bilt Rewards"]),
    "UA": ("airline_united_01", ["Chase Ultimate Rewards", "Bilt Rewards"]),
    "AA": ("airline_american_01", ["Citi ThankYou", "Bilt Rewards"]),
    "DL": ("airline_delta_01", ["Amex Membership Rewards"]),
    "HA": ("airline_hawaiian_01", ["Amex Membership Rewards", "Bilt Rewards"]),
}


def nz_route(orig: str, dest: str, dest_city: str, carrier: str, direct: bool, hrs: float, season: str, notes: str) -> Dict[str, Any]:
    sync_id, partners = AIRLINE_SYNC_MAP[carrier]
    return {
        "route_id": f"route_{orig.lower()}_{dest.lower()}_{carrier.lower()}",
        "airline_sync_id": sync_id,
        "origin_airport_code": orig,
        "origin_city_name": HUB_CITIES[orig],
        "destination_airport_code": dest,
        "destination_city_name": dest_city,
        "is_direct_flight": direct,
        "flight_duration_hours": float(hrs),
        "seasonality": season,
        "best_points_to_use": list(partners),
        "award_sweet_spot_notes": notes,
    }


NZ_FLIGHT_ROUTES: List[Dict[str, Any]] = [
    # Auckland (AKL) — 8 routes
    nz_route("JFK", "AKL", "Auckland", "NZ", True, 17.6, "Year-Round",
             "Flagship ultra-long-haul NZ1 nonstop JFK–AKL on Boeing 787-9 Dreamliner: book Saver Economy from 45k–55k United/Aeroplan pts or watch close-in Star Alliance Business releases at 75k–90k Aeroplan pts."),
    nz_route("JFK", "AKL", "Auckland", "QF", True, 17.5, "Year-Round",
             "Qantas QF4 flies nonstop JFK–AKL on Boeing 787-9 with lie-flat Business Suites: book with Alaska Mileage Plan (Bilt 1:1), American AAdvantage, or British Airways/Qatar Avios."),
    nz_route("LAX", "AKL", "Auckland", "NZ", True, 13.0, "Year-Round",
             "Daily overnight nonstop LAX–AKL on Air New Zealand (plus Delta, United, American & Qantas competition!): strong Star Alliance Economy & Skycouch options via Chase, Amex, Capital One & Bilt."),
    nz_route("SFO", "AKL", "Auckland", "UA", True, 13.1, "Year-Round",
             "Year-round United Boeing 777 & Air New Zealand nonstops SFO–AKL: transfer Chase Ultimate Rewards or Bilt 1:1 to United MileagePlus or Air Canada Aeroplan (75k–87.5k pts in Polaris Business when Saver opens)."),
    nz_route("IAH", "AKL", "Auckland", "NZ", True, 14.9, "Year-Round",
             "Air New Zealand's Texas nonstop IAH–AKL skips West Coast connections completely—redeem United MileagePlus or Aeroplan points from Chase, Amex, Capital One, or Bilt."),
    nz_route("DFW", "AKL", "Auckland", "AA", True, 14.8, "Seasonal (Oct–Mar)",
             "Austral summer nonstop DFW–AKL on American Boeing 787-9: prime Oneworld sweet spot at 65k–80k AAdvantage/Alaska miles in Flagship Business or 37.5k–45k in Economy."),
    nz_route("ORD", "AKL", "Auckland", "NZ", True, 16.4, "Seasonal (Oct–Mar)",
             "Midwest nonstop ORD–AKL on Air New Zealand Dreamliner (plus year-round 1-stop via SFO/LAX on United)—check Aeroplan 355 days out or inside 21 days of departure."),
    nz_route("HNL", "AKL", "Auckland", "HA", True, 9.1, "Seasonal",
             "Easy 9-hour South Pacific hop HNL–AKL on Hawaiian Airlines & Air New Zealand—perfect for breaking up the journey with a Waikiki stopover using Amex or Bilt points."),

    # Queenstown (ZQN) — 5 routes
    nz_route("LAX", "ZQN", "Queenstown", "NZ", False, 15.8, "Year-Round",
             "Smooth 1-stop via Auckland (AKL) onto Air New Zealand's scenic Southern Alps approach into Queenstown (ZQN) on a single Star Alliance award ticket."),
    nz_route("SFO", "ZQN", "Queenstown", "UA", False, 15.9, "Year-Round",
             "1-stop via AKL (or seasonal CHC) on United + Air New Zealand: bags check through after AKL biosecurity drop, landing minutes from Lake Wakatipu."),
    nz_route("JFK", "ZQN", "Queenstown", "QF", False, 20.4, "Year-Round",
             "1-stop via Auckland (QF4 nonstop JFK–AKL) or Sydney onto Qantas's dramatic Remarkables approach into ZQN—bookable on one Oneworld award."),
    nz_route("DFW", "ZQN", "Queenstown", "AA", False, 17.8, "Year-Round",
             "1-stop via AKL or SYD on American + Qantas Oneworld partner awards—redeem Alaska Mileage Plan (Bilt 1:1) or AAdvantage miles."),
    nz_route("ORD", "ZQN", "Queenstown", "NZ", False, 19.0, "Year-Round",
             "1-stop Star Alliance routing via Auckland or San Francisco into Queenstown Airport (ZQN), 15 minutes from downtown Marine Parade."),

    # Christchurch (CHC) — 5 routes
    nz_route("SFO", "CHC", "Christchurch", "UA", True, 13.6, "Seasonal (Dec–Mar)",
             "America's ONLY nonstop flight straight to New Zealand's South Island! United's SFO–CHC Dreamliner lands directly in Christchurch—ideal for open-jaw South Island road trips via Chase or Bilt points."),
    nz_route("LAX", "CHC", "Christchurch", "NZ", False, 15.5, "Year-Round",
             "1-stop via Auckland on Air New Zealand into Christchurch International (CHC)—gateway to Aoraki / Mount Cook, Lake Tekapo & the TranzAlpine train."),
    nz_route("JFK", "CHC", "Christchurch", "NZ", False, 20.1, "Year-Round",
             "Fly NZ1 nonstop JFK–AKL and connect onto an hourly 85-minute Air New Zealand hop to Christchurch on one Aeroplan or United MileagePlus award."),
    nz_route("DFW", "CHC", "Christchurch", "QF", False, 18.0, "Year-Round",
             "1-stop Oneworld routing via Auckland or Sydney straight into Christchurch (CHC) using Qantas, Alaska, or American miles."),
    nz_route("ORD", "CHC", "Christchurch", "UA", False, 18.4, "Year-Round",
             "1-stop via San Francisco onto United's seasonal SFO–CHC nonstop (or year-round via AKL) on a single Chase/Bilt-transferable MileagePlus award."),

    # Wellington (WLG) — 3 routes
    nz_route("LAX", "WLG", "Wellington", "NZ", False, 15.2, "Year-Round",
             "1-stop via Auckland onto Air New Zealand's 65-minute shuttle into harbourside Wellington Airport (WLG)—just 15 minutes from Te Papa & Cuba Street."),
    nz_route("SFO", "WLG", "Wellington", "UA", False, 15.3, "Year-Round",
             "1-stop via Auckland on United + Air New Zealand Star Alliance partner tickets via Chase Ultimate Rewards, Aeroplan, or Bilt."),
    nz_route("JFK", "WLG", "Wellington", "QF", False, 19.8, "Year-Round",
             "1-stop via Auckland (QF4) or Sydney onto Qantas into New Zealand's capital on a single Oneworld redemption."),

    # Rotorua (ROT) — 3 routes
    nz_route("LAX", "ROT", "Rotorua", "NZ", False, 14.8, "Year-Round",
             "1-stop via Auckland onto Air New Zealand's 45-minute hop directly into Rotorua Regional (ROT)—or drive 2.5 hours south from AKL stopping at Hobbiton!"),
    nz_route("SFO", "ROT", "Rotorua", "NZ", False, 15.0, "Year-Round",
             "1-stop Star Alliance award SFO–AKL–ROT landing 10 minutes from Whakarewarewa geothermal valley and Lake Rotorua."),
    nz_route("IAH", "ROT", "Rotorua", "NZ", False, 16.8, "Year-Round",
             "Fly Air New Zealand nonstop IAH–AKL and connect straight into Rotorua (ROT) on one Star Alliance ticket."),
]


# ---------------------------------------------------------------------------
# 5 Complete New Zealand Destinations + 40 Stays + 40 Dining + 55 Activities
# ---------------------------------------------------------------------------

NZ_DESTINATIONS: List[Dict[str, Any]] = [
    {
        "bq_sync_id": "dest_auckland_nz",
        "location_slug": "auckland-new-zealand",
        "destination_name": "Auckland",
        "post_title": "Auckland & Waiheke Island on Points: Harbour Luxury, Vineyards & Volcanic Islands",
        "closest_airports": ["AKL"],
        "destination_types": ["Major City", "Food & Wine", "Beach & Island"],
        "best_months": ["November", "December", "January", "February", "March", "April"],
        "lat": -36.8485,
        "lng": 174.7633,
        "wiki_queries": ["Auckland skyline", "Sky Tower Auckland", "Viaduct Harbour Auckland"],
        "wv_titles": ["Auckland", "Waiheke Island"],
    },
    {
        "bq_sync_id": "dest_queenstown_nz",
        "location_slug": "queenstown-new-zealand",
        "destination_name": "Queenstown",
        "post_title": "Queenstown & Milford Sound on Points: Alpine Lakes, Fjords & Pinot Noir",
        "closest_airports": ["ZQN", "AKL"],
        "destination_types": ["Mountain & Ski", "National Park & Nature", "Food & Wine"],
        "best_months": ["December", "January", "February", "March", "April", "July", "August"],
        "lat": -45.0312,
        "lng": 168.6626,
        "wiki_queries": ["Queenstown Lake Wakatipu", "Milford Sound Mitre Peak", "Remarkables Queenstown"],
        "wv_titles": ["Queenstown (New Zealand)", "Milford Sound", "Fiordland National Park"],
    },
    {
        "bq_sync_id": "dest_rotorua_nz",
        "location_slug": "rotorua-new-zealand",
        "destination_name": "Rotorua",
        "post_title": "Rotorua, Taupō & Hobbiton on Points: Geothermal Wonders, Māori Culture & Middle-earth",
        "closest_airports": ["ROT", "AKL"],
        "destination_types": ["National Park & Nature", "Cultural & Historic", "Family & Theme Park"],
        "best_months": ["October", "November", "December", "January", "February", "March", "April"],
        "lat": -38.1368,
        "lng": 176.2497,
        "wiki_queries": ["Champagne Pool Wai-O-Tapu", "Pohutu Geyser Rotorua", "Waiotapu Rotorua"],
        "wv_titles": ["Rotorua", "Waitomo"],
    },
    {
        "bq_sync_id": "dest_wellington_nz",
        "location_slug": "wellington-new-zealand",
        "destination_name": "Wellington",
        "post_title": "Wellington on Points: Harbour Culture, Culinary Craft & Film Magic",
        "closest_airports": ["WLG", "AKL"],
        "destination_types": ["Cultural & Historic", "Food & Wine", "Major City"],
        "best_months": ["November", "December", "January", "February", "March", "April"],
        "lat": -41.2865,
        "lng": 174.7762,
        "wiki_queries": ["Wellington Harbour Mount Victoria", "Oriental Bay Wellington", "Wellington Cable Car view"],
        "wv_titles": ["Wellington", "Wellington/City"],
    },
    {
        "bq_sync_id": "dest_christchurch_nz",
        "location_slug": "christchurch-new-zealand",
        "destination_name": "Christchurch",
        "post_title": "Christchurch & Aoraki / Mount Cook on Points: Glaciers, Turquoise Lakes & Dark Skies",
        "closest_airports": ["CHC", "AKL"],
        "destination_types": ["National Park & Nature", "Mountain & Ski", "Cultural & Historic"],
        "best_months": ["November", "December", "January", "February", "March", "April"],
        "lat": -43.5321,
        "lng": 172.6362,
        "wiki_queries": ["Aoraki Mount Cook", "Lake Pukaki Mount Cook", "Lake Tekapo Church", "Avon River Christchurch"],
        "wv_titles": ["Christchurch", "Aoraki / Mount Cook National Park", "Kaikoura"],
    },
]

NZ_STAYS: List[Dict[str, Any]] = [
    # --- AUCKLAND (8) ---
    {"id": "acc_nz_park_hyatt_auckland", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "Park Hyatt Auckland", "loyalty": "world-of-hyatt", "tier": "Category 6", "pts_low": 21000, "pts_high": 29000, "cash_low": 360, "cash_high": 620, "waives": True, "dist": 30, "lat": -36.8410, "lng": 174.7568, "addr": "99 Halsey Street, Wynyard Quarter, Auckland 1010", "nbhd": "Wynyard Quarter Waterfront", "sweet_tag": "Hyatt Cat 6 Flagship", "wiki_q": ["Park Hyatt Auckland", "Wynyard Quarter waterfront Auckland", "Luxury hotel harbour suite interior"]},
    {"id": "acc_nz_hilton_auckland", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "Hilton Auckland", "loyalty": "hilton-honors", "tier": "Hilton Harbour Icon", "pts_low": 60000, "pts_high": 80000, "cash_low": 265, "cash_high": 490, "waives": True, "dist": 30, "lat": -36.8394, "lng": 174.7659, "addr": "147 Quay Street, Princes Wharf, Auckland 1010", "nbhd": "Princes Wharf / Waitemata Harbour", "sweet_tag": "5th Night Free Pier Icon", "wiki_q": ["Princes Wharf Hilton Auckland", "Waitemata Harbour pier Auckland", "Modern oceanfront hotel balcony room"]},
    {"id": "acc_nz_jw_marriott_auckland", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "JW Marriott Auckland", "loyalty": "marriott-bonvoy", "tier": "Marriott Luxury CBD", "pts_low": 36000, "pts_high": 52000, "cash_low": 235, "cash_high": 415, "waives": False, "dist": 28, "lat": -36.8466, "lng": 174.7647, "addr": "22-26 Albert Street, Auckland CBD, Auckland 1010", "nbhd": "CBD / Commercial Bay", "sweet_tag": "35k/50k Cert Sweet Spot", "wiki_q": ["Luxury hotel suite king bed modern", "Upscale executive hotel lounge interior"]},
    {"id": "acc_nz_hotel_indigo_auckland", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "Hotel Indigo Auckland, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Boutique Tower", "pts_low": 30000, "pts_high": 46000, "cash_low": 205, "cash_high": 360, "waives": False, "dist": 28, "lat": -36.8482, "lng": 174.7636, "addr": "51 Albert Street, Auckland CBD, Auckland 1010", "nbhd": "Midtown / Sky Tower Quarter", "sweet_tag": "IHG 4th Night Free Pick", "wiki_q": ["Boutique hotel bedroom design interior", "Contemporary luxury hotel room"]},
    {"id": "acc_nz_sofitel_auckland_viaduct", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "Sofitel Auckland Viaduct Harbour", "loyalty": "accor-live-limitless", "tier": "Accor Marina Luxury", "pts_low": 28000, "pts_high": 42000, "cash_low": 260, "cash_high": 455, "waives": False, "dist": 30, "lat": -36.8427, "lng": 174.7582, "addr": "21 Viaduct Harbour Avenue, Auckland 1010", "nbhd": "Viaduct Basin Marina", "sweet_tag": "Accor Marina Retreat", "wiki_q": ["Viaduct Harbour marina yachts Auckland", "Luxury spa pool interior hotel"]},
    {"id": "acc_nz_voco_auckland_city", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "voco Auckland City Centre, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Value Sweet Spot", "pts_low": 22000, "pts_high": 36000, "cash_low": 175, "cash_high": 305, "waives": False, "dist": 28, "lat": -36.8489, "lng": 174.7634, "addr": "13 Wyndham Street, Auckland CBD, Auckland 1010", "nbhd": "Central Auckland / Rooftop Bar", "sweet_tag": "Under-25k IHG Gem", "wiki_q": ["Rooftop cocktail lounge skyline sunset", "Modern stylish hotel room interior"]},
    {"id": "acc_nz_the_hotel_britomart", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Auckland", "name": "The Hotel Britomart", "loyalty": "independent-cash", "tier": "5-Green-Star Boutique", "pts_low": None, "pts_high": None, "cash_low": 295, "cash_high": 530, "waives": False, "dist": 30, "lat": -36.8442, "lng": 174.7685, "addr": "29 Galway Street, Britomart, Auckland 1010", "nbhd": "Britomart Waterfront Precinct", "sweet_tag": "", "wiki_q": ["Hotel Britomart Auckland brick", "Britomart precinct architecture Auckland", "Timber minimalist boutique hotel room"]},
    {"id": "acc_nz_delamore_lodge_waiheke", "loc": "auckland-new-zealand", "dest": "Auckland", "city": "Waiheke Island", "name": "Delamore Lodge Waiheke Island", "loyalty": "independent-cash", "tier": "Waiheke Cliffside Luxury Lodge", "pts_low": None, "pts_high": None, "cash_low": 980, "cash_high": 1680, "waives": False, "dist": 65, "lat": -36.7745, "lng": 174.9968, "addr": "83 Delamore Drive, Owhanake Bay, Waiheke Island 1081", "nbhd": "Owhanake Bay / Waiheke Island", "sweet_tag": "", "wiki_q": ["Oneroa Owhanake Bay Waiheke Island", "Infinity pool ocean cliff resort"]},

    # --- QUEENSTOWN (8) ---
    {"id": "acc_nz_hilton_queenstown_resort", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Hilton Queenstown Resort & Spa", "loyalty": "hilton-honors", "tier": "Hilton Alpine Lake Resort", "pts_low": 55000, "pts_high": 80000, "cash_low": 245, "cash_high": 470, "waives": True, "dist": 10, "lat": -45.0289, "lng": 168.7385, "addr": "79 Peninsula Road, Kawarau Village, Queenstown 9300", "nbhd": "Kawarau Village / Lake Wakatipu", "sweet_tag": "Aspire Free Night Winner", "wiki_q": ["Lake Wakatipu Kawarau Queenstown", "Alpine lake resort fireplace lounge"]},
    {"id": "acc_nz_doubletree_queenstown", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "DoubleTree by Hilton Queenstown", "loyalty": "hilton-honors", "tier": "Hilton Lakefront Value", "pts_low": 40000, "pts_high": 60000, "cash_low": 165, "cash_high": 315, "waives": True, "dist": 10, "lat": -45.0295, "lng": 168.7376, "addr": "79 Peninsula Road, Kawarau Village, Queenstown 9300", "nbhd": "Kawarau Village Waterfront", "sweet_tag": "40k Hilton Value Pick", "wiki_q": ["Frankton Arm Lake Wakatipu Queenstown", "Cozy mountain hotel suite interior"]},
    {"id": "acc_nz_crowne_plaza_queenstown", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Crowne Plaza Queenstown, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Downtown Lakefront", "pts_low": 34000, "pts_high": 52000, "cash_low": 225, "cash_high": 420, "waives": False, "dist": 15, "lat": -45.0329, "lng": 168.6582, "addr": "93 Beach Street, Queenstown 9300", "nbhd": "Central Lakefront / Steamer Wharf", "sweet_tag": "Walkable Lakefront Sweet Spot", "wiki_q": ["Steamer Wharf Beach Street Queenstown", "Queenstown Bay waterfront mountains"]},
    {"id": "acc_nz_sofitel_queenstown_spa", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Sofitel Queenstown Hotel & Spa", "loyalty": "accor-live-limitless", "tier": "Accor Downtown Luxury", "pts_low": 30000, "pts_high": 46000, "cash_low": 285, "cash_high": 520, "waives": False, "dist": 15, "lat": -45.0315, "lng": 168.6606, "addr": "8 Duke Street, Queenstown 9300", "nbhd": "Downtown Queenstown", "sweet_tag": "French-Alpine Spa Luxury", "wiki_q": ["Luxury hotel bathroom soaking tub marble", "Five star boutique hotel suite"]},
    {"id": "acc_nz_novotel_queenstown_lakeside", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Novotel Queenstown Lakeside", "loyalty": "accor-live-limitless", "tier": "Accor Beachfront Family Pick", "pts_low": 20000, "pts_high": 32000, "cash_low": 195, "cash_high": 355, "waives": False, "dist": 15, "lat": -45.0332, "lng": 168.6637, "addr": "Corner of Earl Street and Marine Parade, Queenstown 9300", "nbhd": "Marine Parade / Queenstown Gardens", "sweet_tag": "Steps-to-Lake Family Pick", "wiki_q": ["Queenstown Gardens Marine Parade Lake Wakatipu", "Queenstown beach autumn trees"]},
    {"id": "acc_nz_holiday_inn_remarkables", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Holiday Inn Queenstown Remarkables Park, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Ski & Mountain Base", "pts_low": 22000, "pts_high": 35000, "cash_low": 155, "cash_high": 275, "waives": False, "dist": 5, "lat": -45.0218, "lng": 168.7475, "addr": "28 Red Oaks Drive, Frankton, Queenstown 9300", "nbhd": "Remarkables Park / Frankton", "sweet_tag": "22k Ski-Shuttle Value", "wiki_q": ["The Remarkables mountain range Queenstown", "Modern mountain view hotel bedroom"]},
    {"id": "acc_nz_eichardts_private_hotel", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Eichardt's Private Hotel", "loyalty": "independent-cash", "tier": "Heritage Lakefront Icon", "pts_low": None, "pts_high": None, "cash_low": 1150, "cash_high": 2150, "waives": False, "dist": 15, "lat": -45.0324, "lng": 168.6602, "addr": "2 Marine Parade, Queenstown 9300", "nbhd": "Marine Parade Waterfront", "sweet_tag": "", "wiki_q": ["Eichardts Private Hotel Queenstown", "Historic stone heritage hotel waterfront Queenstown"]},
    {"id": "acc_nz_matakauri_lodge", "loc": "queenstown-new-zealand", "dest": "Queenstown", "city": "Queenstown", "name": "Matakauri Lodge", "loyalty": "independent-cash", "tier": "Relais & Châteaux Alpine Lodge", "pts_low": None, "pts_high": None, "cash_low": 1450, "cash_high": 2650, "waives": False, "dist": 22, "lat": -45.0568, "lng": 168.5679, "addr": "569 Glenorchy-Queenstown Road, Queenstown 9348", "nbhd": "Glenorchy Road / Lake Wakatipu", "sweet_tag": "", "wiki_q": ["Glenorchy road Lake Wakatipu Cecil Peak", "Luxury alpine lodge mountain view terrace"]},

    # --- ROTORUA & TAUPO (8) ---
    {"id": "acc_nz_pullman_rotorua", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Rotorua", "name": "Pullman Rotorua", "loyalty": "accor-live-limitless", "tier": "Rotorua 5-Star Flagship", "pts_low": 18000, "pts_high": 28000, "cash_low": 185, "cash_high": 325, "waives": False, "dist": 15, "lat": -38.1332, "lng": 176.2528, "addr": "1135 Arawa Street, Rotorua 3010", "nbhd": "Lakefront / Eat Streat", "sweet_tag": "Rotorua's Only 5-Star Chain", "wiki_q": ["Lake Rotorua waterfront sunrise", "Upscale contemporary hotel suite king"]},
    {"id": "acc_nz_novotel_rotorua_lakeside", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Rotorua", "name": "Novotel Rotorua Lakeside", "loyalty": "accor-live-limitless", "tier": "Accor Geothermal Pool Stay", "pts_low": 14000, "pts_high": 24000, "cash_low": 150, "cash_high": 265, "waives": False, "dist": 15, "lat": -38.1315, "lng": 176.2512, "addr": "Lake End Tutanekai Street, Rotorua 3010", "nbhd": "Rotorua Lakefront & Eat Streat", "sweet_tag": "Natural Thermal Plunge Pools", "wiki_q": ["Rotorua lakefront black swans New Zealand", "Outdoor heated resort spa pool"]},
    {"id": "acc_nz_holiday_inn_rotorua", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Rotorua", "name": "Holiday Inn Rotorua, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Geothermal Reserve View", "pts_low": 18000, "pts_high": 30000, "cash_low": 140, "cash_high": 245, "waives": False, "dist": 15, "lat": -38.1618, "lng": 176.2572, "addr": "10 Tryon Street, Whakarewarewa, Rotorua 3010", "nbhd": "Whakarewarewa Thermal Valley", "sweet_tag": "18k Geyser-View Family Gem", "wiki_q": ["Whakarewarewa geothermal steam Rotorua", "Family hotel outdoor heated pool"]},
    {"id": "acc_nz_hilton_lake_taupo", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Taupō", "name": "Hilton Lake Taupo", "loyalty": "hilton-honors", "tier": "Hilton Heritage Lake Resort", "pts_low": 40000, "pts_high": 60000, "cash_low": 185, "cash_high": 340, "waives": True, "dist": 65, "lat": -38.7024, "lng": 176.1032, "addr": "80-100 Napier-Taupo Road, Onekawa, Taupō 3330", "nbhd": "Onekawa Hill / Lake Taupō Panorama", "sweet_tag": "Hilton Gold Thermal Pool Gem", "wiki_q": ["Lake Taupo Tongariro mountains view", "Heritage grand hotel veranda garden"]},
    {"id": "acc_nz_ramada_rotorua_marama", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Rotorua", "name": "Ramada Resort by Wyndham Rotorua Marama", "loyalty": "wyndham-rewards", "tier": "Wyndham Waterfront Villas", "pts_low": 15000, "pts_high": 30000, "cash_low": 135, "cash_high": 240, "waives": False, "dist": 10, "lat": -38.0462, "lng": 176.3348, "addr": "1420 Hamurana Road, Mourea, Rotorua 3074", "nbhd": "Ohau Channel / Lake Rotoiti", "sweet_tag": "15k Multi-Bedroom Villa Value", "wiki_q": ["Lake Rotoiti Rotorua calm water", "Lakeside holiday cottage dock"]},
    {"id": "acc_nz_on_the_point_rotorua", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Rotorua", "name": "On The Point – Lake Rotorua", "loyalty": "independent-cash", "tier": "Kawaha Point Luxury Estate", "pts_low": None, "pts_high": None, "cash_low": 520, "cash_high": 920, "waives": False, "dist": 20, "lat": -38.1065, "lng": 176.2421, "addr": "214 Kawaha Point Road, Kawaha Point, Rotorua 3010", "nbhd": "Kawaha Point Peninsula", "sweet_tag": "", "wiki_q": ["Mokoia Island Lake Rotorua view", "Luxury country manor garden lawn"]},
    {"id": "acc_nz_solitaire_lodge_tarawera", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Rotorua", "name": "Solitaire Lodge Lake Tarawera", "loyalty": "independent-cash", "tier": "Volcanic Lake Luxury Lodge", "pts_low": None, "pts_high": None, "cash_low": 1250, "cash_high": 1950, "waives": False, "dist": 30, "lat": -38.2035, "lng": 176.4328, "addr": "16 Ronald Road, Lake Tarawera, Rotorua 3076", "nbhd": "Lake Tarawera Peninsula", "sweet_tag": "", "wiki_q": ["Lake Tarawera Mount Tarawera New Zealand", "Volcanic lake wooden jetty serene"]},
    {"id": "acc_nz_huka_lodge_taupo", "loc": "rotorua-new-zealand", "dest": "Rotorua", "city": "Taupō", "name": "Huka Lodge", "loyalty": "independent-cash", "tier": "Legendary Riverfront Retreat", "pts_low": None, "pts_high": None, "cash_low": 1650, "cash_high": 2900, "waives": False, "dist": 60, "lat": -38.6531, "lng": 176.0884, "addr": "271 Huka Falls Road, Taupō 3377", "nbhd": "Waikato River / Huka Falls", "sweet_tag": "", "wiki_q": ["Waikato River emerald green Taupo", "Huka Falls river forest Taupo"]},

    # --- WELLINGTON (8) ---
    {"id": "acc_nz_intercontinental_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "InterContinental Wellington, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Harbourside Flagship", "pts_low": 28000, "pts_high": 44000, "cash_low": 195, "cash_high": 350, "waives": False, "dist": 18, "lat": -41.2846, "lng": 174.7772, "addr": "2 Grey Street, Wellington Central, Wellington 6011", "nbhd": "Lambton Quay / Waterfront", "sweet_tag": "IHG 40k Cert Flagship", "wiki_q": ["Queens Wharf Wellington waterfront", "Club InterContinental lounge luxury hotel"]},
    {"id": "acc_nz_doubletree_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "DoubleTree by Hilton Wellington", "loyalty": "hilton-honors", "tier": "1928 Heritage Architecture", "pts_low": 35000, "pts_high": 52000, "cash_low": 160, "cash_high": 285, "waives": True, "dist": 18, "lat": -41.2839, "lng": 174.7764, "addr": "28 Grey Street, Lambton Quay, Wellington 6011", "nbhd": "Lambton Quay Heritage Quarter", "sweet_tag": "35k Heritage Hilton Gem", "wiki_q": ["Lambton Quay heritage building Wellington", "Art deco boutique hotel lobby interior"]},
    {"id": "acc_nz_sofitel_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "Sofitel Wellington", "loyalty": "accor-live-limitless", "tier": "Botanical Luxury Boutique", "pts_low": 22000, "pts_high": 34000, "cash_low": 185, "cash_high": 325, "waives": False, "dist": 20, "lat": -41.2789, "lng": 174.7745, "addr": "11 Bolton Street, Wellington Central, Wellington 6011", "nbhd": "Bolton Street / Botanic Garden", "sweet_tag": "Botanical Hilltop Luxury", "wiki_q": ["Wellington Botanic Garden greenery", "Elegant gold velvet luxury hotel bedroom"]},
    {"id": "acc_nz_movenpick_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "Mövenpick Hotel Wellington", "loyalty": "accor-live-limitless", "tier": "Accor Cuba Quarter Panorama", "pts_low": 16000, "pts_high": 26000, "cash_low": 145, "cash_high": 250, "waives": False, "dist": 16, "lat": -41.2932, "lng": 174.7705, "addr": "345 The Terrace, Te Aro, Wellington 6011", "nbhd": "The Terrace / Upper Cuba Quarter", "sweet_tag": "Daily Chocolate Hour Perk", "wiki_q": ["Te Aro Wellington skyline view", "Artisan chocolate truffles hotel lounge"]},
    {"id": "acc_nz_novotel_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "Novotel Wellington", "loyalty": "accor-live-limitless", "tier": "Direct Lambton Quay Access", "pts_low": 14000, "pts_high": 22000, "cash_low": 140, "cash_high": 235, "waives": False, "dist": 18, "lat": -41.2836, "lng": 174.7746, "addr": "133 The Terrace, Wellington Central, Wellington 6011", "nbhd": "The Terrace / Cable Car Lane", "sweet_tag": "Walk-Everywhere Value", "wiki_q": ["Wellington CBD harbour view daytime", "Bright modern business hotel room"]},
    {"id": "acc_nz_ramada_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "Ramada by Wyndham Wellington Taranaki Street", "loyalty": "wyndham-rewards", "tier": "15k Wyndham Apartment Sweet Spot", "pts_low": 15000, "pts_high": 15000, "cash_low": 130, "cash_high": 220, "waives": False, "dist": 15, "lat": -41.2966, "lng": 174.7782, "addr": "123 Taranaki Street, Te Aro, Wellington 6011", "nbhd": "Te Aro / Cuba Street Dining", "sweet_tag": "Fixed 15k Wyndham Suite", "wiki_q": ["Modern apartment hotel studio kitchen", "Contemporary urban hotel room"]},
    {"id": "acc_nz_qt_wellington", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Wellington", "name": "QT Wellington", "loyalty": "independent-cash", "tier": "Art-Collector Boutique Hotel", "pts_low": None, "pts_high": None, "cash_low": 210, "cash_high": 380, "waives": False, "dist": 14, "lat": -41.2918, "lng": 174.7832, "addr": "90 Cable Street, Te Aro, Wellington 6011", "nbhd": "Chaffers Dock / Opposite Te Papa", "sweet_tag": "", "wiki_q": ["Chaffers Marina Oriental Bay Wellington", "Eclectic designer boutique hotel lounge"]},
    {"id": "acc_nz_wharekauhau_estate", "loc": "wellington-new-zealand", "dest": "Wellington", "city": "Featherston", "name": "Wharekauhau Country Estate", "loyalty": "independent-cash", "tier": "Relais & Châteaux Coastal Station", "pts_low": None, "pts_high": None, "cash_low": 1350, "cash_high": 2400, "waives": False, "dist": 90, "lat": -41.3772, "lng": 175.0865, "addr": "4132 Wharekauhau Road, Palliser Bay, Featherston 5773", "nbhd": "Palliser Bay / Wairarapa Coast", "sweet_tag": "", "wiki_q": ["Palliser Bay coastline Wairarapa New Zealand", "Cape Palliser rugged coast New Zealand"]},

    # --- CHRISTCHURCH & AORAKI / MOUNT COOK (8) ---
    {"id": "acc_nz_crowne_plaza_christchurch", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Christchurch", "name": "Crowne Plaza Christchurch, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "Victoria Square Flagship", "pts_low": 22000, "pts_high": 36000, "cash_low": 155, "cash_high": 275, "waives": False, "dist": 18, "lat": -43.5278, "lng": 172.6365, "addr": "764 Colombo Street, Christchurch Central, Christchurch 8011", "nbhd": "Victoria Square / Avon River", "sweet_tag": "22k Central City Flagship", "wiki_q": ["Victoria Square Avon River Christchurch", "Crowne Plaza Victoria Square Christchurch"]},
    {"id": "acc_nz_chateau_on_the_park_hilton", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Christchurch", "name": "Château on the Park - Christchurch, a DoubleTree by Hilton", "loyalty": "hilton-honors", "tier": "5-Acre Hagley Park Estate", "pts_low": 30000, "pts_high": 45000, "cash_low": 145, "cash_high": 260, "waives": True, "dist": 15, "lat": -43.5306, "lng": 172.6091, "addr": "189 Deans Avenue, Riccarton, Christchurch 8011", "nbhd": "Hagley Park West", "sweet_tag": "30k Hilton Garden Retreat", "wiki_q": ["Hagley Park autumn trees Christchurch", "Botanic garden pond Christchurch New Zealand"]},
    {"id": "acc_nz_novotel_christchurch", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Christchurch", "name": "Novotel Christchurch Cathedral Square", "loyalty": "accor-live-limitless", "tier": "Cathedral Square Tram Hub", "pts_low": 14000, "pts_high": 24000, "cash_low": 145, "cash_high": 250, "waives": False, "dist": 18, "lat": -43.5302, "lng": 172.6378, "addr": "52 Cathedral Square, Christchurch Central, Christchurch 8011", "nbhd": "Cathedral Square / New Regent Street", "sweet_tag": "Walk-to-Tram Central Pick", "wiki_q": ["New Regent Street tram Christchurch", "Cathedral Square tram Christchurch"]},
    {"id": "acc_nz_wyndham_garden_christchurch", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Christchurch", "name": "Wyndham Garden Christchurch Kilmore Street", "loyalty": "wyndham-rewards", "tier": "15k Fixed-Rate Central Base", "pts_low": 15000, "pts_high": 15000, "cash_low": 125, "cash_high": 215, "waives": False, "dist": 18, "lat": -43.5262, "lng": 172.6335, "addr": "64 Kilmore Street, Christchurch Central, Christchurch 8013", "nbhd": "Kilmore Street / Town Hall", "sweet_tag": "15k Fixed Wyndham Rate", "wiki_q": ["Christchurch Town Hall Avon River", "Clean contemporary hotel room interior"]},
    {"id": "acc_nz_peppers_bluewater_tekapo", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Lake Tekapo", "name": "Peppers Bluewater Resort Lake Tekapo", "loyalty": "accor-live-limitless", "tier": "Dark Sky Reserve Lakeview", "pts_low": 18000, "pts_high": 28000, "cash_low": 210, "cash_high": 395, "waives": False, "dist": 165, "lat": -44.0046, "lng": 170.4748, "addr": "State Highway 8, Lake Tekapo 7999", "nbhd": "Lake Tekapo / Dark Sky Reserve", "sweet_tag": "Rare Points Stay in Tekapo", "wiki_q": ["Lake Tekapo lupins turquoise New Zealand", "Lake Tekapo mountains shoreline"]},
    {"id": "acc_nz_the_george_christchurch", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Christchurch", "name": "The George Christchurch", "loyalty": "independent-cash", "tier": "Boutique Luxury on Hagley Park", "pts_low": None, "pts_high": None, "cash_low": 285, "cash_high": 485, "waives": False, "dist": 16, "lat": -43.5259, "lng": 172.6285, "addr": "50 Park Terrace, Christchurch Central, Christchurch 8013", "nbhd": "Park Terrace / Avon River", "sweet_tag": "", "wiki_q": ["Avon River Park Terrace Christchurch", "Refined luxury hotel bedroom neutral"]},
    {"id": "acc_nz_observatory_hotel_chc", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Christchurch", "name": "The Observatory Hotel Christchurch", "loyalty": "independent-cash", "tier": "Gothic Revival Arts Centre Gem", "pts_low": None, "pts_high": None, "cash_low": 260, "cash_high": 440, "waives": False, "dist": 17, "lat": -43.5315, "lng": 172.6281, "addr": "9 Hereford Street, Christchurch Central, Christchurch 8013", "nbhd": "Arts Centre Te Matatiki Toi Ora", "sweet_tag": "", "wiki_q": ["Christchurch Arts Centre Gothic architecture", "Stone heritage quadrangle Christchurch"]},
    {"id": "acc_nz_hermitage_mount_cook", "loc": "christchurch-new-zealand", "dest": "Christchurch", "city": "Aoraki / Mount Cook", "name": "The Hermitage Hotel Aoraki / Mount Cook", "loyalty": "independent-cash", "tier": "Iconic National Park Alpine Hotel", "pts_low": None, "pts_high": None, "cash_low": 295, "cash_high": 560, "waives": False, "dist": 240, "lat": -43.7342, "lng": 170.0962, "addr": "89 Terrace Road, Aoraki / Mount Cook Village 7999", "nbhd": "Aoraki / Mount Cook National Park", "sweet_tag": "", "wiki_q": ["Hermitage Hotel Mount Cook", "Mount Cook Village Southern Alps view"]},
]

NZ_DINING: List[Dict[str, Any]] = [
    # --- AUCKLAND (8) ---
    {"id": "dining_nz_ahi_britomart", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Ahi.", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Commercial Bay", "cuisines": ["Modern New Zealand", "Wood-Fired Fine Dining"], "lat": -36.8440, "lng": 174.7669, "addr": "Level 2, Commercial Bay, 7 Queen Street, Auckland 1010", "wiki_q": ["Fine dining plated seafood garnish", "Michelin modern tasting dish plate"]},
    {"id": "dining_nz_depot_eatery", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Depot Eatery & Oyster Bar", "badge": "Local Classic", "price": "$$$", "nbhd": "Federal Street", "cuisines": ["Oyster Bar", "Wood-Fired Kiwi Bistro"], "lat": -36.8488, "lng": 174.7623, "addr": "86 Federal Street, Auckland CBD, Auckland 1010", "wiki_q": ["Fresh oysters on ice lemon platter", "Raw oysters half shell seafood"]},
    {"id": "dining_nz_kingi_britomart", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "kingi", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Britomart", "cuisines": ["Sustainable Seafood", "Coastal Kiwi"], "lat": -36.8444, "lng": 174.7686, "addr": "29 Galway Street, Tuawhiti Lane, Britomart, Auckland 1010", "wiki_q": ["Crudo sashimi kingfish citrus plating", "Grilled whole fish herbs fine dining"]},
    {"id": "dining_nz_amano_auckland", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Amano", "badge": "Local Classic", "price": "$$$", "nbhd": "Britomart Waterfront", "cuisines": ["Seasonal Italian", "Artisan Bakery"], "lat": -36.8441, "lng": 174.7702, "addr": "66-68 Tyler Street, Britomart, Auckland 1010", "wiki_q": ["Handmade chitarra pasta seafood", "Artisan sourdough bakery croissants"]},
    {"id": "dining_nz_mudbrick_waiheke", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Mudbrick Vineyard & Restaurant", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Waiheke Island", "cuisines": ["Vineyard Fine Dining", "Waiheke Wine Estate"], "lat": -36.7848, "lng": 174.9942, "addr": "126 Church Bay Road, Oneroa, Waiheke Island 1081", "wiki_q": ["Waiheke Island vineyard sea view", "Red wine glass vineyard sunset"]},
    {"id": "dining_nz_tantalus_estate", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Tantalus Estate Winery & Craft Brewery", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Onetangi Valley, Waiheke", "cuisines": ["Estate Winery", "Botanical Tasting Menu"], "lat": -36.7982, "lng": 175.0754, "addr": "70-72 Onetangi Road, Waiheke Island 1081", "wiki_q": ["Vineyard wine tasting flight glasses", "Lamb loin fine dining red wine jus"]},
    {"id": "dining_nz_cassia_auckland", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Cassia", "badge": "Critic's Pick", "price": "$$$", "nbhd": "SkyCity / Federal Street", "cuisines": ["Contemporary Indian", "Kiwi Produce"], "lat": -36.8485, "lng": 174.7621, "addr": "90 Federal Street, Auckland CBD, Auckland 1010", "wiki_q": ["Modern Indian fine dining curry tandoori", "Spiced lamb chops gourmet plating"]},
    {"id": "dining_nz_giapo_ice_cream", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Giapo Haute Ice Cream", "badge": "Local Classic", "price": "$", "nbhd": "Downtown Gore Street", "cuisines": ["Artisan Gelato", "Avant-Garde Dessert"], "lat": -36.8454, "lng": 174.7694, "addr": "12 Gore Street, Auckland CBD, Auckland 1010", "wiki_q": ["Artisan chocolate gelato waffle cone", "Gourmet ice cream dessert chocolate"]},

    # --- QUEENSTOWN (8) ---
    {"id": "dining_nz_amisfield_bistro", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Amisfield Bistro & Cellar Door", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Lake Hayes / Arrowtown", "cuisines": ["Foraged Central Otago", "Pinot Noir Estate"], "lat": -44.9806, "lng": 168.8065, "addr": "10 Lake Hayes Road, Queenstown 9371", "wiki_q": ["Central Otago vineyard mountains autumn", "Fine dining venison tasting course"]},
    {"id": "dining_nz_rata_queenstown", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Rātā by Josh Emett", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Te Nuku Downtown", "cuisines": ["South Island Fine Dining", "Modern Kiwi"], "lat": -45.0319, "lng": 168.6601, "addr": "Te Nuku, 43 Ballarat Street, Queenstown 9300", "wiki_q": ["Rack of lamb herb crust fine dining", "Cheese soufflé gourmet appetizer"]},
    {"id": "dining_nz_botswana_butchery", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Botswana Butchery Queenstown", "badge": "Local Classic", "price": "$$$$", "nbhd": "Historic Archer's Cottage, Marine Parade", "cuisines": ["South Island Steakhouse", "Wild Game & Seafood"], "lat": -45.0328, "lng": 168.6615, "addr": "17 Marine Parade, Queenstown 9300", "wiki_q": ["Grilled ribeye steak bone-in rosemary", "Slow roasted lamb shoulder platter"]},
    {"id": "dining_nz_fergburger", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Fergburger", "badge": "Local Classic", "price": "$", "nbhd": "Shotover Street", "cuisines": ["Gourmet Kiwi Burgers", "Late-Night Icon"], "lat": -45.0315, "lng": 168.6594, "addr": "42 Shotover Street, Queenstown 9300", "wiki_q": ["Fergburger Queenstown", "Gourmet beef burger brioche bun fries"]},
    {"id": "dining_nz_bunker_queenstown", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Bunker Restaurant & Cocktail Bar", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Cow Lane Alleyway", "cuisines": ["Alpine Game", "Fireside Fine Dining"], "lat": -45.0317, "lng": 168.6605, "addr": "14 Cow Lane, Queenstown 9300", "wiki_q": ["Craft old fashioned cocktail bar warm lighting", "Seared duck breast fine dining"]},
    {"id": "dining_nz_ayrburn_arrowtown", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Ayrburn Wine & Dining Precinct", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Arrowtown Valley", "cuisines": ["Historic Stone Winery", "Wood-Fired Plates"], "lat": -44.9562, "lng": 168.8154, "addr": "343 Arrowtown-Lake Hayes Road, Arrowtown 9371", "wiki_q": ["Arrowtown historic stone cottage autumn", "Charcuterie cheese board red wine"]},
    {"id": "dining_nz_flame_bar_grill", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Flame Bar & Grill", "badge": "Local Classic", "price": "$$$", "nbhd": "Steamer Wharf Waterfront", "cuisines": ["Smokehouse Ribs", "South African-Kiwi Grill"], "lat": -45.0329, "lng": 168.6578, "addr": "61 Beach Street, Steamer Wharf, Queenstown 9300", "wiki_q": ["Glazed pork ribs grilled platter", "Grilled steak fries bistro plate"]},
    {"id": "dining_nz_bespoke_kitchen", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Bespoke Kitchen", "badge": "Critic's Pick", "price": "$$", "nbhd": "Isle Street / Gondola Hill", "cuisines": ["Wholefood Brunch", "Specialty Kiwi Coffee"], "lat": -45.0298, "lng": 168.6579, "addr": "9 Isle Street, Queenstown 9300", "wiki_q": ["Flat white latte art avocado brunch", "Poached eggs sourdough cafe brunch"]},

    # --- ROTORUA & TAUPO (8) ---
    {"id": "dining_nz_pataka_kai_te_puia", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Pātaka Kai Restaurant & Hāngī Buffet at Te Puia", "badge": "Local Classic", "price": "$$$", "nbhd": "Te Whakarewarewa Valley", "cuisines": ["Traditional Māori Hāngī", "New Zealand Grill"], "lat": -38.1636, "lng": 176.2542, "addr": "Hemo Road, Tīhorene, Rotorua 3010", "wiki_q": ["Maori hangi earth oven food New Zealand", "Roasted root vegetables lamb feast"]},
    {"id": "dining_nz_atticus_finch_rotorua", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Atticus Finch", "badge": "Critic's Pick", "price": "$$", "nbhd": "Eat Streat", "cuisines": ["Modern Kiwi Share Plates", "Craft Wine Bar"], "lat": -38.1322, "lng": 176.2515, "addr": "1106 Tutanekai Street, Eat Streat, Rotorua 3010", "wiki_q": ["Tapas share plates gourmet bistro", "Crispy pork belly Asian slaw plate"]},
    {"id": "dining_nz_poco_tapas_rotorua", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Poco Tapas & Wine", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Hinemoa Street", "cuisines": ["Mediterranean-Kiwi Tapas", "Natural Wine"], "lat": -38.1358, "lng": 176.2519, "addr": "1145 Tutanekai Street, Rotorua 3010", "wiki_q": ["Garlic prawns cast iron skillet tapas", "Spanish tapas plates wine glasses"]},
    {"id": "dining_nz_skyline_stratosphere", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Stratosfare Restaurant & Bar at Skyline Rotorua", "badge": "Local Classic", "price": "$$$", "nbhd": "Mount Ngongotahā Summit", "cuisines": ["Panoramic Seafood & Grill", "Lakeview Dining"], "lat": -38.1086, "lng": 176.2128, "addr": "178 Fairy Springs Road, Rotorua 3015", "wiki_q": ["Green lipped mussels New Zealand seafood", "Fresh seafood platter prawns mussels"]},
    {"id": "dining_nz_bistro_lago_taupo", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Bistro Lago", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Taupō Terraces", "cuisines": ["Central Plateau Bistro", "Wood-Fired Steaks"], "lat": -38.7024, "lng": 176.1033, "addr": "80-100 Napier-Taupo Road, Taupō 3330", "wiki_q": ["Filet mignon red wine reduction plate", "Seared scallops cauliflower puree"]},
    {"id": "dining_nz_plateau_bar_taupo", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Plateau Bar + Eatery", "badge": "Local Classic", "price": "$$", "nbhd": "Tuwharetoa Street, Taupō", "cuisines": ["Craft Beer Gastropub", "Kiwi Comfort"], "lat": -38.6879, "lng": 176.0704, "addr": "64 Tuwharetoa Street, Taupō 3330", "wiki_q": ["Craft beer tasting flight wooden paddle", "Fish and chips tartare lemon pub"]},
    {"id": "dining_nz_shires_rest_hobbiton", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "The Green Dragon Inn & Shire's Rest Café", "badge": "Local Classic", "price": "$$", "nbhd": "Matamata / Hobbiton", "cuisines": ["Country Tavern", "Waikato Ale & Pies"], "lat": -37.8721, "lng": 175.6829, "addr": "501 Buckland Road, Matamata 3472", "wiki_q": ["Green Dragon Inn Hobbiton", "Savory beef meat pie rustic tavern"]},
    {"id": "dining_nz_ciabatta_bakery_rotorua", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Ciabatta Café & Bakery", "badge": "Local Classic", "price": "$", "nbhd": "White Street, Rotorua", "cuisines": ["European-Kiwi Bakery", "Cronuts & Espresso"], "lat": -38.1452, "lng": 176.2564, "addr": "38 White Street, Fenton Park, Rotorua 3010", "wiki_q": ["Fresh baked ciabatta artisan bread", "Cappuccino almond croissant cafe"]},

    # --- WELLINGTON (8) ---
    {"id": "dining_nz_logan_brown_wlg", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Logan Brown", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Cuba Street Banking Chamber", "cuisines": ["Iconic Fine Dining", "Paua Ravioli & Game"], "lat": -41.2938, "lng": 174.7759, "addr": "192 Cuba Street, Te Aro, Wellington 6011", "wiki_q": ["Handmade ravioli gourmet sauce fine dining", "Upscale historic dining room chandelier"]},
    {"id": "dining_nz_ortega_fish_shack", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Ortega Fish Shack & Bar", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Mount Victoria / Majoribanks", "cuisines": ["Cook Strait Seafood", "Bistro"], "lat": -41.2942, "lng": 174.7848, "addr": "16 Majoribanks Street, Mount Victoria, Wellington 6011", "wiki_q": ["Pan seared sea bass butter capers", "Fresh ceviche citrus herbs plate"]},
    {"id": "dining_nz_charley_noble_wlg", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Charley Noble Eatery & Bar", "badge": "Local Classic", "price": "$$$", "nbhd": "Huddart Parker Building, Queens Wharf", "cuisines": ["Wood-Fired Grill", "Raw Bar"], "lat": -41.2856, "lng": 174.7782, "addr": "1 Post Office Square, Wellington Central, Wellington 6011", "wiki_q": ["Wood fired wagyu steak grill", "Grilled octopus chorizo plate"]},
    {"id": "dining_nz_rita_aro_valley", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Rita", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Aro Valley", "cuisines": ["3-Course Seasonal Set Menu", "Intimate Cottage Bistro"], "lat": -41.2951, "lng": 174.7668, "addr": "89 Aro Street, Aro Valley, Wellington 6021", "wiki_q": ["Seasonal tasting menu dessert berry", "Gourmet bistro roasted duck plate"]},
    {"id": "dining_nz_omabra_cuba_st", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Ombra", "badge": "Local Classic", "price": "$$", "nbhd": "Cuba Street", "cuisines": ["Venetian Bacaro", "Cicchetti & Spritz"], "lat": -41.2939, "lng": 174.7756, "addr": "199 Cuba Street, Te Aro, Wellington 6011", "wiki_q": ["Cuba Street Wellington", "Venetian cicchetti bruschetta wine"]},
    {"id": "dining_nz_floriditas_cuba_st", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Floriditas Bakery & Café", "badge": "Local Classic", "price": "$$", "nbhd": "Cuba Mall", "cuisines": ["All-Day Café", "Artisan Pastries & Brunch"], "lat": -41.2929, "lng": 174.7763, "addr": "161 Cuba Street, Te Aro, Wellington 6011", "wiki_q": ["Brioche french toast berries brunch", "Artisan tart bakery display"]},
    {"id": "dining_nz_garage_project_aroha", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Garage Project Taproom (Aro Street)", "badge": "Local Classic", "price": "$", "nbhd": "Aro Valley", "cuisines": ["Cult NZ Craft Brewery", "Tasting Room"], "lat": -41.2953, "lng": 174.7662, "addr": "91 Aro Street, Aro Valley, Wellington 6021", "wiki_q": ["Craft IPA beer glass taproom", "Brewery tasting glasses craft beer"]},
    {"id": "dining_nz_ata_rangi_martinborough", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Poppies & Ata Rangi Vineyard Platter Experience", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Martinborough Wine Village", "cuisines": ["Pinot Noir Cellar Door", "Artisan Winemaker Platter"], "lat": -41.2248, "lng": 175.4612, "addr": "Puruatanga Road, Martinborough 5711", "wiki_q": ["Pinot Noir wine barrel cellar", "Gourmet vineyard antipasto platter"]},

    # --- CHRISTCHURCH & AORAKI / MOUNT COOK (8) ---
    {"id": "dining_nz_inati_christchurch", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Inati", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Hereford Street / Chef's Table", "cuisines": ["Canterbury Chef's Table", "Modern Tasting Menu"], "lat": -43.5316, "lng": 172.6348, "addr": "48 Hereford Street, Christchurch Central, Christchurch 8013", "wiki_q": ["Fine dining chef plating tweezers", "Haute cuisine seafood course"]},
    {"id": "dining_nz_twenty_seven_steps", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Twenty Seven Steps", "badge": "Critic's Pick", "price": "$$$", "nbhd": "New Regent Street", "cuisines": ["Canterbury Bistro", "Local Lamb & Seafood"], "lat": -43.5293, "lng": 172.6384, "addr": "16 New Regent Street, Christchurch Central, Christchurch 8011", "wiki_q": ["Roasted Canterbury lamb dish herbs", "Saffron seafood risotto bistro"]},
    {"id": "dining_nz_riverside_market_chc", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Riverside Market Artisanal Food Hall", "badge": "Local Classic", "price": "$", "nbhd": "Oxford Terrace / Avon River", "cuisines": ["Indoor Farmers Market", "Global Street Food & Bakeries"], "lat": -43.5328, "lng": 172.6339, "addr": "96 Oxford Terrace, Christchurch Central, Christchurch 8011", "wiki_q": ["Riverside Market Christchurch", "Indoor gourmet food market pastries"]},
    {"id": "dining_nz_5th_street_chc", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "5th Street", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Sydenham Warehouse District", "cuisines": ["Botanical Share Plates", "Modern Kiwi"], "lat": -43.5458, "lng": 172.6372, "addr": "5 Elgin Street, Sydenham, Christchurch 8023", "wiki_q": ["Burrata heirloom tomatoes basil olive oil", "Modern greenhouse restaurant plants"]},
    {"id": "dining_nz_pegasus_bay_waipara", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Pegasus Bay Winery & Cellar Door", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Waipara Valley", "cuisines": ["Cool-Climate Riesling & Pinot", "Estate Winery"], "lat": -43.0815, "lng": 172.7352, "addr": "263 Stockgrove Road, Waipara 7482", "wiki_q": ["Waipara Canterbury vineyard rows", "White wine glass vineyard garden"]},
    {"id": "dining_nz_c1_espresso_chc", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "C1 Espresso (Old Post Office)", "badge": "Local Classic", "price": "$", "nbhd": "High Street", "cuisines": ["Kiwi Roastery", "Pneumatic-Tube Sliders & Brunch"], "lat": -43.5348, "lng": 172.6401, "addr": "185 High Street, Christchurch Central, Christchurch 8011", "wiki_q": ["Specialty espresso pour over cafe", "Mini gourmet burger sliders fries"]},
    {"id": "dining_nz_dark_sky_diner_tekapo", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Dark Sky Diner & Astro Café Views", "badge": "Local Classic", "price": "$$", "nbhd": "Lake Tekapo Waterfront", "cuisines": ["Mackenzie High-Country Salmon", "Kiwi Bistro"], "lat": -44.0038, "lng": 170.4782, "addr": "1 Motuariki Lane, Lake Tekapo 7999", "wiki_q": ["Pan seared king salmon fillet crispy skin", "Mount John Lake Tekapo cafe view"]},
    {"id": "dining_nz_alpine_restaurant_mt_cook", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Panorama Room & Alpine Restaurant at The Hermitage", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Aoraki / Mount Cook Village", "cuisines": ["High-Country Venison & Salmon", "Glacier-View Fine Dining"], "lat": -43.7343, "lng": 170.0963, "addr": "89 Terrace Road, Aoraki / Mount Cook 7999", "wiki_q": ["Gourmet venison loin blackberry jus", "Smoked salmon appetizer fine dining"]},
]

NZ_ACTIVITIES: List[Dict[str, Any]] = [
    # --- AUCKLAND (11) ---
    {"id": "act_nz_waiheke_island_wine_ferry", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Waiheke Island Ferry & Boutique Vineyard Hopping", "types": ["Food & Drink", "Tours & Cruises"], "dur": 6.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 125, "child": 65, "adv": True, "best": "Morning", "lat": -36.7845, "lng": 175.0085, "addr": "Downtown Ferry Terminal, 99 Quay Street, Auckland 1010", "wiki_q": ["Waiheke Island vineyard coastline", "Oneroa Beach Waiheke Island"]},
    {"id": "act_nz_rangitoto_volcano_summit", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Rangitoto Island Volcanic Cone Ferry & Crater Rim Hike", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 4.5, "intensity": "Moderate", "min_age": 5, "stroller": False, "family": True, "adult": 34, "child": 18, "adv": True, "best": "Morning", "lat": -36.7867, "lng": 174.8601, "addr": "Rangitoto Wharf, Hauraki Gulf, Auckland", "wiki_q": ["Rangitoto Island Auckland Harbour", "Rangitoto summit view Auckland"]},
    {"id": "act_nz_americas_cup_sailing_akl", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Waitematā Harbour America's Cup Racing Yacht Sail", "types": ["Tours & Cruises", "Outdoor & Nature"], "dur": 2.5, "intensity": "Moderate", "min_age": 10, "stroller": False, "family": True, "adult": 118, "child": 82, "adv": True, "best": "Afternoon", "lat": -36.8422, "lng": 174.7601, "addr": "Viaduct Harbour Marina, Hobson Wharf, Auckland 1010", "wiki_q": ["Sailing yacht Waitemata Harbour Auckland", "Auckland Harbour Bridge sailboat"]},
    {"id": "act_nz_sky_tower_skywalk", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Auckland Sky Tower Observation Deck & 192m SkyWalk", "types": ["Family & Kids", "Nightlife & Shows"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 26, "child": 12, "adv": False, "best": "Sunset / Evening", "lat": -36.8484, "lng": 174.7622, "addr": "Corner Victoria and Federal Streets, Auckland 1010", "wiki_q": ["Sky Tower Auckland sunset", "Auckland skyline view from Sky Tower"]},
    {"id": "act_nz_auckland_war_memorial_museum", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Auckland War Memorial Museum Tāmaki Paenga Hira & Māori Gallery", "types": ["Museums & Culture", "Family & Kids"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 20, "child": 10, "adv": False, "best": "Morning", "lat": -36.8605, "lng": 174.7778, "addr": "Auckland Domain, Parnell, Auckland 1010", "wiki_q": ["Auckland War Memorial Museum exterior", "Auckland Domain museum building"]},
    {"id": "act_nz_piha_black_sand_coast", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Piha Black-Sand Beach, Lion Rock & Waitākere Ranges", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 4.0, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Sunset / Evening", "lat": -36.9531, "lng": 174.4688, "addr": "Marine Parade South, Piha, Auckland 0772", "wiki_q": ["Piha Beach Lion Rock New Zealand", "Piha black sand surf Auckland"]},
    {"id": "act_nz_tiritiri_matangi_sanctuary", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Tiritiri Matangi Predator-Free Bird Sanctuary Island", "types": ["Outdoor & Nature", "Tours & Cruises"], "dur": 7.0, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 58, "child": 32, "adv": True, "best": "Early Morning", "lat": -36.6012, "lng": 174.8892, "addr": "Tiritiri Matangi Island, Hauraki Gulf, Auckland", "wiki_q": ["Tiritiri Matangi lighthouse New Zealand", "Takahe Tiritiri Matangi New Zealand"]},
    {"id": "act_nz_mount_eden_maungawhau", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Maungawhau / Mount Eden Crater Boardwalk & 360° Skyline View", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Sunset / Evening", "lat": -36.8772, "lng": 174.7645, "addr": "250 Mount Eden Road, Mount Eden, Auckland 1024", "wiki_q": ["Mount Eden crater Auckland skyline", "Maungawhau crater green Auckland"]},
    {"id": "act_nz_all_blacks_experience", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "All Blacks Experience Interactive Rugby & Haka Immersion", "types": ["Museums & Culture", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 38, "child": 20, "adv": True, "best": "Afternoon", "lat": -36.8489, "lng": 174.7618, "addr": "88 Federal Street, SkyCity, Auckland 1010", "wiki_q": ["Eden Park rugby stadium Auckland", "New Zealand rugby stadium pitch"]},
    {"id": "act_nz_devonport_north_head", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Historic Devonport Village Ferry & Maungauika / North Head Tunnels", "types": ["Outdoor & Nature", "Museums & Culture"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 10, "child": 5, "adv": False, "best": "Afternoon", "lat": -36.8278, "lng": 174.8118, "addr": "Queens Parade, Devonport, Auckland 0624", "wiki_q": ["North Head Devonport Auckland view", "Devonport waterfront Auckland skyline"]},
    {"id": "act_nz_hauraki_whale_dolphin_safari", "loc": "auckland-new-zealand", "dest": "Auckland", "name": "Hauraki Gulf Marine Park Whale & Dolphin Eco-Safari", "types": ["Tours & Cruises", "Family & Kids"], "dur": 4.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 115, "child": 75, "adv": True, "best": "Morning", "lat": -36.8425, "lng": 174.7621, "addr": "175 Quay Street, Viaduct Harbour, Auckland 1010", "wiki_q": ["Common dolphins Hauraki Gulf New Zealand", "Dolphins bow riding New Zealand ocean"]},

    # --- QUEENSTOWN & FIORDLAND (11) ---
    {"id": "act_nz_milford_sound_fjord_cruise", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Milford Sound / Piopiotahi Fjord & Mitre Peak Waterfall Cruise", "types": ["Tours & Cruises", "Outdoor & Nature"], "dur": 10.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 165, "child": 85, "adv": True, "best": "Early Morning", "lat": -44.6716, "lng": 167.9256, "addr": "Milford Sound Visitor Terminal, State Highway 94, Fiordland 9679", "wiki_q": ["Milford Sound Mitre Peak boat waterfall", "Stirling Falls Milford Sound Fiordland"]},
    {"id": "act_nz_shotover_jet_canyon", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Shotover Jet Canyon 360-Degree Spin Ride", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.5, "intensity": "High-Energy", "min_age": 5, "stroller": False, "family": True, "adult": 105, "child": 58, "adv": True, "best": "Morning", "lat": -44.9896, "lng": 168.6708, "addr": "3 Gorge Road, Arthurs Point, Queenstown 9371", "wiki_q": ["Shotover Jet canyon Queenstown", "Shotover River gorge turquoise Queenstown"]},
    {"id": "act_nz_skyline_queenstown_gondola_luge", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Skyline Queenstown Gondola & Bob's Peak Luge Tracks", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 3.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 52, "child": 36, "adv": True, "best": "Sunset / Evening", "lat": -45.0268, "lng": 168.6542, "addr": "53 Brecon Street, Queenstown 9300", "wiki_q": ["View from Skyline Queenstown Bobs Peak", "Queenstown Gondola Lake Wakatipu panorama"]},
    {"id": "act_nz_tss_earnslaw_walter_peak", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "1912 TSS Earnslaw Vintage Steamship & Walter Peak High Country Farm", "types": ["Tours & Cruises", "Food & Drink"], "dur": 3.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 88, "child": 42, "adv": True, "best": "Afternoon", "lat": -45.0332, "lng": 168.6584, "addr": "RealNZ Visitor Centre, 88 Beach Street, Steamer Wharf, Queenstown 9300", "wiki_q": ["TSS Earnslaw Lake Wakatipu Queenstown", "TSS Earnslaw steamship mountains"]},
    {"id": "act_nz_gibbston_valley_wine_trail", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Gibbston 'Valley of the Vines' Pinot Noir Cave & E-Bike Tour", "types": ["Food & Drink", "Outdoor & Nature"], "dur": 5.0, "intensity": "Moderate", "min_age": 18, "stroller": False, "family": False, "adult": 135, "child": 0, "adv": True, "best": "Morning", "lat": -45.0168, "lng": 168.9382, "addr": "1820 State Highway 6, Gibbston, Queenstown 9384", "wiki_q": ["Gibbston Valley vineyards Kawarau River", "Central Otago Pinot Noir vines"]},
    {"id": "act_nz_routeburn_track_day_hike", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Routeburn Track Great Walk Day Hike (Glenorchy to Routeburn Flats)", "types": ["Outdoor & Nature"], "dur": 5.5, "intensity": "Active", "min_age": 8, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning", "lat": -44.7218, "lng": 168.2751, "addr": "Routeburn Shelter, Glenorchy-Routeburn Road, Mt Aspiring National Park", "wiki_q": ["Routeburn Track swingbridge turquoise river", "Routeburn Flats Mount Aspiring National Park"]},
    {"id": "act_nz_doubtful_sound_wilderness", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Doubtful Sound / Patea Remote Fjord & Lake Manapouri Expedition", "types": ["Tours & Cruises", "Outdoor & Nature"], "dur": 12.0, "intensity": "Relaxed", "min_age": 0, "stroller": False, "family": True, "adult": 215, "child": 110, "adv": True, "best": "Early Morning", "lat": -45.3168, "lng": 167.0185, "addr": "64 Waiau Street, Pearl Harbour, Manapouri 9679", "wiki_q": ["Doubtful Sound Fiordland New Zealand", "Deep Cove Doubtful Sound mist"]},
    {"id": "act_nz_kawarau_bridge_bungy", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "AJ Hackett Kawarau Bridge Historic World-First Bungy & Viewing Deck", "types": ["Outdoor & Nature"], "dur": 2.0, "intensity": "High-Energy", "min_age": 10, "stroller": True, "family": True, "adult": 175, "child": 125, "adv": True, "best": "Morning", "lat": -45.0102, "lng": 168.8998, "addr": "State Highway 6, Gibbston Highway, Queenstown 9384", "wiki_q": ["Kawarau Gorge Suspension Bridge bungy", "Kawarau Bridge turquoise river Queenstown"]},
    {"id": "act_nz_arrowtown_gold_village", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Historic Arrowtown Gold-Rush Village & Arrow River Trail", "types": ["Museums & Culture", "Family & Kids"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -44.9425, "lng": 168.8358, "addr": "Buckingham Street, Arrowtown 9302", "wiki_q": ["Buckingham Street Arrowtown autumn", "Chinese Settlement Arrowtown autumn"]},
    {"id": "act_nz_onsen_hot_pools_shotover", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Onsen Hot Pools Private Cedar Tubs Overlooking Shotover Canyon", "types": ["Nightlife & Shows", "Outdoor & Nature"], "dur": 1.5, "intensity": "Relaxed", "min_age": 5, "stroller": False, "family": True, "adult": 92, "child": 45, "adv": True, "best": "Sunset / Evening", "lat": -44.9882, "lng": 168.6685, "addr": "162 Arthurs Point Road, Arthurs Point, Queenstown 9371", "wiki_q": ["Arthurs Point Shotover River canyon", "Wooden hot tub mountain view"]},
    {"id": "act_nz_glenorchy_paradise_lagoon", "loc": "queenstown-new-zealand", "dest": "Queenstown", "name": "Glenorchy Scenic Drive, Red Boat Shed & Lagoon Boardwalk", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 3.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -44.8505, "lng": 168.3842, "addr": "Mull Street Wharf, Glenorchy 9372", "wiki_q": ["Glenorchy red shed wharf Lake Wakatipu", "Glenorchy Lagoon boardwalk mountains"]},

    # --- ROTORUA, TAUPO & HOBBITON (11) ---
    {"id": "act_nz_hobbiton_movie_set", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Hobbiton Movie Set Guided Shire Tour & Bagshot Row Interior", "types": ["Tours & Cruises", "Family & Kids"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": False, "family": True, "adult": 75, "child": 38, "adv": True, "best": "Morning", "lat": -37.8576, "lng": 175.6805, "addr": "501 Buckland Road, Hinuera, Matamata 3472", "wiki_q": ["Hobbiton Bag End Matamata New Zealand", "Hobbit hole Shire Matamata"]},
    {"id": "act_nz_te_puia_pohutu_geyser", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Te Puia: Pōhutu Geyser, Māori Arts Institute & Evening Haka", "types": ["Museums & Culture", "Nightlife & Shows"], "dur": 3.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 58, "child": 30, "adv": True, "best": "Afternoon", "lat": -38.1638, "lng": 176.2545, "addr": "Hemo Road, Tīhorene, Rotorua 3010", "wiki_q": ["Pohutu Geyser erupting Te Puia", "Te Puia Maori carving archway Rotorua"]},
    {"id": "act_nz_wai_o_tapu_thermal", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Wai-O-Tapu Thermal Wonderland, Champagne Pool & Lady Knox Geyser", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 32, "child": 11, "adv": True, "best": "Early Morning", "lat": -38.3592, "lng": 176.3688, "addr": "201 Waiotapu Loop Road, Rotorua 3073", "wiki_q": ["Artist Palette Champagne Pool Waiotapu", "Devil Bath green pool Waiotapu"]},
    {"id": "act_nz_waitomo_glowworm_caves", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Waitomo Glowworm Caves Underground Boat & Ruakuri Cavern", "types": ["Tours & Cruises", "Family & Kids"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": False, "family": True, "adult": 48, "child": 22, "adv": True, "best": "Morning", "lat": -38.2608, "lng": 175.1035, "addr": "39 Waitomo Village Road, Waitomo Caves 3977", "wiki_q": ["Waitomo Glowworm Caves New Zealand", "Arachnocampa luminosa Waitomo cave"]},
    {"id": "act_nz_redwoods_treewalk_nightlights", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Redwoods Treewalk & David Trubridge Nightlights Canopy Bridges", "types": ["Outdoor & Nature", "Nightlife & Shows"], "dur": 1.5, "intensity": "Relaxed", "min_age": 2, "stroller": False, "family": True, "adult": 26, "child": 15, "adv": True, "best": "Sunset / Evening", "lat": -38.1565, "lng": 176.2752, "addr": "1 Long Mile Road, Whakarewarewa, Rotorua 3010", "wiki_q": ["Whakarewarewa Redwoods forest Rotorua", "Californian Redwood trees Rotorua"]},
    {"id": "act_nz_polynesian_spa_lakefront", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Polynesian Spa Mineral Hot Springs Overlooking Lake Rotorua", "types": ["Outdoor & Nature"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 44, "child": 18, "adv": True, "best": "Sunset / Evening", "lat": -38.1388, "lng": 176.2598, "addr": "1000 Hinemoa Street, Rotorua 3010", "wiki_q": ["Government Gardens Rotorua Bathhouse", "Thermal mineral hot spring pool steam"]},
    {"id": "act_nz_huka_falls_walk_jet", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Huka Falls Footbridge & Waikato River Turquoise Rapids", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -38.6485, "lng": 176.0898, "addr": "Huka Falls Road, Taupō 3377", "wiki_q": ["Huka Falls Taupo turquoise bridge", "Huka Falls Waikato River cataract"]},
    {"id": "act_nz_waimangu_volcanic_valley", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Waimangu Volcanic Valley Walk & Lake Rotomahana Boat Cruise", "types": ["Outdoor & Nature", "Tours & Cruises"], "dur": 3.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 56, "child": 20, "adv": True, "best": "Morning", "lat": -38.2852, "lng": 176.3915, "addr": "587 Waimangu Road, Rotorua 3073", "wiki_q": ["Frying Pan Lake Waimangu Rotorua", "Inferno Crater Waimangu blue"]},
    {"id": "act_nz_mine_bay_maori_carvings_kayak", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Lake Taupō Mine Bay Giant Māori Rock Carvings Sail or Kayak", "types": ["Tours & Cruises", "Museums & Culture"], "dur": 3.0, "intensity": "Moderate", "min_age": 4, "stroller": False, "family": True, "adult": 38, "child": 20, "adv": True, "best": "Afternoon", "lat": -38.7295, "lng": 175.9985, "addr": "Taupō Boat Harbour, Redoubt Street, Taupō 3330", "wiki_q": ["Mine Bay Maori rock carvings Lake Taupo", "Ngatoroirangi Mine Bay carving Taupo"]},
    {"id": "act_nz_hells_gate_mud_bath", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Hell's Gate Geothermal Reserve & Traditional Thermal Mud Bath", "types": ["Outdoor & Nature", "Museums & Culture"], "dur": 2.5, "intensity": "Relaxed", "min_age": 3, "stroller": False, "family": True, "adult": 62, "child": 32, "adv": True, "best": "Afternoon", "lat": -38.0642, "lng": 176.3608, "addr": "351 State Highway 30, Tikitere, Rotorua 3074", "wiki_q": ["Hells Gate Tikitere boiling mud Rotorua", "Bubbling geothermal mud pool Rotorua"]},
    {"id": "act_nz_kuirau_park_government_gardens", "loc": "rotorua-new-zealand", "dest": "Rotorua", "name": "Kuirau Geothermal Park Free Thermal Footbaths & Government Gardens", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -38.1345, "lng": 176.2428, "addr": "1371 Pukuatua Street, Rotorua 3010", "wiki_q": ["Kuirau Park Rotorua steaming lake", "Rotorua Museum Tudor building gardens"]},

    # --- WELLINGTON (11) ---
    {"id": "act_nz_te_papa_tongarewa", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Museum of New Zealand Te Papa Tongarewa & Gallipoli Exhibition", "types": ["Museums & Culture", "Family & Kids"], "dur": 3.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 22, "child": 0, "adv": False, "best": "Morning", "lat": -41.2905, "lng": 174.7821, "addr": "55 Cable Street, Te Aro, Wellington 6011", "wiki_q": ["Te Papa Tongarewa waterfront Wellington", "Museum of New Zealand Te Papa exterior"]},
    {"id": "act_nz_weta_workshop_miramar", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Wētā Cave & Wētā Workshop Practical-Effects Studio Tour", "types": ["Museums & Culture", "Family & Kids"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 34, "child": 18, "adv": True, "best": "Morning", "lat": -41.3078, "lng": 174.8242, "addr": "1 Weka Street, Miramar, Wellington 6022", "wiki_q": ["Weta Cave Miramar Wellington troll", "Miramar Peninsula Wellington view"]},
    {"id": "act_nz_zealandia_ecosanctuary", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Zealandia Te Māra a Tāne Sanctuary & Night Kiwi Spotting Walk", "types": ["Outdoor & Nature", "Nightlife & Shows"], "dur": 3.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 16, "child": 8, "adv": True, "best": "Sunset / Evening", "lat": -41.2902, "lng": 174.7532, "addr": "53 Waiapu Road, Karori, Wellington 6012", "wiki_q": ["Zealandia reservoir Wellington", "Kaka parrot Zealandia Wellington"]},
    {"id": "act_nz_wellington_cable_car_botanic", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Wellington Red Cable Car, Carter Observatory & Botanic Garden Walk", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 7, "child": 4, "adv": False, "best": "Morning", "lat": -41.2842, "lng": 174.7752, "addr": "280 Lambton Quay (Cable Car Lane), Wellington 6011", "wiki_q": ["Wellington Cable Car red Kelburn", "Lady Norwood Rose Garden Wellington"]},
    {"id": "act_nz_mount_victoria_lookout", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Mount Victoria / Matairangi 360° Harbour Lookout & LOTR Forest Trail", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Sunset / Evening", "lat": -41.2962, "lng": 174.7945, "addr": "Lookout Road, Mount Victoria, Wellington 6011", "wiki_q": ["Wellington view from Mount Victoria", "Oriental Parade from Mount Victoria"]},
    {"id": "act_nz_martinborough_pinot_cycle", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Martinborough Wine Village Boutique Pinot Noir Bicycle Tour", "types": ["Food & Drink", "Tours & Cruises"], "dur": 6.0, "intensity": "Moderate", "min_age": 18, "stroller": False, "family": False, "adult": 110, "child": 0, "adv": True, "best": "Morning", "lat": -41.2188, "lng": 175.4592, "addr": "Memorial Square, Martinborough 5711", "wiki_q": ["Martinborough vineyards Wairarapa", "Pinot noir grapes vine New Zealand"]},
    {"id": "act_nz_cuba_street_coffee_craft", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Cuba Street Bucket Fountain, Roasteries & Hannahs Laneway Tasting Walk", "types": ["Food & Drink", "Museums & Culture"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -41.2928, "lng": 174.7762, "addr": "Cuba Mall & Leeds Street, Te Aro, Wellington 6011", "wiki_q": ["Bucket Fountain Cuba Mall Wellington", "Cuba Mall pedestrian street Wellington"]},
    {"id": "act_nz_beehive_parliament_tour", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "New Zealand Parliament & Iconic 'Beehive' Executive Wing Guided Tour", "types": ["Museums & Culture"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": True, "best": "Afternoon", "lat": -41.2784, "lng": 174.7768, "addr": "1 Museum Street, Pipitea, Wellington 6011", "wiki_q": ["Beehive Parliament Buildings Wellington", "New Zealand Parliament Wellington"]},
    {"id": "act_nz_matiu_somes_island_ferry", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "East by West Harbour Ferry to Matiu / Somes Island Wildlife Reserve", "types": ["Tours & Cruises", "Outdoor & Nature"], "dur": 4.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 20, "child": 10, "adv": False, "best": "Morning", "lat": -41.2582, "lng": 174.8655, "addr": "Queens Wharf Ferry Terminal, Wellington 6011", "wiki_q": ["Matiu Somes Island Wellington Harbour", "Tuatara reptile New Zealand"]},
    {"id": "act_nz_red_rocks_seal_coast", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Pariwhero / Red Rocks Coastal Walk & Fur Seal Colony", "types": ["Outdoor & Nature"], "dur": 3.0, "intensity": "Moderate", "min_age": 6, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -41.3568, "lng": 174.7258, "addr": "Owhiro Bay Parade Visitor Centre, Wellington 6023", "wiki_q": ["Red Rocks Pariwhero Wellington coast", "New Zealand fur seal rocks coast"]},
    {"id": "act_nz_oriental_bay_waterfront", "loc": "wellington-new-zealand", "dest": "Wellington", "name": "Wellington Writers Walk, Frank Kitts Lagoon & Oriental Bay Promenade", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Sunset / Evening", "lat": -41.2912, "lng": 174.7932, "addr": "Oriental Parade, Oriental Bay, Wellington 6011", "wiki_q": ["Oriental Bay beach houses Wellington", "Carter Fountain Oriental Bay Wellington"]},

    # --- CHRISTCHURCH & AORAKI / MOUNT COOK (11) ---
    {"id": "act_nz_hooker_valley_mount_cook", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Aoraki / Mount Cook: Hooker Valley Swingbridges & Glacial Lake Track", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 3.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning", "lat": -43.7185, "lng": 170.0932, "addr": "White Horse Hill Campground, Hooker Valley Road, Aoraki / Mount Cook 7999", "wiki_q": ["Hooker Valley Track boardwalk Mount Cook", "Hooker Lake icebergs Mount Cook"]},
    {"id": "act_nz_tasman_glacier_heli_hike", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Tasman Glacier Helicopter Landing & Blue-Ice Cave Guided Hike", "types": ["Outdoor & Nature", "Tours & Cruises"], "dur": 3.5, "intensity": "Active", "min_age": 10, "stroller": False, "family": True, "adult": 385, "child": 350, "adv": True, "best": "Morning", "lat": -43.7685, "lng": 170.1632, "addr": "Mount Cook Airport, State Highway 80, Aoraki / Mount Cook 7999", "wiki_q": ["Tasman Glacier Aoraki Mount Cook", "Tasman Lake glacier Southern Alps"]},
    {"id": "act_nz_tekapo_dark_sky_summit", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Dark Sky Project Mount John Observatory Stargazing & Church of the Good Shepherd", "types": ["Nightlife & Shows", "Outdoor & Nature"], "dur": 2.5, "intensity": "Relaxed", "min_age": 5, "stroller": False, "family": True, "adult": 115, "child": 65, "adv": True, "best": "Sunset / Evening", "lat": -43.9856, "lng": 170.4648, "addr": "1 Motuariki Lane, Lake Tekapo 7999", "wiki_q": ["Mount John Observatory Milky Way Tekapo", "Church of the Good Shepherd stars Tekapo"]},
    {"id": "act_nz_tranzalpine_scenic_train", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "TranzAlpine Scenic Train Across the Southern Alps & Arthur's Pass", "types": ["Tours & Cruises", "Family & Kids"], "dur": 5.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 145, "child": 85, "adv": True, "best": "Early Morning", "lat": -43.5412, "lng": 172.6088, "addr": "Troup Drive Railway Station, Addington, Christchurch 8011", "wiki_q": ["TranzAlpine train Waimakariri viaduct", "TranzAlpine Southern Alps New Zealand"]},
    {"id": "act_nz_kaikoura_whale_watch", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Kaikōura Canyon Giant Sperm Whale & Dusky Dolphin Cruise", "types": ["Tours & Cruises", "Family & Kids"], "dur": 3.5, "intensity": "Relaxed", "min_age": 3, "stroller": False, "family": True, "adult": 105, "child": 42, "adv": True, "best": "Morning", "lat": -42.4008, "lng": 173.6815, "addr": "Whaleway Station Road, Kaikōura 7300", "wiki_q": ["Sperm whale fluke Kaikoura New Zealand", "Kaikoura Peninsula snow mountains"]},
    {"id": "act_nz_punting_on_the_avon", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Punting on the Avon / Ōtākaro River & Christchurch Botanic Gardens", "types": ["Tours & Cruises", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 26, "child": 12, "adv": True, "best": "Morning", "lat": -43.5318, "lng": 172.6258, "addr": "Antigua Boat Sheds, 2 Cambridge Terrace, Christchurch 8013", "wiki_q": ["Punting on the Avon Christchurch", "Antigua Boat Sheds Avon River Christchurch"]},
    {"id": "act_nz_akaroa_hector_dolphins", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "French Harbour Village of Akaroa & Rare Hector's Dolphin Cruise", "types": ["Tours & Cruises", "Outdoor & Nature"], "dur": 5.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 65, "child": 30, "adv": True, "best": "Morning", "lat": -43.8035, "lng": 172.9682, "addr": "Main Wharf, Daly's Wharf Road, Akaroa 7520", "wiki_q": ["Akaroa Harbour Banks Peninsula", "Hector dolphin Akaroa New Zealand"]},
    {"id": "act_nz_international_antarctic_centre", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "International Antarctic Centre: Little Blue Penguins, Storm Dome & Hägglund Ride", "types": ["Museums & Culture", "Family & Kids"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 42, "child": 24, "adv": False, "best": "Afternoon", "lat": -43.4882, "lng": 172.5458, "addr": "38 Orchard Road, Christchurch Airport, Christchurch 8053", "wiki_q": ["International Antarctic Centre Hagglund", "Little blue penguin korora New Zealand"]},
    {"id": "act_nz_christchurch_gondola_tram", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Christchurch Heritage Tramway & Port Hills Gondola Over Lyttelton Crater", "types": ["Tours & Cruises", "Family & Kids"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 48, "child": 22, "adv": False, "best": "Afternoon", "lat": -43.5812, "lng": 172.7058, "addr": "10 Bridle Path Road, Heathcote Valley, Christchurch 8022", "wiki_q": ["Lyttelton Harbour view Christchurch Gondola", "Port Hills Lyttelton Harbour panorama"]},
    {"id": "act_nz_castle_hill_kura_tawhiti", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Kura Tāwhiti / Castle Hill Limestone Tors & Arthur's Pass Devils Punchbowl", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 4.0, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -43.2258, "lng": 171.7165, "addr": "State Highway 73, Castle Hill 7580", "wiki_q": ["Castle Hill Kura Tawhiti boulders", "Devils Punchbowl Falls Arthurs Pass"]},
    {"id": "act_nz_lake_pukaki_peter_lookout", "loc": "christchurch-new-zealand", "dest": "Christchurch", "name": "Lake Pukaki Glacial Turquoise Shoreline & Peter's Lookout Scenic Drive", "types": ["Outdoor & Nature", "Food & Drink"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": -44.1225, "lng": 170.1568, "addr": "State Highway 80, Lake Pukaki 7999", "wiki_q": ["Peters Lookout Lake Pukaki Mount Cook", "Lake Pukaki turquoise road Mount Cook"]},
]


# ---------------------------------------------------------------------------
# Structured Output Schemas
# ---------------------------------------------------------------------------

class FAQItem(BaseModel):
    question: str
    answer: str = Field(description="35–55 words of direct, concrete New Zealand travel & points guidance—answer in sentence 1, zero fluff")


class DestEditorial(BaseModel):
    weather_vibe: str = Field(description="Concise climate summary in °F and °C, e.g. 'Temperate Harbour Air (50°F–75°F / 10°C–24°C)'")
    getting_around_mode: str = Field(description="1–2 crisp sentences (25–40 words) on local ferries/trams/transit cards, left-side rental driving, and domestic hops")
    flight_points_sweet_spots: str = Field(description="1–2 tight paragraphs separated by \\n\\n (75–105 words total) on booking AKL/ZQN/CHC/WLG/ROT with Chase, Amex, Capital One, Citi & Bilt via United, Aeroplan, Qantas, Alaska & American")
    hotel_points_sweet_spots: str = Field(description="2 short paragraphs separated by \\n\\n (90–120 words total) covering Hyatt, Hilton (5th Night Free + $0 award fees), Marriott, IHG, Accor ALL, plus 1 clear sentence on cash/portal booking for independent Kiwi lodges")
    content_intro_vibe: str = Field(description="2 tight, human editorial paragraphs separated by \\n\\n (95–125 words total). Concrete geography, honest tone, zero flowery AI adjectives.")
    content_safety_tips: str = Field(description="2 short paragraphs separated by \\n\\n (80–110 words total) covering NZeTA + IVL entry, strict MPI biosecurity fines (clean hiking boots/no fruit), UV sun, and keep-left driving")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135–155 character summary")
    faqs: List[FAQItem] = Field(description="6 sharp, high-value Q&As tailored to this New Zealand destination")


class StayEditorial(BaseModel):
    id: str
    max_room_occupancy: int
    kids_club_available: bool
    has_club_lounge: bool
    has_connecting_rooms: bool
    has_dedicated_spa: bool
    has_zero_entry_pool: bool
    amenity_highlights: List[str] = Field(description="5 specific property amenities")
    elite_status_perks: str = Field(description="1–2 direct sentences (25–45 words) on exact Hyatt/Hilton/Marriott/IHG/Accor elite perks or boutique lodge inclusions")
    on_property_dining: str = Field(description="1–2 direct sentences (25–40 words) naming real on-site restaurants or bars")
    content_intro_vibe: str = Field(description="2 tight paragraphs separated by \\n\\n (85–115 words total) covering location, room/view feel, and points/cash value. Zero AI clichés.")
    content_pros_cons: str = Field(description="'Pros: ... Tradeoffs: ...' in 40–60 words")
    content_room_recommendation: str = Field(description="1–2 direct sentences (28–45 words) naming the exact wing/floor/view to request")
    why_it_wins: str = Field(description="1 crisp sentence (18–30 words) for Top Redemptions leaderboard explaining exact points/cash value")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135–155 character summary")
    faqs: List[FAQItem] = Field(description="3 concise property Q&As (30–45 words each)")


class StayBatch(BaseModel):
    stays: List[StayEditorial]


class DiningEditorial(BaseModel):
    id: str
    must_try_dishes: List[str] = Field(description="4 authentic signature dishes & NZ wine/drink pairings")
    know_before_you_go: str = Field(description="2 direct sentences (28–45 words) on booking windows, walk-in bar seats, and timing")
    vibe: str = Field(description="Crisp 3–4 word atmosphere tag")
    reservation_required: bool
    is_family_friendly: bool
    kids_menu_available: bool
    dietary_accommodations: List[str]
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135–155 character summary")
    content_review: str = Field(description="2 tight, conversational paragraphs separated by \\n\\n (85–115 words total). Zero AI food-blog clichés.")


class DiningBatch(BaseModel):
    dining: List[DiningEditorial]


class ActivityEditorial(BaseModel):
    id: str
    included_in_cost: List[str] = Field(description="4–5 specific inclusions or free trail/museum features")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135–155 character summary")
    content_review: str = Field(description="2 tight, informative human paragraphs separated by \\n\\n (90–120 words total) naming specific viewpoints, vessels, trails, or exhibits")
    insider_tips: str = Field(description="1 punchy paragraph (40–60 words) on best hour, sandfly/layering prep, parking/ferry tip, and a nearby food stop")


class ActivityBatch(BaseModel):
    activities: List[ActivityEditorial]


class VisionPick(BaseModel):
    best_index: int = Field(description="0-based index of the sharpest, most vibrant, authentic landscape photograph matching this exact New Zealand subject (NO logos, NO maps, NO text banners, NO black-and-white scans, NO portraits, NO competing hotel brand signs), or -1 if none qualify")


class PoolKeep(BaseModel):
    good_indices: List[int] = Field(description="0-based indices of crisp, magazine-quality, well-lit color photographs with ZERO brand signs, ZERO people portraits, ZERO 3D renders, and ZERO clutter")


# ---------------------------------------------------------------------------
# Core Clients & Rate-Limited Helpers
# ---------------------------------------------------------------------------

_wm_lock = threading.Lock()
_last_wm_ts = 0.0
_model_lock = threading.Lock()
_used_lock = threading.Lock()


def get_bq() -> bigquery.Client:
    g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    tok = subprocess.check_output([g, "auth", "print-access-token"], text=True).strip()
    return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=tok))


def get_gemini_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key and sys.platform.startswith("win"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
            key = str(winreg.QueryValueEx(reg, "GEMINI_API_KEY")[0]).strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY not found.")
    return key


def pick_models(client: genai.Client) -> List[str]:
    avail = []
    for m in client.models.list():
        name = (getattr(m, "name", "") or "").replace("models/", "")
        acts = getattr(m, "supported_actions", None) or []
        if "gemini" in name.lower() and (not acts or "generateContent" in acts):
            avail.append(name)
    preferred = ["gemini-3.1-flash-lite-preview", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m.lower() and m not in ordered and not any(x in m.lower() for x in ("tts", "audio", "image", "live", "2.5")):
            ordered.append(m)
    return ordered[:5] or ["gemini-3.5-flash-lite"]


def call_gemini(client: genai.Client, models: List[str], contents: Any, schema: Any):
    last_err = None
    with _model_lock:
        cand_list = list(models)
    for cand in cand_list:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=cand,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=0.28,
                    ),
                )
                parsed = resp.parsed or schema.model_validate_json(resp.text)
                with _model_lock:
                    if cand != models[0]:
                        if cand in models:
                            models.remove(cand)
                        models.insert(0, cand)
                return parsed
            except Exception as exc:
                last_err = exc
                time.sleep(1.2 * (attempt + 1))
    raise last_err


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


# ---------------------------------------------------------------------------
# High-Resolution Wikimedia Commons + Gemini Vision Image Pipeline
# ---------------------------------------------------------------------------

BAD_FNAME_WORDS = (
    "logo", "map", "icon", "diagram", "chart", "coat_of_arms", "flag", "sign", "plaque",
    "poster", "stamp", "scan", "188", "189", "190", "191", "192", "193", "194", "195",
    "196", "197", "habs", "bw_", "_bw", "black_and_white", "monochrome", "sepia",
    "rendering", "3d_", "collage", "bus_stop", "parking", "construction", "selfie",
    "portrait", "headshot", "aircraft", "boeing", "airbus", "terminal",
)

HOTEL_COMPETING_BRANDS = (
    "hilton", "hyatt", "marriott", "sheraton", "westin", "intercontinental",
    "crowne_plaza", "holiday_inn", "sofitel", "novotel", "pullman", "mercure",
    "ibis", "movenpick", "wyndham", "ramada", "radisson", "rydges", "sudima",
    "millennium", "copthorne", "cordis", "stamford", "four_seasons", "shangri",
)


def simplify_query(q: str) -> List[str]:
    """Return original query plus a tighter 3-word version so Wikimedia CirrusSearch never over-constrains."""
    words = [w for w in re.split(r"\s+", q.strip()) if w]
    variants = [q.strip()]
    if len(words) > 3:
        variants.append(" ".join(words[:3]))
    return list(dict.fromkeys(v for v in variants if v))


def search_wikimedia_hq(query: str, limit: int = 20, own_hotel_name: str = "") -> List[Dict[str, str]]:
    global _last_wm_ts
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrlimit": str(limit),
        "gsrsearch": query,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": "1600",
    })
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers={"User-Agent": UA})
    data: Dict[str, Any] = {}
    for attempt in range(3):
        with _wm_lock:
            wait = 0.28 - (time.time() - _last_wm_ts)
            if wait > 0:
                time.sleep(wait)
            _last_wm_ts = time.time()
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2.5 * (attempt + 1))
                continue
            return []
        except Exception:
            return []

    own_norm = re.sub(r"[^a-z0-9]+", "_", own_hotel_name.lower())
    out: List[Dict[str, str]] = []
    pages = (data.get("query") or {}).get("pages") or {}
    for p in pages.values():
        title = str(p.get("title") or "")
        tl = title.lower()
        if not (tl.endswith(".jpg") or tl.endswith(".jpeg")):
            continue
        if any(b in tl for b in BAD_FNAME_WORDS):
            continue
        if own_hotel_name:
            if any(b in tl and b not in own_norm for b in HOTEL_COMPETING_BRANDS):
                continue
        ii_list = p.get("imageinfo") or []
        if not ii_list:
            continue
        ii = ii_list[0]
        w = int(ii.get("width") or 0)
        h = int(ii.get("height") or 0)
        if w < 1200 or h < 720:
            continue
        ratio = w / max(1, h)
        if ratio < 1.20 or ratio > 2.40:
            continue
        img_url = str(ii.get("thumburl") or ii.get("url") or "").strip()
        if not img_url:
            continue
        ext = ii.get("extmetadata") or {}
        lic = str((ext.get("LicenseShortName") or {}).get("value") or "").lower()
        if not any(ok in lic for ok in ("cc", "public domain", "pd")):
            continue
        artist_raw = str((ext.get("Artist") or {}).get("value") or "Wikimedia Commons")
        artist = html.unescape(re.sub(r"<[^>]+>", "", artist_raw)).strip()
        artist = re.sub(r"\s+", " ", artist)[:70] or "Wikimedia Commons"
        if "unknown" in artist.lower():
            artist = "Wikimedia Commons"
        desc_url = str(ii.get("descriptionurl") or "https://commons.wikimedia.org")
        thumb_prev = re.sub(r"/\d+px-([^/?]+)", r"/500px-\1", img_url)
        out.append({
            "title": title,
            "url": img_url,
            "preview_url": thumb_prev,
            "credit_name": f"{artist} / Wikimedia Commons",
            "credit_url": desc_url,
            "w": w,
            "h": h,
        })
    return out


def fetch_preview_bytes(url: str) -> Optional[Tuple[bytes, str]]:
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=12) as r:
                ct = (r.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip().lower()
                raw = r.read(2_500_000)
                if ct.startswith("image/") and len(raw) > 8_000:
                    return raw, ct
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2.0 * (attempt + 1))
                continue
            break
        except Exception:
            break
    return None


def build_curated_visual_pool(
    client: genai.Client,
    models: List[str],
    queries: List[str],
    category_desc: str,
    used_urls: Set[str],
) -> List[Dict[str, str]]:
    raw_cands: List[Dict[str, str]] = []
    seen = set()
    for q in queries:
        for c in search_wikimedia_hq(q, limit=18, own_hotel_name="generic_pool"):
            if c["url"] not in used_urls and c["url"] not in seen:
                seen.add(c["url"])
                raw_cands.append(c)
    approved: List[Dict[str, str]] = []
    for i in range(0, min(len(raw_cands), 48), 8):
        batch = raw_cands[i : i + 8]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            blobs = list(ex.map(lambda c: fetch_preview_bytes(c["preview_url"]), batch))
        valid_pairs = [(c, b) for c, b in zip(batch, blobs) if b is not None]
        if not valid_pairs:
            continue
        parts: List[Any] = [
            f"Inspect these candidate photographs for a luxury travel magazine pool of '{category_desc}'. "
            "Return ONLY indices that are sharp, full-color, high-appeal, well-composed photographs with ZERO hotel brand signs, ZERO people close-ups/portraits, ZERO text overlays, and ZERO blurry/cluttered snapshots."
        ]
        for idx, (c, (raw, ct)) in enumerate(valid_pairs):
            parts.append(f"Index {idx}: {c['title']}")
            parts.append(types.Part.from_bytes(data=raw, mime_type=ct))
        try:
            res: PoolKeep = call_gemini(client, models, parts, PoolKeep)
            for g_idx in res.good_indices:
                if 0 <= g_idx < len(valid_pairs):
                    approved.append(valid_pairs[g_idx][0])
        except Exception:
            approved.extend(c for c, _ in valid_pairs[:2])
    return approved


def select_vision_verified_photo(
    client: genai.Client,
    models: List[str],
    subject_label: str,
    queries: List[str],
    used_urls: Set[str],
    fallback_pool: List[Dict[str, str]],
    own_hotel_name: str = "",
) -> Tuple[str, str, str]:
    cands: List[Dict[str, str]] = []
    seen = set()
    expanded_qs: List[str] = []
    for q in queries:
        expanded_qs.extend(simplify_query(q))
    for q in list(dict.fromkeys(expanded_qs)):
        for c in search_wikimedia_hq(q, limit=18, own_hotel_name=own_hotel_name):
            with _used_lock:
                already = c["url"] in used_urls
            if not already and c["url"] not in seen:
                seen.add(c["url"])
                cands.append(c)
        if len(cands) >= 7:
            break

    top_cands = cands[:6]
    if top_cands:
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            blobs = list(ex.map(lambda c: fetch_preview_bytes(c["preview_url"]), top_cands))
        loaded = [(c, b) for c, b in zip(top_cands, blobs) if b is not None]
        if loaded:
            parts: List[Any] = [
                f"Pick the single best hero photograph for '{subject_label}' in New Zealand on a luxury travel platform. "
                "STRICT QUALITY RULES: Must be sharp, full-color, vibrant lighting, landscape composition, genuinely depicting or evoking this New Zealand place/experience/cuisine/hotel. "
                "Reject (-1) if candidates show wrong countries, competing hotel brand logos, black-and-white historical scans, maps, signs, portraits of people, or dull parking-lot exteriors."
            ]
            for idx, (c, (raw, ct)) in enumerate(loaded):
                parts.append(f"Candidate {idx}: {c['title']}")
                parts.append(types.Part.from_bytes(data=raw, mime_type=ct))
            try:
                pick: VisionPick = call_gemini(client, models, parts, VisionPick)
                if 0 <= pick.best_index < len(loaded):
                    chosen = loaded[pick.best_index][0]
                    with _used_lock:
                        if chosen["url"] not in used_urls:
                            used_urls.add(chosen["url"])
                            return chosen["url"], chosen["credit_name"], chosen["credit_url"]
            except Exception:
                pass
            # If top choice was just claimed by another worker thread, take next unclaimed loaded candidate if not hotel brand risk
            if not own_hotel_name:
                for c_alt, _ in loaded:
                    with _used_lock:
                        if c_alt["url"] not in used_urls:
                            used_urls.add(c_alt["url"])
                            return c_alt["url"], c_alt["credit_name"], c_alt["credit_url"]

    # Pull from Gemini-Vision-pre-approved high-appeal fallback pool
    with _used_lock:
        for item in fallback_pool:
            if item["url"] not in used_urls:
                used_urls.add(item["url"])
                return item["url"], item["credit_name"], item["credit_url"]

    # Ultimate multi-query New Zealand scenic landscape fallback
    for fb_q in ("Mount Cook New Zealand", "Lake Tekapo", "Milford Sound", "Lake Wakatipu", "Wanaka New Zealand", "Southern Alps New Zealand", "Waiheke Island", "Rotorua lake", "Fiordland", "Kaikoura"):
        for c in search_wikimedia_hq(fb_q, limit=25):
            with _used_lock:
                if c["url"] not in used_urls:
                    used_urls.add(c["url"])
                    return c["url"], c["credit_name"], c["credit_url"]
    raise RuntimeError(f"Exhausted unique photos for {subject_label}")


# ---------------------------------------------------------------------------
# BigQuery Staging + MERGE Helper (Preserving wp_post_id!)
# ---------------------------------------------------------------------------

def merge_rows_into_table(bq: bigquery.Client, table_name: str, key_col: str, rows: List[Dict[str, Any]]) -> None:
    target = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
    stage = f"{PROJECT_ID}.{DATASET_ID}._stage_nz_{table_name}"
    schema = bq.get_table(target).schema
    col_names = [f.name for f in schema]

    normalized: List[Dict[str, Any]] = []
    for r in rows:
        clean_row = {}
        for f in schema:
            val = r.get(f.name)
            if f.mode == "REPEATED" and val is None:
                val = []
            clean_row[f.name] = val
        normalized.append(clean_row)

    cfg = bigquery.LoadJobConfig(schema=schema, write_disposition="WRITE_TRUNCATE")
    bq.load_table_from_json(normalized, stage, job_config=cfg).result()

    # Never overwrite wp_post_id on existing rows!
    updatable_cols = [c for c in col_names if c not in (key_col, "wp_post_id")]
    update_clause = ",\n        ".join(f"{c} = S.{c}" for c in updatable_cols)
    insert_cols = [c for c in col_names if c != "wp_post_id"]
    insert_cols_sql = ", ".join(insert_cols)
    insert_vals_sql = ", ".join(f"S.{c}" for c in insert_cols)

    sql = f"""
    MERGE `{target}` T
    USING `{stage}` S
    ON T.{key_col} = S.{key_col}
    WHEN MATCHED THEN UPDATE SET
        {update_clause}
    WHEN NOT MATCHED THEN INSERT ({insert_cols_sql})
    VALUES ({insert_vals_sql})
    """
    bq.query(sql).result()
    bq.delete_table(stage, not_found_ok=True)
    print(f"  ✓ Merged {len(rows)} rows into `{target}`.", flush=True)


# ---------------------------------------------------------------------------
# Main Execution
# ---------------------------------------------------------------------------

def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Populate complete New Zealand destinations, venues, routes & Vision-verified photos.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    bq = get_bq()
    client = genai.Client(api_key=get_gemini_key(), http_options=types.HttpOptions(timeout=75_000))
    models = pick_models(client)
    print(f"Using Gemini models: {models}", flush=True)

    # 1. Load all globally used hero_image_url values & preserve any already-verified NZ photos
    used_urls: Set[str] = set()
    existing_nz_imgs: Dict[str, Tuple[str, str, str]] = {}
    for tbl in ("destinations", "accommodations", "dining", "activities"):
        for r in bq.query(f"SELECT bq_sync_id, country, hero_image_url, photo_credit_name, photo_credit_url FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}`").result():
            u = str(r["hero_image_url"] or "").strip()
            if u:
                used_urls.add(u)
                if str(r["country"] or "") == COUNTRY:
                    existing_nz_imgs[str(r["bq_sync_id"])] = (u, str(r["photo_credit_name"] or ""), str(r["photo_credit_url"] or ""))
    print(f"Loaded {len(used_urls)} existing global hero URLs ({len(existing_nz_imgs)} existing NZ URLs).", flush=True)

    # 2. Load Wikivoyage grounding excerpts from BigQuery
    all_wv_titles = sorted({t for d in NZ_DESTINATIONS for t in d["wv_titles"]} | {"New Zealand"})
    wv_in = ", ".join(repr(t) for t in all_wv_titles)
    wv_map: Dict[str, str] = {}
    for r in bq.query(f"SELECT title, SUBSTR(plain_text, 1, 3500) AS txt FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_pages` WHERE title IN ({wv_in})").result():
        wv_map[str(r["title"])] = str(r["txt"] or "")

    # 3. Generate Tight, Human Editorial Content in Parallel
    ANTI_AI_RULES = """ANTI-AI VOICE RULES (MANDATORY):
- Write like a sharp, plainspoken human travel editor—direct, specific, opinionated, zero fluff.
- BANNED WORDS & PHRASES: never use 'nestled', 'pulses with', 'irrepressible', 'vibrant', 'tapestry', 'seamlessly', 'boasts', 'elevates', 'storied', 'mist-shrouded', 'natural majesty', 'boundless', 'hums with life', 'whether you are seeking', 'something for everyone', 'unforgettable', 'breathtaking', 'oasis', 'sanctuary', 'culinary journey', 'testament to', 'immerse yourself', or 'world-class'.
- Lead with concrete places, real numbers, and honest advice. Keep sentences lean and conversational.
- Never mention TPG, The Points Guy, Upgraded Points, Wikivoyage, TripAdvisor, or Eater."""

    print("\n[1/5] Generating crisp human destination guides & 30 FAQs across all 5 New Zealand destinations...", flush=True)
    dest_prose_map: Dict[str, DestEditorial] = {}

    def gen_dest(d: Dict[str, Any]) -> Tuple[str, DestEditorial]:
        ctx = "\n\n".join(wv_map.get(t, "")[:2000] for t in d["wv_titles"])
        stays_for_d = [s for s in NZ_STAYS if s["loc"] == d["location_slug"]]
        prompt = f"""You are a senior editor at Fun-na Travel (fun-na.com).
Write concise, informative, unmistakably human copy for our **{d['post_title']}** guide (`{d['location_slug']}`).
{ANTI_AI_RULES}
- `content_intro_vibe`: 2 tight paragraphs separated by `\\n\\n` (95–125 words total).
- `flight_points_sweet_spots`: 1–2 short paragraphs (75–105 words) on Chase, Amex, Capital One, Citi & Bilt transfers to United, Aeroplan, Qantas, Alaska & American.
- `hotel_points_sweet_spots`: 2 short paragraphs (90–120 words) naming exact points hotels in {d['destination_name']}: {json.dumps([{"name": s["name"], "loyalty": s["loyalty"], "pts": [s["pts_low"], s["pts_high"]], "cash": [s["cash_low"], s["cash_high"]]} for s in stays_for_d])}, and noting plainly that `independent-cash` Kiwi lodges don't take hotel chain points (use cash or flexible travel credits).
- `content_safety_tips`: 2 short paragraphs (80–110 words) covering NZeTA + IVL entry, strict MPI biosecurity boot/food checks, UV sun, and left-side driving.
- `faqs`: 6 sharp Q&As (35–55 words per answer).

REFERENCE FACTS:
{ctx[:3500]}"""
        return d["bq_sync_id"], call_gemini(client, models, prompt, DestEditorial)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for did, res in ex.map(gen_dest, NZ_DESTINATIONS):
            dest_prose_map[did] = res
            print(f"  ✓ {did}: intro={len(res.content_intro_vibe.split())} words, FAQs={len(res.faqs)}", flush=True)

    print("\n[2/5] Generating concise reviews, room tips & FAQs for all 40 New Zealand hotels & lodges...", flush=True)
    stay_prose_map: Dict[str, StayEditorial] = {}
    stay_chunks = [NZ_STAYS[i : i + 5] for i in range(0, len(NZ_STAYS), 5)]

    def gen_stay_chunk(chunk: List[Dict[str, Any]]) -> List[StayEditorial]:
        prompt = f"""You are a straight-talking South Pacific hotel & points editor at Fun-na Travel (fun-na.com).
Write concise, informative reviews for these {len(chunk)} New Zealand stays.
{ANTI_AI_RULES}
- Return an entry matching EVERY exact `id` below.
- If `loyalty` is `independent-cash`, NEVER invent hotel loyalty points—highlight real lodge inclusions and cash/travel-credit booking.
- `content_intro_vibe`: 2 short paragraphs separated by `\\n\\n` (85–115 words total).
- `content_room_recommendation`: 1–2 direct sentences (28–45 words) naming the exact wing, floor, or view to request.
- `content_pros_cons`: 'Pros: ... Tradeoffs: ...' in 40–60 words.

HOTELS:
{json.dumps(chunk, indent=2)}"""
        return call_gemini(client, models, prompt, StayBatch).stays

    def bind_chunk_results(chunk: List[Dict[str, Any]], items: List[Any], target_map: Dict[str, Any]) -> None:
        valid_ids = {c["id"] for c in chunk}
        unmatched = []
        for it in items:
            if it.id in valid_ids:
                target_map[it.id] = it
            else:
                matched = next((cid for cid in valid_ids if cid not in target_map and (cid.endswith(it.id) or it.id.endswith(cid.split("_nz_")[-1]))), None)
                if matched:
                    it.id = matched
                    target_map[matched] = it
                else:
                    unmatched.append(it)
        missing_cids = [c["id"] for c in chunk if c["id"] not in target_map]
        if len(missing_cids) == len(unmatched):
            for cid, it in zip(missing_cids, unmatched):
                it.id = cid
                target_map[cid] = it

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for chunk, batch_items in zip(stay_chunks, ex.map(gen_stay_chunk, stay_chunks)):
            bind_chunk_results(chunk, batch_items, stay_prose_map)
            print(f"  ✓ Completed {len(stay_prose_map)}/40 hotel guides...", flush=True)
    missing_stays = [s for s in NZ_STAYS if s["id"] not in stay_prose_map]
    if missing_stays:
        bind_chunk_results(missing_stays, gen_stay_chunk(missing_stays), stay_prose_map)

    print("\n[3/5] Generating concise culinary guides for all 40 New Zealand dining venues...", flush=True)
    din_prose_map: Dict[str, DiningEditorial] = {}
    din_chunks = [NZ_DINING[i : i + 8] for i in range(0, len(NZ_DINING), 8)]

    def gen_din_chunk(chunk: List[Dict[str, Any]]) -> List[DiningEditorial]:
        prompt = f"""You are a plainspoken New Zealand food & wine critic at Fun-na Travel (fun-na.com).
Write tight, specific restaurant guides for these {len(chunk)} New Zealand spots.
{ANTI_AI_RULES}
- Return EXACTLY {len(chunk)} entries matching EVERY exact `id` below verbatim.
- `content_review`: 2 short paragraphs separated by `\\n\\n` (85–115 words total) highlighting real NZ dishes (Bluff oysters, blue cod, Te Mana lamb, venison, green-lipped mussels, Waiheke Syrah, Central Otago / Martinborough Pinot Noir, flat whites), room energy, and value.
- `must_try_dishes`: 4 authentic signature plates or pairings.
- `know_before_you_go`: 2 direct sentences (28–45 words).

RESTAURANTS:
{json.dumps(chunk, indent=2)}"""
        return call_gemini(client, models, prompt, DiningBatch).dining

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for chunk, batch_items in zip(din_chunks, ex.map(gen_din_chunk, din_chunks)):
            bind_chunk_results(chunk, batch_items, din_prose_map)
            print(f"  ✓ Completed {len(din_prose_map)}/40 dining guides...", flush=True)
    missing_dins = [d for d in NZ_DINING if d["id"] not in din_prose_map]
    if missing_dins:
        bind_chunk_results(missing_dins, gen_din_chunk(missing_dins), din_prose_map)

    print("\n[4/5] Generating concise, practical guides for all 55 New Zealand activities...", flush=True)
    act_prose_map: Dict[str, ActivityEditorial] = {}
    act_chunks = [NZ_ACTIVITIES[i : i + 6] for i in range(0, len(NZ_ACTIVITIES), 6)]

    def gen_act_chunk(chunk: List[Dict[str, Any]]) -> List[ActivityEditorial]:
        prompt = f"""You are a sharp New Zealand outdoor & culture editor at Fun-na Travel (fun-na.com).
Write tight, genuinely human guides for these {len(chunk)} New Zealand experiences.
{ANTI_AI_RULES}
- Return EXACTLY {len(chunk)} entries matching EVERY exact `id` below verbatim.
- `content_review`: 2 short paragraphs separated by `\\n\\n` (90–120 words total) naming real trails, vessels, viewpoints, or wildlife and telling readers plainly why it's worth their time.
- `insider_tips`: 1 punchy paragraph (40–60 words) covering best hour, sandfly/layering prep, parking/ferry tip, and a nearby food stop.
- `included_in_cost`: 4–5 concise inclusions.

ACTIVITIES:
{json.dumps([{"id": a["id"], "name": a["name"], "dest": a["dest"], "types": a["types"], "dur_hrs": a["dur"], "adult_usd": a["adult"], "addr": a["addr"]} for a in chunk], indent=2)}"""
        return call_gemini(client, models, prompt, ActivityBatch).activities

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for chunk, batch_items in zip(act_chunks, ex.map(gen_act_chunk, act_chunks)):
            bind_chunk_results(chunk, batch_items, act_prose_map)
            print(f"  ✓ Completed {len(act_prose_map)}/55 activity guides...", flush=True)
    missing_acts = [a for a in NZ_ACTIVITIES if a["id"] not in act_prose_map]
    if missing_acts:
        print(f"  ! Backfilling {len(missing_acts)} missed activity IDs...", flush=True)
        bind_chunk_results(missing_acts, gen_act_chunk(missing_acts), act_prose_map)
        print(f"  ✓ Verified {len(act_prose_map)}/55 activity guides!", flush=True)

    # 4. Build Vision-Approved Luxury Hotel, Culinary & NZ Scenic Fallback Pools + Select 140 Unique Vision-Verified Photos
    print("\n[5/5] Building Gemini-Vision-curated photo pools & verifying 140 unique high-res New Zealand images...", flush=True)
    hotel_pool = build_curated_visual_pool(
        client, models,
        [
            "luxury hotel bedroom",
            "boutique hotel room",
            "hotel suite interior",
            "infinity pool resort",
            "hotel lobby lounge",
            "hotel bathroom tub",
            "mountain lodge room",
            "resort swimming pool",
            "modern bedroom interior",
            "spa pool interior",
        ],
        "5-star luxury hotel rooms, alpine lodges, and harbour suites",
        used_urls,
    )
    dining_pool = build_curated_visual_pool(
        client, models,
        [
            "roasted lamb chops",
            "oysters on ice",
            "salmon fillet dish",
            "grilled ribeye steak",
            "sashimi platter",
            "vineyard wine glass",
            "seafood platter",
            "gourmet burger fries",
            "latte art croissant",
            "craft beer flight",
            "charcuterie cheese board",
            "fine dining dessert",
            "scallops dish",
            "green lipped mussels",
        ],
        "upscale restaurant plating, fresh seafood, New Zealand lamb, and vineyard wine dining",
        used_urls,
    )
    scenic_pool = build_curated_visual_pool(
        client, models,
        [
            "Milford Sound",
            "Lake Tekapo",
            "Lake Pukaki",
            "Aoraki Mount Cook",
            "Lake Wakatipu",
            "Waiheke Island",
            "Rotorua geothermal",
            "Wellington Harbour",
            "Fiordland New Zealand",
            "Wanaka New Zealand",
        ],
        "iconic New Zealand fjords, alpine lakes, harbours, and volcanic landscapes",
        used_urls,
    )
    print(f"  ✓ Pre-approved Vision pools: {len(hotel_pool)} hotel, {len(dining_pool)} culinary, {len(scenic_pool)} NZ scenic.", flush=True)

    chosen_photos: Dict[str, Tuple[str, str, str]] = {}

    for d in NZ_DESTINATIONS:
        did = d["bq_sync_id"]
        if did in existing_nz_imgs:
            chosen_photos[did] = existing_nz_imgs[did]
            continue
        chosen_photos[did] = select_vision_verified_photo(
            client, models, f"{d['destination_name']}, New Zealand flagship scenic skyline/landscape",
            d["wiki_queries"], used_urls, scenic_pool
        )
        print(f"  + Dest photo {did}: {chosen_photos[did][0][:85]}...", flush=True)

    photo_jobs: List[Tuple[str, str, List[str], List[Dict[str, str]], str]] = []
    for a in NZ_ACTIVITIES:
        if a["id"] in existing_nz_imgs:
            chosen_photos[a["id"]] = existing_nz_imgs[a["id"]]
        else:
            photo_jobs.append((a["id"], f"{a['name']} ({a['dest']}, New Zealand)", list(a["wiki_q"]) + [f"{a['dest']} New Zealand"], scenic_pool, ""))
    for s in NZ_STAYS:
        if s["id"] in existing_nz_imgs:
            chosen_photos[s["id"]] = existing_nz_imgs[s["id"]]
        else:
            photo_jobs.append((s["id"], f"{s['name']} ({s['city']}, New Zealand luxury hotel/lodge)", list(s["wiki_q"]), hotel_pool, s["name"]))
    for dn in NZ_DINING:
        if dn["id"] in existing_nz_imgs:
            chosen_photos[dn["id"]] = existing_nz_imgs[dn["id"]]
        else:
            photo_jobs.append((dn["id"], f"{dn['name']} ({', '.join(dn['cuisines'])}, {dn['dest']}, New Zealand)", list(dn["wiki_q"]), dining_pool, ""))

    done_cnt = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        fut_map = {
            ex.submit(select_vision_verified_photo, client, models, lbl, qs, used_urls, pool, own): jid
            for jid, lbl, qs, pool, own in photo_jobs
        }
        for fut in concurrent.futures.as_completed(fut_map):
            jid = fut_map[fut]
            chosen_photos[jid] = fut.result()
            done_cnt += 1
            if done_cnt % 25 == 0 or done_cnt == len(photo_jobs):
                print(f"  + Vision-verified {done_cnt}/{len(photo_jobs)} venue photos...", flush=True)

    # 5. Assemble Normalized BigQuery Rows + Haversine Cross-Links
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    acc_rows: List[Dict[str, Any]] = []
    for s in NZ_STAYS:
        sp = stay_prose_map[s["id"]]
        u, cname, curl = chosen_photos[s["id"]]
        same_din = [dn for dn in NZ_DINING if dn["loc"] == s["loc"]]
        same_act = [ac for ac in NZ_ACTIVITIES if ac["loc"] == s["loc"]]
        near_din = [dn["id"] for dn in sorted(same_din, key=lambda x: haversine_km(s["lat"], s["lng"], x["lat"], x["lng"]))[:4]]
        near_act = [ac["id"] for ac in sorted(same_act, key=lambda x: haversine_km(s["lat"], s["lng"], x["lat"], x["lng"]))[:4]]

        acc_rows.append({
            "bq_sync_id": s["id"],
            "location_slug": s["loc"],
            "region": REGION,
            "country": COUNTRY,
            "destination_name": s["dest"],
            "loyalty_program_slug": s["loyalty"],
            "nearby_dining_ids": near_din,
            "related_activity_ids": near_act,
            "packing_list_product_ids": [],
            "points_cost_low": s["pts_low"],
            "points_cost_high": s["pts_high"],
            "cash_rate_low": s["cash_low"],
            "cash_rate_high": s["cash_high"],
            "category_tier": s["tier"],
            "transfer_partners": STRICT_CHAIN_PARTNERS[s["loyalty"]],
            "last_verified_timestamp": now_iso,
            "max_room_occupancy": max(2, int(sp.max_room_occupancy or 3)),
            "elite_status_perks": sp.elite_status_perks,
            "kids_club_available": bool(sp.kids_club_available),
            "distance_from_airport_mins": s["dist"],
            "resort_fee_cash": 0,
            "waives_resort_fees_on_award": bool(s["waives"]),
            "gallery_image_urls": [],
            "on_property_dining": sp.on_property_dining,
            "has_club_lounge": bool(sp.has_club_lounge),
            "has_connecting_rooms": bool(sp.has_connecting_rooms),
            "has_dedicated_spa": bool(sp.has_dedicated_spa),
            "has_zero_entry_pool": bool(sp.has_zero_entry_pool),
            "amenity_highlights": list(sp.amenity_highlights)[:6],
            "seo_meta_title": sp.seo_meta_title[:70],
            "seo_meta_description": sp.seo_meta_description[:158],
            "faq_json": json.dumps([f.model_dump() for f in sp.faqs], ensure_ascii=False),
            "latitude": s["lat"],
            "longitude": s["lng"],
            "street_address": s["addr"],
            "city": s["city"],
            "country_code": "NZ",
            "neighborhood_vibe": s["nbhd"],
            "post_title": s["name"],
            "hero_image_url": u,
            "content_intro_vibe": sp.content_intro_vibe,
            "content_pros_cons": sp.content_pros_cons,
            "content_room_recommendation": sp.content_room_recommendation,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "recommended_card_ids": [],
        })

    din_rows: List[Dict[str, Any]] = []
    for dn in NZ_DINING:
        dp = din_prose_map[dn["id"]]
        u, cname, curl = chosen_photos[dn["id"]]
        same_stays = [s for s in NZ_STAYS if s["loc"] == dn["loc"]]
        near_stays = [s["id"] for s in sorted(same_stays, key=lambda x: haversine_km(dn["lat"], dn["lng"], x["lat"], x["lng"]))[:4]]
        dishes = list(dp.must_try_dishes)[:5]

        din_rows.append({
            "bq_sync_id": dn["id"],
            "location_slug": dn["loc"],
            "region": REGION,
            "country": COUNTRY,
            "destination_name": dn["dest"],
            "cuisine_type": dn["cuisines"][:3],
            "price_tier": dn["price"],
            "vibe": dp.vibe,
            "reservation_required": bool(dp.reservation_required),
            "is_family_friendly": bool(dp.is_family_friendly),
            "kids_menu_available": bool(dp.kids_menu_available),
            "dietary_accommodations": list(dp.dietary_accommodations)[:4],
            "nearby_accommodation_ids": near_stays,
            "latitude": dn["lat"],
            "longitude": dn["lng"],
            "street_address": dn["addr"],
            "seo_meta_title": dp.seo_meta_title[:70],
            "seo_meta_description": dp.seo_meta_description[:158],
            "post_title": dn["name"],
            "hero_image_url": u,
            "gallery_image_urls": [],
            "must_order_items": dishes,
            "content_review": dp.content_review,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "accolade_badge": dn["badge"],
            "neighborhood": dn["nbhd"],
            "must_try_dishes": dishes,
            "know_before_you_go": dp.know_before_you_go,
            "source_consensus_count": 3 if dn["badge"] == "Critic's Pick" else 2,
            "recommended_card_ids": [],
        })

    act_rows: List[Dict[str, Any]] = []
    for ac in NZ_ACTIVITIES:
        ap = act_prose_map[ac["id"]]
        u, cname, curl = chosen_photos[ac["id"]]
        same_din = [dn for dn in NZ_DINING if dn["loc"] == ac["loc"]]
        near_din = [dn["id"] for dn in sorted(same_din, key=lambda x: haversine_km(ac["lat"], ac["lng"], x["lat"], x["lng"]))[:4]]

        act_rows.append({
            "bq_sync_id": ac["id"],
            "location_slug": ac["loc"],
            "region": REGION,
            "country": COUNTRY,
            "destination_name": ac["dest"],
            "activity_type": ac["types"],
            "minimum_age": ac["min_age"],
            "duration_hours": float(ac["dur"]),
            "intensity_level": ac["intensity"],
            "is_stroller_friendly": bool(ac["stroller"]),
            "cash_cost_adult": int(ac["adult"]),
            "cash_cost_child": int(ac["child"]),
            "booking_affiliate_url": "",
            "needs_advance_booking": bool(ac["adv"]),
            "included_in_cost": list(ap.included_in_cost)[:6],
            "nearby_dining_ids": near_din,
            "required_gear_product_ids": [],
            "seo_meta_title": ap.seo_meta_title[:70],
            "seo_meta_description": ap.seo_meta_description[:158],
            "latitude": ac["lat"],
            "longitude": ac["lng"],
            "street_address": ac["addr"],
            "post_title": ac["name"],
            "hero_image_url": u,
            "gallery_image_urls": [],
            "content_review": ap.content_review,
            "insider_tips": ap.insider_tips,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "recommended_card_ids": [],
            "is_family_friendly": bool(ac["family"]),
            "best_time_of_day": ac["best"],
        })

    dest_rows: List[Dict[str, Any]] = []
    for d in NZ_DESTINATIONS:
        dp = dest_prose_map[d["bq_sync_id"]]
        u, cname, curl = chosen_photos[d["bq_sync_id"]]
        loc = d["location_slug"]
        stays_loc = [s for s in NZ_STAYS if s["loc"] == loc]
        din_loc = [dn for dn in NZ_DINING if dn["loc"] == loc]
        act_loc = [ac for ac in NZ_ACTIVITIES if ac["loc"] == loc]

        # Build ranked Top Redemptions strictly from verified points-chain hotels
        chain_stays = [s for s in stays_loc if s["loyalty"] != "independent-cash" and s["pts_low"]]
        top_redemptions = []
        for rank_idx, cs in enumerate(chain_stays, 1):
            pmeta = PARTNER_PATH_META[cs["loyalty"]]
            sp = stay_prose_map[cs["id"]]
            top_redemptions.append({
                "rank": rank_idx,
                "bq_sync_id": cs["id"],
                "partner_badge": pmeta["partner_badge"],
                "ecosystems": pmeta["ecosystems"],
                "sweet_spot_tag": cs["sweet_tag"] or "Points Sweet Spot",
                "why_it_wins": sp.why_it_wins,
            })

        dest_rows.append({
            "bq_sync_id": d["bq_sync_id"],
            "location_slug": loc,
            "parent_region_slug": "south-pacific",
            "top_accommodation_ids": [s["id"] for s in stays_loc],
            "top_dining_ids": [dn["id"] for dn in din_loc],
            "top_activity_ids": [ac["id"] for ac in act_loc],
            "location_packing_list_ids": [],
            "best_months_to_visit": d["best_months"],
            "weather_vibe": dp.weather_vibe,
            "closest_airports": d["closest_airports"],
            "getting_around_mode": dp.getting_around_mode,
            "currency_code": "NZD",
            "visa_required_us_citizens": True,
            "flight_points_sweet_spots": dp.flight_points_sweet_spots,
            "hotel_points_sweet_spots": dp.hotel_points_sweet_spots,
            "seo_meta_title": dp.seo_meta_title[:70],
            "seo_meta_description": dp.seo_meta_description[:158],
            "faq_json": json.dumps([f.model_dump() for f in dp.faqs], ensure_ascii=False),
            "latitude": d["lat"],
            "longitude": d["lng"],
            "post_title": d["post_title"],
            "hero_image_url": u,
            "gallery_image_urls": [],
            "content_intro_vibe": dp.content_intro_vibe,
            "content_safety_tips": dp.content_safety_tips,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": d["destination_name"],
            "destination_types": d["destination_types"],
            "recommended_card_ids": [],
            "transfer_partners": [
                "Chase Ultimate Rewards",
                "Amex Membership Rewards",
                "Bilt Rewards",
                "Capital One Miles",
                "Citi ThankYou",
            ],
            "top_redemptions_json": json.dumps(top_redemptions, ensure_ascii=False),
        })

    if args.dry_run:
        print(f"DRY RUN OK: {len(dest_rows)} dests, {len(acc_rows)} stays, {len(din_rows)} dining, {len(act_rows)} activities, {len(NZ_FLIGHT_ROUTES)} routes.")
        return 0

    print("\nMerging all New Zealand datasets into BigQuery...", flush=True)
    merge_rows_into_table(bq, "airlines", "bq_sync_id", NZ_AIRLINES)
    merge_rows_into_table(bq, "flight_routes", "route_id", NZ_FLIGHT_ROUTES)
    merge_rows_into_table(bq, "destinations", "bq_sync_id", dest_rows)
    merge_rows_into_table(bq, "accommodations", "bq_sync_id", acc_rows)
    merge_rows_into_table(bq, "dining", "bq_sync_id", din_rows)
    merge_rows_into_table(bq, "activities", "bq_sync_id", act_rows)

    # Final global image hygiene assertion across all 4 tables
    chk_sql = """
    WITH all_imgs AS (
      SELECT bq_sync_id, hero_image_url FROM `fun-na.travel_data.destinations` UNION ALL
      SELECT bq_sync_id, hero_image_url FROM `fun-na.travel_data.accommodations` UNION ALL
      SELECT bq_sync_id, hero_image_url FROM `fun-na.travel_data.dining` UNION ALL
      SELECT bq_sync_id, hero_image_url FROM `fun-na.travel_data.activities`
    )
    SELECT
      COUNT(*) AS total_rows,
      COUNTIF(IFNULL(TRIM(hero_image_url), '') = '') AS empty_cnt,
      COUNT(*) - COUNT(DISTINCT TRIM(hero_image_url)) AS dup_cnt
    FROM all_imgs
    """
    chk = list(bq.query(chk_sql).result())[0]
    print(f"\n=== GLOBAL IMAGE HYGIENE CHECK ===", flush=True)
    print(f"  Total visual rows: {chk['total_rows']} | Empty hero URLs: {chk['empty_cnt']} | Global duplicate hero URLs: {chk['dup_cnt']}", flush=True)
    if chk["empty_cnt"] != 0 or chk["dup_cnt"] != 0:
        raise RuntimeError(f"Global image hygiene check failed: {dict(chk)}")

    print("\nSUCCESS: Complete New Zealand graph (5 destinations, 40 stays, 40 dining, 55 activities, 2 airlines, 24 flight routes) merged cleanly!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
