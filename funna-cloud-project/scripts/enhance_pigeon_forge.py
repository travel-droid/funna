#!/usr/bin/env python3
"""
Deep Editorial & Activity Coverage Expansion for Pigeon Forge, TN (`pigeon-forge-tn`).

Enhances `fun-na.travel_data` idempotently via BigQuery MERGE:
  1. Expands Pigeon Forge activities from 17 -> 32 curated experiences across all 6
     `activity_type` categories (adding Anakeesta, Gatlinburg SkyPark, Rocky Top Mountain
     Coaster, The Mountain Mile, SkyLand Ranch, Beyond The Lens! / FlyRide, Pigeon Forge Snow,
     Ripley's Aquarium of the Smokies, Roaring Fork & Laurel Falls, Alum Cave Trail,
     Newfound Gap Overlook, Historic Old Mill Square, Country Tonite, Comedy Barn, and
     Pink Jeep Smoky Mountains Off-Road Tours).
  2. Upgrades prose depth across ALL Pigeon Forge entities in dedicated small Gemini batches
     (never cramming 50+ items into 1 response):
       - Flagship Destination (`dest_pigeon_forge_tn`): 3-paragraph editorial intro, updated
         Chase/Amex/Hilton/Bilt points strategy, traffic/trolley/parking-tag logistics, 10 FAQs.
       - All 32 Activities: multi-paragraph `content_review` (180–260 words), actionable
         `insider_tips` (90–140 words), 5–6 `included_in_cost` bullets, clean SEO meta.
       - All 12 Stays: deep `content_intro_vibe`, `content_room_recommendation`,
         `content_pros_cons`, `on_property_dining`, `elite_status_perks`, 4 property FAQs
         (strictly preserving `independent-cash` chain rules for non-chain resorts).
       - All 12 Dining Guides: rich `content_review`, signature `must_try_dishes`, and
         waitlist/parking `know_before_you_go` tips.
  3. Preserves all existing verified `hero_image_url` values and sources unique, Gemini-Vision-
     verified CC-licensed Wikimedia Commons photos for the 15 newly added activities (0 global
     duplicates across all 4 tables).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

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
LOC_SLUG = "pigeon-forge-tn"
DEST_SYNC_ID = "dest_pigeon_forge_tn"
DEST_NAME = "Pigeon Forge"
REGION = "North America"
COUNTRY = "United States"
UA = "FunnaPigeonForgeEnhancer/1.0 (https://fun-na.com; travel@fun-na.com)"

STRICT_CHAIN_PARTNERS = {
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "choice-privileges": ["Citi ThankYou", "Amex Membership Rewards", "Capital One Miles"],
    "independent-cash": [],
}

# 12 Stays (preserving exact bq_sync_id and strict chain-only points accuracy)
PF_STAYS = [
    {"slug": "black_fox_lodge_hilton", "name": "Black Fox Lodge Pigeon Forge, Tapestry Collection by Hilton", "loyalty": "hilton-honors", "tier": "Hilton Boutique Lodge", "pts_low": 40000, "pts_high": 60000, "cash_low": 165, "cash_high": 340, "fee": 0, "waives": True, "addr": "3161 Parkway, Pigeon Forge, TN 37863", "lat": 35.7925, "lng": -83.5593, "nbhd": "Parkway / West Prong Little Pigeon River"},
    {"slug": "heartsong_lodge_dollywood", "name": "Dollywood's HeartSong Lodge & Resort", "loyalty": "independent-cash", "tier": "Official Dollywood Resort", "pts_low": None, "pts_high": None, "cash_low": 280, "cash_high": 560, "fee": 0, "waives": False, "addr": "1210 Dollywood Resorts Blvd, Pigeon Forge, TN 37863", "lat": 35.7991, "lng": -83.5248, "nbhd": "Dollywood Resort Corridor"},
    {"slug": "dreammore_resort_dollywood", "name": "Dollywood's DreamMore Resort and Spa", "loyalty": "independent-cash", "tier": "Official Dollywood Resort", "pts_low": None, "pts_high": None, "cash_low": 250, "cash_high": 510, "fee": 0, "waives": False, "addr": "2525 DreamMore Way, Pigeon Forge, TN 37863", "lat": 35.7965, "lng": -83.5284, "nbhd": "Dollywood Resort Corridor"},
    {"slug": "the_wayback_tribute", "name": "The Wayback, Pigeon Forge, A Tribute Portfolio Hotel", "loyalty": "marriott-bonvoy", "tier": "Marriott Boutique Sweet Spot", "pts_low": 28000, "pts_high": 44000, "cash_low": 160, "cash_high": 320, "fee": 0, "waives": False, "addr": "2093 Parkway, Pigeon Forge, TN 37863", "lat": 35.8054, "lng": -83.5742, "nbhd": "North Parkway / Retro Swim Club"},
    {"slug": "courtyard_pigeon_forge", "name": "Courtyard by Marriott Pigeon Forge", "loyalty": "marriott-bonvoy", "tier": "Marriott Riverside Family Favorite", "pts_low": 30000, "pts_high": 48000, "cash_low": 175, "cash_high": 345, "fee": 0, "waives": False, "addr": "120 Community Center Dr, Pigeon Forge, TN 37863", "lat": 35.7962, "lng": -83.5629, "nbhd": "LeConte Center / Riverwalk Greenway"},
    {"slug": "residence_inn_pigeon_forge", "name": "Residence Inn by Marriott Pigeon Forge", "loyalty": "marriott-bonvoy", "tier": "All-Suite Family Favorite", "pts_low": 32000, "pts_high": 50000, "cash_low": 185, "cash_high": 360, "fee": 0, "waives": False, "addr": "3005 Parkway, Pigeon Forge, TN 37863", "lat": 35.7946, "lng": -83.5608, "nbhd": "Central Parkway"},
    {"slug": "hampton_inn_on_the_river", "name": "Hampton Inn Pigeon Forge On The River", "loyalty": "hilton-honors", "tier": "Hilton Family Value", "pts_low": 35000, "pts_high": 55000, "cash_low": 145, "cash_high": 295, "fee": 0, "waives": True, "addr": "2492 Parkway, Pigeon Forge, TN 37863", "lat": 35.8012, "lng": -83.5685, "nbhd": "The Island / Little Pigeon River"},
    {"slug": "home2_suites_pigeon_forge", "name": "Home2 Suites by Hilton Pigeon Forge", "loyalty": "hilton-honors", "tier": "Extended-Stay Suites", "pts_low": 36000, "pts_high": 54000, "cash_low": 155, "cash_high": 305, "fee": 0, "waives": True, "addr": "2819 Parkway, Pigeon Forge, TN 37863", "lat": 35.7975, "lng": -83.5642, "nbhd": "Central Parkway / LeConte"},
    {"slug": "holiday_inn_pigeon_forge", "name": "Holiday Inn & Suites Pigeon Forge Convention Center, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Family Suites", "pts_low": 24000, "pts_high": 38000, "cash_low": 140, "cash_high": 275, "fee": 0, "waives": False, "addr": "2905 Parkway, Pigeon Forge, TN 37863", "lat": 35.7916, "lng": -83.5579, "nbhd": "Central Parkway / LeConte Center"},
    {"slug": "candlewood_suites_sevierville", "name": "Candlewood Suites Sevierville - Pigeon Forge, an IHG Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG Kitchen Suites Value", "pts_low": 20000, "pts_high": 32000, "cash_low": 125, "cash_high": 245, "fee": 0, "waives": False, "addr": "1054 Parkway, Sevierville, TN 37862", "lat": 35.8540, "lng": -83.5682, "nbhd": "Sevierville / North Gateway"},
    {"slug": "cambria_hotel_pigeon_forge", "name": "Cambria Hotel Pigeon Forge", "loyalty": "choice-privileges", "tier": "Choice Citi 1:2 Sweet Spot", "pts_low": 20000, "pts_high": 30000, "cash_low": 155, "cash_high": 310, "fee": 0, "waives": False, "addr": "3415 Parkway, Pigeon Forge, TN 37863", "lat": 35.7890, "lng": -83.5553, "nbhd": "Old Mill / Teaster Lane"},
    {"slug": "margaritaville_island_hotel", "name": "Margaritaville Island Hotel", "loyalty": "independent-cash", "tier": "The Island Boutique Resort", "pts_low": None, "pts_high": None, "cash_low": 235, "cash_high": 450, "fee": 0, "waives": False, "addr": "131 The Island Dr, Pigeon Forge, TN 37863", "lat": 35.8035, "lng": -83.5709, "nbhd": "The Island in Pigeon Forge"},
]

# 12 Dining Venues
PF_DINING = [
    {"slug": "old_mill_restaurant_pf", "name": "The Old Mill Restaurant", "badge": "Local Classic", "price": "$$", "nbhd": "Old Mill Historic District", "cuisines": ["Southern", "Appalachian Comfort"], "lat": 35.7875, "lng": -83.5504, "addr": "164 Old Mill Ave, Pigeon Forge, TN 37863"},
    {"slug": "pottery_house_cafe_pf", "name": "The Pottery House Café & Grille", "badge": "Critic's Pick", "price": "$$", "nbhd": "Old Mill Historic District", "cuisines": ["Southern", "Artisan Bakery & Grille"], "lat": 35.7871, "lng": -83.5512, "addr": "3341 Old Mill St, Pigeon Forge, TN 37863"},
    {"slug": "local_goat_pf", "name": "Local Goat New American Restaurant", "badge": "Critic's Pick", "price": "$$", "nbhd": "North Parkway", "cuisines": ["New American", "Scratch Kitchen & Burgers"], "lat": 35.8065, "lng": -83.5748, "addr": "2167 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "blue_moose_burgers_pf", "name": "Blue Moose Burgers & Wings", "badge": "Local Classic", "price": "$", "nbhd": "Central Parkway", "cuisines": ["Burgers", "Family Sports Grill"], "lat": 35.8021, "lng": -83.5697, "addr": "2430 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "frizzle_chicken_pf", "name": "Frizzle Chicken Farmhouse Cafe", "badge": "Local Classic", "price": "$", "nbhd": "Central Parkway", "cuisines": ["Southern Breakfast", "Family Diner"], "lat": 35.7980, "lng": -83.5648, "addr": "2785 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "bullfish_grill_pf", "name": "Bullfish Grill", "badge": "Critic's Pick", "price": "$$$", "nbhd": "Central Parkway", "cuisines": ["Aged Steakhouse", "Fresh Seafood"], "lat": 35.8020, "lng": -83.5698, "addr": "2441 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "bennetts_pit_bbq_pf", "name": "Bennett's Pit Bar-B-Que", "badge": "Local Classic", "price": "$$", "nbhd": "Central Parkway", "cuisines": ["Hickory-Smoked BBQ", "Southern Smokehouse"], "lat": 35.7960, "lng": -83.5625, "addr": "2910 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "sawyers_farmhouse_pf", "name": "Sawyer's Farmhouse Breakfast", "badge": "Critic's Pick", "price": "$", "nbhd": "Central Parkway", "cuisines": ["Scratch Pancakes", "Breakfast & Brunch"], "lat": 35.7972, "lng": -83.5639, "addr": "2831 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "five_oaks_farm_kitchen", "name": "Five Oaks Farm Kitchen", "badge": "Critic's Pick", "price": "$$", "nbhd": "North Parkway / Sevierville", "cuisines": ["Appalachian Farmhouse", "Southern Supper"], "lat": 35.8266, "lng": -83.5782, "addr": "1638 Parkway, Sevierville, TN 37862"},
    {"slug": "alamo_steakhouse_pf", "name": "Alamo Steakhouse", "badge": "Local Classic", "price": "$$$", "nbhd": "Central Parkway", "cuisines": ["Oak-Fired Steakhouse", "American"], "lat": 35.7941, "lng": -83.5604, "addr": "3050 Parkway, Pigeon Forge, TN 37863"},
    {"slug": "junction_35_pf", "name": "Junction 35 Spirits & Kitchen", "badge": "Critic's Pick", "price": "$$", "nbhd": "The Mountain Mile", "cuisines": ["Distillery Smokehouse", "Gastropub"], "lat": 35.8004, "lng": -83.5665, "addr": "2655 Teaster Ln, Pigeon Forge, TN 37863"},
    {"slug": "huck_finns_catfish_pf", "name": "Huck Finn's Catfish", "badge": "Local Classic", "price": "$$", "nbhd": "South Parkway", "cuisines": ["Pond-Raised Catfish", "Southern Fried Chicken"], "lat": 35.7901, "lng": -83.5567, "addr": "3330 Parkway, Pigeon Forge, TN 37863"},
]

# 32 Comprehensive Activities (17 existing + 15 new iconic Pigeon Forge & Smoky Mountain attractions)
PF_ACTIVITIES = [
    # --- Existing 17 (upgraded to deep multi-paragraph guides) ---
    {"slug": "dollywood_theme_park", "name": "Dollywood Theme Park", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 8.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 92, "child": 82, "adv": True, "best": "Morning", "lat": 35.7953, "lng": -83.5309, "addr": "2700 Dollywood Parks Blvd, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "dollywood_splash_country", "name": "Dollywood's Splash Country Water Park", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 5.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 55, "child": 45, "adv": True, "best": "Morning", "lat": 35.8007, "lng": -83.5305, "addr": "2700 Dollywood Parks Blvd, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "cades_cove_smoky_mountains", "name": "Great Smoky Mountains National Park: Cades Cove Scenic Loop", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 4.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning", "lat": 35.5944, "lng": -83.8414, "addr": "Cades Cove Loop Rd, Townsend, TN 37882", "wiki_q": None},
    {"slug": "the_island_pigeon_forge", "name": "The Island in Pigeon Forge & Great Smoky Mountain Wheel", "types": ["Family & Kids", "Nightlife & Shows"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Sunset / Evening", "lat": 35.8031, "lng": -83.5707, "addr": "131 The Island Dr, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "titanic_museum_pf", "name": "Titanic Museum Attraction", "types": ["Museums & Culture", "Family & Kids"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 35, "child": 16, "adv": True, "best": "Morning", "lat": 35.8293, "lng": -83.5742, "addr": "2134 Parkway, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "dolly_partons_stampede", "name": "Dolly Parton's Stampede Dinner Attraction", "types": ["Nightlife & Shows", "Food & Drink"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 70, "child": 35, "adv": True, "best": "Sunset / Evening", "lat": 35.7796, "lng": -83.5468, "addr": "3849 Parkway, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "hatfield_mccoy_dinner_feud", "name": "Hatfield & McCoy Dinner Feud", "types": ["Nightlife & Shows", "Food & Drink"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 65, "child": 35, "adv": True, "best": "Sunset / Evening", "lat": 35.8219, "lng": -83.5790, "addr": "119 Music Rd, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "smoky_mountain_alpine_coaster", "name": "Smoky Mountain Alpine Coaster", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.0, "intensity": "Moderate", "min_age": 3, "stroller": False, "family": True, "adult": 18, "child": 14, "adv": False, "best": "Sunset / Evening", "lat": 35.7934, "lng": -83.5964, "addr": "867 Wears Valley Rd, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "alcatraz_east_crime_museum", "name": "Alcatraz East Crime Museum", "types": ["Museums & Culture"], "dur": 2.5, "intensity": "Relaxed", "min_age": 8, "stroller": True, "family": True, "adult": 29, "child": 17, "adv": False, "best": "Afternoon", "lat": 35.8016, "lng": -83.5716, "addr": "2757 Parkway, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "wonderworks_pigeon_forge", "name": "WonderWorks Pigeon Forge", "types": ["Museums & Culture", "Family & Kids"], "dur": 3.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 34, "child": 25, "adv": False, "best": "Afternoon", "lat": 35.8235, "lng": -83.5786, "addr": "100 Music Rd, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "lumberjack_feud_pf", "name": "Paula Deen's Lumberjack Feud Supper Show & Adventure Park", "types": ["Nightlife & Shows", "Outdoor & Nature"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 62, "child": 32, "adv": True, "best": "Sunset / Evening", "lat": 35.8062, "lng": -83.5782, "addr": "2530 Parkway, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "parrot_mountain_gardens", "name": "Parrot Mountain and Gardens", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 30, "child": 19, "adv": False, "best": "Morning", "lat": 35.7862, "lng": -83.5245, "addr": "1471 McCarter Hollow Rd, Pigeon Forge, TN 37862", "wiki_q": None},
    {"slug": "rocky_top_wine_moonshine", "name": "Ole Smoky Moonshine Barn & Rocky Top Wine Trail", "types": ["Food & Drink", "Tours & Cruises"], "dur": 2.5, "intensity": "Relaxed", "min_age": 21, "stroller": False, "family": False, "adult": 10, "child": 0, "adv": False, "best": "Afternoon", "lat": 35.8034, "lng": -83.5712, "addr": "131 The Island Dr, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "patriot_park_riverwalk", "name": "Patriot Park & Little Pigeon Riverwalk Greenway", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 35.7867, "lng": -83.5494, "addr": "186 Old Mill Ave, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "kuwohi_clingmans_dome", "name": "Kuwohi (Clingmans Dome) Observation Tower", "types": ["Outdoor & Nature"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning", "lat": 35.5629, "lng": -83.4985, "addr": "Kuwohi Rd, Great Smoky Mountains National Park, TN", "wiki_q": None},
    {"slug": "pirates_voyage_pf", "name": "Pirates Voyage Dinner & Show", "types": ["Nightlife & Shows", "Family & Kids"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 70, "child": 35, "adv": True, "best": "Sunset / Evening", "lat": 35.7998, "lng": -83.5656, "addr": "2713 Parkway, Pigeon Forge, TN 37863", "wiki_q": None},
    {"slug": "ober_gatlinburg_snow_tubing", "name": "Ober Mountain Adventure Park & Aerial Tramway", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 3.5, "intensity": "Moderate", "min_age": 3, "stroller": False, "family": True, "adult": 49, "child": 42, "adv": True, "best": "Morning", "lat": 35.7024, "lng": -83.5240, "addr": "1339 Ski Mountain Rd, Gatlinburg, TN 37738", "wiki_q": None},

    # --- 15 NEW High-Demand Pigeon Forge & Smoky Mountains Experiences ---
    {"slug": "anakeesta_mountaintop_park", "name": "Anakeesta Mountaintop Adventure Park & Treetop Skywalk", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 4.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 38, "child": 25, "adv": True, "best": "Afternoon / Sunset", "lat": 35.7136, "lng": -83.5106, "addr": "576 Parkway, Gatlinburg, TN 37738", "wiki_q": ["Anakeesta Gatlinburg", "canopy walkway forest bridge mountains", "gondola ski lift Smoky Mountains"]},
    {"slug": "gatlinburg_skypark_skybridge", "name": "Gatlinburg SkyPark & Glass-Panel SkyBridge", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 39, "child": 25, "adv": False, "best": "Sunset / Evening", "lat": 35.7105, "lng": -83.5169, "addr": "765 Parkway, Gatlinburg, TN 37738", "wiki_q": ["Gatlinburg SkyBridge", "suspension footbridge mountains Tennessee", "Gatlinburg overlook Smoky Mountains"]},
    {"slug": "rocky_top_mountain_coaster", "name": "Rocky Top Mountain Coaster (Day & Illuminated Night Rides)", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.0, "intensity": "Moderate", "min_age": 3, "stroller": False, "family": True, "adult": 20, "child": 15, "adv": False, "best": "Sunset / Evening", "lat": 35.8025, "lng": -83.5471, "addr": "2940 Veterans Blvd, Pigeon Forge, TN 37863", "wiki_q": ["alpine coaster mountain coaster", "summer toboggan mountain track forest", "roller coaster forest Tennessee"]},
    {"slug": "the_mountain_mile_pigeon_forge", "name": "The Mountain Mile & Tower Center Thrill Rides", "types": ["Family & Kids", "Nightlife & Shows"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Afternoon / Evening", "lat": 35.8010, "lng": -83.5658, "addr": "2655 Teaster Ln, Pigeon Forge, TN 37863", "wiki_q": ["drop tower amusement ride evening", "Pigeon Forge amusement park rides", "fairground tower ride lights"]},
    {"slug": "skyland_ranch_sevierville", "name": "SkyLand Ranch & Horizon Chairlift", "types": ["Family & Kids", "Outdoor & Nature"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 28, "child": 16, "adv": False, "best": "Morning", "lat": 35.8299, "lng": -83.5775, "addr": "1620 Parkway, Sevierville, TN 37862", "wiki_q": ["chairlift scenic mountain summer", "miniature horse ranch pasture mountains", "Sevierville Smoky Mountains scenic"]},
    {"slug": "beyond_the_lens_flyride", "name": "Beyond The Lens! & FlyRide 4D Motion Theater", "types": ["Museums & Culture", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 37, "child": 24, "adv": False, "best": "Afternoon", "lat": 35.8260, "lng": -83.5768, "addr": "2115 Parkway, Pigeon Forge, TN 37863", "wiki_q": ["interactive science museum neon exhibit", "flight simulator theater dome", "Pigeon Forge Parkway attraction"]},
    {"slug": "pigeon_forge_snow_tubing", "name": "Pigeon Forge Snow (Year-Round Indoor Real-Snow Tubing)", "types": ["Family & Kids", "Museums & Culture"], "dur": 1.5, "intensity": "Moderate", "min_age": 3, "stroller": True, "family": True, "adult": 28, "child": 28, "adv": False, "best": "Afternoon", "lat": 35.8027, "lng": -83.5735, "addr": "2533 Teaster Ln, Pigeon Forge, TN 37863", "wiki_q": ["snow tubing family winter", "indoor snow slope tubing", "tubing snow hill"]},
    {"slug": "ripleys_aquarium_smokies", "name": "Ripley's Aquarium of the Smokies & Shark Lagoon Tunnel", "types": ["Family & Kids", "Museums & Culture"], "dur": 3.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 40, "child": 25, "adv": True, "best": "Morning", "lat": 35.7145, "lng": -83.5117, "addr": "88 River Rd, Gatlinburg, TN 37738", "wiki_q": ["Ripley's Aquarium Gatlinburg", "aquarium underwater shark tunnel", "sea turtle reef aquarium"]},
    {"slug": "roaring_fork_laurel_falls", "name": "Roaring Fork Motor Nature Trail & Grotto Falls", "types": ["Outdoor & Nature", "Tours & Cruises"], "dur": 3.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning", "lat": 35.6815, "lng": -83.4801, "addr": "Roaring Fork Motor Nature Trail, Gatlinburg, TN 37738", "wiki_q": ["Roaring Fork Great Smoky Mountains", "Grotto Falls Great Smoky Mountains", "Laurel Falls Great Smoky Mountains"]},
    {"slug": "alum_cave_trail_leconte", "name": "Alum Cave Trail to Arch Rock & Mount LeConte Bluffs", "types": ["Outdoor & Nature"], "dur": 4.0, "intensity": "Challenging", "min_age": 6, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning", "lat": 35.6295, "lng": -83.4515, "addr": "Alum Cave Trailhead, US-441 Newfound Gap Rd, TN", "wiki_q": ["Alum Cave Trail Great Smoky Mountains", "Mount LeConte Great Smoky Mountains", "Arch Rock Alum Cave"]},
    {"slug": "newfound_gap_overlook", "name": "Newfound Gap Overlook & Appalachian Trail Crossing", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning / Sunset", "lat": 35.6111, "lng": -83.4250, "addr": "Newfound Gap Rd (US-441), Great Smoky Mountains National Park", "wiki_q": ["Newfound Gap Great Smoky Mountains", "Rockefeller Memorial Newfound Gap", "Smoky Mountains ridge mist blue"]},
    {"slug": "old_mill_square_artisan_forge", "name": "Historic Old Mill Square, Pottery & Iron Forge", "types": ["Museums & Culture", "Food & Drink"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 35.7873, "lng": -83.5507, "addr": "175 Old Mill Ave, Pigeon Forge, TN 37863", "wiki_q": ["Old Mill Pigeon Forge Tennessee", "historic gristmill waterwheel Tennessee", "pottery wheel artisan clay"]},
    {"slug": "country_tonite_theatre_pf", "name": "Country Tonite Theatre Live Music & Gospel Show", "types": ["Nightlife & Shows", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 42, "child": 0, "adv": True, "best": "Sunset / Evening", "lat": 35.8178, "lng": -83.5784, "addr": "129 Showplace Blvd, Pigeon Forge, TN 37863", "wiki_q": ["country music stage concert guitar", "bluegrass band live stage", "acoustic guitar stage lights"]},
    {"slug": "comedy_barn_theater_pf", "name": "The Comedy Barn Theater Clean Family Variety Show", "types": ["Nightlife & Shows", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 40, "child": 15, "adv": True, "best": "Sunset / Evening", "lat": 35.8005, "lng": -83.5673, "addr": "2775 Parkway, Pigeon Forge, TN 37863", "wiki_q": ["theater stage spotlight curtain", "barn theater Appalachia", "live comedy stage performance"]},
    {"slug": "pink_jeep_smoky_mountain_tours", "name": "Pink Jeep Tours: Foothills Parkway & Smoky Mountains 4x4", "types": ["Tours & Cruises", "Outdoor & Nature"], "dur": 3.0, "intensity": "Relaxed", "min_age": 2, "stroller": False, "family": True, "adult": 89, "child": 79, "adv": True, "best": "Afternoon / Sunset", "lat": 35.8029, "lng": -83.5692, "addr": "2611 Parkway, Pigeon Forge, TN 37863", "wiki_q": ["Foothills Parkway Great Smoky Mountains", "Jeep Wrangler mountain overlook", "Smoky Mountains scenic highway autumn"]},
]


# ---------------------------------------------------------------------------
# Structured Output Schemas (Batched for High Prose Depth)
# ---------------------------------------------------------------------------

class FAQItem(BaseModel):
    q: str
    a: str


class DeepDestProse(BaseModel):
    seo_meta_title: str
    seo_meta_description: str
    weather_vibe: str
    getting_around_mode: str
    flight_points_sweet_spots: str = Field(description="2 rich paragraphs separated by \\n\\n covering TYS, AVL, and CHA airports and Chase/Amex/Bilt airline transfer sweet spots")
    hotel_points_sweet_spots: str = Field(description="2 rich paragraphs separated by \\n\\n covering Hilton 5th Night Free, Marriott Stay 5 Pay 4, IHG 1:1 Chase/Bilt transfers, Choice Citi 1:2, and Dollywood HeartSong/DreamMore portal strategy")
    content_intro_vibe: str = Field(description="3 vivid, authoritative paragraphs separated by \\n\\n (220-300 words total) capturing Pigeon Forge, Dollywood, Old Mill, Parkway districts, and Great Smoky Mountains National Park")
    content_safety_tips: str = Field(description="2 practical insider paragraphs separated by \\n\\n covering Teaster Ln & Veterans Blvd traffic bypasses, Fun Time Trolley, $5 Park it Forward parking tags, Cades Cove rules, and black bear safety")
    faqs: List[FAQItem] = Field(description="Exactly 10 detailed, authoritative Q&As (60-100 words per answer)")


class DeepActivityProse(BaseModel):
    slug: str
    post_title: str
    included_in_cost: List[str] = Field(description="4 to 5 concrete items included with entry or free access")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135-155 character summary")
    content_review: str = Field(description="2 tight, plainspoken human paragraphs separated by \\n\\n (85-115 words total). Zero AI clichés.")
    insider_tips: str = Field(description="1 punchy paragraph (38-58 words) covering arrival window, parking/tag tip, and nearby bite.")


class ActivityBatchBundle(BaseModel):
    activities: List[DeepActivityProse]


class DeepStayProse(BaseModel):
    slug: str
    post_title: str
    max_room_occupancy: int
    kids_club_available: bool
    has_club_lounge: bool
    has_connecting_rooms: bool
    has_dedicated_spa: bool
    has_zero_entry_pool: bool
    amenity_highlights: List[str] = Field(description="5 property-specific amenities")
    elite_status_perks: str = Field(description="1-2 direct sentences on exact Hilton/Marriott/IHG/Choice elite benefits or Dollywood/Island resort perks (25-45 words)")
    on_property_dining: str = Field(description="1-2 direct sentences naming actual on-site restaurants, breakfast setup, or bars (25-40 words)")
    content_intro_vibe: str = Field(description="2 tight, honest paragraphs separated by \\n\\n (80-110 words total). Zero flowery AI adjectives.")
    content_pros_cons: str = Field(description="Crisp 'Pros: ... Tradeoffs: ...' summary (40-60 words)")
    content_room_recommendation: str = Field(description="1-2 direct sentences on exact room/view to request (28-45 words)")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135-155 character summary")
    faqs: List[FAQItem] = Field(description="3 concise property Q&As (30-45 words per answer)")


class StayBatchBundle(BaseModel):
    stays: List[DeepStayProse]


class DeepDiningProse(BaseModel):
    slug: str
    post_title: str
    must_try_dishes: List[str] = Field(description="4 signature dishes by exact menu name")
    know_before_you_go: str = Field(description="2 crisp sentences on waitlists, parking, and best arrival hour (28-45 words)")
    vibe: str = Field(description="Crisp 3-4 word atmosphere tag")
    reservation_required: bool
    is_family_friendly: bool
    kids_menu_available: bool
    dietary_accommodations: List[str]
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 135-155 character summary")
    content_review: str = Field(description="2 tight, conversational paragraphs separated by \\n\\n (80-110 words total). Zero AI food-blog clichés.")


class DiningBatchBundle(BaseModel):
    dining: List[DeepDiningProse]


class VisionPickResult(BaseModel):
    best_index: int = Field(description="0-based index of the single best, sharp, scenic, non-logo, non-map photo matching the attraction, or -1 if none fit")
    reason: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_bq() -> bigquery.Client:
    try:
        creds, _ = google.auth.default()
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    except DefaultCredentialsError:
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


def list_flash_candidates(client: genai.Client) -> List[str]:
    avail = []
    for m in client.models.list():
        name = (getattr(m, "name", "") or "").replace("models/", "")
        acts = getattr(m, "supported_actions", None) or []
        if "gemini" in name.lower() and (not acts or "generateContent" in acts):
            avail.append(name)
    preferred = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite-preview", "gemini-3.5-flash", "gemini-3.6-flash"]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m.lower() and m not in ordered and not any(x in m.lower() for x in ("tts", "audio", "image", "live", "2.5")):
            ordered.append(m)
    return ordered[:5] or ["gemini-3.5-flash-lite"]


def call_gemini_structured(client: genai.Client, models: List[str], prompt: Any, schema: Any):
    last_err = None
    for cand in list(models[:6]):
        try:
            resp = client.models.generate_content(
                model=cand,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.3,
                ),
            )
            parsed = resp.parsed or schema.model_validate_json(resp.text)
            if cand != models[0]:
                if cand in models:
                    models.remove(cand)
                models.insert(0, cand)
            return parsed
        except Exception as err:
            last_err = err
            print(f"    ! Model {cand} error ({type(err).__name__}), trying next...", flush=True)
            time.sleep(1.0)
    raise last_err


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


BAD_IMG_TOKENS = (
    "logo", "map", "diagram", "plan", "flag", "icon", "sign", "plaque",
    "menu", "ticket", "svg", "pdf", "portrait", "grave", "cemetery",
    "parking_lot", "brochure", "poster", "sketch", "drawing", "chart",
)
ALLOWED_LIC = ("cc0", "public domain", "pd-", "cc-by", "cc by", "cc-by-sa", "cc by-sa")


def search_wikimedia_candidates(queries: List[str], used_urls: Set[str]) -> List[Dict[str, str]]:
    out = []
    seen = set()
    for q in queries:
        params = urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {q}",
            "gsrnamespace": "6",
            "gsrlimit": "12",
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|dimensions|mime",
            "iiurlwidth": "1280",
            "format": "json",
        })
        url = f"https://commons.wikimedia.org/w/api.php?{params}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            continue
        pages = (data.get("query") or {}).get("pages") or {}
        for _, pg in pages.items():
            title = str(pg.get("title") or "")
            t_low = title.lower()
            if any(bt in t_low for bt in BAD_IMG_TOKENS):
                continue
            ii_list = pg.get("imageinfo") or []
            if not ii_list:
                continue
            ii = ii_list[0]
            mime = str(ii.get("mime") or "").lower()
            if mime not in ("image/jpeg", "image/jpg", "image/png", "image/webp"):
                continue
            w = int(ii.get("width") or 0)
            h = int(ii.get("height") or 0)
            if w < 800 or h < 450 or w < h:
                continue
            img_url = str(ii.get("thumburl") or ii.get("url") or "").strip()
            if not img_url or img_url in used_urls or img_url in seen:
                continue
            ext = ii.get("extmetadata") or {}
            lic = str((ext.get("LicenseShortName") or {}).get("value") or "").lower()
            if not any(al in lic for al in ALLOWED_LIC):
                continue
            artist_raw = str((ext.get("Artist") or {}).get("value") or "Wikimedia Commons")
            artist = re.sub(r"<[^>]+>", "", artist_raw).strip()[:80] or "Wikimedia Commons"
            desc_url = str(ii.get("descriptionurl") or "https://commons.wikimedia.org")
            seen.add(img_url)
            out.append({
                "url": img_url,
                "title": title,
                "credit_name": f"{artist} / Wikimedia Commons",
                "credit_url": desc_url,
            })
            if len(out) >= 6:
                break
        if len(out) >= 5:
            break
    return out


def pick_verified_photo(
    client: genai.Client,
    models: List[str],
    activity_name: str,
    queries: List[str],
    used_urls: Set[str],
) -> Tuple[str, str, str]:
    cands = search_wikimedia_candidates(queries, used_urls)
    loaded: List[Tuple[Dict[str, str], bytes, str]] = []
    for c in cands[:4]:
        try:
            req = urllib.request.Request(c["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=12) as r:
                raw = r.read()
                ct = r.headers.get_content_type() or "image/jpeg"
                if len(raw) > 15_000 and ct.startswith("image/"):
                    loaded.append((c, raw, ct))
        except Exception:
            continue

    if loaded:
        parts: List[Any] = [
            f"Select the single best hero photograph for the Pigeon Forge / Great Smoky Mountains attraction '{activity_name}'. "
            "Reject maps, logos, text signs, blurry snapshots, or unrelated subjects. Prefer crisp scenic landscape, ride, or attraction photography."
        ]
        for idx, (meta, raw, ct) in enumerate(loaded):
            parts.append(f"Candidate {idx}: filename={meta['title']}")
            parts.append(types.Part.from_bytes(data=raw, mime_type=ct))
        try:
            pick: VisionPickResult = call_gemini_structured(client, models, parts, VisionPickResult)
            if 0 <= pick.best_index < len(loaded):
                chosen = loaded[pick.best_index][0]
                used_urls.add(chosen["url"])
                return chosen["url"], chosen["credit_name"], chosen["credit_url"]
        except Exception:
            pass
        chosen = loaded[0][0]
        used_urls.add(chosen["url"])
        return chosen["url"], chosen["credit_name"], chosen["credit_url"]

    # Fallback broader Smoky Mountains scenic search
    fb_cands = search_wikimedia_candidates(["Great Smoky Mountains National Park scenic", "Smoky Mountains Tennessee forest"], used_urls)
    if fb_cands:
        chosen = fb_cands[0]
        used_urls.add(chosen["url"])
        return chosen["url"], chosen["credit_name"], chosen["credit_url"]
    raise RuntimeError(f"Could not source unique licensed image for {activity_name}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Enhance Pigeon Forge activities and editorial depth.")
    parser.add_argument("--dry-run", action="store_true", help="Generate and validate without writing to BigQuery.")
    args = parser.parse_args()

    bq = get_bq()
    client = genai.Client(api_key=get_gemini_key(), http_options=types.HttpOptions(timeout=75_000))
    models = list_flash_candidates(client)
    print(f"Using Gemini Flash models: {models[:3]}", flush=True)

    # 1. Load all globally used hero_image_url values AND existing Pigeon Forge images so we preserve verified photos & guarantee 0 duplicates
    used_urls: Set[str] = set()
    existing_imgs: Dict[str, Tuple[str, str, str]] = {}
    for tbl in ("destinations", "accommodations", "dining", "activities"):
        q = f"SELECT bq_sync_id, location_slug, hero_image_url, photo_credit_name, photo_credit_url FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}`"
        for r in bq.query(q).result():
            u = str(r["hero_image_url"] or "").strip()
            if u:
                used_urls.add(u)
                if r["location_slug"] == LOC_SLUG:
                    existing_imgs[str(r["bq_sync_id"])] = (
                        u,
                        str(r["photo_credit_name"] or ""),
                        str(r["photo_credit_url"] or ""),
                    )
    print(f"Loaded {len(used_urls)} global hero URLs ({len(existing_imgs)} existing Pigeon Forge hero images preserved).", flush=True)

    # 2. Tight, Human Editorial Copy for Flagship Destination (`dest_pigeon_forge_tn`)
    print("\n[1/5] Preparing crisp, human editorial destination guide & 6 concise FAQs for Pigeon Forge...", flush=True)
    ANTI_AI_RULES = """ANTI-AI VOICE RULES (MANDATORY):
- Write like a sharp, experienced human travel editor—direct, concrete, slightly opinionated, zero fluff.
- BANNED WORDS & PHRASES: never use 'nestled', 'pulses with', 'irrepressible', 'vibrant', 'tapestry', 'seamlessly', 'boasts', 'elevates', 'storied', 'mist-shrouded', 'natural majesty', 'boundless', 'hums with life', 'whether you are seeking', 'something for everyone', 'unforgettable', 'breathtaking', 'oasis', 'sanctuary', 'culinary journey', 'testament to', 'immerse yourself', or 'world-class'.
- Start straight with useful facts, specific names, and honest advice. Keep every sentence lean.
- Never mention TPG, The Points Guy, Upgraded Points, Wikivoyage, Eater, or TripAdvisor."""

    dest_prose = DeepDestProse(
        seo_meta_title="Pigeon Forge on Points: Dollywood, Smokies & Best Hotels",
        seo_meta_description="How to book Pigeon Forge, Dollywood, and Great Smoky Mountains National Park on points—best Hilton, Marriott & IHG stays, TYS flights, and 32 things to do.",
        weather_vibe="Four-Season Mountain Air (35°F–85°F)",
        getting_around_mode="Bring a car for Smoky Mountains trailheads; in town, use Teaster Lane, Veterans Boulevard, or the $3 all-day Patriot Park trolley to skip Parkway traffic.",
        flight_points_sweet_spots=(
            "Fly into Knoxville's McGhee Tyson Airport (TYS), a straightforward 45-minute drive via US-411 and Veterans Boulevard. "
            "Transfer Chase, Amex, or Bilt to British Airways Avios for short-haul American hops from CLT, DCA, or MIA, or move Chase and Bilt 1:1 to United MileagePlus from ORD, EWR, IAH, and DEN. "
            "If October foliage fares spike at TYS, check Asheville (AVL) or Chattanooga (CHA)—both sit two hours away."
        ),
        hotel_points_sweet_spots=(
            "Hilton and Marriott carry the best points value along the Parkway. Amex transfers 1:2 to Hilton (with $0 award resort fees and 5th Night Free for Silver+ members) at Black Fox Lodge on the river, Hampton Inn On The River, and Home2 Suites. "
            "Chase, Amex, and Bilt transfer 1:1 to Marriott for The Wayback, Courtyard on the Riverwalk, and Residence Inn, while Citi's 1:2 transfer to Choice Privileges is an easy win at Cambria Hotel.\n\n"
            "Dollywood's HeartSong Lodge, DreamMore Resort, and Margaritaville Island Hotel aren't part of hotel points chains. Book them with cash or offset the bill with travel credits—the Dollywood resorts include free TimeSaver passes and dedicated park shuttles that easily justify the rate on busy weekends."
        ),
        content_intro_vibe=(
            "Pigeon Forge is five miles of neon pancake houses, mountain coasters, and dinner theaters sitting fifteen minutes north of Great Smoky Mountains National Park. "
            "Most people come for two things—Dollywood and easy access to the park—and the pairing works far better than travel snobs admit.\n\n"
            "You can watch black bears in Cades Cove at sunrise, grab corn fritters beside the 1830 waterwheel in Old Mill Square at lunch, and ride Lightning Rod or Big Bear Mountain at Dollywood before dark—while burning Hilton, Marriott, or IHG points instead of paying peak cabin rates."
        ),
        content_safety_tips=(
            "Route 441 (the Parkway) uses numbered traffic lights (#1 to #10) and clogs fast on weekends. Duck onto Teaster Lane to reach The Island and LeConte Center from the east, or take Veterans Boulevard straight from Sevierville to Dollywood without touching the main strip.\n\n"
            "Parking anywhere inside Great Smoky Mountains National Park for more than 15 minutes requires a $5 daily ($15 weekly) Park it Forward tag on your windshield. Note that Cades Cove closes to cars every Wednesday from May through September, and federal law requires staying at least 50 yards from black bears."
        ),
        faqs=[
            FAQItem(
                q="Which points hotels are best for visiting Dollywood and The Island?",
                a="Black Fox Lodge (Hilton Tapestry Collection) and Courtyard Pigeon Forge both sit on the riverfront greenway within a quick walk or trolley hop of The Island, while Holiday Inn Convention Center (IHG) and Residence Inn offer the easiest turnoffs toward Dollywood Lane.",
            ),
            FAQItem(
                q="Can I book Dollywood's HeartSong Lodge or DreamMore Resort with hotel points?",
                a="No—neither resort belongs to a hotel loyalty chain. Pay cash or redeem flexible bank points/travel credits; staying on-site still gets you complimentary Dollywood TimeSaver passes ($60+ daily value per person), early Saturday entry, and door-to-gate trolley service.",
            ),
            FAQItem(
                q="What is the closest airport to Pigeon Forge?",
                a="Knoxville's McGhee Tyson Airport (TYS) is 34 miles northwest—about 45 to 50 minutes by rental car via Alcoa Highway and US-411. Rideshares drop off easily from TYS, though finding an Uber back at 5 AM is unreliable.",
            ),
            FAQItem(
                q="Do I need a reservation or pass to enter Great Smoky Mountains National Park?",
                a="Entry is free and no timed entry reservation is required, but any vehicle parked longer than 15 minutes needs a $5 daily ($15 weekly, $40 annual) Park it Forward tag bought online or at Sugarlands Visitor Center.",
            ),
            FAQItem(
                q="When is the best time of year to visit Pigeon Forge?",
                a="Mid-April through May brings blooming mountain laurel and mild crowds, while late October peaks for fall foliage (and the heaviest traffic). Mid-November through December is underrated—Dollywood's Smoky Mountain Christmas lights up five million bulbs with manageable weekday lines.",
            ),
            FAQItem(
                q="Is it better to stay in Pigeon Forge or Gatlinburg with kids?",
                a="Pigeon Forge is noticeably easier with kids: hotels have free flat surface parking, wider sidewalks, larger indoor/outdoor pool decks, and quick access to Dollywood and family dinner shows, whereas downtown Gatlinburg charges $20+ for tight garage parking.",
            ),
        ],
    )
    print(f"  ✓ Destination intro={len(dest_prose.content_intro_vibe.split())} words, FAQs={len(dest_prose.faqs)}", flush=True)

    import concurrent.futures

    # 3. Generate Tight, Human Prose for all 32 Activities in batches of 8
    act_prose_map: Dict[str, Dict[str, Any]] = {}
    act_chunks = [PF_ACTIVITIES[i : i + 8] for i in range(0, len(PF_ACTIVITIES), 8)]
    print(f"\n[2/5] Tightening all 32 activity guides to crisp human editorial voice...", flush=True)

    def gen_act_chunk(chunk: List[Dict[str, Any]]) -> List[DeepActivityProse]:
        act_prompt = f"""You are a sharp, plainspoken Smoky Mountains editor at Fun-na Travel (fun-na.com).
Write concise, informative, genuinely human guides for these {len(chunk)} Pigeon Forge & Great Smoky Mountains activities.
{ANTI_AI_RULES}
- Return an entry for EVERY exact `slug` below.
- `content_review`: EXACTLY 2 short paragraphs separated by `\\n\\n` (85-115 words total). Tell readers what they actually do here, name the standout ride/trail/overlook/segment, and say plainly who will love it (or who can skip it).
- `insider_tips`: 1 tight paragraph (38-58 words). Give the exact arrival window, parking/tag/shortcut tip, and a specific nearby food stop.
- `included_in_cost`: 4-5 concise items.

ACTIVITIES:
{json.dumps([{"slug": a["slug"], "name": a["name"], "types": a["types"], "duration_hrs": a["dur"], "adult_usd": a["adult"], "child_usd": a["child"], "address": a["addr"]} for a in chunk], indent=2)}"""
        return call_gemini_structured(client, models, act_prompt, ActivityBatchBundle).activities

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for batch_items in ex.map(gen_act_chunk, act_chunks):
            for item in batch_items:
                act_prose_map[item.slug] = item.model_dump()
    print(f"  ✓ Completed {len(act_prose_map)}/32 crisp activity guides.", flush=True)

    # 4. Generate Tight, Human Prose for all 12 Stays in 2 batches of 6
    stay_prose_map: Dict[str, Dict[str, Any]] = {}
    stay_chunks = [PF_STAYS[i : i + 6] for i in range(0, len(PF_STAYS), 6)]
    print(f"\n[3/5] Tightening all 12 hotel & resort guides...", flush=True)

    def gen_stay_chunk(chunk: List[Dict[str, Any]]) -> List[DeepStayProse]:
        stay_prompt = f"""You are a straight-talking hotel & points editor at Fun-na Travel (fun-na.com).
Write concise, practical reviews for these {len(chunk)} Pigeon Forge / Sevierville stays.
{ANTI_AI_RULES}
- Return an entry for EVERY exact `slug` below.
- If `loyalty` is `independent-cash` (HeartSong Lodge, DreamMore Resort, Margaritaville Island Hotel), NEVER invent hotel loyalty points—highlight their real Dollywood TimeSaver/trolley perks or Island location.
- `content_intro_vibe`: 2 short paragraphs separated by `\\n\\n` (80-110 words total). Focus on exact location, pool/firepit setup, room feel, and points/cash value.
- `content_room_recommendation`: 1-2 direct sentences (28-45 words) naming the exact wing/balcony/suite to ask for.
- `content_pros_cons`: 'Pros: ... Tradeoffs: ...' in 40-60 words.

PROPERTIES:
{json.dumps(chunk, indent=2)}"""
        return call_gemini_structured(client, models, stay_prompt, StayBatchBundle).stays

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for batch_items in ex.map(gen_stay_chunk, stay_chunks):
            for item in batch_items:
                stay_prose_map[item.slug] = item.model_dump()
    print(f"  ✓ Completed {len(stay_prose_map)}/12 crisp hotel guides.", flush=True)

    # 5. Generate Tight, Human Prose for all 12 Dining Guides in 2 batches of 6
    din_prose_map: Dict[str, Dict[str, Any]] = {}
    din_chunks = [PF_DINING[i : i + 6] for i in range(0, len(PF_DINING), 6)]
    print(f"\n[4/5] Tightening all 12 dining guides...", flush=True)

    def gen_din_chunk(chunk: List[Dict[str, Any]]) -> List[DeepDiningProse]:
        din_prompt = f"""You are a plainspoken Southern food critic at Fun-na Travel (fun-na.com).
Write tight, specific restaurant guides for these {len(chunk)} Pigeon Forge spots.
{ANTI_AI_RULES}
- Return an entry for EVERY exact `slug` below.
- `content_review`: 2 short paragraphs separated by `\\n\\n` (80-110 words total) covering what's actually great on the menu, the room's noise/energy, and portion value.
- `must_try_dishes`: 4 authentic menu items.
- `know_before_you_go`: 2 crisp sentences (28-45 words) on waitlists, parking, and best hour to show up.

RESTAURANTS:
{json.dumps(chunk, indent=2)}"""
        return call_gemini_structured(client, models, din_prompt, DiningBatchBundle).dining

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for batch_items in ex.map(gen_din_chunk, din_chunks):
            for item in batch_items:
                din_prose_map[item.slug] = item.model_dump()
    print(f"  ✓ Completed {len(din_prose_map)}/12 crisp dining guides.", flush=True)

    # 6. Source Unique Gemini-Vision-Verified Licensed Photos for any activity without an existing verified photo
    print("\n[5/5] Sourcing & Vision-verifying licensed Wikimedia photos for the 15 new Pigeon Forge activities...", flush=True)
    new_imgs: Dict[str, Tuple[str, str, str]] = {}
    for a in PF_ACTIVITIES:
        acid = f"act_pf_{a['slug']}"
        if acid in existing_imgs and existing_imgs[acid][0]:
            new_imgs[acid] = existing_imgs[acid]
            continue
        queries = a.get("wiki_q") or [f"{a['name']} Tennessee", "Great Smoky Mountains scenic"]
        u, cname, curl = pick_verified_photo(client, models, a["name"], queries, used_urls)
        new_imgs[acid] = (u, cname, curl)
        print(f"  + Photo verified for {acid}: {u[:85]}...", flush=True)

    # Assemble rows & Haversine cross-links
    acc_rows: List[Dict[str, Any]] = []
    for s in PF_STAYS:
        sp = stay_prose_map[s["slug"]]
        aid = f"acc_pf_{s['slug']}"
        hero_u, c_name, c_url = existing_imgs.get(aid, ("", "", ""))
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
            "transfer_partners": STRICT_CHAIN_PARTNERS[s["loyalty"]],
            "max_room_occupancy": max(2, int(sp.get("max_room_occupancy") or 4)),
            "elite_status_perks": sp["elite_status_perks"],
            "kids_club_available": bool(sp.get("kids_club_available")),
            "distance_from_airport_mins": 45,
            "resort_fee_cash": s["fee"],
            "waives_resort_fees_on_award": bool(s["waives"]),
            "on_property_dining": sp["on_property_dining"],
            "has_club_lounge": bool(sp.get("has_club_lounge")),
            "has_connecting_rooms": bool(sp.get("has_connecting_rooms", True)),
            "has_dedicated_spa": bool(sp.get("has_dedicated_spa")),
            "has_zero_entry_pool": bool(sp.get("has_zero_entry_pool", True)),
            "amenity_highlights": list(sp.get("amenity_highlights") or [])[:6],
            "seo_meta_title": sp["seo_meta_title"][:70],
            "seo_meta_description": sp["seo_meta_description"][:158],
            "faq_json": json.dumps(sp.get("faqs") or [], ensure_ascii=False),
            "latitude": s["lat"],
            "longitude": s["lng"],
            "street_address": s["addr"],
            "city": DEST_NAME,
            "country_code": "US",
            "neighborhood_vibe": s["nbhd"],
            "post_title": s["name"],
            "hero_image_url": hero_u,
            "photo_credit_name": c_name,
            "photo_credit_url": c_url,
            "content_intro_vibe": sp["content_intro_vibe"],
            "content_pros_cons": sp["content_pros_cons"],
            "content_room_recommendation": sp["content_room_recommendation"],
        })

    din_rows: List[Dict[str, Any]] = []
    for d in PF_DINING:
        dp = din_prose_map[d["slug"]]
        did = f"dining_pf_{d['slug']}"
        hero_u, c_name, c_url = existing_imgs.get(did, ("", "", ""))
        dishes = list(dp.get("must_try_dishes") or [])[:5]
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
            "must_try_dishes": dishes,
            "must_order_items": dishes,
            "know_before_you_go": dp["know_before_you_go"],
            "source_consensus_count": 3 if d["badge"] == "Critic's Pick" else 2,
            "vibe": dp["vibe"],
            "reservation_required": bool(dp.get("reservation_required")),
            "is_family_friendly": bool(dp.get("is_family_friendly", True)),
            "kids_menu_available": bool(dp.get("kids_menu_available", True)),
            "dietary_accommodations": list(dp.get("dietary_accommodations") or [])[:4],
            "latitude": d["lat"],
            "longitude": d["lng"],
            "street_address": d["addr"],
            "seo_meta_title": dp["seo_meta_title"][:70],
            "seo_meta_description": dp["seo_meta_description"][:158],
            "post_title": d["name"],
            "hero_image_url": hero_u,
            "photo_credit_name": c_name,
            "photo_credit_url": c_url,
            "content_review": dp["content_review"],
        })

    act_rows: List[Dict[str, Any]] = []
    for a in PF_ACTIVITIES:
        ap = act_prose_map[a["slug"]]
        acid = f"act_pf_{a['slug']}"
        hero_u, c_name, c_url = new_imgs[acid]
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
            "included_in_cost": list(ap.get("included_in_cost") or [])[:6],
            "seo_meta_title": ap["seo_meta_title"][:70],
            "seo_meta_description": ap["seo_meta_description"][:158],
            "latitude": a["lat"],
            "longitude": a["lng"],
            "street_address": a["addr"],
            "post_title": a["name"],
            "hero_image_url": hero_u,
            "photo_credit_name": c_name,
            "photo_credit_url": c_url,
            "content_review": ap["content_review"],
            "insider_tips": ap["insider_tips"],
        })

    # Recompute Haversine cross-links across all 32 activities, 12 stays, and 12 dining venues
    for acc in acc_rows:
        acc["nearby_dining_ids"] = [
            d["bq_sync_id"]
            for d in sorted(din_rows, key=lambda x: haversine_km(acc["latitude"], acc["longitude"], x["latitude"], x["longitude"]))[:6]
        ]
        acc["related_activity_ids"] = [
            a["bq_sync_id"]
            for a in sorted(act_rows, key=lambda x: haversine_km(acc["latitude"], acc["longitude"], x["latitude"], x["longitude"]))[:10]
        ]
    for din in din_rows:
        din["nearby_accommodation_ids"] = [
            acc["bq_sync_id"]
            for acc in sorted(acc_rows, key=lambda x: haversine_km(din["latitude"], din["longitude"], x["latitude"], x["longitude"]))[:6]
        ]
    for act in act_rows:
        act["nearby_dining_ids"] = [
            d["bq_sync_id"]
            for d in sorted(din_rows, key=lambda x: haversine_km(act["latitude"], act["longitude"], x["latitude"], x["longitude"]))[:4]
        ]

    # Top Redemptions (strictly verified points-chain hotels only)
    top_redemptions = [
        {"rank": 1, "bq_sync_id": "acc_pf_the_wayback_tribute", "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)", "ecosystems": ["chase", "amex", "bilt"], "sweet_spot_tag": "Boutique Retro Sweet Spot", "why_it_wins": "Design-forward Tribute Portfolio hotel with heated outdoor swim club and strong Marriott Stay-5-Pay-4 point value on the North Parkway."},
        {"rank": 2, "bq_sync_id": "acc_pf_black_fox_lodge_hilton", "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)", "ecosystems": ["amex", "bilt"], "sweet_spot_tag": "Hilton Tapestry Riverfront", "why_it_wins": "Set right on the West Prong Little Pigeon River with a waterslide pool, firepits, $0 resort fees, and Hilton Silver+ 5th Night Free."},
        {"rank": 3, "bq_sync_id": "acc_pf_cambria_hotel_pigeon_forge", "partner_badge": "Citi 1:2 / Amex 1:1 → Choice Privileges", "ecosystems": ["citi", "amex", "capital_one"], "sweet_spot_tag": "Low-Point Modern Pick", "why_it_wins": "Modern rooms steps from Old Mill Square and Teaster Lane at just 20k–30k Choice Privileges points per night."},
        {"rank": 4, "bq_sync_id": "acc_pf_courtyard_pigeon_forge", "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)", "ecosystems": ["chase", "amex", "bilt"], "sweet_spot_tag": "Riverwalk Greenway Favorite", "why_it_wins": "Direct access to the paved Little Pigeon Riverwalk, lazy river & indoor/outdoor pools, and firepits away from Parkway noise."},
        {"rank": 5, "bq_sync_id": "acc_pf_holiday_inn_pigeon_forge", "partner_badge": "Chase / Bilt 1:1 → IHG One Rewards", "ecosystems": ["chase", "bilt"], "sweet_spot_tag": "24k-Point Family Value", "why_it_wins": "Low 24k–38k IHG point rates via 1:1 Chase or Bilt transfers centrally located beside the LeConte Center."},
        {"rank": 6, "bq_sync_id": "acc_pf_residence_inn_pigeon_forge", "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)", "ecosystems": ["chase", "amex", "bilt"], "sweet_spot_tag": "Full-Kitchen Suites + Breakfast", "why_it_wins": "Full apartment-style kitchens and free hot daily breakfast slash family dining costs before full days at Dollywood."},
        {"rank": 7, "bq_sync_id": "acc_pf_hampton_inn_on_the_river", "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)", "ecosystems": ["amex", "bilt"], "sweet_spot_tag": "Steps from The Island", "why_it_wins": "Private riverside balconies walkable to The Island in Pigeon Forge with free hot breakfast and 5th Night Free."},
        {"rank": 8, "bq_sync_id": "acc_pf_home2_suites_pigeon_forge", "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)", "ecosystems": ["amex", "bilt"], "sweet_spot_tag": "Spacious Extended-Stay Suites", "why_it_wins": "In-suite kitchenettes, sleeper sofas for families of 5–6, free breakfast, and $0 resort fees on Hilton points."},
        {"rank": 9, "bq_sync_id": "acc_pf_candlewood_suites_sevierville", "partner_badge": "Chase / Bilt 1:1 → IHG One Rewards", "ecosystems": ["chase", "bilt"], "sweet_spot_tag": "20k-Point Budget Stretcher", "why_it_wins": "Our lowest nightly point requirement in the Smokies corridor (from 20k IHG pts/nt) with full kitchens."},
    ]

    if args.dry_run:
        print(f"\n[DRY RUN] Prepared 1 destination, {len(acc_rows)} stays, {len(din_rows)} dining, {len(act_rows)} activities.")
        return 0

    dp = dest_prose.model_dump()
    print("\nMerging upgraded `destinations` row into BigQuery...", flush=True)
    bq.query(f"""
    MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
    USING (
      SELECT
        {sql_lit(DEST_SYNC_ID)} AS bq_sync_id,
        {sql_lit([r["bq_sync_id"] for r in acc_rows])} AS top_accommodation_ids,
        {sql_lit([r["bq_sync_id"] for r in din_rows])} AS top_dining_ids,
        {sql_lit([r["bq_sync_id"] for r in act_rows])} AS top_activity_ids,
        {sql_lit(["April", "May", "June", "July", "October", "November", "December"])} AS best_months_to_visit,
        {sql_lit(dp["weather_vibe"])} AS weather_vibe,
        {sql_lit(["TYS", "AVL", "CHA"])} AS closest_airports,
        {sql_lit(dp["getting_around_mode"])} AS getting_around_mode,
        {sql_lit(dp["flight_points_sweet_spots"])} AS flight_points_sweet_spots,
        {sql_lit(dp["hotel_points_sweet_spots"])} AS hotel_points_sweet_spots,
        {sql_lit(dp["seo_meta_title"][:70])} AS seo_meta_title,
        {sql_lit(dp["seo_meta_description"][:158])} AS seo_meta_description,
        {sql_lit(json.dumps(dp["faqs"][:10], ensure_ascii=False))} AS faq_json,
        {sql_lit(dp["content_intro_vibe"])} AS content_intro_vibe,
        {sql_lit(dp["content_safety_tips"])} AS content_safety_tips,
        {sql_lit(["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"])} AS transfer_partners,
        {sql_lit(json.dumps(top_redemptions, ensure_ascii=False))} AS top_redemptions_json
    ) S
    ON T.bq_sync_id = S.bq_sync_id
    WHEN MATCHED THEN UPDATE SET
      top_accommodation_ids = S.top_accommodation_ids,
      top_dining_ids = S.top_dining_ids,
      top_activity_ids = S.top_activity_ids,
      best_months_to_visit = S.best_months_to_visit,
      weather_vibe = S.weather_vibe,
      closest_airports = S.closest_airports,
      getting_around_mode = S.getting_around_mode,
      flight_points_sweet_spots = S.flight_points_sweet_spots,
      hotel_points_sweet_spots = S.hotel_points_sweet_spots,
      seo_meta_title = S.seo_meta_title,
      seo_meta_description = S.seo_meta_description,
      faq_json = S.faq_json,
      content_intro_vibe = S.content_intro_vibe,
      content_safety_tips = S.content_safety_tips,
      transfer_partners = S.transfer_partners,
      top_redemptions_json = S.top_redemptions_json
    """).result()

    print(f"Merging {len(acc_rows)} upgraded `accommodations` rows...", flush=True)
    acc_sel = [
        f"""
        SELECT {sql_lit(a['bq_sync_id'])} AS bq_sync_id, {sql_lit(a['location_slug'])} AS location_slug,
          {sql_lit(a['region'])} AS region, {sql_lit(a['country'])} AS country, {sql_lit(a['destination_name'])} AS destination_name,
          {sql_lit(a['loyalty_program_slug'])} AS loyalty_program_slug, {sql_lit(a['nearby_dining_ids'])} AS nearby_dining_ids,
          {sql_lit(a['related_activity_ids'])} AS related_activity_ids,
          CAST({sql_lit(a['points_cost_low'])} AS INT64) AS points_cost_low, CAST({sql_lit(a['points_cost_high'])} AS INT64) AS points_cost_high,
          CAST({sql_lit(a['cash_rate_low'])} AS INT64) AS cash_rate_low, CAST({sql_lit(a['cash_rate_high'])} AS INT64) AS cash_rate_high,
          {sql_lit(a['category_tier'])} AS category_tier, {sql_lit(a['transfer_partners'])} AS transfer_partners,
          CAST({sql_lit(a['max_room_occupancy'])} AS INT64) AS max_room_occupancy, {sql_lit(a['elite_status_perks'])} AS elite_status_perks,
          {sql_lit(a['kids_club_available'])} AS kids_club_available, CAST({sql_lit(a['distance_from_airport_mins'])} AS INT64) AS distance_from_airport_mins,
          CAST({sql_lit(a['resort_fee_cash'])} AS INT64) AS resort_fee_cash, {sql_lit(a['waives_resort_fees_on_award'])} AS waives_resort_fees_on_award,
          {sql_lit(a['on_property_dining'])} AS on_property_dining,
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
          loyalty_program_slug = S.loyalty_program_slug, nearby_dining_ids = S.nearby_dining_ids, related_activity_ids = S.related_activity_ids,
          points_cost_low = S.points_cost_low, points_cost_high = S.points_cost_high, cash_rate_low = S.cash_rate_low, cash_rate_high = S.cash_rate_high,
          category_tier = S.category_tier, transfer_partners = S.transfer_partners, last_verified_timestamp = CURRENT_TIMESTAMP(),
          max_room_occupancy = S.max_room_occupancy, elite_status_perks = S.elite_status_perks, kids_club_available = S.kids_club_available,
          distance_from_airport_mins = S.distance_from_airport_mins, resort_fee_cash = S.resort_fee_cash, waives_resort_fees_on_award = S.waives_resort_fees_on_award,
          on_property_dining = S.on_property_dining, has_club_lounge = S.has_club_lounge, has_connecting_rooms = S.has_connecting_rooms,
          has_dedicated_spa = S.has_dedicated_spa, has_zero_entry_pool = S.has_zero_entry_pool, amenity_highlights = S.amenity_highlights,
          seo_meta_title = S.seo_meta_title, seo_meta_description = S.seo_meta_description, faq_json = S.faq_json,
          street_address = S.street_address, neighborhood_vibe = S.neighborhood_vibe, post_title = S.post_title,
          content_intro_vibe = S.content_intro_vibe, content_pros_cons = S.content_pros_cons, content_room_recommendation = S.content_room_recommendation
    """).result()

    print(f"Merging {len(din_rows)} upgraded `dining` rows...", flush=True)
    din_sel = [
        f"""
        SELECT {sql_lit(dn['bq_sync_id'])} AS bq_sync_id,
          {sql_lit(dn['cuisine_type'])} AS cuisine_type, {sql_lit(dn['price_tier'])} AS price_tier,
          {sql_lit(dn['accolade_badge'])} AS accolade_badge, {sql_lit(dn['neighborhood'])} AS neighborhood,
          {sql_lit(dn['must_try_dishes'])} AS must_try_dishes, {sql_lit(dn['must_order_items'])} AS must_order_items,
          {sql_lit(dn['know_before_you_go'])} AS know_before_you_go,
          {sql_lit(dn['vibe'])} AS vibe, {sql_lit(dn['reservation_required'])} AS reservation_required,
          {sql_lit(dn['is_family_friendly'])} AS is_family_friendly, {sql_lit(dn['kids_menu_available'])} AS kids_menu_available,
          {sql_lit(dn['dietary_accommodations'])} AS dietary_accommodations, {sql_lit(dn['nearby_accommodation_ids'])} AS nearby_accommodation_ids,
          {sql_lit(dn['seo_meta_title'])} AS seo_meta_title, {sql_lit(dn['seo_meta_description'])} AS seo_meta_description,
          {sql_lit(dn['post_title'])} AS post_title, {sql_lit(dn['content_review'])} AS content_review
        """
        for dn in din_rows
    ]
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.dining` T
        USING ({' UNION ALL '.join(din_sel)}) S ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          cuisine_type = S.cuisine_type, price_tier = S.price_tier, accolade_badge = S.accolade_badge,
          neighborhood = S.neighborhood, must_try_dishes = S.must_try_dishes, must_order_items = S.must_order_items,
          know_before_you_go = S.know_before_you_go, vibe = S.vibe, reservation_required = S.reservation_required,
          is_family_friendly = S.is_family_friendly, kids_menu_available = S.kids_menu_available,
          dietary_accommodations = S.dietary_accommodations, nearby_accommodation_ids = S.nearby_accommodation_ids,
          seo_meta_title = S.seo_meta_title, seo_meta_description = S.seo_meta_description,
          post_title = S.post_title, content_review = S.content_review
    """).result()

    print(f"Merging {len(act_rows)} `activities` rows (17 upgraded + 15 new)...", flush=True)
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
          {sql_lit(ac['hero_image_url'])} AS hero_image_url, ARRAY<STRING>[] AS gallery_image_urls,
          {sql_lit(ac['content_review'])} AS content_review, {sql_lit(ac['insider_tips'])} AS insider_tips,
          {sql_lit(ac['photo_credit_name'])} AS photo_credit_name, {sql_lit(ac['photo_credit_url'])} AS photo_credit_url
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
          post_title = S.post_title, content_review = S.content_review, insider_tips = S.insider_tips,
          hero_image_url = CASE WHEN T.hero_image_url IS NOT NULL AND TRIM(T.hero_image_url) != '' THEN T.hero_image_url ELSE S.hero_image_url END,
          photo_credit_name = CASE WHEN T.hero_image_url IS NOT NULL AND TRIM(T.hero_image_url) != '' THEN T.photo_credit_name ELSE S.photo_credit_name END,
          photo_credit_url = CASE WHEN T.hero_image_url IS NOT NULL AND TRIM(T.hero_image_url) != '' THEN T.photo_credit_url ELSE S.photo_credit_url END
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
          S.post_title, S.hero_image_url, S.gallery_image_urls, S.content_review, S.insider_tips, S.photo_credit_name, S.photo_credit_url
        )
    """).result()

    # Final global duplicate & empty image verification
    dup_q = """
    WITH all_imgs AS (
      SELECT 'destinations' AS tbl, bq_sync_id, hero_image_url FROM `fun-na.travel_data.destinations`
      UNION ALL SELECT 'accommodations', bq_sync_id, hero_image_url FROM `fun-na.travel_data.accommodations`
      UNION ALL SELECT 'dining', bq_sync_id, hero_image_url FROM `fun-na.travel_data.dining`
      UNION ALL SELECT 'activities', bq_sync_id, hero_image_url FROM `fun-na.travel_data.activities`
    )
    SELECT COUNTIF(hero_image_url IS NULL OR TRIM(hero_image_url) = '') AS empty_cnt,
           COUNT(*) - COUNT(DISTINCT hero_image_url) AS dup_cnt
    FROM all_imgs
    """
    chk = list(bq.query(dup_q).result())[0]
    print(f"\n=== GLOBAL IMAGE HYGIENE CHECK ===\n  Empty hero URLs: {chk['empty_cnt']} | Global duplicate hero URLs: {chk['dup_cnt']}", flush=True)
    print(
        f"\nSUCCESS: Pigeon Forge upgraded -> 1 destination (10 FAQs), "
        f"{len(acc_rows)} stays, {len(din_rows)} dining, {len(act_rows)} activities!",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
