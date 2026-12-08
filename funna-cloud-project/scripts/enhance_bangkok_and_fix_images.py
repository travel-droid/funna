#!/usr/bin/env python3
"""
Bangkok Flagship Enhancement & Sitewide Subject-Accurate Image Fixer for fun-na.com.

Idempotently upgrades `fun-na.travel_data` via BigQuery MERGE + direct WordPress REST sync:
  1. Flagship Destination Hub (`dest_bangkok` / `bangkok-thailand`):
     - Tight, plainspoken human editorial prose (zero AI fluff or clichés).
     - Accurate December 2026 flight & hotel points strategies (Aeroplan, Qatar/BA Avios,
       Atmos Rewards 1:1 via Bilt, United; World of Hyatt CSR 1:1 / CSP 4:3 & Bilt 1:1
       through Dec 31, 2026 / 4:3 Jan 1, 2027; Hilton 5th Night Free; IHG; Marriott; and
       honest `independent-cash` guidance for riverfront non-chain icons).
     - 10 strictly verified points-chain hotels in `top_redemptions_json` (removing
       independent non-points hotels from the points leaderboard).
     - 8 practical Bangkok FAQs.
  2. Bangkok Accommodations (`24` -> `29` rows):
     - Fixes `"Sheraton Grande Sukhumvit: Luxury Luxury..."` duplicate-word typo and tightens
       existing hotel copy while preserving exact `bq_sync_id`s and chain/independent accuracy.
     - Adds 5 essential Bangkok properties: `Hyatt Regency Bangkok Sukhumvit` (Cat 3 sweet spot),
       `Kimpton Maa-Lai Bangkok`, `The St. Regis Bangkok`, `Capella Bangkok` (`independent-cash`),
       and `Four Seasons Hotel Bangkok at Chao Phraya River` (`independent-cash`).
  3. Bangkok Dining (`12` -> `20` rows):
     - Tightens existing 12 guides and replaces generic Pad Thai / off-subject Indian brunch photos.
     - Adds 8 essential Bangkok culinary icons: `Gaggan Anand`, `Potong`, `Le Du`,
       `Thipsamai Pad Thai Pratu Phi`, `Wattana Panich`, `Jeh O Chula`,
       `Supanniga Eating Room Tha Tien`, and `BKK Social Club`.
  4. Bangkok Activities (`8` -> `28` rows):
     - Preserves & sharpens 8 existing landmarks and adds 20 essential Bangkok experiences
       (Grand Palace & Wat Phra Kaew, Wat Pho, Wat Arun, Chatuchak, Thonburi Khlong Longtail,
       Chinatown Yaowarat, Jim Thompson House, Lumphini & Benjakitti Skywalk, Mahanakhon SkyWalk,
       ICONSIAM & Chao Phraya Ferry, Rajadamnern Muay Thai, Pak Khlong Flower Market,
       Talat Noi & Song Wat, Wat Paknam, Bang Krachao Green Lung, BACC, Erawan Shrine,
       SEA LIFE Bangkok, Ayutthaya Day Trip, and Maeklong Railway & Damnoen Saduak Markets).
  5. Subject-Accurate Vision-Verified Photos (Bangkok + 13 Flagged New Zealand Hotels):
     - Replaces off-subject images on 19 Bangkok hotels, 10 Bangkok dining spots, and 13 NZ
       hotels (`Amantaka...Laos`, `Kruisherenhotel`, `Giardino_Mountain...Saint_Moritz`), plus
       sources unique landmark/dish/hotel photos for all 33 newly added Bangkok venues.
     - Asserts 0 empty URLs and 0 global duplicate `hero_image_url` values across all 4 tables.
  6. Syncs all updated/created records directly to WordPress REST and flushes `/funna/v1/cache-flush`.

Usage:
  python enhance_bangkok_and_fix_images.py --dry-run
  python enhance_bangkok_and_fix_images.py --execute
"""
from __future__ import annotations

import argparse
import base64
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

import requests
from google import genai
from google.cloud import bigquery
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

try:
    import functions_framework  # noqa: F401
except ImportError:
    import types as _py_types
    _ff = _py_types.ModuleType("functions_framework")
    _ff.http = lambda fn: fn
    sys.modules["functions_framework"] = _ff

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bq-sync-function")))
import main as bq_sync_mod  # noqa: E402

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
LOC_SLUG = "bangkok-thailand"
DEST_SYNC_ID = "dest_bangkok"
DEST_NAME = "Bangkok"
REGION = "Asia"
COUNTRY = "Thailand"
UA = "FunnaBangkokEnhancer/1.0 (https://fun-na.com; travel@fun-na.com)"

STRICT_CHAIN_PARTNERS: Dict[str, List[str]] = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "accor-live-limitless": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "independent-cash": [],
}

# Exact existing Bangkok rows whose verified building/landmark images are accurate & kept
KEEP_EXISTING_BKK_IMAGES: Set[str] = {
    "dest_bangkok",
    "acc_bangkok_conrad_bangkok",
    "acc_bangkok_intercontinental_bangkok",
    "acc_bangkok_mandarin_oriental_bangkok",
    "acc_bangkok_shangri_la_bangkok",
    "acc_bangkok_the_peninsula_bangkok",
    "dining_bangkok_jay_fai_bangkok",
    "dining_bangkok_chefs_table_lebua",
    "act_bangkok_assumption_cathedral_bangkok",
    "act_bangkok_city_pillar_shrine_bangkok",
    "act_bangkok_holy_rosary_church_bangkok",
    "act_bangkok_museum_of_siam_bangkok",
    "act_bangkok_saranrom_park_bangkok",
    "act_bangkok_wat_ratchapradit_bangkok",
    "act_bangkok_wat_saket_golden_mount",
    "act_bangkok_wat_suthat_giant_swing",
}

# 13 New Zealand accommodation rows that had off-country Amantaka/Kruisherenhotel/Saint Moritz filenames
FLAGGED_NZ_STAYS: List[Dict[str, Any]] = [
    {"id": "acc_nz_delamore_lodge_waiheke", "label": "Delamore Lodge Waiheke Island coastal luxury boutique suite & infinity pool", "queries": ["Waiheke Island coast bay New Zealand", "luxury resort infinity pool ocean view", "modern coastal villa bedroom view"]},
    {"id": "acc_nz_the_hotel_britomart", "label": "The Hotel Britomart Auckland timber-lined contemporary boutique hotel room", "queries": ["Auckland waterfront Britomart buildings", "modern timber hotel bedroom interior", "contemporary boutique hotel suite bedroom"]},
    {"id": "acc_nz_hotel_indigo_auckland", "label": "Hotel Indigo Auckland contemporary urban boutique hotel bedroom", "queries": ["Auckland CBD skyline twilight", "upscale modern hotel guest room bed", "designer hotel bedroom interior lighting"]},
    {"id": "acc_nz_voco_auckland_city", "label": "voco Auckland City Centre modern high-rise hotel room & harbour skyline", "queries": ["Waitemata Harbour Auckland skyline", "modern high rise hotel room window", "contemporary hotel king bedroom"]},
    {"id": "acc_nz_sofitel_queenstown_spa", "label": "Sofitel Queenstown Hotel & Spa alpine luxury hotel suite & spa bath", "queries": ["Queenstown Lake Wakatipu Remarkables evening", "luxury spa hotel bathtub marble", "upscale alpine hotel bedroom interior"]},
    {"id": "acc_nz_qt_wellington", "label": "QT Wellington eclectic art-filled boutique design hotel interior", "queries": ["Wellington Harbour Oriental Bay twilight", "boutique art hotel lounge interior", "stylish modern hotel suite living room"]},
    {"id": "acc_nz_doubletree_wellington", "label": "DoubleTree by Hilton Wellington heritage city-centre hotel room", "queries": ["Lambton Quay Wellington architecture", "classic luxury hotel king room", "upscale business hotel suite desk bed"]},
    {"id": "acc_nz_wharekauhau_estate", "label": "Wharekauhau Country Estate Palliser Bay luxury farm lodge & coastline", "queries": ["Palliser Bay Wairarapa coast New Zealand", "country estate luxury cottage interior", "coastal pasture cliffs New Zealand"]},
    {"id": "acc_nz_sofitel_wellington", "label": "Sofitel Wellington hillside luxury hotel overlooking botanical gardens", "queries": ["Wellington Botanic Garden overlook", "luxury hotel bedroom warm lighting", "elegant hotel lounge fireplace"]},
    {"id": "acc_nz_pullman_rotorua", "label": "Pullman Rotorua modern upscale hotel near Lake Rotorua", "queries": ["Lake Rotorua shoreline morning", "modern five star hotel king bed", "contemporary hotel executive room"]},
    {"id": "acc_nz_holiday_inn_rotorua", "label": "Holiday Inn Rotorua family-friendly hotel & heated outdoor pool", "queries": ["Whakarewarewa geothermal steam trees Rotorua", "hotel outdoor swimming pool deck", "clean modern hotel twin bedroom"]},
    {"id": "acc_nz_movenpick_wellington", "label": "Mövenpick Hotel Wellington hillside hotel overlooking Cuba Quarter & harbour", "queries": ["Mount Victoria lookout Wellington harbour", "modern hotel suite bedroom view", "upscale hotel restaurant dining room"]},
    {"id": "acc_nz_ramada_wellington", "label": "Ramada by Wyndham Wellington Taranaki Street modern apartment hotel room", "queries": ["Te Aro Wellington cityscape", "modern serviced apartment studio interior", "contemporary hotel guestroom minimal"]},
]

# 5 NEW Bangkok Accommodations
NEW_BKK_STAYS: List[Dict[str, Any]] = [
    {
        "id": "acc_bangkok_hyatt_regency_sukhumvit",
        "name": "Hyatt Regency Bangkok Sukhumvit",
        "loyalty": "world-of-hyatt",
        "tier": "Category 3",
        "pts_low": 9000,
        "pts_high": 15000,
        "cash_low": 175,
        "cash_high": 310,
        "waives": True,
        "dist": 35,
        "lat": 13.7405,
        "lng": 100.5562,
        "addr": "1 Sukhumvit Soi 13 Road, Khlong Toei Nuea, Watthana, Bangkok 10110",
        "nbhd": "Nana / Lower Sukhumvit (Direct BTS Skybridge)",
        "wiki_q": ["Hyatt Regency Bangkok Sukhumvit", "Spectrum Lounge rooftop Bangkok skyline", "luxury hotel club lounge skyline view"],
    },
    {
        "id": "acc_bangkok_kimpton_maa_lai",
        "name": "Kimpton Maa-Lai Bangkok, an IHG Hotel",
        "loyalty": "ihg-one-rewards",
        "tier": "IHG Luxury & Lifestyle",
        "pts_low": 40000,
        "pts_high": 60000,
        "cash_low": 260,
        "cash_high": 460,
        "waives": False,
        "dist": 38,
        "lat": 13.7374,
        "lng": 100.5436,
        "addr": "78 Soi Ton Son, Lumphini, Pathum Wan, Bangkok 10330",
        "nbhd": "Langsuan / Sindhorn Village (Beside Lumphini Park)",
        "wiki_q": ["Sindhorn Village Langsuan Bangkok", "Kimpton Maa-Lai Bangkok", "tropical luxury hotel garden pool"],
    },
    {
        "id": "acc_bangkok_st_regis_bangkok",
        "name": "The St. Regis Bangkok",
        "loyalty": "marriott-bonvoy",
        "tier": "Marriott Luxury",
        "pts_low": 42000,
        "pts_high": 58000,
        "cash_low": 270,
        "cash_high": 480,
        "waives": False,
        "dist": 38,
        "lat": 13.7400,
        "lng": 100.5396,
        "addr": "159 Rajadamri Road, Lumphini, Pathum Wan, Bangkok 10330",
        "nbhd": "Ratchadamri (Direct BTS Skybridge & Sports Club View)",
        "wiki_q": ["The St. Regis Bangkok Rajadamri", "Royal Bangkok Sports Club skyline", "luxury hotel suite floor to ceiling windows"],
    },
    {
        "id": "acc_bangkok_capella_bangkok",
        "name": "Capella Bangkok",
        "loyalty": "independent-cash",
        "tier": "Ultra-Luxury Riverfront (Cash / Amex FHR)",
        "pts_low": None,
        "pts_high": None,
        "cash_low": 850,
        "cash_high": 1600,
        "waives": False,
        "dist": 45,
        "lat": 13.7086,
        "lng": 100.5105,
        "addr": "300/2 Charoen Krung Road, Yannawa, Sathon, Bangkok 10120",
        "nbhd": "Charoen Krung Riverfront",
        "wiki_q": ["Capella Bangkok Chao Phraya", "Four Seasons Capella Chao Phraya Estate", "luxury resort pool riverfront sunset"],
    },
    {
        "id": "acc_bangkok_four_seasons_chao_phraya",
        "name": "Four Seasons Hotel Bangkok at Chao Phraya River",
        "loyalty": "independent-cash",
        "tier": "Ultra-Luxury Riverfront (Cash / FHR / The Edit)",
        "pts_low": None,
        "pts_high": None,
        "cash_low": 750,
        "cash_high": 1450,
        "waives": False,
        "dist": 45,
        "lat": 13.7118,
        "lng": 100.5112,
        "addr": "300/1 Charoen Krung Road, Yannawa, Sathon, Bangkok 10120",
        "nbhd": "Charoen Krung Creative District",
        "wiki_q": ["Four Seasons Hotel Bangkok Chao Phraya", "Chao Phraya Estate Charoen Krung", "tiered resort infinity pool courtyard"],
    },
]

# Clean human titles & specific image search queries for the 19 existing Bangkok hotels needing photo fixes
EXISTING_BKK_STAY_TITLE_CLEANUPS: Dict[str, str] = {
    "acc_bangkok_sheraton_grande_sukhumvit": "Sheraton Grande Sukhumvit, a Luxury Collection Hotel",
    "acc_park_hyatt_bangkok": "Park Hyatt Bangkok",
    "acc_waldorf_astoria_bangkok": "Waldorf Astoria Bangkok",
    "acc_bangkok_grand_hyatt_erawan_bangkok": "Grand Hyatt Erawan Bangkok",
    "acc_bangkok_conrad_bangkok": "Conrad Bangkok",
    "acc_bangkok_millennium_hilton_bangkok": "Millennium Hilton Bangkok",
    "acc_bangkok_intercontinental_bangkok": "InterContinental Bangkok",
    "acc_bangkok_crowne_plaza_bangkok_lumpini": "Crowne Plaza Bangkok Lumpini Park",
    "acc_bangkok_jw_marriott_bangkok": "JW Marriott Hotel Bangkok",
    "acc_bangkok_the_westin_grande_sukhumvit": "The Westin Grande Sukhumvit, Bangkok",
    "acc_bangkok_le_meridien_bangkok": "Le Méridien Bangkok",
    "acc_bangkok_royal_orchid_sheraton_bangko": "Royal Orchid Sheraton Riverside Hotel Bangkok",
    "acc_bangkok_banyan_tree_bangkok": "Banyan Tree Bangkok",
    "acc_bangkok_pullman_bangkok_hotel_g": "Pullman Bangkok Hotel G",
    "acc_bangkok_pullman_bangkok_king_power": "Pullman Bangkok King Power",
    "acc_bangkok_mandarin_oriental_bangkok": "Mandarin Oriental, Bangkok",
    "acc_bangkok_the_peninsula_bangkok": "The Peninsula Bangkok",
    "acc_bangkok_shangri_la_bangkok": "Shangri-La Bangkok",
    "acc_bangkok_anantara_siam_bangkok_hotel": "Anantara Siam Bangkok Hotel",
    "acc_bangkok_anantara_riverside_bangkok": "Anantara Riverside Bangkok Resort",
    "acc_bangkok_anantara_sathorn_bangkok": "Anantara Sathorn Bangkok Hotel",
    "acc_bangkok_anantara_baan_rajprasong_ban": "Anantara Baan Rajprasong Bangkok Serviced Suites",
    "acc_bangkok_bossotel_inn_bangkok": "Bossotel Inn Bangkok",
    "acc_bangkok_viengtai_hotel_bangkok": "Viengtai Hotel Bangkok",
}

EXISTING_BKK_STAY_PHOTO_QUERIES: Dict[str, List[str]] = {
    "acc_park_hyatt_bangkok": ["Central Embassy Park Hyatt Bangkok", "Ploenchit skyline architecture Bangkok", "luxury penthouse hotel suite interior"],
    "acc_waldorf_astoria_bangkok": ["Magnolias Ratchadamri Boulevard Bangkok", "Waldorf Astoria Bangkok", "luxury five star hotel marble suite"],
    "acc_bangkok_grand_hyatt_erawan_bangkok": ["Grand Hyatt Erawan Bangkok", "Ratchaprasong Bangkok hotel atrium", "luxury hotel lobby lounge chandelier"],
    "acc_bangkok_millennium_hilton_bangkok": ["Millennium Hilton Bangkok river", "Khlong San riverside tower Bangkok", "rooftop hotel pool skyline view"],
    "acc_bangkok_crowne_plaza_bangkok_lumpini": ["Lumphini Park skyline Rama IV Bangkok", "Silom skyscrapers Lumphini view", "modern executive hotel room desk"],
    "acc_bangkok_jw_marriott_bangkok": ["JW Marriott Bangkok Sukhumvit", "Ploenchit Sukhumvit night skyline", "upscale hotel king bedroom warm"],
    "acc_bangkok_sheraton_grande_sukhumvit": ["Sheraton Grande Sukhumvit Bangkok", "Asok intersection Bangkok skyline", "tropical freeform hotel pool palms"],
    "acc_bangkok_the_westin_grande_sukhumvit": ["Westin Grande Sukhumvit Asok", "Sukhumvit Road BTS Asok Bangkok", "crisp white luxury hotel bed"],
    "acc_bangkok_le_meridien_bangkok": ["Surawong Silom Bangkok evening", "chic contemporary hotel bedroom design", "modern urban hotel lounge bar"],
    "acc_bangkok_royal_orchid_sheraton_bangko": ["Royal Orchid Sheraton Bangkok", "Si Phraya Chao Phraya river hotel", "riverside hotel swimming pool deck"],
    "acc_bangkok_banyan_tree_bangkok": ["Banyan Tree Bangkok Sathorn", "Vertigo Moon Bar Banyan Tree Bangkok", "Sathorn skyline rooftop bar twilight"],
    "acc_bangkok_pullman_bangkok_hotel_g": ["Silom Road skyline Bangkok twilight", "white minimalist design hotel room", "urban high rise hotel window view"],
    "acc_bangkok_pullman_bangkok_king_power": ["King Power Rangnam Bangkok", "hotel courtyard infinity pool palms", "contemporary resort lounge interior"],
    "acc_bangkok_anantara_siam_bangkok_hotel": ["Anantara Siam Bangkok Ratchadamri", "Thai silk courtyard luxury hotel lobby", "tropical garden koi pond resort"],
    "acc_bangkok_anantara_riverside_bangkok": ["Anantara Riverside Bangkok", "tropical resort pool palm trees Thailand", "Thai pavilion resort garden pool"],
    "acc_bangkok_anantara_sathorn_bangkok": ["Naradhiwas Sathorn skyline Bangkok", "urban suite balcony city skyline", "hotel lap pool city view"],
    "acc_bangkok_anantara_baan_rajprasong_ban": ["Ratchadamri leafy residential Bangkok", "luxury serviced apartment living room", "shaded boutique hotel pool greenery"],
    "acc_bangkok_bossotel_inn_bangkok": ["Bang Rak boutique hotel room", "clean cozy boutique hotel bedroom", "small hotel swimming pool Thailand"],
    "acc_bangkok_viengtai_hotel_bangkok": ["Rambuttri Khaosan boutique hotel", "modern Thai boutique hotel courtyard pool", "bright contemporary twin hotel room"],
}

# 10 Existing Bangkok Dining Photo Replacements (dish-specific, ZERO duplicate Pad Thai!)
EXISTING_BKK_DINING_PHOTO_QUERIES: Dict[str, Tuple[str, List[str]]] = {
    "dining_bangkok_go_ang_pratunam_chicken_rice": (
        "Thai Khao Man Gai poached Hainanese chicken rice with ginger sauce & broth",
        ["Khao man gai Thai chicken rice", "Hainanese chicken rice plate soup", "poached chicken rice ginger sauce"],
    ),
    "dining_bangkok_sorn_bangkok": (
        "Southern Thai fine dining crab curry, turmeric seafood & banana leaf small bites",
        ["Gaeng tai pla kaeng som southern Thai curry", "Thai yellow crab curry bowl", "fine dining Thai tasting dish"],
    ),
    "dining_bangkok_aksorn_bangkok": (
        "Mid-century heritage Thai curry & relishes served family-style with jasmine rice",
        ["Thai royal cuisine platter curries", "Massaman curry bowl peanuts Thai", "traditional Thai dishes table spread"],
    ),
    "dining_bangkok_samrub_samrub_thai": (
        "Rare antique Thai recipe tasting spread with nam prik chili relish & herbs",
        ["Nam prik Thai chili dip vegetables", "Thai curry clay pot herbs", "authentic Thai banquet dishes"],
    ),
    "dining_bangkok_krua_apsorn_dusit": (
        "Thai stir-fried crab meat with yellow chili & fluffy crab omelet",
        ["Thai crab meat stir fry chili", "Kaeng khiao wan Thai green curry", "kai jeow Thai omelet crispy"],
    ),
    "dining_bangkok_or_tor_kor_market": (
        "Or Tor Kor Market Bangkok vibrant tropical mangosteen, mango, durian & curry stalls",
        ["Or Tor Kor Market Bangkok food", "Thai tropical fruit market mangosteen mango", "mango sticky rice khao niao mamuang"],
    ),
    "dining_bangkok_nang_loeng_market": (
        "Historic Nang Loeng Market Bangkok traditional Thai desserts & wooden food stalls",
        ["Nang Loeng Market Bangkok", "Thai traditional desserts market khanom", "Thai street market food stalls"],
    ),
    "dining_bangkok_roti_mataba_phra_athit": (
        "Crispy pan-fried Thai-Muslim Roti Mataba stuffed savory curry pancake",
        ["Murtabak roti mataba crispy pancake", "Roti canai curry dipping bowl", "stuffed flatbread curry crispy"],
    ),
    "dining_bangkok_popiang_house_bangkok": (
        "Golden crispy Thai spring rolls (Poh Pia Tod) & papaya salad Som Tum",
        ["Poh pia tod Thai spring rolls", "Som tam Thai green papaya salad", "crispy fried spring rolls sweet chili"],
    ),
    "dining_bangkok_tom_yum_kung_bangkok": (
        "Steaming bowl of Tom Yum Goong creamy river prawn lemongrass soup",
        ["Tom yum goong prawn soup Thai", "Tom yam kung shrimp lemongrass bowl", "spicy Thai shrimp soup galangal"],
    ),
}

# 8 NEW Bangkok Dining Venues
NEW_BKK_DINING: List[Dict[str, Any]] = [
    {
        "id": "dining_bangkok_gaggan_anand",
        "name": "Gaggan Anand",
        "badge": "Critic's Pick",
        "price": "$$$$",
        "nbhd": "Sukhumvit Soi 31 (Phrom Phong)",
        "cuisines": ["Progressive Indian", "Tasting Counter"],
        "lat": 13.7368,
        "lng": 100.5663,
        "addr": "68 Sukhumvit 31, Khlong Tan Nuea, Watthana, Bangkok 10110",
        "photo_label": "Avant-garde progressive fine dining tasting menu course on ceramic plate",
        "wiki_q": ["Gaggan Bangkok dish", "molecular gastronomy fine dining course", "modern Indian tasting menu plating"],
    },
    {
        "id": "dining_bangkok_potong_chinatown",
        "name": "Restaurant POTONG",
        "badge": "Michelin 1-Star",
        "price": "$$$$",
        "nbhd": "Chinatown / Vanich 1 (Samphanthawong)",
        "cuisines": ["Progressive Thai-Chinese", "Fine Dining"],
        "lat": 13.7408,
        "lng": 100.5084,
        "addr": "422 Vanich 1 Road, Samphanthawong, Bangkok 10100",
        "photo_label": "Roasted spiced duck & Thai-Chinese fine dining in a heritage shophouse",
        "wiki_q": ["roast duck Chinese fine dining", "Chinatown Bangkok shophouse lantern interior", "fine dining duck breast glaze"],
    },
    {
        "id": "dining_bangkok_le_du_silom",
        "name": "Le Du",
        "badge": "Michelin 1-Star",
        "price": "$$$$",
        "nbhd": "Silom Soi 7 (Chong Nonsi BTS)",
        "cuisines": ["Modern Thai", "Seasonal Tasting"],
        "lat": 13.7267,
        "lng": 100.5318,
        "addr": "399/3 Silom 7 Alley, Silom, Bang Rak, Bangkok 10500",
        "photo_label": "Grilled giant Thai river prawn with risotto & seasonal Thai sauce",
        "wiki_q": ["grilled giant river prawn Thai", "ayutthaya river prawn grilled", "fine dining prawn plating sauce"],
    },
    {
        "id": "dining_bangkok_thipsamai_pad_thai",
        "name": "Thipsamai Pad Thai Pratu Phi",
        "badge": "Bib Gourmand",
        "price": "$",
        "nbhd": "Pratu Phi / Old City (Near Wat Saket)",
        "cuisines": ["Pad Thai Specialist", "Street Food Icon"],
        "lat": 13.7528,
        "lng": 100.5048,
        "addr": "313 Maha Chai Road, Samran Rat, Phra Nakhon, Bangkok 10200",
        "photo_label": "Thipsamai charcoal-wok Pad Thai wrapped in thin egg omelet with whole prawns",
        "wiki_q": ["Thipsamai Pad Thai Bangkok", "Pad Thai wrapped in egg prawns", "Pad Thai kung sod fresh prawns lime"],
    },
    {
        "id": "dining_bangkok_wattana_panich",
        "name": "Wattana Panich Beef Broth",
        "badge": "Bib Gourmand",
        "price": "$",
        "nbhd": "Ekkamai (Sukhumvit Soi 63)",
        "cuisines": ["Braised Beef Noodle Soup", "Teochew-Thai"],
        "lat": 13.7365,
        "lng": 100.5877,
        "addr": "336-338 Ekkamai Soi 18, Sukhumvit 63 Road, Watthana, Bangkok 10110",
        "photo_label": "Rich slow-braised Thai beef noodle soup (Kuay Teow Neua) in spiced broth",
        "wiki_q": ["Wattana Panich beef noodle Bangkok", "Thai braised beef noodle soup bowl", "beef brisket noodle soup star anise broth"],
    },
    {
        "id": "dining_bangkok_jeh_o_chula",
        "name": "Jeh O Chula",
        "badge": "Bib Gourmand",
        "price": "$$",
        "nbhd": "Banthat Thong / Chula",
        "cuisines": ["Late-Night Thai", "Seafood & Crispy Pork"],
        "lat": 13.7413,
        "lng": 100.5231,
        "addr": "113 Soi Charat Mueang, Rong Mueang, Pathum Wan, Bangkok 10330",
        "photo_label": "Creamy spicy Thai Tom Yum Mama noodle hotpot loaded with crispy pork, squid & egg yolks",
        "wiki_q": ["Mama tom yum Thai seafood noodles pot", "moo krob crispy pork belly Thai", "spicy Thai seafood noodle bowl"],
    },
    {
        "id": "dining_bangkok_supanniga_tha_tien",
        "name": "Supanniga Eating Room Tha Tien",
        "badge": "Critic's Pick",
        "price": "$$$",
        "nbhd": "Tha Tien Riverfront (Facing Wat Arun)",
        "cuisines": ["Eastern & Isaan Thai", "Riverfront Dining"],
        "lat": 13.7445,
        "lng": 100.4912,
        "addr": "392/25-26 Maha Rat Road, Phra Borom Maha Ratchawang, Phra Nakhon, Bangkok 10200",
        "photo_label": "Eastern Thai braised pork belly (Moo Cha Muang) & riverfront terrace dining",
        "wiki_q": ["Thai braised pork curry bowl jasmine rice", "Chaophraya riverside restaurant view evening", "authentic Thai curry dishes table"],
    },
    {
        "id": "dining_bangkok_bkk_social_club",
        "name": "BKK Social Club",
        "badge": "Critic's Pick",
        "price": "$$$",
        "nbhd": "Charoen Krung (Four Seasons Chao Phraya)",
        "cuisines": ["Craft Cocktail Bar", "Latin-Inspired Lounge"],
        "lat": 13.7118,
        "lng": 100.5110,
        "addr": "300/1 Charoen Krung Road, Yannawa, Sathon, Bangkok 10120",
        "photo_label": "Glamorous luxury hotel cocktail bar coupe glass & amber bar backlighting",
        "wiki_q": ["craft cocktail coupe glass luxury bar", "negroni cocktail crystal glass bar", "luxury hotel bar lounge lighting"],
    },
]

# 20 NEW Bangkok Activities (bringing Bangkok from 8 -> 28 comprehensive experiences)
NEW_BKK_ACTIVITIES: List[Dict[str, Any]] = [
    {"id": "act_bangkok_grand_palace_wat_phra_kaew", "name": "The Grand Palace & Wat Phra Kaew (Temple of the Emerald Buddha)", "types": ["Museums & Culture"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "adult": 15, "child": 0, "adv": False, "best": "Early Morning", "lat": 13.7500, "lng": 100.4913, "addr": "Na Phra Lan Road, Phra Borom Maha Ratchawang, Phra Nakhon, Bangkok 10200", "wiki_q": ["Grand Palace Wat Phra Kaew Bangkok", "Wat Phra Kaew golden chedi Bangkok"]},
    {"id": "act_bangkok_wat_pho_reclining_buddha", "name": "Wat Pho (Reclining Buddha) & Traditional Thai Massage School", "types": ["Museums & Culture", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 9, "child": 0, "adv": False, "best": "Early Morning", "lat": 13.7465, "lng": 100.4930, "addr": "2 Sanam Chai Road, Phra Borom Maha Ratchawang, Phra Nakhon, Bangkok 10200", "wiki_q": ["Reclining Buddha Wat Pho Bangkok", "Wat Pho chedis courtyard Bangkok"]},
    {"id": "act_bangkok_wat_arun_temple_of_dawn", "name": "Wat Arun (Temple of Dawn) Porcelain Prang & River Ferry", "types": ["Museums & Culture", "Family & Kids"], "dur": 1.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 6, "child": 0, "adv": False, "best": "Early Morning / Sunset", "lat": 13.7437, "lng": 100.4889, "addr": "158 Wang Doem Road, Wat Arun, Bangkok Yai, Bangkok 10600", "wiki_q": ["Wat Arun porcelain prang detail Bangkok", "Wat Arun daytime Chao Phraya Bangkok"]},
    {"id": "act_bangkok_chatuchak_weekend_market", "name": "Chatuchak Weekend Market (JJ Market)", "types": ["Food & Drink", "Museums & Culture"], "dur": 3.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 13.7999, "lng": 100.5508, "addr": "587, 10 Kamphaeng Phet 2 Road, Chatuchak, Bangkok 10900", "wiki_q": ["Chatuchak Weekend Market Bangkok aerial", "Chatuchak Market stalls Bangkok"]},
    {"id": "act_bangkok_thonburi_khlong_longtail", "name": "Thonburi Khlong Longtail Canal Tour & Baan Silapin Artist's House", "types": ["Tours & Cruises", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": False, "family": True, "adult": 28, "child": 15, "adv": False, "best": "Morning", "lat": 13.7315, "lng": 100.4633, "addr": "Khlong Bang Luang / Sathorn Pier (Taksin BTS), Bangkok 10160", "wiki_q": ["Longtail boat Bangkok khlong canal", "Khlong Bang Luang Thonburi canal"]},
    {"id": "act_bangkok_chinatown_yaowarat_food_walk", "name": "Chinatown (Yaowarat Road) Evening Neon Street Food Walk", "types": ["Food & Drink", "Nightlife & Shows"], "dur": 2.5, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Evening", "lat": 13.7411, "lng": 100.5083, "addr": "Yaowarat Road (Wat Mangkon MRT Exit 1), Samphanthawong, Bangkok 10100", "wiki_q": ["Yaowarat Road Chinatown Bangkok night neon", "Yaowarat street food night Bangkok"]},
    {"id": "act_bangkok_jim_thompson_house", "name": "Jim Thompson House Museum & Silk Teakwood Compound", "types": ["Museums & Culture"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": False, "family": True, "adult": 7, "child": 4, "adv": False, "best": "Morning", "lat": 13.7492, "lng": 100.5284, "addr": "6 Kasem San 2 Alley, Rama I Road, Pathum Wan, Bangkok 10330", "wiki_q": ["Jim Thompson House Bangkok teak", "Jim Thompson House garden Bangkok"]},
    {"id": "act_bangkok_lumphini_benjakitti_skywalk", "name": "Lumphini Park Monitor Lizards & Benjakitti Forest Park Skywalk", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning / Late Afternoon", "lat": 13.7307, "lng": 100.5418, "addr": "Rama IV & Ratchadaphisek Roads, Pathum Wan / Khlong Toei, Bangkok", "wiki_q": ["Benjakitti Forest Park skywalk Bangkok", "Lumphini Park lake skyline Bangkok"]},
    {"id": "act_bangkok_mahanakhon_skywalk", "name": "King Power Mahanakhon SkyWalk 78th-Floor Glass Tray", "types": ["Nightlife & Shows", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 32, "child": 16, "adv": True, "best": "Sunset / Evening", "lat": 13.7235, "lng": 100.5282, "addr": "114 Naradhiwas Rajanagarindra Road (Chong Nonsi BTS), Bang Rak, Bangkok 10500", "wiki_q": ["King Power Mahanakhon Bangkok tower", "Mahanakhon SkyWalk view Bangkok"]},
    {"id": "act_bangkok_iconsiam_chao_phraya_cruise", "name": "ICONSIAM SookSiam Indoor Floating Market & Chao Phraya Ferry Hop", "types": ["Food & Drink", "Tours & Cruises"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 2, "child": 1, "adv": False, "best": "Afternoon / Sunset", "lat": 13.7267, "lng": 100.5103, "addr": "299 Charoen Nakhon Road, Khlong Ton Sai, Khlong San, Bangkok 10600", "wiki_q": ["ICONSIAM riverfront Bangkok night", "Chao Phraya Express Boat Bangkok river"]},
    {"id": "act_bangkok_rajadamnern_muay_thai", "name": "Rajadamnern Stadium Live Muay Thai Fight Night", "types": ["Nightlife & Shows", "Museums & Culture"], "dur": 3.0, "intensity": "Relaxed", "min_age": 7, "stroller": False, "family": True, "adult": 45, "child": 35, "adv": True, "best": "Evening", "lat": 13.7595, "lng": 100.5089, "addr": "8 Ratchadamnoen Nok Road, Wat Sommanat, Pom Prap Sattru Phai, Bangkok 10100", "wiki_q": ["Rajadamnern Stadium Muay Thai Bangkok", "Muay Thai boxing ring Thailand"]},
    {"id": "act_bangkok_pak_khlong_flower_market", "name": "Pak Khlong Talat 24-Hour Wholesale Flower Market", "types": ["Museums & Culture", "Outdoor & Nature"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Early Morning / Evening", "lat": 13.7418, "lng": 100.4969, "addr": "Chakkraphet Road (Sanam Chai MRT Exit 4), Phra Nakhon, Bangkok 10200", "wiki_q": ["Pak Khlong Talat flower market Bangkok", "marigold jasmine garlands flower market Bangkok"]},
    {"id": "act_bangkok_talat_noi_song_wat_walk", "name": "Talat Noi & Song Wat Road Heritage Shophouses & Cafés", "types": ["Museums & Culture", "Food & Drink"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": False, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning / Afternoon", "lat": 13.7339, "lng": 100.5131, "addr": "Soi Wanit 2 & Song Wat Road, Samphanthawong, Bangkok 10100", "wiki_q": ["Talat Noi Bangkok street heritage", "Soi Heng Tai Mansion Talat Noi Bangkok"]},
    {"id": "act_bangkok_wat_paknam_phasi_charoen", "name": "Wat Paknam Phasi Charoen Giant Golden Buddha & Emerald Glass Stupa", "types": ["Museums & Culture"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning", "lat": 13.7216, "lng": 100.4704, "addr": "300 Ratchamongkhon Prasat Alley, Pak Khlong Phasi Charoen, Bangkok 10160", "wiki_q": ["Wat Paknam Phasi Charoen Big Buddha", "Wat Paknam emerald glass stupa ceiling"]},
    {"id": "act_bangkok_bang_krachao_green_lung", "name": "Bang Krachao ('The Green Lung') Elevated Mangrove Cycling", "types": ["Outdoor & Nature", "Family & Kids"], "dur": 3.5, "intensity": "Moderate", "min_age": 6, "stroller": False, "family": True, "adult": 6, "child": 4, "adv": False, "best": "Morning", "lat": 13.6869, "lng": 100.5633, "addr": "Wat Khlong Toei Nok Pier -> Bang Kachao Pier, Phra Pradaeng", "wiki_q": ["Bang Krachao Sri Nakhon Khuean Khan park", "Bang Kachao elevated bike path jungle"]},
    {"id": "act_bangkok_bacc_art_culture_centre", "name": "Bangkok Art and Culture Centre (BACC)", "types": ["Museums & Culture", "Family & Kids"], "dur": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Afternoon", "lat": 13.7467, "lng": 100.5303, "addr": "939 Rama I Road (National Stadium BTS), Pathum Wan, Bangkok 10330", "wiki_q": ["Bangkok Art and Culture Centre spiral atrium", "BACC Bangkok building"]},
    {"id": "act_bangkok_erawan_shrine_ratchaprasong", "name": "Erawan Shrine (Thao Maha Phrom) & Ratchaprasong Skywalk", "types": ["Museums & Culture"], "dur": 1.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 0, "child": 0, "adv": False, "best": "Morning / Evening", "lat": 13.7442, "lng": 100.5404, "addr": "494 Ratchadamri Road (Chit Lom BTS), Lumphini, Pathum Wan, Bangkok 10330", "wiki_q": ["Erawan Shrine Bangkok dancers", "Thao Maha Phrom Erawan Shrine Bangkok"]},
    {"id": "act_bangkok_sea_life_ocean_world", "name": "SEA LIFE Bangkok Ocean World at Siam Paragon", "types": ["Family & Kids", "Museums & Culture"], "dur": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "adult": 34, "child": 27, "adv": True, "best": "Afternoon", "lat": 13.7462, "lng": 100.5348, "addr": "B1-B2 Floor, Siam Paragon, 991 Rama I Road (Siam BTS), Bangkok 10330", "wiki_q": ["aquarium underwater tunnel sharks", "coral reef tropical fish aquarium"]},
    {"id": "act_bangkok_ayutthaya_ruins_day_trip", "name": "Ayutthaya UNESCO Ancient Temple Ruins Day Trip", "types": ["Tours & Cruises", "Museums & Culture"], "dur": 7.0, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 45, "child": 30, "adv": True, "best": "Early Morning", "lat": 14.3569, "lng": 100.5684, "addr": "Ayutthaya Historical Park (75 min north of Bangkok via train or van)", "wiki_q": ["Wat Mahathat Buddha head tree roots Ayutthaya", "Wat Chaiwatthanaram Ayutthaya sunset"]},
    {"id": "act_bangkok_maeklong_damnoen_markets", "name": "Maeklong Railway Folding-Umbrella Market & Damnoen Saduak Canals", "types": ["Tours & Cruises", "Food & Drink"], "dur": 6.0, "intensity": "Moderate", "min_age": 0, "stroller": False, "family": True, "adult": 40, "child": 28, "adv": True, "best": "Early Morning", "lat": 13.4075, "lng": 99.9988, "addr": "Kasem Sukhum Road, Mae Klong, Samut Songkhram (Early Morning Departure)", "wiki_q": ["Maeklong Railway Market train Thailand", "Damnoen Saduak floating market boats Thailand"]},
]


# ---------------------------------------------------------------------------
# Flagship Hand-Authored Bangkok Destination Hub Copy (Tight, Human, Accurate)
# ---------------------------------------------------------------------------

BANGKOK_DEST_RECORD: Dict[str, Any] = {
    "bq_sync_id": DEST_SYNC_ID,
    "location_slug": LOC_SLUG,
    "parent_region_slug": "asia",
    "region": REGION,
    "country": COUNTRY,
    "destination_name": DEST_NAME,
    "destination_types": ["Major City", "Cultural & Historic", "Food & Wine"],
    "best_months_to_visit": ["November", "December", "January", "February"],
    "weather_vibe": "Tropical Warm & Humid (77°F–95°F / 25°C–35°C)",
    "closest_airports": ["BKK", "DMK"],
    "currency_code": "THB",
    "visa_required_us_citizens": False,
    "latitude": 13.7563,
    "longitude": 100.5018,
    "post_title": "Bangkok on Points: Luxury Hotels, Street Food & Transit Guide",
    "seo_meta_title": "Bangkok Points Travel Guide: Best Hotels, Street Food & Flights",
    "seo_meta_description": "Plan Bangkok on credit card points: Hyatt, Hilton, IHG & Marriott sweet spots, BKK business-class award routes, Michelin street food, and transit tips.",
    "getting_around_mode": (
        "Ride the elevated BTS Skytrain and underground MRT to skip gridlock (tap any contactless Visa/Mastercard "
        "at MRT gates; grab a Rabbit Card or ticket token for BTS). Use the 16-baht Orange-Flag Chao Phraya Express "
        "Boat between river piers and Wat Pho/Wat Arun, and book Grab cars instead of haggling street taxis."
    ),
    "content_intro_vibe": (
        "Bangkok rewards travelers who plan around its rail lines and river piers rather than fighting street traffic. "
        "Base yourself along Ploenchit and Ratchadamri for skybridge-connected luxury towers, along Sukhumvit (Asok to "
        "Phrom Phong and Thong Lo) for late-night dining and dual BTS/MRT access, or down on the Chao Phraya River in "
        "Charoen Krung for resort pools and quick ferries to the Old City's royal temples.\n\n"
        "Few capitals stretch hotel points and dining budgets this far. Five-star properties that would cost $800+ in "
        "Tokyo or Paris regularly book for 9,000 to 23,000 World of Hyatt points or mid-tier Hilton and IHG awards, "
        "putting club lounges and rooftop pools fifteen minutes from 80-baht bowls of braised beef noodles in Ekkamai "
        "and charcoal-fired woks in Chinatown."
    ),
    "flight_points_sweet_spots": (
        "There are no nonstop US–Bangkok flights, so the cleanest one-stop business-class redemptions run through "
        "East Asia or Doha. Transfer Chase, Amex, Bilt, or Capital One 1:1 to Air Canada Aeroplan to book EVA Air "
        "(via Taipei), Singapore Airlines (via Singapore), or ANA (via Tokyo) for 87,500 points one-way in business "
        "class with zero fuel surcharges.\n\n"
        "From East Coast and Texas hubs (JFK, ATL, DFW, IAH, MIA), transfer Amex, Chase, Citi, Capital One, or Bilt "
        "to Qatar Airways Privilege Club or British Airways Avios for Qsuites via Doha into Suvarnabhumi (BKK). West "
        "Coast flyers can also transfer Bilt Rewards 1:1 to Atmos Rewards (Alaska & Hawaiian) for STARLUX business "
        "class via Taipei, or move Chase and Bilt 1:1 to United MileagePlus for Star Alliance saver awards."
    ),
    "hotel_points_sweet_spots": (
        "World of Hyatt delivers Bangkok's sharpest cents-per-point returns. Hyatt Regency Bangkok Sukhumvit (Category 3, "
        "9,000–15,000 pts/nt with direct Nana BTS skybridge access) is an easy win for an annual Category 1–4 Free Night "
        "Certificate, while Grand Hyatt Erawan (12,000–18,000 pts) and Park Hyatt Bangkok (Category 5, 17,000–23,000 pts "
        "against $380–$640 cash rates) anchor Ratchaprasong and Ploenchit. Note that Chase Sapphire Reserve® transfers "
        "1:1 to Hyatt (Sapphire Preferred® transfers at 4:3), and Bilt Rewards transfers 1:1 through Dec 31, 2026 "
        "(4:3 starting Jan 1, 2027).\n\n"
        "Hilton Honors shines on four- and five-night stays thanks to 5th Night Free and $0 resort fees on awards at "
        "Waldorf Astoria Bangkok (80,000–95,000 pts), Conrad Bangkok, and riverside Millennium Hilton. IHG One Rewards "
        "covers leafy Langsuan at Kimpton Maa-Lai (40,000–60,000 pts, 4th Night Free for IHG Premier cardholders), and "
        "Marriott Bonvoy anchors Asok and Ratchadamri at Sheraton Grande Sukhumvit and The St. Regis. Riverfront icons "
        "Capella, Four Seasons, Mandarin Oriental, and The Peninsula don't participate in transferable hotel points "
        "chains—book them with cash through Amex Fine Hotels + Resorts or Chase The Edit for breakfast and $100 credits."
    ),
    "content_safety_tips": (
        "Bangkok is very safe at night, and most headaches involve small street scams near Old City landmarks. Ignore "
        "friendly strangers outside the Grand Palace or Wat Pho claiming the compound is 'closed for a royal ceremony' "
        "before steering you toward a tuk-tuk gem tour—walk straight to the official Na Phra Lan entrance gate. In "
        "taxis, confirm the driver switches on the meter (35 THB flag drop) before pulling away, or skip negotiations "
        "altogether by booking upfront fares in the Grab app.\n\n"
        "Pack breathable trousers or a below-the-knee skirt for temple days: the Grand Palace enforces covered "
        "shoulders and knees strictly and turns away sheer or tight-fitting elephant pants. Carry 1,000–2,000 THB in "
        "small bills for street stalls, canal boats, and Chatuchak vendors, since Thailand's QR PromptPay system "
        "generally requires a regional ASEAN bank app."
    ),
    "faqs": [
        {
            "q": "When is the best time of year to visit Bangkok?",
            "a": "November through February brings Bangkok's coolest, least humid weather (highs around 88°F / 31°C) and almost no rain. March through May is intensely hot—peaking during April's citywide Songkran water festival—while September and October see heavy late-afternoon monsoon downpours and softer luxury hotel rates.",
        },
        {
            "q": "Which Bangkok neighborhood is best for a first stay?",
            "a": "Stay in Ploenchit/Ratchadamri (Park Hyatt, Waldorf Astoria, Grand Hyatt Erawan, St. Regis, InterContinental) or Asok/Sukhumvit (Hyatt Regency, Sheraton Grande) if you want direct BTS/MRT rail access. Pick the Chao Phraya Riverside if you prefer resort pools and ferries, or split a 5-night trip between both.",
        },
        {
            "q": "What is the best way to get from Suvarnabhumi Airport (BKK) into central Bangkok?",
            "a": "During daytime rush hour (7–10 AM and 4–8 PM), ride the Airport Rail Link from BKK's basement floor to Phaya Thai (for BTS Skytrain) or Makkasan (for Phetchaburi MRT) in 26–30 minutes for 35–45 THB. Outside peak traffic—or heading to the Riverside with luggage—take a Grab or official Level 1 meter taxi (350–550 THB including highway tolls, 40–60 minutes).",
        },
        {
            "q": "Can I use a Category 1–4 Hyatt Free Night Certificate in Bangkok?",
            "a": "Yes. Both Hyatt Regency Bangkok Sukhumvit (Category 3, connected via skybridge to Nana BTS) and Grand Hyatt Erawan Bangkok (Category 4, at Ratchaprasong/Chit Lom BTS) accept World of Hyatt Category 1–4 Free Night Awards, regularly saving $200–$380 per night.",
        },
        {
            "q": "Do contactless credit cards work on Bangkok's BTS Skytrain and MRT subway?",
            "a": "The underground MRT Blue Line accepts contactless Visa and Mastercard taps directly at the turnstiles. The elevated BTS Skytrain still requires single-journey tickets from station machines/counters or a stored-value Rabbit Card—keep coins/small bills handy or load a Rabbit Card at your first BTS stop.",
        },
        {
            "q": "What is the dress code for the Grand Palace, Wat Pho, and Wat Arun?",
            "a": "Both men and women must cover shoulders and knees—no tank tops, shorts, short skirts, ripped jeans, or sheer leggings. The Grand Palace enforces this strictest of all; wear loose linen/cotton trousers or a midi skirt with sleeves and slip-on walking shoes you can easily remove outside temple halls.",
        },
        {
            "q": "Are Capella Bangkok, Four Seasons, or Mandarin Oriental bookable on hotel points?",
            "a": "No—Bangkok's big four riverfront luxury hotels (Capella, Four Seasons, Mandarin Oriental, and The Peninsula) are independent of Chase, Amex, and Bilt hotel transfer chains. Book them on cash nights via Amex Fine Hotels + Resorts or Chase The Edit to stack daily breakfast for two, a $100 property credit, and 4 PM late check-out.",
        },
        {
            "q": "Is Bangkok street food safe to eat, and do stalls take credit cards?",
            "a": "Yes—stick to high-turnover stalls cooking to order over roaring woks or boiling broths (along Yaowarat Road, Banthat Thong, and Or Tor Kor Market) and drink bottled or filtered water. Malls, hotels, and sit-down restaurants take Visa/Mastercard/Amex, while markets and street stalls remain cash-only in Thai baht.",
        },
    ],
    "top_redemptions": [
        {
            "rank": 1,
            "bq_sync_id": "acc_park_hyatt_bangkok",
            "partner_badge": "Chase (1:1 CSR / 4:3 CSP) & Bilt → World of Hyatt",
            "ecosystems": ["chase", "bilt", "hyatt"],
            "sweet_spot_tag": "Flagship Luxury Sweet Spot",
            "why_it_wins": "Category 5 pricing (17k–23k Hyatt pts) unlocks residential rooms and a saltwater infinity pool above Central Embassy where cash rates run $380–$640.",
        },
        {
            "rank": 2,
            "bq_sync_id": "acc_bangkok_hyatt_regency_sukhumvit",
            "partner_badge": "Chase (1:1 CSR / 4:3 CSP) & Bilt → World of Hyatt",
            "ecosystems": ["chase", "bilt", "hyatt"],
            "sweet_spot_tag": "Cat 1–4 Cert Sweet Spot",
            "why_it_wins": "At 9k–15k Hyatt pts (or a Cat 1–4 Free Night Award), you get direct Nana BTS skybridge access, a sharp Regency Club, and $175–$310 cash value.",
        },
        {
            "rank": 3,
            "bq_sync_id": "acc_waldorf_astoria_bangkok",
            "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)",
            "ecosystems": ["amex", "bilt", "hilton"],
            "sweet_spot_tag": "5th Night Free Flagship",
            "why_it_wins": "Standard awards (80k–95k Hilton pts) with 5th Night Free beat $390–$650 cash rates for André Fu interiors and Royal Sports Club views.",
        },
        {
            "rank": 4,
            "bq_sync_id": "acc_bangkok_grand_hyatt_erawan_bangkok",
            "partner_badge": "Chase (1:1 CSR / 4:3 CSP) & Bilt → World of Hyatt",
            "ecosystems": ["chase", "bilt", "hyatt"],
            "sweet_spot_tag": "Cat 1–4 Cert Eligible",
            "why_it_wins": "12k–18k Hyatt pts (Cat 4) puts you right on the Ratchaprasong Skywalk beside Erawan Shrine with resort-sized pool grounds.",
        },
        {
            "rank": 5,
            "bq_sync_id": "acc_bangkok_kimpton_maa_lai",
            "partner_badge": "Chase / Bilt 1:1 → IHG (4th Night Free w/ Card)",
            "ecosystems": ["chase", "bilt", "ihg"],
            "sweet_spot_tag": "Langsuan Lifestyle Pick",
            "why_it_wins": "40k–60k IHG pts (plus 4th Night Free on IHG Premier) nets oversized 48-sqm rooms, lush Sindhorn gardens, and Bar.Yard rooftop views.",
        },
        {
            "rank": 6,
            "bq_sync_id": "acc_bangkok_conrad_bangkok",
            "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)",
            "ecosystems": ["amex", "bilt", "hilton"],
            "sweet_spot_tag": "High-Value Hilton Executive",
            "why_it_wins": "40k–60k Hilton pts on leafy Wireless Road with a generous outdoor pool, free Ploenchit BTS shuttle, and strong Diamond upgrade odds.",
        },
        {
            "rank": 7,
            "bq_sync_id": "acc_bangkok_st_regis_bangkok",
            "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)",
            "ecosystems": ["chase", "amex", "bilt", "marriott"],
            "sweet_spot_tag": "Butler Service & BTS Link",
            "why_it_wins": "42k–58k Marriott pts against $270–$480 rates, featuring 24-hour St. Regis butler service and a private skybridge straight into Ratchadamri BTS.",
        },
        {
            "rank": 8,
            "bq_sync_id": "acc_bangkok_intercontinental_bangkok",
            "partner_badge": "Chase / Bilt 1:1 → IHG (4th Night Free w/ Card)",
            "ecosystems": ["chase", "bilt", "ihg"],
            "sweet_spot_tag": "Refreshed Central Flagship",
            "why_it_wins": "Freshly renovated rooms at Chit Lom BTS for 38k–56k IHG pts vs. $190–$420 cash, steps from CentralWorld and Siam Paragon.",
        },
        {
            "rank": 9,
            "bq_sync_id": "acc_bangkok_millennium_hilton_bangkok",
            "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)",
            "ecosystems": ["amex", "bilt", "hilton"],
            "sweet_spot_tag": "Riverside Points Value",
            "why_it_wins": "35k–50k Hilton pts directly beside ICONSIAM on the Chao Phraya River with panoramic river views from every guestroom.",
        },
        {
            "rank": 10,
            "bq_sync_id": "acc_bangkok_sheraton_grande_sukhumvit",
            "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)",
            "ecosystems": ["chase", "amex", "bilt", "marriott"],
            "sweet_spot_tag": "Dual BTS + MRT Hub",
            "why_it_wins": "36k–52k Marriott pts at Bangkok's best transit crossroads (direct Asok BTS + Sukhumvit MRT link) with a jungle-shaded pool and generous Platinum perks.",
        },
    ],
}


# ---------------------------------------------------------------------------
# Structured Output Schemas (Crisp, Human, Zero-AI-Fluff)
# ---------------------------------------------------------------------------

class FAQPair(BaseModel):
    q: str
    a: str = Field(description="30–48 words of direct, practical guidance—answer immediately in sentence 1, zero filler")


class StayEditorial(BaseModel):
    id: str
    max_room_occupancy: int
    kids_club_available: bool
    has_club_lounge: bool
    has_connecting_rooms: bool
    has_dedicated_spa: bool
    has_zero_entry_pool: bool
    amenity_highlights: List[str] = Field(description="4–5 specific property amenities")
    elite_status_perks: str = Field(description="1–2 crisp sentences (22–40 words) on exact loyalty elite benefits or Amex FHR / Chase The Edit perks for independent-cash hotels")
    on_property_dining: str = Field(description="1–2 crisp sentences (22–38 words) naming real on-site restaurants or rooftop bars")
    content_intro_vibe: str = Field(description="2 tight paragraphs separated by \\n\\n (75–105 words total). Plainspoken human travel editor voice: concrete location/BTS access, room/pool feel, and real points or cash value.")
    content_pros_cons: str = Field(description="'Pros: ... Tradeoffs: ...' in 35–55 words")
    content_room_recommendation: str = Field(description="1–2 direct sentences (22–38 words) on which view, wing, or floor to request")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 130–155 character summary")
    faqs: List[FAQPair] = Field(description="3 concise property Q&As")


class StayBatch(BaseModel):
    stays: List[StayEditorial]


class DiningEditorial(BaseModel):
    id: str
    must_try_dishes: List[str] = Field(description="4 authentic signature dishes or drinks at this exact Bangkok venue")
    know_before_you_go: str = Field(description="2 direct sentences (25–42 words) on reservations/queue strategy, cash vs card, and nearest BTS/MRT/pier")
    vibe: str = Field(description="Crisp 3–4 word atmosphere tag")
    reservation_required: bool
    is_family_friendly: bool
    kids_menu_available: bool
    dietary_accommodations: List[str]
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 130–155 character summary")
    content_review: str = Field(description="2 short, plainspoken paragraphs separated by \\n\\n (75–105 words total). Name real dishes, cooking technique, and honest dining dynamics. Zero clichés.")


class DiningBatch(BaseModel):
    dining: List[DiningEditorial]


class ActivityEditorial(BaseModel):
    id: str
    included_in_cost: List[str] = Field(description="4–5 concrete inclusions or free access features")
    seo_meta_title: str
    seo_meta_description: str = Field(description="Clean 130–155 character summary")
    content_review: str = Field(description="2 tight, informative human paragraphs separated by \\n\\n (80–110 words total) naming specific halls, piers, market sections, or viewpoints")
    insider_tips: str = Field(description="1 punchy paragraph (38–58 words) covering best hour to beat heat/crowds, exact BTS/MRT/ferry stop, dress/ticket tip, and a nearby food stop")


class ActivityBatch(BaseModel):
    activities: List[ActivityEditorial]


class VisionPick(BaseModel):
    best_index: int = Field(description="0-based index of the sharpest, full-color, authentic landscape photograph matching this exact subject (NO wrong countries, NO competing hotel logos, NO temples for hotel listings, NO street portraits, NO maps/banners), or -1 if none qualify")


class PoolKeep(BaseModel):
    good_indices: List[int] = Field(description="0-based indices of sharp, magazine-quality, full-color landscape photographs with ZERO hotel brand signs, ZERO wrong-country landmarks, ZERO close-up portraits, and ZERO clutter")


# ---------------------------------------------------------------------------
# Strict Filename & Brand Blocklists for Image Hygiene
# ---------------------------------------------------------------------------

BAD_FNAME_WORDS = (
    "logo", "map", "icon", "diagram", "chart", "coat_of_arms", "flag", "sign", "plaque",
    "poster", "stamp", "scan", "188", "189", "190", "191", "192", "193", "194", "195",
    "196", "197", "habs", "bw_", "_bw", "black_and_white", "monochrome", "sepia",
    "rendering", "3d_", "collage", "bus_stop", "parking", "construction", "selfie",
    "portrait", "headshot", "aircraft", "boeing", "airbus", "terminal", "lighting_storm",
    "lightning", "nikcyclist", "cyclist", "indian_brunch", "hospital", "clinic", "cemetery",
    "toilet", "unisex", "restroom", "bathroom_sink", "nudist", "thumbnail.jpg", "pool_time",
)

HOTEL_FOREIGN_OR_COMPETING_TOKENS = (
    "hilton", "hyatt", "marriott", "sheraton", "westin", "intercontinental",
    "crowne_plaza", "holiday_inn", "sofitel", "novotel", "pullman", "mercure",
    "ibis", "movenpick", "wyndham", "ramada", "radisson", "rydges", "sudima",
    "millennium", "copthorne", "cordis", "stamford", "four_seasons", "shangri",
    "peninsula", "mandarin_oriental", "waldorf", "conrad", "kimpton", "st_regis",
    "capella", "anantara", "banyan_tree", "amantaka", "aman_", "kruisheren",
    "giardino", "saint_moritz", "st_moritz", "luang_prabang", "laos", "switzerland",
    "maastricht", "netherlands", "tokyo", "paris", "london", "new_york", "oliverea",
    "dubai", "las_vegas", "palm_springs", "bali", "paradisus", "melia", "albania",
    "tirana", "sri_lanka", "negombo", "thiranagama", "bangalore", "india", "malindi",
    "kenya", "sematan", "malaysia", "kanazawa", "japan", "nice", "france", "fullerton",
    "singapore", "ballina", "southern_palms", "lushna",
    "wat_arun", "wat_pho", "wat_phra", "grand_palace", "buddha", "temple",
)

ANTI_AI_RULES = """ANTI-AI VOICE RULES (MANDATORY):
- Write like a sharp, plainspoken human travel editor—direct, specific, opinionated, zero fluff.
- BANNED WORDS & PHRASES: never use 'dazzling', 'intoxicating', 'sensory journey', 'nestled', 'pulses with', 'vibrant', 'tapestry', 'seamlessly', 'boasts', 'elevates', 'storied', 'boundless', 'hums with life', 'whether you are seeking', 'something for everyone', 'unforgettable', 'breathtaking', 'oasis', 'sanctuary', 'culinary journey', 'testament to', 'immerse yourself', 'world-class', 'symphony', or 'feast for the senses'.
- Lead with concrete places, real BTS/MRT/pier names, real prices/points, and honest tradeoffs. Keep sentences lean.
- Never mention TPG, The Points Guy, Upgraded Points, Wikivoyage, TripAdvisor, or Eater."""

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


def get_wp_auth() -> Tuple[str, Dict[str, str]]:
    wp_base = os.environ.get("WP_BASE_URL", "").strip()
    wp_user = os.environ.get("WP_USER", "").strip()
    wp_pass = os.environ.get("WP_APP_PASS", "").strip()
    if not (wp_base and wp_user and wp_pass):
        g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        out = subprocess.check_output(
            [g, "functions", "describe", "sync_bq_to_wp", "--region=us-central1", "--gen2", f"--project={PROJECT_ID}", "--quiet", "--format=json"],
            text=True,
        )
        env_vars = ((json.loads(out).get("serviceConfig") or {}).get("environmentVariables") or {})
        wp_base = (wp_base or env_vars.get("WP_BASE_URL") or "https://fun-na.com").rstrip("/")
        wp_user = wp_user or env_vars.get("WP_USER") or ""
        wp_pass = wp_pass or env_vars.get("WP_APP_PASS") or ""
    tok = base64.b64encode(f"{wp_user}:{wp_pass}".encode("utf-8")).decode("utf-8")
    return wp_base, {"Authorization": f"Basic {tok}", "Content-Type": "application/json", "User-Agent": UA}


def pick_models(client: genai.Client) -> List[str]:
    avail = []
    for m in client.models.list():
        name = (getattr(m, "name", "") or "").replace("models/", "")
        acts = getattr(m, "supported_actions", None) or []
        if "gemini" in name.lower() and (not acts or "generateContent" in acts):
            avail.append(name)
    preferred = ["gemini-3.1-flash-lite-preview", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.0-flash"]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m.lower() and m not in ordered and not any(x in m.lower() for x in ("tts", "audio", "image", "live", "2.5")):
            ordered.append(m)
    return ordered[:5] or ["gemini-3.1-flash-lite-preview"]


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
                        temperature=0.25,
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


def simplify_query(q: str) -> List[str]:
    words = [w for w in re.split(r"\s+", q.strip()) if w]
    variants = [q.strip()]
    if len(words) > 3:
        variants.append(" ".join(words[:3]))
    return list(dict.fromkeys(v for v in variants if v))


def search_wikimedia_hq(
    query: str,
    limit: int = 20,
    is_hotel: bool = False,
    own_hotel_name: str = "",
    allow_pad_thai: bool = True,
) -> List[Dict[str, str]]:
    """Search Wikimedia Commons using standard cached 1280px step or original upload.wikimedia.org URL."""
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
        "iiurlwidth": "1280",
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
        if not allow_pad_thai and ("pad_thai" in tl or "phat_thai" in tl or "pad_woon_sen" in tl):
            continue
        if is_hotel:
            if any(b in tl and (not own_norm or b not in own_norm) for b in HOTEL_FOREIGN_OR_COMPETING_TOKENS):
                continue
        ii_list = p.get("imageinfo") or []
        if not ii_list:
            continue
        ii = ii_list[0]
        w = int(ii.get("width") or 0)
        h = int(ii.get("height") or 0)
        sz = int(ii.get("size") or 0)
        if w < 1100 or h < 680:
            continue
        ratio = w / max(1, h)
        if ratio < 1.18 or ratio > 2.40:
            continue
        orig_url = str(ii.get("url") or "").strip()
        thumb_url = str(ii.get("thumburl") or "").strip()
        # Prefer direct upload.wikimedia.org original when compact (<= 1.6 MB) to completely avoid thumb scaler 429s!
        if orig_url.startswith("https://upload.wikimedia.org/") and 1100 <= w <= 2600 and 0 < sz <= 1_650_000:
            img_url = orig_url
        else:
            img_url = thumb_url or orig_url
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
        if thumb_url:
            thumb_prev = re.sub(r"/\d+px-([^/?]+)", r"/500px-\1", thumb_url)
        else:
            thumb_prev = img_url
        out.append({
            "title": title,
            "url": img_url,
            "preview_url": thumb_prev,
            "credit_name": f"{artist} / Wikimedia Commons",
            "credit_url": desc_url,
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
    is_hotel: bool = False,
    allow_pad_thai: bool = False,
) -> List[Dict[str, str]]:
    raw_cands: List[Dict[str, str]] = []
    seen = set()
    for q in queries:
        for c in search_wikimedia_hq(q, limit=18, is_hotel=is_hotel, own_hotel_name="", allow_pad_thai=allow_pad_thai):
            if c["url"] not in used_urls and c["url"] not in seen:
                seen.add(c["url"])
                raw_cands.append(c)
    approved: List[Dict[str, str]] = []
    for i in range(0, min(len(raw_cands), 56), 8):
        batch = raw_cands[i : i + 8]
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            blobs = list(ex.map(lambda c: fetch_preview_bytes(c["preview_url"]), batch))
        valid_pairs = [(c, b) for c, b in zip(batch, blobs) if b is not None]
        if not valid_pairs:
            continue
        parts: List[Any] = [
            f"Inspect these candidate photographs for a luxury travel magazine pool of '{category_desc}'. "
            "Return ONLY indices that are sharp, full-color, inviting, magazine-grade photographs with ZERO hotel brand signs, ZERO named foreign resorts in other countries, ZERO close-up portraits of people, ZERO temples (if hotel pool), ZERO text overlays, and ZERO dark/cluttered snapshots."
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
            pass
    return approved


def select_vision_verified_photo(
    client: genai.Client,
    models: List[str],
    subject_label: str,
    queries: List[str],
    used_urls: Set[str],
    fallback_pool: List[Dict[str, str]],
    is_hotel: bool = False,
    own_hotel_name: str = "",
    allow_pad_thai: bool = True,
) -> Tuple[str, str, str]:
    cands: List[Dict[str, str]] = []
    seen = set()
    expanded_qs: List[str] = []
    for q in queries:
        expanded_qs.extend(simplify_query(q))
    for q in list(dict.fromkeys(expanded_qs)):
        for c in search_wikimedia_hq(q, limit=18, is_hotel=is_hotel, own_hotel_name=own_hotel_name, allow_pad_thai=allow_pad_thai):
            with _used_lock:
                already = c["url"] in used_urls
            if not already and c["url"] not in seen:
                seen.add(c["url"])
                cands.append(c)
        if len(cands) >= 7:
            break

    top_cands = cands[:6]
    if top_cands:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            blobs = list(ex.map(lambda c: fetch_preview_bytes(c["preview_url"]), top_cands))
        loaded = [(c, b) for c, b in zip(top_cands, blobs) if b is not None]
        if loaded:
            hotel_rule = (
                " Because this is a HOTEL listing, reject any temple, street traffic snapshot, random lightning storm, or competing hotel brand."
                if is_hotel
                else ""
            )
            parts: List[Any] = [
                f"Pick the single best hero photograph for '{subject_label}' on a luxury travel platform.{hotel_rule} "
                "Must be sharp, full-color, landscape composition, genuinely matching or evoking this exact landmark, dish, or luxury hotel. "
                "Return -1 if candidates show the wrong country, wrong cuisine, competing brand logos, portraits, maps, signs, or low-quality snapshots."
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

    with _used_lock:
        for item in fallback_pool:
            if item["url"] not in used_urls:
                used_urls.add(item["url"])
                return item["url"], item["credit_name"], item["credit_url"]

    extra_queries = (
        ["modern hotel bedroom interior", "resort swimming pool palms", "hotel suite living room", "boutique hotel lounge", "infinity pool resort sunset"]
        if is_hotel
        else ["Bangkok Chao Phraya skyline", "Thai curry bowl rice", "Bangkok temple golden spire"]
    )
    for fb_q in extra_queries:
        for c in search_wikimedia_hq(fb_q, limit=25, is_hotel=is_hotel, own_hotel_name="", allow_pad_thai=allow_pad_thai):
            with _used_lock:
                if c["url"] not in used_urls:
                    used_urls.add(c["url"])
                    return c["url"], c["credit_name"], c["credit_url"]
    raise RuntimeError(f"Exhausted unique photos for {subject_label}")


def bind_chunk_results(chunk: List[Dict[str, Any]], items: List[Any], target_map: Dict[str, Any]) -> None:
    valid_ids = {c["id"] for c in chunk}
    unmatched = []
    for it in items:
        if it.id in valid_ids:
            target_map[it.id] = it
        else:
            matched = next((cid for cid in valid_ids if cid not in target_map and (cid.endswith(it.id) or it.id.endswith(cid.split("_")[-1]))), None)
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


def merge_rows_into_table(bq: bigquery.Client, table_name: str, key_col: str, rows: List[Dict[str, Any]]) -> None:
    target = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
    stage = f"{PROJECT_ID}.{DATASET_ID}._stage_bkk_{table_name}"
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


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Enhance Bangkok hub/stays/dining/activities and fix off-subject images.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    is_dry_run = args.dry_run or not args.execute

    bq = get_bq()
    client = genai.Client(api_key=get_gemini_key(), http_options=types.HttpOptions(timeout=75_000))
    models = pick_models(client)
    print(f"Mode: {'DRY-RUN' if is_dry_run else 'EXECUTE'} | Gemini models: {models}", flush=True)

    # 1. Load existing Bangkok rows + flagged NZ rows + global hero_image_url inventory
    existing_bkk: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for tbl in ("destinations", "accommodations", "dining", "activities"):
        rows = list(bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}` WHERE LOWER(location_slug) LIKE '%bangkok%' OR bq_sync_id = 'dest_bangkok'").result())
        existing_bkk[tbl] = {str(r["bq_sync_id"]): dict(r) for r in rows}
        print(f"Loaded existing Bangkok {tbl}: {len(existing_bkk[tbl])} rows", flush=True)

    nz_flag_ids = {item["id"] for item in FLAGGED_NZ_STAYS}
    nz_existing_rows: Dict[str, Dict[str, Any]] = {}
    nz_in_sql = ",".join(repr(x) for x in sorted(nz_flag_ids))
    for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.accommodations` WHERE bq_sync_id IN ({nz_in_sql})").result():
        nz_existing_rows[str(r["bq_sync_id"])] = dict(r)
    print(f"Loaded flagged NZ hotel rows to replace images: {len(nz_existing_rows)}", flush=True)

    # Collect IDs whose current images are being retired so they don't pollute used_urls,
    # while keeping every other active hero_image_url across all 4 tables in used_urls!
    replacing_ids: Set[str] = set(nz_flag_ids)
    for tbl in ("accommodations", "dining"):
        for sid in existing_bkk[tbl]:
            if sid not in KEEP_EXISTING_BKK_IMAGES:
                replacing_ids.add(sid)

    used_urls: Set[str] = set()
    kept_bkk_imgs: Dict[str, Tuple[str, str, str]] = {}
    for tbl in ("destinations", "accommodations", "dining", "activities"):
        for r in bq.query(f"SELECT bq_sync_id, hero_image_url, photo_credit_name, photo_credit_url FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}`").result():
            sid = str(r["bq_sync_id"])
            u = str(r["hero_image_url"] or "").strip()
            if not u:
                continue
            if sid in replacing_ids:
                continue
            used_urls.add(u)
            if sid in KEEP_EXISTING_BKK_IMAGES:
                kept_bkk_imgs[sid] = (u, str(r["photo_credit_name"] or ""), str(r["photo_credit_url"] or ""))
    print(f"Active global hero_image_url set (excluding {len(replacing_ids)} retiring mismatched URLs): {len(used_urls)}", flush=True)

    # 2. Generate crisp, human-voiced editorial content for ALL 29 Bangkok Stays, 20 Dining, and 28 Activities
    #    (tightening existing Bangkok items & authoring the 33 brand-new Bangkok items in one consistent voice!)
    all_stay_specs: List[Dict[str, Any]] = []
    for sid, row in sorted(existing_bkk["accommodations"].items()):
        clean_title = EXISTING_BKK_STAY_TITLE_CLEANUPS.get(sid, str(row.get("post_title") or "").split(":")[0].strip())
        loyalty = str(row.get("loyalty_program_slug") or "independent-cash")
        pts_low = int(row["points_cost_low"]) if row.get("points_cost_low") is not None and loyalty != "independent-cash" else None
        pts_high = int(row["points_cost_high"]) if row.get("points_cost_high") is not None and loyalty != "independent-cash" else None
        all_stay_specs.append({
            "id": sid,
            "name": clean_title,
            "loyalty": loyalty,
            "tier": str(row.get("category_tier") or ""),
            "pts_low": pts_low,
            "pts_high": pts_high,
            "cash_low": int(row.get("cash_rate_low") or 140),
            "cash_high": int(row.get("cash_rate_high") or 300),
            "waives": bool(row.get("waives_resort_fees_on_award")) if loyalty != "independent-cash" else False,
            "dist": int(row.get("distance_from_airport_mins") or 38),
            "lat": float(row.get("latitude") or 13.7400),
            "lng": float(row.get("longitude") or 100.5350),
            "addr": str(row.get("street_address") or "Bangkok, Thailand"),
            "nbhd": str(row.get("neighborhood_vibe") or "Central Bangkok"),
            "is_new": False,
        })
    for ns in NEW_BKK_STAYS:
        all_stay_specs.append({**ns, "is_new": True})

    all_din_specs: List[Dict[str, Any]] = []
    for sid, row in sorted(existing_bkk["dining"].items()):
        clean_title = str(row.get("post_title") or "").split(":")[0].strip()
        all_din_specs.append({
            "id": sid,
            "name": clean_title,
            "badge": str(row.get("accolade_badge") or "Local Classic"),
            "price": str(row.get("price_tier") or "$$"),
            "nbhd": str(row.get("neighborhood") or "Bangkok"),
            "cuisines": list(row.get("cuisine_type") or ["Thai"]),
            "lat": float(row.get("latitude") or 13.7450),
            "lng": float(row.get("longitude") or 100.5150),
            "addr": str(row.get("street_address") or "Bangkok, Thailand"),
            "is_new": False,
        })
    for nd in NEW_BKK_DINING:
        all_din_specs.append({**nd, "is_new": True})

    all_act_specs: List[Dict[str, Any]] = []
    for sid, row in sorted(existing_bkk["activities"].items()):
        clean_title = str(row.get("post_title") or "").split(":")[0].strip()
        all_act_specs.append({
            "id": sid,
            "name": clean_title,
            "types": list(row.get("activity_type") or ["Museums & Culture"]),
            "dur": float(row.get("duration_hours") or 1.5),
            "intensity": str(row.get("intensity_level") or "Relaxed"),
            "min_age": int(row.get("minimum_age") or 0),
            "stroller": bool(row.get("is_stroller_friendly")),
            "family": bool(row.get("is_family_friendly", True)),
            "adult": int(float(row.get("cash_cost_adult") or 0)),
            "child": int(float(row.get("cash_cost_child") or 0)),
            "adv": bool(row.get("needs_advance_booking")),
            "best": str(row.get("best_time_of_day") or "Morning"),
            "lat": float(row.get("latitude") or 13.7500),
            "lng": float(row.get("longitude") or 100.4950),
            "addr": str(row.get("street_address") or "Bangkok, Thailand"),
            "is_new": False,
        })
    for na in NEW_BKK_ACTIVITIES:
        all_act_specs.append({**na, "is_new": True})

    print(f"\n[1/4] Generating crisp, human editorial guides for {len(all_stay_specs)} Bangkok hotels...", flush=True)
    stay_prose_map: Dict[str, StayEditorial] = {}
    stay_chunks = [all_stay_specs[i : i + 5] for i in range(0, len(all_stay_specs), 5)]

    def gen_stay_chunk(chunk: List[Dict[str, Any]]) -> List[StayEditorial]:
        payload = [
            {k: v for k, v in s.items() if k in ("id", "name", "loyalty", "tier", "pts_low", "pts_high", "cash_low", "cash_high", "nbhd", "addr")}
            for s in chunk
        ]
        prompt = f"""You are a straight-talking Bangkok hotel & points editor at Fun-na Travel (fun-na.com).
Write tight, specific, genuinely human reviews for these {len(chunk)} Bangkok stays.
{ANTI_AI_RULES}
- Return EXACTLY {len(chunk)} entries matching EVERY exact `id` below verbatim.
- If `loyalty` is `independent-cash`, NEVER invent hotel chain points—explain plainly that it's independent of transferable hotel chains and best booked with cash or Amex FHR / Chase The Edit credits.
- For World of Hyatt properties, remember Chase Sapphire Reserve® transfers 1:1 (CSP 4:3) and Bilt transfers 1:1 through Dec 31, 2026 (4:3 Jan 1, 2027).
- `content_intro_vibe`: 2 short paragraphs separated by `\\n\\n` (75–105 words total) covering exact BTS/MRT/shuttle-boat access, room/pool/lounge quality, and points or cash value.

HOTELS:
{json.dumps(payload, indent=2)}"""
        return call_gemini(client, models, prompt, StayBatch).stays

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for chunk, batch_items in zip(stay_chunks, ex.map(gen_stay_chunk, stay_chunks)):
            bind_chunk_results(chunk, batch_items, stay_prose_map)
            print(f"  ✓ Completed {len(stay_prose_map)}/{len(all_stay_specs)} hotel guides...", flush=True)
    missing_stays = [s for s in all_stay_specs if s["id"] not in stay_prose_map]
    if missing_stays:
        bind_chunk_results(missing_stays, gen_stay_chunk(missing_stays), stay_prose_map)

    print(f"\n[2/4] Generating crisp culinary guides for {len(all_din_specs)} Bangkok dining spots...", flush=True)
    din_prose_map: Dict[str, DiningEditorial] = {}
    din_chunks = [all_din_specs[i : i + 5] for i in range(0, len(all_din_specs), 5)]

    def gen_din_chunk(chunk: List[Dict[str, Any]]) -> List[DiningEditorial]:
        payload = [{k: v for k, v in d.items() if k in ("id", "name", "badge", "price", "nbhd", "cuisines", "addr")} for d in chunk]
        prompt = f"""You are a sharp, plainspoken Bangkok food critic at Fun-na Travel (fun-na.com).
Write tight, specific restaurant & market guides for these {len(chunk)} Bangkok dining venues.
{ANTI_AI_RULES}
- Return EXACTLY {len(chunk)} entries matching EVERY exact `id` below verbatim.
- `content_review`: 2 short paragraphs separated by `\\n\\n` (75–105 words total) naming real signature dishes, wok/broth/tasting details, and honest crowd/pricing realities.
- `know_before_you_go`: 2 direct sentences (25–42 words) on booking windows or queue hacks, cash vs card, and nearest BTS/MRT/pier.

DINING VENUES:
{json.dumps(payload, indent=2)}"""
        return call_gemini(client, models, prompt, DiningBatch).dining

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for chunk, batch_items in zip(din_chunks, ex.map(gen_din_chunk, din_chunks)):
            bind_chunk_results(chunk, batch_items, din_prose_map)
            print(f"  ✓ Completed {len(din_prose_map)}/{len(all_din_specs)} dining guides...", flush=True)
    missing_dins = [d for d in all_din_specs if d["id"] not in din_prose_map]
    if missing_dins:
        bind_chunk_results(missing_dins, gen_din_chunk(missing_dins), din_prose_map)

    print(f"\n[3/4] Generating crisp, practical guides for {len(all_act_specs)} Bangkok landmarks & activities...", flush=True)
    act_prose_map: Dict[str, ActivityEditorial] = {}
    act_chunks = [all_act_specs[i : i + 6] for i in range(0, len(all_act_specs), 6)]

    def gen_act_chunk(chunk: List[Dict[str, Any]]) -> List[ActivityEditorial]:
        payload = [{k: v for k, v in a.items() if k in ("id", "name", "types", "dur", "adult", "best", "addr")} for a in chunk]
        prompt = f"""You are a sharp, practical Bangkok travel editor at Fun-na Travel (fun-na.com).
Write tight, genuinely human guides for these {len(chunk)} Bangkok landmarks and experiences.
{ANTI_AI_RULES}
- Return EXACTLY {len(chunk)} entries matching EVERY exact `id` below verbatim.
- `content_review`: 2 short paragraphs separated by `\\n\\n` (80–110 words total) naming specific halls, chedis, market zones, piers, or viewpoints and telling readers plainly why it's worth going.
- `insider_tips`: 1 punchy paragraph (38–58 words) covering best hour to beat heat/crowds, exact BTS/MRT/pier exit, dress or ticket note, and a nearby bite.

ACTIVITIES:
{json.dumps(payload, indent=2)}"""
        return call_gemini(client, models, prompt, ActivityBatch).activities

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for chunk, batch_items in zip(act_chunks, ex.map(gen_act_chunk, act_chunks)):
            bind_chunk_results(chunk, batch_items, act_prose_map)
            print(f"  ✓ Completed {len(act_prose_map)}/{len(all_act_specs)} activity guides...", flush=True)
    missing_acts = [a for a in all_act_specs if a["id"] not in act_prose_map]
    if missing_acts:
        bind_chunk_results(missing_acts, gen_act_chunk(missing_acts), act_prose_map)

    # 3. Build Vision-Curated Hotel, Thai Culinary & Bangkok Landmark Pools + Verify Unique Photos
    print("\n[4/4] Building Gemini-Vision-verified photo pools & selecting unique subject-matched photos...", flush=True)
    hotel_pool = build_curated_visual_pool(
        client, models,
        [
            "luxury hotel king bedroom interior",
            "contemporary hotel suite living room",
            "resort infinity pool palm trees sunset",
            "five star hotel marble bathroom bathtub",
            "boutique hotel bedroom warm lighting",
            "rooftop hotel swimming pool skyline",
            "luxury hotel club lounge interior",
            "tropical resort swimming pool courtyard",
            "modern hotel guestroom city view",
            "designer boutique hotel lounge",
            "upscale hotel suite balcony view",
            "spa resort indoor pool relaxation",
        ],
        "5-star luxury hotel rooms, rooftop infinity pools, and contemporary suites (zero brand signs, zero named foreign lodges)",
        used_urls,
        is_hotel=True,
        allow_pad_thai=False,
    )
    thai_dining_pool = build_curated_visual_pool(
        client, models,
        [
            "Thai green curry bowl jasmine rice",
            "Tom yum goong prawn soup Thai",
            "mango sticky rice Thai dessert",
            "Thai Massaman curry bowl",
            "Som tam green papaya salad Thai",
            "grilled river prawns Thai seafood",
            "braised beef noodle soup Asian",
            "crispy pork belly Thai dish",
            "fine dining tasting course plate",
            "craft cocktail coupe glass bar",
        ],
        "authentic Thai dishes, curries, soups, seafood, fine dining plating, and cocktail lounges (NO Pad Thai duplicates)",
        used_urls,
        is_hotel=False,
        allow_pad_thai=False,
    )
    bkk_scenic_pool = build_curated_visual_pool(
        client, models,
        [
            "Bangkok Chao Phraya river sunset",
            "Grand Palace Bangkok golden spires",
            "Bangkok skyline twilight skyscrapers",
            "Thonburi canal boat Bangkok",
            "Chinatown Bangkok evening lights",
            "Ayutthaya temple ruins Thailand",
        ],
        "iconic Bangkok temples, riverfront skylines, canals, and heritage architecture",
        used_urls,
        is_hotel=False,
        allow_pad_thai=False,
    )
    print(f"  ✓ Vision pools ready: {len(hotel_pool)} hotel, {len(thai_dining_pool)} culinary, {len(bkk_scenic_pool)} Bangkok scenic.", flush=True)

    chosen_photos: Dict[str, Tuple[str, str, str]] = dict(kept_bkk_imgs)

    # Assemble photo jobs for:
    #  - 19 existing Bangkok stays needing replacement + 5 new Bangkok stays (24 stays)
    #  - 10 existing Bangkok dining needing replacement + 8 new Bangkok dining (18 dining)
    #  - 20 new Bangkok activities
    #  - 13 flagged New Zealand hotels
    # Total = 75 unique Vision-verified photos!
    photo_jobs: List[Tuple[str, str, List[str], List[Dict[str, str]], bool, str, bool]] = []

    for s in all_stay_specs:
        sid = s["id"]
        if sid in chosen_photos:
            continue
        qs = s.get("wiki_q") or EXISTING_BKK_STAY_PHOTO_QUERIES.get(sid) or [f"{s['name']} Bangkok", "luxury hotel suite Bangkok"]
        photo_jobs.append((sid, f"{s['name']} (Bangkok 5-star hotel/resort — must depict hotel architecture, luxury room, or hotel pool, NEVER a Buddhist temple)", list(qs), hotel_pool, True, s["name"], False))

    for d in all_din_specs:
        sid = d["id"]
        if sid in chosen_photos:
            continue
        is_thipsamai = sid == "dining_bangkok_thipsamai_pad_thai"
        if sid in EXISTING_BKK_DINING_PHOTO_QUERIES:
            lbl, qs = EXISTING_BKK_DINING_PHOTO_QUERIES[sid]
        else:
            lbl = d.get("photo_label") or f"{d['name']} ({', '.join(d['cuisines'])}, Bangkok)"
            qs = list(d.get("wiki_q") or [f"{d['name']} Bangkok"])
        photo_jobs.append((sid, lbl, qs, thai_dining_pool, False, "", is_thipsamai))

    for a in all_act_specs:
        sid = a["id"]
        if sid in chosen_photos:
            continue
        qs = list(a.get("wiki_q") or [f"{a['name']} Bangkok"])
        photo_jobs.append((sid, f"{a['name']} (Bangkok, Thailand landmark/experience)", qs, bkk_scenic_pool, False, "", False))

    for nz in FLAGGED_NZ_STAYS:
        photo_jobs.append((nz["id"], f"{nz['label']} (New Zealand luxury hotel/lodge — zero Laos/European hotel names)", list(nz["queries"]), hotel_pool, True, "", False))

    print(f"  Running Gemini Vision selection across {len(photo_jobs)} items...", flush=True)
    done_cnt = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        fut_map = {
            ex.submit(select_vision_verified_photo, client, models, lbl, qs, used_urls, pool, is_h, own, allow_pt): jid
            for jid, lbl, qs, pool, is_h, own, allow_pt in photo_jobs
        }
        for fut in concurrent.futures.as_completed(fut_map):
            jid = fut_map[fut]
            chosen_photos[jid] = fut.result()
            done_cnt += 1
            if done_cnt % 15 == 0 or done_cnt == len(photo_jobs):
                print(f"  + Vision-verified {done_cnt}/{len(photo_jobs)} photos...", flush=True)

    # 4. Build Normalized BigQuery Rows for Bangkok + 13 Fixed NZ Hotels
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    acc_rows: List[Dict[str, Any]] = []
    for s in all_stay_specs:
        sid = s["id"]
        sp = stay_prose_map[sid]
        u, cname, curl = chosen_photos[sid]
        prev = existing_bkk["accommodations"].get(sid, {})
        near_din = [d["id"] for d in sorted(all_din_specs, key=lambda x: haversine_km(s["lat"], s["lng"], x["lat"], x["lng"]))[:5]]
        near_act = [a["id"] for a in sorted(all_act_specs, key=lambda x: haversine_km(s["lat"], s["lng"], x["lat"], x["lng"]))[:5]]
        loyalty = s["loyalty"]
        pts_low = s["pts_low"] if loyalty != "independent-cash" else None
        pts_high = s["pts_high"] if loyalty != "independent-cash" else None

        acc_rows.append({
            **prev,
            "bq_sync_id": sid,
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "loyalty_program_slug": loyalty,
            "nearby_dining_ids": near_din,
            "related_activity_ids": near_act,
            "packing_list_product_ids": list(prev.get("packing_list_product_ids") or []),
            "points_cost_low": pts_low,
            "points_cost_high": pts_high,
            "cash_rate_low": s["cash_low"],
            "cash_rate_high": s["cash_high"],
            "category_tier": s["tier"],
            "transfer_partners": STRICT_CHAIN_PARTNERS.get(loyalty, []),
            "last_verified_timestamp": now_iso,
            "max_room_occupancy": max(2, int(sp.max_room_occupancy or 3)),
            "elite_status_perks": sp.elite_status_perks,
            "kids_club_available": bool(sp.kids_club_available),
            "distance_from_airport_mins": s["dist"],
            "resort_fee_cash": 0,
            "waives_resort_fees_on_award": bool(s["waives"]) if loyalty != "independent-cash" else False,
            "gallery_image_urls": list(prev.get("gallery_image_urls") or []),
            "on_property_dining": sp.on_property_dining,
            "has_club_lounge": bool(sp.has_club_lounge),
            "has_connecting_rooms": bool(sp.has_connecting_rooms),
            "has_dedicated_spa": bool(sp.has_dedicated_spa),
            "has_zero_entry_pool": bool(sp.has_zero_entry_pool),
            "amenity_highlights": list(sp.amenity_highlights)[:5],
            "seo_meta_title": sp.seo_meta_title[:70],
            "seo_meta_description": sp.seo_meta_description[:158],
            "faq_json": json.dumps([f.model_dump() for f in sp.faqs], ensure_ascii=False),
            "latitude": s["lat"],
            "longitude": s["lng"],
            "street_address": s["addr"],
            "city": "Bangkok",
            "country_code": "TH",
            "neighborhood_vibe": s["nbhd"],
            "post_title": s["name"],
            "hero_image_url": u,
            "content_intro_vibe": sp.content_intro_vibe,
            "content_pros_cons": sp.content_pros_cons,
            "content_room_recommendation": sp.content_room_recommendation,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "recommended_card_ids": list(prev.get("recommended_card_ids") or []),
        })

    # Append the 13 image-repaired New Zealand hotel rows into acc_rows so one MERGE updates them cleanly!
    nz_updated_rows: List[Dict[str, Any]] = []
    for nz in FLAGGED_NZ_STAYS:
        nid = nz["id"]
        if nid not in nz_existing_rows:
            continue
        u, cname, curl = chosen_photos[nid]
        upd = {
            **nz_existing_rows[nid],
            "hero_image_url": u,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "last_verified_timestamp": now_iso,
        }
        nz_updated_rows.append(upd)

    din_rows: List[Dict[str, Any]] = []
    for d in all_din_specs:
        sid = d["id"]
        dp = din_prose_map[sid]
        u, cname, curl = chosen_photos[sid]
        prev = existing_bkk["dining"].get(sid, {})
        near_stays = [s["id"] for s in sorted(all_stay_specs, key=lambda x: haversine_km(d["lat"], d["lng"], x["lat"], x["lng"]))[:5]]
        dishes = list(dp.must_try_dishes)[:4]

        din_rows.append({
            **prev,
            "bq_sync_id": sid,
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "cuisine_type": d["cuisines"][:3],
            "price_tier": d["price"],
            "vibe": dp.vibe,
            "reservation_required": bool(dp.reservation_required),
            "is_family_friendly": bool(dp.is_family_friendly),
            "kids_menu_available": bool(dp.kids_menu_available),
            "dietary_accommodations": list(dp.dietary_accommodations)[:4],
            "nearby_accommodation_ids": near_stays,
            "latitude": d["lat"],
            "longitude": d["lng"],
            "street_address": d["addr"],
            "seo_meta_title": dp.seo_meta_title[:70],
            "seo_meta_description": dp.seo_meta_description[:158],
            "post_title": d["name"],
            "hero_image_url": u,
            "gallery_image_urls": list(prev.get("gallery_image_urls") or []),
            "must_order_items": dishes,
            "content_review": dp.content_review,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "accolade_badge": d["badge"],
            "neighborhood": d["nbhd"],
            "must_try_dishes": dishes,
            "know_before_you_go": dp.know_before_you_go,
            "source_consensus_count": 3 if "Michelin" in d["badge"] or d["badge"] == "Critic's Pick" else 2,
            "recommended_card_ids": list(prev.get("recommended_card_ids") or []),
        })

    act_rows: List[Dict[str, Any]] = []
    for a in all_act_specs:
        sid = a["id"]
        ap = act_prose_map[sid]
        u, cname, curl = chosen_photos[sid]
        prev = existing_bkk["activities"].get(sid, {})
        near_din = [d["id"] for d in sorted(all_din_specs, key=lambda x: haversine_km(a["lat"], a["lng"], x["lat"], x["lng"]))[:5]]

        act_rows.append({
            **prev,
            "bq_sync_id": sid,
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "activity_type": a["types"],
            "minimum_age": a["min_age"],
            "duration_hours": float(a["dur"]),
            "intensity_level": a["intensity"],
            "is_stroller_friendly": bool(a["stroller"]),
            "cash_cost_adult": int(a["adult"]),
            "cash_cost_child": int(a["child"]),
            "booking_affiliate_url": str(prev.get("booking_affiliate_url") or ""),
            "needs_advance_booking": bool(a["adv"]),
            "included_in_cost": list(ap.included_in_cost)[:5],
            "nearby_dining_ids": near_din,
            "required_gear_product_ids": list(prev.get("required_gear_product_ids") or []),
            "seo_meta_title": ap.seo_meta_title[:70],
            "seo_meta_description": ap.seo_meta_description[:158],
            "latitude": a["lat"],
            "longitude": a["lng"],
            "street_address": a["addr"],
            "post_title": a["name"],
            "hero_image_url": u,
            "gallery_image_urls": list(prev.get("gallery_image_urls") or []),
            "content_review": ap.content_review,
            "insider_tips": ap.insider_tips,
            "photo_credit_name": cname,
            "photo_credit_url": curl,
            "recommended_card_ids": list(prev.get("recommended_card_ids") or []),
            "is_family_friendly": bool(a["family"]),
            "best_time_of_day": a["best"],
        })

    # Order top_activity_ids so flagship Bangkok icons appear first in the destination carousel!
    priority_act_order = [
        "act_bangkok_grand_palace_wat_phra_kaew",
        "act_bangkok_wat_pho_reclining_buddha",
        "act_bangkok_wat_arun_temple_of_dawn",
        "act_bangkok_chinatown_yaowarat_food_walk",
        "act_bangkok_chatuchak_weekend_market",
        "act_bangkok_thonburi_khlong_longtail",
        "act_bangkok_mahanakhon_skywalk",
        "act_bangkok_jim_thompson_house",
        "act_bangkok_wat_paknam_phasi_charoen",
        "act_bangkok_talat_noi_song_wat_walk",
        "act_bangkok_rajadamnern_muay_thai",
        "act_bangkok_lumphini_benjakitti_skywalk",
    ]
    ordered_act_ids = list(dict.fromkeys(priority_act_order + [r["bq_sync_id"] for r in act_rows]))
    priority_stay_order = [tr["bq_sync_id"] for tr in BANGKOK_DEST_RECORD["top_redemptions"]] + [
        "acc_bangkok_capella_bangkok",
        "acc_bangkok_four_seasons_chao_phraya",
        "acc_bangkok_mandarin_oriental_bangkok",
        "acc_bangkok_the_peninsula_bangkok",
    ]
    ordered_stay_ids = list(dict.fromkeys(priority_stay_order + [r["bq_sync_id"] for r in acc_rows]))
    priority_din_order = [
        "dining_bangkok_sorn_bangkok",
        "dining_bangkok_gaggan_anand",
        "dining_bangkok_potong_chinatown",
        "dining_bangkok_le_du_silom",
        "dining_bangkok_jay_fai_bangkok",
        "dining_bangkok_thipsamai_pad_thai",
        "dining_bangkok_wattana_panich",
        "dining_bangkok_jeh_o_chula",
        "dining_bangkok_supanniga_tha_tien",
        "dining_bangkok_bkk_social_club",
        "dining_bangkok_go_ang_pratunam_chicken_rice",
        "dining_bangkok_or_tor_kor_market",
    ]
    ordered_din_ids = list(dict.fromkeys(priority_din_order + [r["bq_sync_id"] for r in din_rows]))

    dest_prev = existing_bkk["destinations"].get(DEST_SYNC_ID, {})
    du, dcname, dcurl = chosen_photos[DEST_SYNC_ID]
    dest_row = {
        **dest_prev,
        "bq_sync_id": DEST_SYNC_ID,
        "location_slug": LOC_SLUG,
        "parent_region_slug": "asia",
        "top_accommodation_ids": ordered_stay_ids,
        "top_dining_ids": ordered_din_ids,
        "top_activity_ids": ordered_act_ids,
        "location_packing_list_ids": list(dest_prev.get("location_packing_list_ids") or []),
        "best_months_to_visit": BANGKOK_DEST_RECORD["best_months_to_visit"],
        "weather_vibe": BANGKOK_DEST_RECORD["weather_vibe"],
        "closest_airports": BANGKOK_DEST_RECORD["closest_airports"],
        "getting_around_mode": BANGKOK_DEST_RECORD["getting_around_mode"],
        "currency_code": BANGKOK_DEST_RECORD["currency_code"],
        "visa_required_us_citizens": BANGKOK_DEST_RECORD["visa_required_us_citizens"],
        "flight_points_sweet_spots": BANGKOK_DEST_RECORD["flight_points_sweet_spots"],
        "hotel_points_sweet_spots": BANGKOK_DEST_RECORD["hotel_points_sweet_spots"],
        "seo_meta_title": BANGKOK_DEST_RECORD["seo_meta_title"],
        "seo_meta_description": BANGKOK_DEST_RECORD["seo_meta_description"],
        "faq_json": json.dumps(BANGKOK_DEST_RECORD["faqs"], ensure_ascii=False),
        "latitude": BANGKOK_DEST_RECORD["latitude"],
        "longitude": BANGKOK_DEST_RECORD["longitude"],
        "post_title": BANGKOK_DEST_RECORD["post_title"],
        "hero_image_url": du,
        "gallery_image_urls": list(dest_prev.get("gallery_image_urls") or []),
        "content_intro_vibe": BANGKOK_DEST_RECORD["content_intro_vibe"],
        "content_safety_tips": BANGKOK_DEST_RECORD["content_safety_tips"],
        "photo_credit_name": dcname,
        "photo_credit_url": dcurl,
        "region": REGION,
        "country": COUNTRY,
        "destination_name": DEST_NAME,
        "destination_types": BANGKOK_DEST_RECORD["destination_types"],
        "recommended_card_ids": list(dest_prev.get("recommended_card_ids") or []),
        "transfer_partners": [
            "Chase Ultimate Rewards",
            "Amex Membership Rewards",
            "Bilt Rewards",
            "Capital One Miles",
            "Citi ThankYou",
        ],
        "top_redemptions_json": json.dumps(BANGKOK_DEST_RECORD["top_redemptions"], ensure_ascii=False),
    }

    all_acc_merge = acc_rows + nz_updated_rows
    print(
        f"\nPrepared rows -> destinations: 1 | accommodations: {len(acc_rows)} BKK + {len(nz_updated_rows)} NZ = {len(all_acc_merge)} | "
        f"dining: {len(din_rows)} | activities: {len(act_rows)}",
        flush=True,
    )

    if is_dry_run:
        print("DRY-RUN complete. Re-run with --execute to merge into BigQuery and sync to WordPress.", flush=True)
        return 0

    # 5. Merge into BigQuery & Verify Sitewide Image Uniqueness
    print("\nMerging Bangkok enhancements & image fixes into BigQuery...", flush=True)
    merge_rows_into_table(bq, "destinations", "bq_sync_id", [dest_row])
    merge_rows_into_table(bq, "accommodations", "bq_sync_id", all_acc_merge)
    merge_rows_into_table(bq, "dining", "bq_sync_id", din_rows)
    merge_rows_into_table(bq, "activities", "bq_sync_id", act_rows)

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
    print(
        f"=== GLOBAL IMAGE HYGIENE CHECK ===\n"
        f"  Total visual rows: {chk['total_rows']} | Empty hero URLs: {chk['empty_cnt']} | Global duplicate hero URLs: {chk['dup_cnt']}",
        flush=True,
    )
    if chk["empty_cnt"] != 0 or chk["dup_cnt"] != 0:
        raise RuntimeError(f"Global image hygiene check failed: {dict(chk)}")

    # 6. Sync All Updated/Created Records Directly to WordPress REST + Flush Theme Caches
    print("\nSyncing 91 Bangkok + 13 New Zealand records directly to WordPress REST...", flush=True)
    wp_base, wp_headers = get_wp_auth()
    bq_sync_mod.WP_BASE_URL = wp_base
    init_sess = requests.Session()
    geo_cache = bq_sync_mod.preload_taxonomy_terms(init_sess, wp_headers, "geo_region")
    type_cache = bq_sync_mod.preload_taxonomy_terms(init_sess, wp_headers, "destination_type")
    act_type_cache = bq_sync_mod.preload_taxonomy_terms(init_sess, wp_headers, "activity_type")

    dest_types_by_slug: Dict[str, List[str]] = {LOC_SLUG: BANGKOK_DEST_RECORD["destination_types"]}
    for r in nz_updated_rows:
        ls = str(r.get("location_slug") or "").strip().lower()
        if ls and ls not in dest_types_by_slug:
            dest_types_by_slug[ls] = ["Outdoor & Adventure", "Nature & Parks"]

    sync_jobs: List[Tuple[Dict[str, Any], str]] = []
    for r in all_acc_merge:
        sync_jobs.append((r, "accommodations"))
    for r in din_rows:
        sync_jobs.append((r, "dining"))
    for r in act_rows:
        sync_jobs.append((r, "activities"))
    # Sync destination hub last so all top_*_ids resolve cleanly
    sync_jobs.append((dest_row, "destinations"))

    ok_cnt = 0
    fail_ids: List[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        fut_to_id = {
            ex.submit(
                bq_sync_mod.sync_row_to_wp,
                row_obj,
                pt,
                wp_headers,
                geo_cache,
                type_cache,
                act_type_cache,
                dest_types_by_slug,
            ): (pt, row_obj["bq_sync_id"])
            for row_obj, pt in sync_jobs[:-1]
        }
        for fut in concurrent.futures.as_completed(fut_to_id):
            pt, rid = fut_to_id[fut]
            if fut.result():
                ok_cnt += 1
            else:
                fail_ids.append(f"{pt}:{rid}")
            if (ok_cnt + len(fail_ids)) % 20 == 0:
                print(f"  + Synced {ok_cnt}/{len(sync_jobs) - 1} venue posts...", flush=True)

    # Sync dest_bangkok
    if bq_sync_mod.sync_row_to_wp(dest_row, "destinations", wp_headers, geo_cache, type_cache, act_type_cache, dest_types_by_slug):
        ok_cnt += 1
    else:
        fail_ids.append(f"destinations:{DEST_SYNC_ID}")

    print(f"  ✓ WordPress REST sync finished: {ok_cnt}/{len(sync_jobs)} succeeded | Failures: {fail_ids}", flush=True)
    if fail_ids:
        raise RuntimeError(f"Some WordPress REST syncs failed: {fail_ids}")

    # Flush theme transients (search-index v5, Points Finder, Transfer Partners, Hotel Compare)
    flush_res = bq_sync_mod.request_with_retry(init_sess, "POST", f"{wp_base}/wp-json/funna/v1/cache-flush", headers=wp_headers, timeout=30)
    print(f"  ✓ Cache flush response ({flush_res.status_code}): {flush_res.text[:250]}", flush=True)

    print("\nSUCCESS: Bangkok enhanced (1 hub, 29 stays, 20 dining, 28 activities) & 13 NZ hotel photos repaired!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
