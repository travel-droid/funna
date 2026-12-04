"""Flagship New York City destination-graph builder for fun-na.com.

Synthesizes and grounds New York City (`dest_new_york_usa` / `new-york-usa` -> `/destinations/new-york-city/`)
across all BigQuery knowledge-base sources:
  - `v_clean_points_content` (`tpg_raw` + `upgradedpoints_raw` — NYC hotel reviews, points sweet spots, JFK/LGA/EWR guides)
  - `v_clean_dining_candidates` (`michelin_raw` + `eater_places` + `infatuation_places` + `wikivoyage_listings`)
  - `timeout_pages` (Time Out NYC food & neighborhood features)
  - `wikivoyage_pages` & `wikivoyage_listings` (`New York City` + `Manhattan/*`, `Brooklyn/*`, `Queens/*`, `Bronx/*`, `Staten Island/*`)
  - `airlines` & `credit_cards`

Populates idempotently via BigQuery MERGE:
  - 1 Flagship Destination (`dest_new_york_usa`, 8 grounded Q&As)
  - 25 Points-Bookable Accommodations across all 8 loyalty & luxury-portal ecosystems
  - 20 Michelin, Critic's Pick & Iconic NYC Restaurants across Manhattan & Brooklyn
  - 16 Essential NYC Activities across all 6 `activity_type` categories (including $0 Free sweet spots)
  - 8 Inbound Award Flight Routes into JFK, LGA & EWR
  - Deterministic Haversine cross-links (`nearby_dining_ids`, `related_activity_ids`, `nearby_accommodation_ids`)
    and `credit_cards.associated_destination_slugs` linkage.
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
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
LOC_SLUG = "new-york-usa"
DEST_SYNC_ID = "dest_new_york_usa"
DEST_NAME = "New York City"
REGION = "North America"
COUNTRY = "United States"

LOYALTY_PARTNERS_MAP = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "accor-live-limitless": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "choice-privileges": ["Citi ThankYou", "Capital One Miles", "Amex Membership Rewards"],
    "wyndham-rewards": ["Capital One Miles", "Citi ThankYou"],
    "independent-luxury": ["Amex Membership Rewards", "Chase Ultimate Rewards", "Capital One Miles"],
}

ALLOWED_ACTIVITY_TYPES = {
    "Outdoor & Nature",
    "Museums & Culture",
    "Food & Drink",
    "Family & Kids",
    "Tours & Cruises",
    "Nightlife & Shows",
}

# 25 curated flagship NYC points & portal properties grounded in TPG/UpgradedPoints/Wikivoyage
CURATED_NYC_STAYS = [
    {"slug": "park_hyatt_new_york", "name": "Park Hyatt New York", "loyalty": "world-of-hyatt", "tier": "Category 8", "pts_low": 35000, "pts_high": 45000, "cash_low": 950, "cash_high": 1550, "fee": 0, "waives": True, "addr": "153 W 57th St, New York, NY 10019", "lat": 40.7652, "lng": -73.9790, "nbhd": "Billionaires' Row / Midtown"},
    {"slug": "thompson_central_park_nyc", "name": "Thompson Central Park New York", "loyalty": "world-of-hyatt", "tier": "Category 6", "pts_low": 21000, "pts_high": 29000, "cash_low": 460, "cash_high": 790, "fee": 45, "waives": True, "addr": "119 W 56th St, New York, NY 10019", "lat": 40.7642, "lng": -73.9785, "nbhd": "Midtown / Central Park South"},
    {"slug": "the_beekman_thompson_nyc", "name": "The Beekman, A Thompson Hotel", "loyalty": "world-of-hyatt", "tier": "Category 6", "pts_low": 21000, "pts_high": 29000, "cash_low": 450, "cash_high": 780, "fee": 45, "waives": True, "addr": "123 Nassau St, New York, NY 10038", "lat": 40.7112, "lng": -74.0067, "nbhd": "Lower Manhattan / FiDi"},
    {"slug": "andaz_5th_avenue_nyc", "name": "Andaz 5th Avenue", "loyalty": "world-of-hyatt", "tier": "Category 7", "pts_low": 25000, "pts_high": 35000, "cash_low": 560, "cash_high": 950, "fee": 45, "waives": True, "addr": "485 5th Ave, New York, NY 10017", "lat": 40.7527, "lng": -73.9815, "nbhd": "Bryant Park / Fifth Avenue"},
    {"slug": "the_chatwal_nyc", "name": "The Chatwal, The Unbound Collection by Hyatt", "loyalty": "world-of-hyatt", "tier": "Category 8", "pts_low": 35000, "pts_high": 45000, "cash_low": 690, "cash_high": 1150, "fee": 50, "waives": True, "addr": "130 W 44th St, New York, NY 10036", "lat": 40.7565, "lng": -73.9843, "nbhd": "Theater District"},
    {"slug": "hotel_seville_nomad_nyc", "name": "Hotel Seville NoMad, The Unbound Collection by Hyatt", "loyalty": "world-of-hyatt", "tier": "Category 6", "pts_low": 21000, "pts_high": 29000, "cash_low": 410, "cash_high": 690, "fee": 40, "waives": True, "addr": "22 E 29th St, New York, NY 10016", "lat": 40.7448, "lng": -73.9849, "nbhd": "NoMad"},
    {"slug": "gild_hall_thompson_nyc", "name": "Gild Hall, A Thompson Hotel", "loyalty": "world-of-hyatt", "tier": "Category 5", "pts_low": 17000, "pts_high": 23000, "cash_low": 320, "cash_high": 560, "fee": 40, "waives": True, "addr": "15 Gold St, New York, NY 10038", "lat": 40.7079, "lng": -74.0072, "nbhd": "Financial District"},
    {"slug": "hyatt_place_nyc_times_square", "name": "Hyatt Place New York City / Times Square", "loyalty": "world-of-hyatt", "tier": "Category 5", "pts_low": 17000, "pts_high": 23000, "cash_low": 270, "cash_high": 490, "fee": 35, "waives": True, "addr": "350 W 39th St, New York, NY 10018", "lat": 40.7562, "lng": -73.9927, "nbhd": "Midtown West / Garment District"},
    {"slug": "waldorf_astoria_new_york", "name": "Waldorf Astoria New York", "loyalty": "hilton-honors", "tier": "Luxury Icon", "pts_low": 120000, "pts_high": 150000, "cash_low": 1150, "cash_high": 1850, "fee": 0, "waives": True, "addr": "301 Park Ave, New York, NY 10022", "lat": 40.7565, "lng": -73.9739, "nbhd": "Park Avenue / Midtown East"},
    {"slug": "conrad_new_york_downtown", "name": "Conrad New York Downtown", "loyalty": "hilton-honors", "tier": "All-Suite Luxury", "pts_low": 85000, "pts_high": 95000, "cash_low": 520, "cash_high": 880, "fee": 45, "waives": True, "addr": "102 North End Ave, New York, NY 10282", "lat": 40.7150, "lng": -74.0157, "nbhd": "Battery Park City"},
    {"slug": "tempo_by_hilton_times_square", "name": "Tempo by Hilton New York Times Square", "loyalty": "hilton-honors", "tier": "Lifestyle Upper Upscale", "pts_low": 70000, "pts_high": 90000, "cash_low": 360, "cash_high": 640, "fee": 40, "waives": True, "addr": "1568 Broadway, New York, NY 10036", "lat": 40.7590, "lng": -73.9849, "nbhd": "Times Square"},
    {"slug": "martinique_new_york_curio", "name": "Martinique New York on Broadway, Curio Collection by Hilton", "loyalty": "hilton-honors", "tier": "Historic Boutique", "pts_low": 60000, "pts_high": 80000, "cash_low": 310, "cash_high": 560, "fee": 35, "waives": True, "addr": "49 W 32nd St, New York, NY 10001", "lat": 40.7481, "lng": -73.9869, "nbhd": "Herald Square / Koreatown"},
    {"slug": "motto_by_hilton_nyc_chelsea", "name": "Motto by Hilton New York City Chelsea", "loyalty": "hilton-honors", "tier": "Smart Lifestyle", "pts_low": 55000, "pts_high": 75000, "cash_low": 280, "cash_high": 490, "fee": 30, "waives": True, "addr": "113 W 24th St, New York, NY 10011", "lat": 40.7440, "lng": -73.9936, "nbhd": "Chelsea"},
    {"slug": "st_regis_new_york", "name": "The St. Regis New York", "loyalty": "marriott-bonvoy", "tier": "Luxury Flagship", "pts_low": 94000, "pts_high": 122000, "cash_low": 1050, "cash_high": 1750, "fee": 60, "waives": False, "addr": "2 E 55th St, New York, NY 10022", "lat": 40.7616, "lng": -73.9746, "nbhd": "Fifth Avenue / Midtown"},
    {"slug": "ritz_carlton_nyc_nomad", "name": "The Ritz-Carlton New York, NoMad", "loyalty": "marriott-bonvoy", "tier": "Luxury Skyscraper", "pts_low": 88000, "pts_high": 116000, "cash_low": 880, "cash_high": 1450, "fee": 55, "waives": False, "addr": "25 W 28th St, New York, NY 10001", "lat": 40.7453, "lng": -73.9888, "nbhd": "NoMad"},
    {"slug": "the_new_york_edition", "name": "The New York EDITION", "loyalty": "marriott-bonvoy", "tier": "Boutique Luxury", "pts_low": 78000, "pts_high": 106000, "cash_low": 680, "cash_high": 1120, "fee": 45, "waives": False, "addr": "5 Madison Ave, New York, NY 10010", "lat": 40.7413, "lng": -73.9874, "nbhd": "Madison Square Park / Flatiron"},
    {"slug": "jw_marriott_essex_house_nyc", "name": "JW Marriott Essex House New York", "loyalty": "marriott-bonvoy", "tier": "Central Park Luxury", "pts_low": 70000, "pts_high": 98000, "cash_low": 590, "cash_high": 980, "fee": 45, "waives": False, "addr": "160 Central Park S, New York, NY 10019", "lat": 40.7670, "lng": -73.9789, "nbhd": "Central Park South"},
    {"slug": "moxy_nyc_east_village", "name": "Moxy NYC East Village", "loyalty": "marriott-bonvoy", "tier": "Marriott Cert Sweet Spot", "pts_low": 42000, "pts_high": 62000, "cash_low": 290, "cash_high": 510, "fee": 35, "waives": False, "addr": "112 E 11th St, New York, NY 10003", "lat": 40.7317, "lng": -73.9890, "nbhd": "East Village"},
    {"slug": "intercontinental_ny_barclay", "name": "InterContinental New York Barclay", "loyalty": "ihg-one-rewards", "tier": "IHG Luxury Classic", "pts_low": 58000, "pts_high": 85000, "cash_low": 420, "cash_high": 740, "fee": 45, "waives": False, "addr": "111 E 48th St, New York, NY 10017", "lat": 40.7556, "lng": -73.9735, "nbhd": "Midtown East"},
    {"slug": "kimpton_hotel_eventi_nyc", "name": "Kimpton Hotel Eventi", "loyalty": "ihg-one-rewards", "tier": "Boutique Upper Upscale", "pts_low": 52000, "pts_high": 78000, "cash_low": 380, "cash_high": 660, "fee": 45, "waives": False, "addr": "851 6th Ave, New York, NY 10001", "lat": 40.7475, "lng": -73.9901, "nbhd": "Chelsea / NoMad"},
    {"slug": "hotel_indigo_lower_east_side", "name": "Hotel Indigo Lower East Side New York", "loyalty": "ihg-one-rewards", "tier": "IHG 40k Cert Sweet Spot", "pts_low": 38000, "pts_high": 60000, "cash_low": 280, "cash_high": 490, "fee": 35, "waives": False, "addr": "171 Ludlow St, New York, NY 10002", "lat": 40.7219, "lng": -73.9881, "nbhd": "Lower East Side"},
    {"slug": "sofitel_new_york", "name": "Sofitel New York", "loyalty": "accor-live-limitless", "tier": "Accor Luxury", "pts_low": 40000, "pts_high": 62000, "cash_low": 430, "cash_high": 720, "fee": 40, "waives": False, "addr": "45 W 44th St, New York, NY 10036", "lat": 40.7556, "lng": -73.9818, "nbhd": "Midtown / Fifth Avenue"},
    {"slug": "cambria_hotel_nyc_chelsea", "name": "Cambria Hotel New York - Chelsea", "loyalty": "choice-privileges", "tier": "Choice Citi 1:2 Sweet Spot", "pts_low": 25000, "pts_high": 35000, "cash_low": 260, "cash_high": 460, "fee": 25, "waives": False, "addr": "135 W 28th St, New York, NY 10001", "lat": 40.7468, "lng": -73.9921, "nbhd": "Chelsea Flower District"},
    {"slug": "the_new_yorker_wyndham", "name": "The New Yorker, A Wyndham Hotel", "loyalty": "wyndham-rewards", "tier": "Wyndham Midtown Icon", "pts_low": 30000, "pts_high": 30000, "cash_low": 250, "cash_high": 470, "fee": 40, "waives": False, "addr": "481 8th Ave, New York, NY 10001", "lat": 40.7527, "lng": -73.9935, "nbhd": "Midtown West / Penn District"},
    {"slug": "baccarat_hotel_new_york", "name": "Baccarat Hotel New York", "loyalty": "independent-luxury", "tier": "Luxury Portal / Amex FHR", "pts_low": 95000, "pts_high": 145000, "cash_low": 1050, "cash_high": 1750, "fee": 0, "waives": False, "addr": "28 W 53rd St, New York, NY 10019", "lat": 40.7609, "lng": -73.9772, "nbhd": "Midtown / MoMA"},
]

# 20 curated Michelin, Critic's Pick & iconic NYC dining venues grounded in v_clean_dining_candidates
CURATED_NYC_DINING = [
    {"slug": "le_bernardin_nyc", "name": "Le Bernardin", "badge": "Michelin 3-Star", "price": "$$$$", "nbhd": "Midtown West", "cuisines": ["French", "Seafood", "Fine Dining"], "lat": 40.7615, "lng": -73.9818, "addr": "155 W 51st St, New York, NY 10019"},
    {"slug": "per_se_nyc", "name": "Per Se", "badge": "Michelin 3-Star", "price": "$$$$", "nbhd": "Columbus Circle / Upper West Side", "cuisines": ["Contemporary", "French", "Tasting Menu"], "lat": 40.7685, "lng": -73.9829, "addr": "10 Columbus Cir, 4th Floor, New York, NY 10019"},
    {"slug": "eleven_madison_park_nyc", "name": "Eleven Madison Park", "badge": "Michelin 3-Star", "price": "$$$$", "nbhd": "Flatiron / Madison Square", "cuisines": ["Contemporary", "Plant-Forward", "Fine Dining"], "lat": 40.7416, "lng": -73.9872, "addr": "11 Madison Ave, New York, NY 10010"},
    {"slug": "atomix_nyc", "name": "Atomix", "badge": "Michelin 2-Star", "price": "$$$$", "nbhd": "NoMad", "cuisines": ["Korean", "Contemporary", "Tasting Counter"], "lat": 40.7443, "lng": -73.9852, "addr": "104 E 30th St, New York, NY 10016"},
    {"slug": "jean_georges_nyc", "name": "Jean-Georges", "badge": "Michelin 2-Star", "price": "$$$$", "nbhd": "Upper West Side / Columbus Circle", "cuisines": ["French", "Contemporary"], "lat": 40.7691, "lng": -73.9816, "addr": "1 Central Park W, New York, NY 10023"},
    {"slug": "gramercy_tavern_nyc", "name": "Gramercy Tavern", "badge": "Michelin 1-Star", "price": "$$$$", "nbhd": "Flatiron / Gramercy", "cuisines": ["New American", "Seasonal"], "lat": 40.7384, "lng": -73.9884, "addr": "42 E 20th St, New York, NY 10003"},
    {"slug": "rezdora_nyc", "name": "Rezdôra", "badge": "Michelin 1-Star", "price": "$$$", "nbhd": "Flatiron", "cuisines": ["Italian", "Handmade Pasta"], "lat": 40.7393, "lng": -73.9896, "addr": "27 E 20th St, New York, NY 10003"},
    {"slug": "casa_mono_nyc", "name": "Casa Mono", "badge": "Michelin 1-Star", "price": "$$$", "nbhd": "Gramercy Park", "cuisines": ["Spanish", "Tapas"], "lat": 40.7359, "lng": -73.9868, "addr": "52 Irving Pl, New York, NY 10003"},
    {"slug": "the_four_horsemen_brooklyn", "name": "The Four Horsemen", "badge": "Michelin 1-Star", "price": "$$$", "nbhd": "Williamsburg, Brooklyn", "cuisines": ["New American", "Wine Bar"], "lat": 40.7130, "lng": -73.9573, "addr": "295 Grand St, Brooklyn, NY 11211"},
    {"slug": "dirt_candy_nyc", "name": "Dirt Candy", "badge": "Michelin 1-Star", "price": "$$$", "nbhd": "Lower East Side", "cuisines": ["Vegetarian", "Contemporary"], "lat": 40.7179, "lng": -73.9908, "addr": "86 Allen St, New York, NY 10002"},
    {"slug": "semma_nyc", "name": "Semma", "badge": "Michelin 1-Star", "price": "$$$", "nbhd": "Greenwich Village", "cuisines": ["South Indian", "Regional Indian"], "lat": 40.7323, "lng": -74.0005, "addr": "60 Greenwich Ave, New York, NY 10011"},
    {"slug": "katzs_delicatessen_nyc", "name": "Katz's Delicatessen", "badge": "Critic's Pick", "price": "$$", "nbhd": "Lower East Side", "cuisines": ["Jewish Deli", "Sandwiches"], "lat": 40.7222, "lng": -73.9874, "addr": "205 E Houston St, New York, NY 10002"},
    {"slug": "keens_steakhouse_nyc", "name": "Keens Steakhouse", "badge": "Critic's Pick", "price": "$$$$", "nbhd": "Midtown / Herald Square", "cuisines": ["Steakhouse", "Classic American"], "lat": 40.7508, "lng": -73.9865, "addr": "72 W 36th St, New York, NY 10018"},
    {"slug": "via_carota_nyc", "name": "Via Carota", "badge": "Critic's Pick", "price": "$$$", "nbhd": "West Village", "cuisines": ["Italian", "Tuscan Trattoria"], "lat": 40.7331, "lng": -74.0037, "addr": "51 Grove St, New York, NY 10014"},
    {"slug": "russ_and_daughters_cafe_nyc", "name": "Russ & Daughters Cafe", "badge": "Critic's Pick", "price": "$$", "nbhd": "Lower East Side", "cuisines": ["Bagels & Appetizing", "Brunch"], "lat": 40.7196, "lng": -73.9896, "addr": "127 Orchard St, New York, NY 10002"},
    {"slug": "robertas_brooklyn", "name": "Roberta's", "badge": "Critic's Pick", "price": "$$", "nbhd": "Bushwick, Brooklyn", "cuisines": ["Wood-Fired Pizza", "Italian"], "lat": 40.7051, "lng": -73.9336, "addr": "261 Moore St, Brooklyn, NY 11206"},
    {"slug": "nom_wah_tea_parlor_nyc", "name": "Nom Wah Tea Parlor", "badge": "Critic's Pick", "price": "$", "nbhd": "Chinatown", "cuisines": ["Chinese", "Dim Sum"], "lat": 40.7145, "lng": -73.9982, "addr": "13 Doyers St, New York, NY 10013"},
    {"slug": "spicy_village_nyc", "name": "Spicy Village", "badge": "Critic's Pick", "price": "$", "nbhd": "Chinatown", "cuisines": ["Chinese", "Henan Hand-Pulled Noodles"], "lat": 40.7170, "lng": -73.9934, "addr": "68 Forsyth St #B, New York, NY 10002"},
    {"slug": "joes_pizza_greenwich_village", "name": "Joe's Pizza", "badge": "Local Classic", "price": "$", "nbhd": "Greenwich Village", "cuisines": ["New York Pizza", "Slice Shop"], "lat": 40.7306, "lng": -74.0021, "addr": "7 Carmine St, New York, NY 10014"},
    {"slug": "los_tacos_no_1_chelsea", "name": "Los Tacos No. 1", "badge": "Local Classic", "price": "$", "nbhd": "Chelsea Market", "cuisines": ["Mexican", "Tacos"], "lat": 40.7424, "lng": -74.0060, "addr": "75 9th Ave, New York, NY 10011"},
]

# 16 curated iconic NYC activities across all 6 activity_type taxonomies
CURATED_NYC_ACTIVITIES = [
    {"slug": "metropolitan_museum_of_art_nyc", "name": "The Metropolitan Museum of Art (The Met)", "types": ["Museums & Culture"], "adult": 30, "child": 0, "hrs": 3.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Morning", "lat": 40.7794, "lng": -73.9632, "addr": "1000 5th Ave, New York, NY 10028"},
    {"slug": "central_park_bethesda_bow_bridge", "name": "Central Park: Bethesda Terrace, Bow Bridge & The Mall", "types": ["Outdoor & Nature", "Family & Kids"], "adult": 0, "child": 0, "hrs": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": False, "best_time": "Morning", "lat": 40.7738, "lng": -73.9708, "addr": "Mid-Park at 72nd St, New York, NY 10021"},
    {"slug": "statue_of_liberty_ellis_island", "name": "Statue of Liberty & Ellis Island Ferry Experience", "types": ["Tours & Cruises", "Museums & Culture"], "adult": 25, "child": 16, "hrs": 4.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Morning", "lat": 40.6892, "lng": -74.0445, "addr": "Battery Park, New York, NY 10004"},
    {"slug": "the_high_line_park_walk_nyc", "name": "The High Line Elevated Park & Hudson Yards Walk", "types": ["Outdoor & Nature"], "adult": 0, "child": 0, "hrs": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": False, "best_time": "Sunset / Evening", "lat": 40.7480, "lng": -74.0048, "addr": "Gansevoort St & Washington St, New York, NY 10014"},
    {"slug": "broadway_theater_district_show", "name": "Broadway Musical or Play in the Theater District", "types": ["Nightlife & Shows"], "adult": 135, "child": 115, "hrs": 2.5, "intensity": "Relaxed", "min_age": 4, "stroller": False, "family": True, "advance": True, "best_time": "Sunset / Evening", "lat": 40.7580, "lng": -73.9855, "addr": "234 W 44th St, New York, NY 10036"},
    {"slug": "911_memorial_and_museum_nyc", "name": "9/11 Memorial & Museum", "types": ["Museums & Culture"], "adult": 33, "child": 21, "hrs": 2.5, "intensity": "Relaxed", "min_age": 8, "stroller": True, "family": True, "advance": True, "best_time": "Morning", "lat": 40.7115, "lng": -74.0134, "addr": "180 Greenwich St, New York, NY 10007"},
    {"slug": "brooklyn_bridge_dumbo_walk", "name": "Brooklyn Bridge Pedestrian Crossing & DUMBO Waterfront", "types": ["Outdoor & Nature", "Family & Kids"], "adult": 0, "child": 0, "hrs": 2.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "advance": False, "best_time": "Morning", "lat": 40.7061, "lng": -73.9969, "addr": "Brooklyn Bridge Promenade, New York, NY 10038"},
    {"slug": "american_museum_natural_history_nyc", "name": "American Museum of Natural History & Gilder Center", "types": ["Family & Kids", "Museums & Culture"], "adult": 28, "child": 16, "hrs": 3.5, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Morning", "lat": 40.7813, "lng": -73.9740, "addr": "200 Central Park W, New York, NY 10024"},
    {"slug": "top_of_the_rock_rockefeller_center", "name": "Top of the Rock Observation Deck at Rockefeller Center", "types": ["Tours & Cruises", "Family & Kids"], "adult": 44, "child": 38, "hrs": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Sunset / Evening", "lat": 40.7594, "lng": -73.9794, "addr": "30 Rockefeller Plaza, New York, NY 10112"},
    {"slug": "museum_of_modern_art_moma_nyc", "name": "The Museum of Modern Art (MoMA)", "types": ["Museums & Culture"], "adult": 30, "child": 0, "hrs": 2.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Afternoon", "lat": 40.7614, "lng": -73.9776, "addr": "11 W 53rd St, New York, NY 10019"},
    {"slug": "staten_island_ferry_harbor_ride", "name": "Staten Island Ferry Free Harbor & Statue Views", "types": ["Tours & Cruises", "Family & Kids"], "adult": 0, "child": 0, "hrs": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": False, "best_time": "Sunset / Evening", "lat": 40.7014, "lng": -74.0131, "addr": "4 Whitehall St, New York, NY 10004"},
    {"slug": "lower_east_side_chinatown_food_walk", "name": "Lower East Side & Chinatown Artisanal Food Walk", "types": ["Food & Drink", "Tours & Cruises"], "adult": 68, "child": 49, "hrs": 3.0, "intensity": "Moderate", "min_age": 5, "stroller": True, "family": True, "advance": True, "best_time": "Afternoon", "lat": 40.7185, "lng": -73.9910, "addr": "Delancey St & Essex St, New York, NY 10002"},
    {"slug": "empire_state_building_observatory", "name": "Empire State Building 86th Floor Open-Air Observatory", "types": ["Tours & Cruises", "Nightlife & Shows"], "adult": 44, "child": 38, "hrs": 1.5, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Sunset / Evening", "lat": 40.7484, "lng": -73.9857, "addr": "20 W 34th St, New York, NY 10001"},
    {"slug": "solomon_r_guggenheim_museum_nyc", "name": "Solomon R. Guggenheim Museum", "types": ["Museums & Culture"], "adult": 30, "child": 0, "hrs": 2.0, "intensity": "Relaxed", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Afternoon", "lat": 40.7830, "lng": -73.9590, "addr": "1071 5th Ave, New York, NY 10128"},
    {"slug": "village_vanguard_jazz_evening_nyc", "name": "Village Vanguard & Greenwich Village Live Jazz Evening", "types": ["Nightlife & Shows"], "adult": 40, "child": 40, "hrs": 2.0, "intensity": "Relaxed", "min_age": 16, "stroller": False, "family": False, "advance": True, "best_time": "Sunset / Evening", "lat": 40.7360, "lng": -74.0017, "addr": "178 7th Ave S, New York, NY 10014"},
    {"slug": "intrepid_museum_sea_air_space_nyc", "name": "Intrepid Museum: Aircraft Carrier & Space Shuttle Pavilion", "types": ["Family & Kids", "Museums & Culture"], "adult": 36, "child": 26, "hrs": 3.0, "intensity": "Moderate", "min_age": 0, "stroller": True, "family": True, "advance": True, "best_time": "Morning", "lat": 40.7645, "lng": -73.9996, "addr": "Pier 86, W 46th St & 12th Ave, New York, NY 10036"},
]

# 8 Inbound Award Flight Routes into JFK, LGA & EWR
CURATED_NYC_ROUTES = [
    {"route_id": "route_lax_jfk_aa", "airline_sync_id": "airline_american_01", "orig": "LAX", "orig_city": "Los Angeles", "dest": "JFK", "dest_city": "New York City", "direct": True, "hrs": 5.5, "season": "Year-round", "pts": ["Bilt Rewards", "Chase Ultimate Rewards", "Amex Membership Rewards"], "notes": "Flagship A321T transcontinental service with Flagship First and lie-flat Business. Economy awards start around 10.5k–15k AAdvantage miles (via Bilt) or 16k Qantas/Qatar Avios via Chase, Amex, and Citi."},
    {"route_id": "route_sfo_jfk_dl", "airline_sync_id": "airline_delta_01", "orig": "SFO", "orig_city": "San Francisco", "dest": "JFK", "dest_city": "New York City", "direct": True, "hrs": 5.5, "season": "Year-round", "pts": ["Amex Membership Rewards", "Chase Ultimate Rewards"], "notes": "Nonstop Delta One lie-flat and Main Cabin transcon into JFK Terminal 4. Amex cardholders with a Delta co-brand card save 15% via TakeOff 15 (often 11k–16k SkyMiles one-way in economy), or book partner Virgin Atlantic Flying Club awards."},
    {"route_id": "route_ord_lga_ua", "airline_sync_id": "airline_united_01", "orig": "ORD", "orig_city": "Chicago", "dest": "LGA", "dest_city": "New York City", "direct": True, "hrs": 2.3, "season": "Year-round", "pts": ["Chase Ultimate Rewards", "Bilt Rewards"], "notes": "Hourly shuttle frequencies directly into newly rebuilt LaGuardia Terminal B—the fastest Manhattan cab or free Q70 SBS transit link. Saver economy awards start at 7.5k–10k United MileagePlus miles via 1:1 Chase or Bilt transfers."},
    {"route_id": "route_atl_lga_dl", "airline_sync_id": "airline_delta_01", "orig": "ATL", "orig_city": "Atlanta", "dest": "LGA", "dest_city": "New York City", "direct": True, "hrs": 2.2, "season": "Year-round", "pts": ["Amex Membership Rewards", "Chase Ultimate Rewards"], "notes": "High-frequency nonstop flights into Delta's sparkling new LaGuardia Terminal C Sky Club hub. Check Virgin Atlantic Flying Club (7.5k–11k points from Chase/Amex/Bilt/Citi) alongside Delta SkyMiles flash sales from 6.5k miles."},
    {"route_id": "route_mia_jfk_aa", "airline_sync_id": "airline_american_01", "orig": "MIA", "orig_city": "Miami", "dest": "JFK", "dest_city": "New York City", "direct": True, "hrs": 3.1, "season": "Year-round", "pts": ["Bilt Rewards", "Chase Ultimate Rewards", "Amex Membership Rewards"], "notes": "Frequent daily nonstops into JFK Terminal 8 (plus LGA). Economy Web Specials often dip to 7.5k–9k AAdvantage miles, or transfer Chase/Amex/Capital One points to British Airways Avios for short-haul partner space."},
    {"route_id": "route_dfw_lga_aa", "airline_sync_id": "airline_american_01", "orig": "DFW", "orig_city": "Dallas", "dest": "LGA", "dest_city": "New York City", "direct": True, "hrs": 3.4, "season": "Year-round", "pts": ["Bilt Rewards", "Chase Ultimate Rewards"], "notes": "Direct hub-to-LaGuardia service avoiding longer JFK highway transfers. Book from 8.5k–12k AAdvantage miles via Bilt, or compare Southwest Rapid Rewards into LGA via 1:1 Chase Ultimate Rewards transfers with two free checked bags."},
    {"route_id": "route_lhr_jfk_ba", "airline_sync_id": "airline_british_01", "orig": "LHR", "orig_city": "London", "dest": "JFK", "dest_city": "New York City", "direct": True, "hrs": 7.8, "season": "Year-round", "pts": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Bilt Rewards"], "notes": "The world's premier transatlantic corridor featuring British Airways Club Suite into JFK Terminal 8. Watch for 30% transfer bonuses from Chase or Amex to Avios (off-peak Economy from 25k Avios + low Reward Flight Saver fees; Club Suite 80k Avios)."},
    {"route_id": "route_cdg_jfk_af", "airline_sync_id": "airline_airfrance_01", "orig": "CDG", "orig_city": "Paris", "dest": "JFK", "dest_city": "New York City", "direct": True, "hrs": 8.3, "season": "Year-round", "pts": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"], "notes": "Air France's flagship JFK route with new sliding-door Business Class suites and 25% family mileage discounts on children's tickets (ages 2–11). Saver awards start at 20k Flying Blue miles in Economy and 50k–60k miles in Business."},
]


# ---------------------------------------------------------------------------
# Pydantic Schemas for Grounded Gemini Editorial Synthesis
# ---------------------------------------------------------------------------

class FAQItem(BaseModel):
    q: str = Field(description="Specific, high-intent traveler question mentioning New York City or the property")
    a: str = Field(description="Authoritative, concise 2-4 sentence answer grounded in the KB facts")


class DestEditorialPayload(BaseModel):
    post_title: str = Field(description="Flagship Fun-na editorial destination title, e.g. 'New York City on Points: Iconic Stays, Michelin Dining & Borough Strategy'")
    weather_vibe: str = Field(description="Four-season summary with typical temp ranges, e.g. 'Crisp Four-Season Icon (35°F–84°F)'")
    best_months_to_visit: List[str] = Field(description="4-5 prime months, e.g. ['April', 'May', 'June', 'September', 'October']")
    getting_around_mode: str = Field(description="Practical transit summary mentioning OMNY contactless Subway/Buses, LIRR/AirTrain & walkable neighborhoods")
    flight_points_sweet_spots: str = Field(description="Rich 3-4 sentence HTML-safe points strategy covering JFK, LGA & EWR award sweet spots")
    hotel_points_sweet_spots: str = Field(description="Rich 3-4 sentence points strategy covering Hyatt Cat 5-8 & Hilton destination-fee waivers, Marriott/IHG 4th/5th night free, Citi->Choice 1:2, and Amex FHR")
    content_intro_vibe: str = Field(description="Engaging 3-4 sentence editorial introduction capturing NYC's five-borough energy, food scene, Broadway, and points potential")
    content_safety_tips: str = Field(description="Practical 3-4 sentence NYC insider logistics: OMNY 7-day fare cap, JFK LIRR/Jamaica AirTrain vs Q70 free LaGuardia link, destination fee traps, and family tips")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO meta description under 155 chars")
    faqs: List[FAQItem] = Field(description="Exactly 8 distinct, high-value Q&As grounded in TPG, Upgraded Points, Michelin/Eater, and Wikivoyage")


class HotelEditorialItem(BaseModel):
    slug: str = Field(description="Exact slug from input")
    post_title: str = Field(description="Clean editorial title starting with the EXACT hotel name followed by ': ' and a short hook, e.g. 'Park Hyatt New York: Flagship Billionaires\\' Row Sanctuary on Points'")
    max_room_occupancy: int = Field(description="2, 3, or 4")
    kids_club_available: bool
    distance_from_airport_mins: int = Field(description="Realistic transit/drive mins from LGA/JFK (25-55)")
    has_club_lounge: bool
    has_connecting_rooms: bool
    has_dedicated_spa: bool
    has_zero_entry_pool: bool
    amenity_highlights: List[str] = Field(description="4 standout real property amenities")
    elite_status_perks: str = Field(description="Accurate 1-2 sentence elite/portal benefit summary for this hotel's true program (Globalist/Diamond/Platinum/IHG Diamond/ALL/FHR)")
    on_property_dining: str = Field(description="1 sentence naming real signature restaurant/bar on property (e.g. Living Room, Parker's, Temple Court, King Cole Bar, Nubeluz)")
    content_intro_vibe: str = Field(description="Original 2-3 sentence editorial review grounded in the KB")
    content_pros_cons: str = Field(description="Concise pros and trade-offs for points travelers (mentioning destination fee waiver or fee where applicable)")
    content_room_recommendation: str = Field(description="Specific standard award room or suite upgrade tip")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO meta description under 155 chars")
    faqs: List[FAQItem] = Field(description="2 property-specific Q&As")


class HotelEditorialBatch(BaseModel):
    items: List[HotelEditorialItem]


class DiningEditorialItem(BaseModel):
    slug: str = Field(description="Exact slug from input")
    post_title: str = Field(description="Editorial title starting with EXACT restaurant name followed by ': ' and hook, e.g. 'Le Bernardin: Three-Michelin-Starred Seafood Mastery in Midtown'")
    vibe: str = Field(description="Short 3-6 word atmosphere label")
    reservation_required: bool
    is_family_friendly: bool
    kids_menu_available: bool
    dietary_accommodations: List[str] = Field(description="1-3 accurate dietary tags")
    must_try_dishes: List[str] = Field(description="3 real signature dishes at this exact NYC restaurant")
    know_before_you_go: str = Field(description="1-2 sentence insider booking/line/ordering tip (e.g. Resy/Tock release window, Katz's ticket rule, walk-in bar seats)")
    content_review: str = Field(description="Original 3-sentence Fun-na review grounded in Michelin/Eater/Infatuation/Wikivoyage")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO description under 155 chars")


class DiningEditorialBatch(BaseModel):
    items: List[DiningEditorialItem]


class ActivityEditorialItem(BaseModel):
    slug: str = Field(description="Exact slug from input")
    post_title: str = Field(description="Clean landmark-first title, e.g. 'The Metropolitan Museum of Art: Masterpieces Along Fifth Avenue'")
    included_in_cost: List[str] = Field(description="3 concrete inclusions")
    content_review: str = Field(description="Original 3-sentence editorial guide grounded in Wikivoyage & NYC guides")
    insider_tips: str = Field(description="2-sentence tactical tip (e.g. TKTS booth/rush tickets, Crown/Pedestal booking lead time, NY/NJ/CT pay-what-you-wish vs visitor tickets, best entrance)")
    seo_meta_title: str = Field(description="SEO title under 65 chars")
    seo_meta_description: str = Field(description="SEO description under 155 chars")


class ActivityEditorialBatch(BaseModel):
    items: List[ActivityEditorialItem]


def log(msg: str) -> None:
    print(msg, flush=True)


def get_env_key(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if not val and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                val = str(winreg.QueryValueEx(reg, name)[0]).strip()
        except OSError:
            val = ""
    return val


def get_bq() -> bigquery.Client:
    g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    tok = subprocess.check_output([g, "auth", "print-access-token"], text=True).strip()
    return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=tok))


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
    escaped = str(val).replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
    return f"'{escaped}'"


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def pick_models(client: genai.Client) -> List[str]:
    avail = []
    for m in client.models.list():
        name = (getattr(m, "name", "") or "").replace("models/", "")
        acts = getattr(m, "supported_actions", None) or []
        if "gemini" in name.lower() and (not acts or "generateContent" in acts):
            avail.append(name)
    preferred = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m and m not in ordered:
            ordered.append(m)
    return ordered[:4] or ["gemini-3.5-flash-lite"]


def call_structured(client: genai.Client, models: List[str], prompt: str, schema_cls):
    last_err = None
    for m in models:
        for attempt in range(3):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                        response_schema=schema_cls,
                    ),
                )
                return schema_cls.model_validate_json(resp.text)
            except Exception as e:
                last_err = e
                time.sleep(2.5 * (attempt + 1))
    raise RuntimeError(f"Gemini structured call failed: {last_err}")


def main() -> int:
    api_key = get_env_key("GEMINI_API_KEY")
    if not api_key:
        log("ERROR: GEMINI_API_KEY missing")
        return 1

    bq = get_bq()
    client = genai.Client(api_key=api_key)
    models = pick_models(client)
    log(f"Using Gemini models: {models}")

    # 1. Gather BigQuery Knowledge Base Context across TPG, UpgradedPoints, Time Out, Michelin/Eater/Infatuation, and Wikivoyage
    log("Fetching NYC knowledge-base context from BigQuery (TPG, UpgradedPoints, Time Out, Michelin, Eater, Infatuation, Wikivoyage)...")

    wv_overview = list(bq.query("""
        SELECT title, SUBSTR(plain_text, 1, 7500) AS txt
        FROM `fun-na.travel_data.wikivoyage_pages`
        WHERE title IN ('New York City', 'Manhattan', 'Brooklyn')
        ORDER BY LENGTH(plain_text) DESC
    """).result())

    pts_articles = list(bq.query("""
        SELECT UPPER(source) AS src, title, SUBSTR(content_text, 1, 2200) AS txt
        FROM `fun-na.travel_data.v_clean_points_content`
        WHERE REGEXP_CONTAINS(LOWER(title), r'new york|\\bnyc\\b|park hyatt new york|thompson central park|beekman|chatwal|gild hall|waldorf astoria new york|motto by hilton|seville nomad|jfk')
        ORDER BY
          IF(REGEXP_CONTAINS(LOWER(title), r'best.*hotels.*points|things to do in new york|john f\\. kennedy|park hyatt|thompson|beekman|chatwal|gild hall|waldorf'), 0, 1),
          content_timestamp DESC
        LIMIT 16
    """).result())

    timeout_nyc = list(bq.query("""
        SELECT title, SUBSTR(content_text, 1, 1800) AS txt
        FROM `fun-na.travel_data.timeout_pages`
        WHERE LOWER(title) LIKE '%new york city%'
        LIMIT 3
    """).result())

    # Enrich curated dining from v_clean_dining_candidates (real consensus counts, notes & GPS if present)
    din_kb_map: Dict[str, dict] = {}
    for r in bq.query("""
        SELECT venue_name, accolade_badge, source_consensus_count, neighborhood, street_address,
               latitude, longitude, cuisine_type, must_try_hint, know_before_hint,
               SUBSTR(COALESCE(editorial_notes, ''), 1, 450) AS notes
        FROM `fun-na.travel_data.v_clean_dining_candidates`
        WHERE city_norm = 'new york'
          AND (max_accolade_rank >= 60 OR source_consensus_count >= 2)
        ORDER BY source_consensus_count DESC, max_accolade_rank DESC
        LIMIT 250
    """).result():
        k = re.sub(r"[^a-z0-9]", "", (r["venue_name"] or "").lower())
        if k and k not in din_kb_map:
            din_kb_map[k] = dict(r)

    sleep_kb = list(bq.query("""
        SELECT name, address, latitude, longitude, SUBSTR(COALESCE(content, ''), 1, 350) AS notes, destination_title
        FROM `fun-na.travel_data.wikivoyage_listings`
        WHERE SPLIT(destination_title, '/')[OFFSET(0)] IN ('Manhattan', 'Brooklyn', 'Queens', 'New York City')
          AND LOWER(listing_type) = 'sleep'
        LIMIT 140
    """).result())
    sleep_kb_map = {re.sub(r"[^a-z0-9]", "", (r["name"] or "").lower()): dict(r) for r in sleep_kb if r["name"]}

    act_kb = list(bq.query("""
        SELECT activity_name, street_address, latitude, longitude, price_text, SUBSTR(COALESCE(description, ''), 1, 380) AS notes
        FROM `fun-na.travel_data.v_clean_activity_candidates`
        WHERE city_norm = 'new york'
        LIMIT 250
    """).result())

    log(f"Loaded {len(wv_overview)} WV borough pages, {len(pts_articles)} TPG/UP NYC guides, {len(timeout_nyc)} Time Out features, {len(din_kb_map)} multi-source dining records, {len(sleep_kb_map)} WV sleep listings, {len(act_kb)} WV activity listings.")

    kb_summary_blob = (
        "\n\n".join(f"[WIKIVOYAGE {r['title']}]\n{r['txt'][:3500]}" for r in wv_overview[:2])
        + "\n\n"
        + "\n\n".join(f"[{r['src']} — {r['title']}]\n{r['txt'][:1500]}" for r in pts_articles[:12])
        + ("\n\n" + "\n\n".join(f"[TIME OUT — {r['title']}]\n{r['txt'][:1000]}" for r in timeout_nyc) if timeout_nyc else "")
    )

    # 2A. Synthesize Flagship Destination + 8 Grounded Q&As
    log("Synthesizing Flagship Destination guide & 8 grounded Q&As for New York City...")
    dest_prompt = f"""You are the executive travel & points-strategy editor for fun-na.com ("Premium Explorer" voice).
Synthesize the flagship **New York City** destination guide (`location_slug='new-york-usa'`, `closest_airports=['JFK','LGA','EWR']`) grounded in the TPG, Upgraded Points, Time Out, and Wikivoyage sources below.

Include concrete, factually accurate NYC points & transit details:
- Mention how **World of Hyatt** (e.g. Park Hyatt New York Cat 8, Thompson Central Park Cat 6, The Beekman Cat 6, Gild Hall Cat 5) and **Hilton Honors** (Waldorf Astoria, Conrad Downtown, Tempo Times Square) **waive NYC's $35–$60/night destination fees on award nights**, plus **Citi ThankYou -> Choice Privileges 1:2** transfers in Chelsea and **Marriott/IHG 5th/4th night free**.
- Mention **JFK** (AirTrain + LIRR to Grand Central Madison or Penn Station in ~35 mins), **LaGuardia LGA** (free Q70 LaGuardia Link SBS bus to Jackson Heights E/F/M/R/7 subway), and **Newark EWR** (AirTrain + NJ Transit to Penn Station), plus **OMNY** contactless tap-to-pay on subways/buses with the automatic 7-day fare cap.
- Generate **EXACTLY 8** distinct, high-value FAQs covering: (1) best NYC points hotel sweet spots & destination-fee waivers, (2) JFK vs. LGA vs. EWR transit into Manhattan, (3) best airline miles & transfer partners for flying to NYC, (4) OMNY subway/bus tap-to-pay & family transit tips, (5) best Manhattan & Brooklyn neighborhoods to stay in, (6) scoring Broadway tickets (TKTS, digital rush/lotteries), (7) best seasons & months to visit (spring/fall vs. December holidays vs. January award value), and (8) free & budget-friendly NYC icons (Staten Island Ferry, High Line, Brooklyn Bridge, Central Park, museum tips).

REFERENCE SOURCES:
{kb_summary_blob[:24000]}
"""
    dest_ed: DestEditorialPayload = call_structured(client, models, dest_prompt, DestEditorialPayload)
    log(f"  Destination synthesized: '{dest_ed.post_title}' ({len(dest_ed.faqs)} FAQs)")

    # 2B. Synthesize 25 NYC Accommodations in 3 clean batches of ~8-9
    log("Synthesizing 25 Flagship NYC Points Accommodations across all 8 loyalty ecosystems...")
    hotel_ed_map: Dict[str, HotelEditorialItem] = {}
    pts_hotel_ctx = "\n\n".join(f"[{r['src']} — {r['title']}]\n{r['txt'][:1400]}" for r in pts_articles)
    for start in range(0, len(CURATED_NYC_STAYS), 9):
        chunk = CURATED_NYC_STAYS[start:start + 9]
        lines = []
        for h in chunk:
            nk = re.sub(r"[^a-z0-9]", "", h["name"].lower())
            wv_note = (sleep_kb_map.get(nk) or {}).get("notes") or ""
            lines.append(
                f"- slug='{h['slug']}' | exact_name='{h['name']}' | loyalty='{h['loyalty']}' | tier='{h['tier']}' "
                f"| points={h['pts_low']}-{h['pts_high']}/nt | cash=${h['cash_low']}-${h['cash_high']}/nt "
                f"| resort_fee=${h['fee']} | waives_on_award={h['waives']} | nbhd='{h['nbhd']}' | addr='{h['addr']}' | wv_notes={json.dumps(wv_note)}"
            )
        h_prompt = f"""You are the senior hotel & loyalty editor at fun-na.com.
Write grounded, original editorial profiles for each of these {len(chunk)} real New York City hotels.
CRITICAL RULES:
- `post_title` MUST begin with the EXACT hotel name (`exact_name`) followed by `: ` and a crisp 4-8 word hook (so Booking.com / Stay22 hotel-name resolution stays 100% exact!).
- Match `elite_status_perks` strictly to each hotel's `loyalty` program:
  * `world-of-hyatt`: Globalist suite upgrades, complimentary full breakfast, 4 PM late checkout, and waived destination fees on all award/eligible stays (plus Guest of Honor).
  * `hilton-honors`: Gold/Diamond daily $18–$25 per-person Food & Beverage credit in US markets, space-available upgrades, 5th Night Free on awards, and $0 resort/destination fees on award stays.
  * `marriott-bonvoy`: Platinum/Titanium welcome gift/breakfast (brand-dependent; note Ritz-Carlton & EDITION exclude free elite breakfast!), 4 PM late checkout (subject to availability), and Stay for 5, Pay for 4 on points (destination fee applies).
  * `ihg-one-rewards`: Diamond Elite complimentary breakfast welcome amenity, IHG One Rewards Premier card 4th Night Reward on points, and Milestone Suite Upgrades.
  * `accor-live-limitless`: ALL Gold/Platinum room upgrades, welcome drink, and fixed-value 2,000 pts = €40 redemptions via Capital One / Citi / Bilt transfers.
  * `choice-privileges`: High-value 1:2 Citi ThankYou transfer sweet spot for central Manhattan rooms.
  * `wyndham-rewards`: Flat 30,000 pts/night redemption (10% discount = 27,000 pts/night for Wyndham Earner cardholders).
  * `independent-luxury`: Bookable via Amex Fine Hotels + Resorts (FHR) or Chase The Edit with daily breakfast for two, $100 property credit, Noon check-in, and guaranteed 4 PM late checkout.

HOTELS TO PROFILE:
{chr(10).join(lines)}

NYC HOTEL POINTS CONTEXT (TPG & UPGRADED POINTS):
{pts_hotel_ctx[:14000]}
"""
        res: HotelEditorialBatch = call_structured(client, models, h_prompt, HotelEditorialBatch)
        for item in res.items:
            hotel_ed_map[item.slug] = item
        log(f"  Synthesized {len(hotel_ed_map)}/{len(CURATED_NYC_STAYS)} NYC stays...")

    # 2C. Synthesize 20 NYC Dining Venues in 2 batches of 10
    log("Synthesizing 20 Michelin, Critic's Pick & Iconic NYC Dining venues...")
    din_ed_map: Dict[str, DiningEditorialItem] = {}
    for start in range(0, len(CURATED_NYC_DINING), 10):
        chunk = CURATED_NYC_DINING[start:start + 10]
        lines = []
        for d in chunk:
            nk = re.sub(r"[^a-z0-9]", "", d["name"].lower())
            kb = din_kb_map.get(nk) or {}
            # Update GPS/address from KB if available and non-zero
            if kb.get("latitude") and kb.get("longitude"):
                d["lat"] = float(kb["latitude"])
                d["lng"] = float(kb["longitude"])
            if kb.get("street_address"):
                d["addr"] = str(kb["street_address"])
            d["consensus"] = max(2 if d["badge"] != "Local Classic" else 2, int(kb.get("source_consensus_count") or 3))
            lines.append(
                f"- slug='{d['slug']}' | exact_name={json.dumps(d['name'])} | badge='{d['badge']}' | price='{d['price']}' "
                f"| nbhd='{d['nbhd']}' | cuisines={d['cuisines']} | kb_must_try={json.dumps(kb.get('must_try_hint') or '')} "
                f"| kb_tip={json.dumps(kb.get('know_before_hint') or '')} | kb_notes={json.dumps(kb.get('notes') or '')}"
            )
        d_prompt = f"""You are the senior dining editor at fun-na.com.
Write grounded, original editorial reviews for each of these {len(chunk)} iconic New York City restaurants using our Michelin, Eater NY, Infatuation NY, Time Out, and Wikivoyage data.
- `post_title` MUST start with the exact restaurant name followed by `: ` and an evocative subtitle.
- Name real, authentic signature dishes in `must_try_dishes` (e.g. hand-carved pastrami on rye at Katz's, legendary mutton chop at Keens, uovo raviolo / grandma walking through forest in Emilia at Rezdôra, Bee Sting pizza at Roberta's, Big Tray Chicken at Spicy Village, insalata verde & cacio e pepe at Via Carota, thinly pounded yellowfin tuna at Le Bernardin).
- Include actionable reservation or line strategy in `know_before_you_go`.

RESTAURANTS:
{chr(10).join(lines)}
"""
        res_d: DiningEditorialBatch = call_structured(client, models, d_prompt, DiningEditorialBatch)
        for item in res_d.items:
            din_ed_map[item.slug] = item
        log(f"  Synthesized {len(din_ed_map)}/{len(CURATED_NYC_DINING)} NYC dining spots...")

    # 2D. Synthesize 16 Iconic NYC Activities in 2 batches of 8
    log("Synthesizing 16 Essential NYC Activities with full Trip Logistics...")
    act_ed_map: Dict[str, ActivityEditorialItem] = {}
    act_kb_text = "\n".join(
        f"- {r['activity_name']} ({r['street_address'] or ''}, {r['price_text'] or ''}): {r['notes'] or ''}"
        for r in act_kb[:45]
    )
    for start in range(0, len(CURATED_NYC_ACTIVITIES), 8):
        chunk = CURATED_NYC_ACTIVITIES[start:start + 8]
        lines = [
            f"- slug='{a['slug']}' | name={json.dumps(a['name'])} | types={a['types']} | adult=${a['adult']} | child=${a['child']} | duration={a['hrs']}h | best_time='{a['best_time']}' | addr='{a['addr']}'"
            for a in chunk
        ]
        a_prompt = f"""You are the senior experiences editor at fun-na.com.
Write grounded, original editorial guides and tactical insider tips for each of these {len(chunk)} New York City landmarks and experiences.
- `post_title` MUST begin with the clean landmark/experience name (do NOT start with gerunds like 'Exploring' or 'Visiting') followed by `: ` and a crisp subtitle.
- Ground `content_review` and `insider_tips` in real NYC visitor logistics (e.g. Statue City Cruises official Battery Park ferry & booking Pedestal/Crown months ahead; Staten Island Ferry Whitehall Terminal boarding on the starboard/right side heading out for Statue views; Met 81st St Uris Center group/stroller entrance; TKTS Times Square/Lincoln Center booths & TodayTix digital rush; Brooklyn Bridge early morning walk from Brooklyn->Manhattan facing the skyline).

ACTIVITIES:
{chr(10).join(lines)}

WIKIVOYAGE NYC SEE/DO NOTES:
{act_kb_text[:8000]}
"""
        res_a: ActivityEditorialBatch = call_structured(client, models, a_prompt, ActivityEditorialBatch)
        for item in res_a.items:
            act_ed_map[item.slug] = item
        log(f"  Synthesized {len(act_ed_map)}/{len(CURATED_NYC_ACTIVITIES)} NYC activities...")

    # 3. Assemble Full Records + Deterministic Haversine Spatial Cross-Links
    acc_rows = []
    for h in CURATED_NYC_STAYS:
        ed = hotel_ed_map[h["slug"]]
        # Guarantee post_title starts with exact hotel name for Stay22 Booking.com precision
        pt = ed.post_title.strip()
        if not pt.lower().startswith(h["name"].lower()):
            hook = pt.split(":", 1)[-1].strip() if ":" in pt else "Points Strategy & Insider Review"
            pt = f"{h['name']}: {hook}"
        acc_rows.append({
            "bq_sync_id": f"acc_{h['slug']}",
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "loyalty_program_slug": h["loyalty"],
            "points_cost_low": h["pts_low"],
            "points_cost_high": h["pts_high"],
            "cash_rate_low": h["cash_low"],
            "cash_rate_high": h["cash_high"],
            "category_tier": h["tier"],
            "transfer_partners": LOYALTY_PARTNERS_MAP[h["loyalty"]],
            "max_room_occupancy": max(2, min(6, ed.max_room_occupancy)),
            "elite_status_perks": ed.elite_status_perks,
            "kids_club_available": bool(ed.kids_club_available),
            "distance_from_airport_mins": max(20, min(75, ed.distance_from_airport_mins)),
            "resort_fee_cash": h["fee"],
            "waives_resort_fees_on_award": h["waives"],
            "on_property_dining": ed.on_property_dining,
            "has_club_lounge": bool(ed.has_club_lounge),
            "has_connecting_rooms": bool(ed.has_connecting_rooms),
            "has_dedicated_spa": bool(ed.has_dedicated_spa),
            "has_zero_entry_pool": bool(ed.has_zero_entry_pool),
            "amenity_highlights": ed.amenity_highlights[:5],
            "seo_meta_title": ed.seo_meta_title[:65],
            "seo_meta_description": ed.seo_meta_description[:155],
            "faq_json": json.dumps([{"q": f.q, "a": f.a} for f in ed.faqs[:3]], ensure_ascii=False),
            "latitude": h["lat"],
            "longitude": h["lng"],
            "street_address": h["addr"],
            "city": "New York",
            "country_code": "US",
            "neighborhood_vibe": h["nbhd"],
            "post_title": pt,
            "content_intro_vibe": ed.content_intro_vibe,
            "content_pros_cons": ed.content_pros_cons,
            "content_room_recommendation": ed.content_room_recommendation,
        })

    din_rows = []
    for d in CURATED_NYC_DINING:
        ed = din_ed_map[d["slug"]]
        pt = ed.post_title.strip()
        if not pt.lower().startswith(d["name"].lower()):
            hook = pt.split(":", 1)[-1].strip() if ":" in pt else f"{d['nbhd']} Culinary Essential"
            pt = f"{d['name']}: {hook}"
        dishes = [x.strip() for x in ed.must_try_dishes if x.strip()][:4]
        din_rows.append({
            "bq_sync_id": f"din_{d['slug']}",
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "cuisine_type": d["cuisines"],
            "price_tier": d["price"],
            "accolade_badge": d["badge"],
            "neighborhood": d["nbhd"],
            "must_try_dishes": dishes,
            "must_order_items": dishes,
            "know_before_you_go": ed.know_before_you_go,
            "source_consensus_count": int(d.get("consensus") or 3),
            "vibe": ed.vibe,
            "reservation_required": bool(ed.reservation_required),
            "is_family_friendly": bool(ed.is_family_friendly),
            "kids_menu_available": bool(ed.kids_menu_available),
            "dietary_accommodations": ed.dietary_accommodations[:3],
            "latitude": d["lat"],
            "longitude": d["lng"],
            "street_address": d["addr"],
            "seo_meta_title": ed.seo_meta_title[:65],
            "seo_meta_description": ed.seo_meta_description[:155],
            "post_title": pt,
            "content_review": ed.content_review,
        })

    act_rows = []
    for a in CURATED_NYC_ACTIVITIES:
        ed = act_ed_map[a["slug"]]
        types_clean = [t for t in a["types"] if t in ALLOWED_ACTIVITY_TYPES] or ["Museums & Culture"]
        act_rows.append({
            "bq_sync_id": f"act_{a['slug']}",
            "location_slug": LOC_SLUG,
            "region": REGION,
            "country": COUNTRY,
            "destination_name": DEST_NAME,
            "activity_type": types_clean,
            "minimum_age": a["min_age"],
            "duration_hours": a["hrs"],
            "intensity_level": a["intensity"],
            "best_time_of_day": a["best_time"],
            "is_family_friendly": a["family"],
            "is_stroller_friendly": a["stroller"],
            "cash_cost_adult": a["adult"],
            "cash_cost_child": a["child"],
            "booking_affiliate_url": "",
            "needs_advance_booking": a["advance"],
            "included_in_cost": ed.included_in_cost[:4],
            "seo_meta_title": ed.seo_meta_title[:65],
            "seo_meta_description": ed.seo_meta_description[:155],
            "latitude": a["lat"],
            "longitude": a["lng"],
            "street_address": a["addr"],
            "post_title": ed.post_title.strip(),
            "content_review": ed.content_review,
            "insider_tips": ed.insider_tips,
        })

    # Compute Haversine proximity cross-links (< 5 km preferred, top 3 closest)
    for a in acc_rows:
        a["nearby_dining_ids"] = [
            d["bq_sync_id"]
            for d in sorted(din_rows, key=lambda x: haversine_km(a["latitude"], a["longitude"], x["latitude"], x["longitude"]))[:3]
        ]
        a["related_activity_ids"] = [
            ac["bq_sync_id"]
            for ac in sorted(act_rows, key=lambda x: haversine_km(a["latitude"], a["longitude"], x["latitude"], x["longitude"]))[:3]
        ]
    for d in din_rows:
        d["nearby_accommodation_ids"] = [
            a["bq_sync_id"]
            for a in sorted(acc_rows, key=lambda x: haversine_km(d["latitude"], d["longitude"], x["latitude"], x["longitude"]))[:3]
        ]
    for ac in act_rows:
        ac["nearby_dining_ids"] = [
            d["bq_sync_id"]
            for d in sorted(din_rows, key=lambda x: haversine_km(ac["latitude"], ac["longitude"], x["latitude"], x["longitude"]))[:3]
        ]

    # 4. MERGE into BigQuery (`destinations`, `accommodations`, `dining`, `activities`, `flight_routes`, `credit_cards`)
    log("Merging New York City flagship records into BigQuery...")

    dest_faq_json = json.dumps([{"q": f.q, "a": f.a} for f in dest_ed.faqs[:8]], ensure_ascii=False)
    top_acc_ids = [r["bq_sync_id"] for r in acc_rows[:10]]
    top_din_ids = [r["bq_sync_id"] for r in din_rows[:10]]
    top_act_ids = [r["bq_sync_id"] for r in act_rows[:10]]
    dest_partners = ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"]
    dest_types = ["Major City", "Food & Wine", "Cultural & Historic"]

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
            {sql_lit(dest_types)} AS destination_types,
            {sql_lit(top_acc_ids)} AS top_accommodation_ids,
            {sql_lit(top_din_ids)} AS top_dining_ids,
            {sql_lit(top_act_ids)} AS top_activity_ids,
            ARRAY<STRING>[] AS location_packing_list_ids,
            {sql_lit(dest_ed.best_months_to_visit[:5])} AS best_months_to_visit,
            {sql_lit(dest_ed.weather_vibe)} AS weather_vibe,
            ARRAY<STRING>['JFK', 'LGA', 'EWR'] AS closest_airports,
            {sql_lit(dest_ed.getting_around_mode)} AS getting_around_mode,
            'USD' AS currency_code,
            FALSE AS visa_required_us_citizens,
            {sql_lit(dest_ed.flight_points_sweet_spots)} AS flight_points_sweet_spots,
            {sql_lit(dest_ed.hotel_points_sweet_spots)} AS hotel_points_sweet_spots,
            {sql_lit(dest_ed.seo_meta_title[:65])} AS seo_meta_title,
            {sql_lit(dest_ed.seo_meta_description[:155])} AS seo_meta_description,
            {sql_lit(dest_faq_json)} AS faq_json,
            40.7580 AS latitude,
            -73.9855 AS longitude,
            {sql_lit(dest_ed.post_title)} AS post_title,
            ARRAY<STRING>[] AS gallery_image_urls,
            {sql_lit(dest_ed.content_intro_vibe)} AS content_intro_vibe,
            {sql_lit(dest_ed.content_safety_tips)} AS content_safety_tips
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
    """).result()
    log("  Merged `destinations` (`dest_new_york_usa`).")

    # Check if destinations has transfer_partners column and update if present
    dest_cols = {r["column_name"] for r in bq.query(f"SELECT column_name FROM `{PROJECT_ID}.{DATASET_ID}.INFORMATION_SCHEMA.COLUMNS` WHERE table_name='destinations'").result()}
    if "transfer_partners" in dest_cols:
        bq.query(f"UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations` SET transfer_partners = {sql_lit(dest_partners)} WHERE bq_sync_id = {sql_lit(DEST_SYNC_ID)}").result()

    # MERGE accommodations
    acc_selects = []
    for a in acc_rows:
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
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
        USING ({' UNION ALL '.join(acc_selects)}) S
        ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          location_slug = S.location_slug, region = S.region, country = S.country,
          destination_name = S.destination_name, loyalty_program_slug = S.loyalty_program_slug,
          nearby_dining_ids = S.nearby_dining_ids, related_activity_ids = S.related_activity_ids,
          points_cost_low = S.points_cost_low, points_cost_high = S.points_cost_high,
          cash_rate_low = S.cash_rate_low, cash_rate_high = S.cash_rate_high,
          category_tier = S.category_tier, transfer_partners = S.transfer_partners,
          last_verified_timestamp = CURRENT_TIMESTAMP(), max_room_occupancy = S.max_room_occupancy,
          elite_status_perks = S.elite_status_perks, kids_club_available = S.kids_club_available,
          distance_from_airport_mins = S.distance_from_airport_mins, resort_fee_cash = S.resort_fee_cash,
          waives_resort_fees_on_award = S.waives_resort_fees_on_award, on_property_dining = S.on_property_dining,
          has_club_lounge = S.has_club_lounge, has_connecting_rooms = S.has_connecting_rooms,
          has_dedicated_spa = S.has_dedicated_spa, has_zero_entry_pool = S.has_zero_entry_pool,
          amenity_highlights = S.amenity_highlights, seo_meta_title = S.seo_meta_title,
          seo_meta_description = S.seo_meta_description, faq_json = S.faq_json,
          latitude = S.latitude, longitude = S.longitude, street_address = S.street_address,
          city = S.city, country_code = S.country_code, neighborhood_vibe = S.neighborhood_vibe,
          post_title = S.post_title, content_intro_vibe = S.content_intro_vibe,
          content_pros_cons = S.content_pros_cons, content_room_recommendation = S.content_room_recommendation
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
    log(f"  Merged {len(acc_rows)} rows into `accommodations`.")

    # MERGE dining
    din_selects = []
    for dn in din_rows:
        din_selects.append(f"""
        SELECT
          {sql_lit(dn['bq_sync_id'])} AS bq_sync_id,
          {sql_lit(dn['location_slug'])} AS location_slug,
          {sql_lit(dn['region'])} AS region,
          {sql_lit(dn['country'])} AS country,
          {sql_lit(dn['destination_name'])} AS destination_name,
          {sql_lit(dn['cuisine_type'])} AS cuisine_type,
          {sql_lit(dn['price_tier'])} AS price_tier,
          {sql_lit(dn['accolade_badge'])} AS accolade_badge,
          {sql_lit(dn['neighborhood'])} AS neighborhood,
          {sql_lit(dn['must_try_dishes'])} AS must_try_dishes,
          {sql_lit(dn['know_before_you_go'])} AS know_before_you_go,
          CAST({sql_lit(dn['source_consensus_count'])} AS INT64) AS source_consensus_count,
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
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.dining` T
        USING ({' UNION ALL '.join(din_selects)}) S
        ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          location_slug = S.location_slug, region = S.region, country = S.country,
          destination_name = S.destination_name, cuisine_type = S.cuisine_type,
          price_tier = S.price_tier, accolade_badge = S.accolade_badge,
          neighborhood = S.neighborhood, must_try_dishes = S.must_try_dishes,
          know_before_you_go = S.know_before_you_go, source_consensus_count = S.source_consensus_count,
          vibe = S.vibe, reservation_required = S.reservation_required,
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
    log(f"  Merged {len(din_rows)} rows into `dining`.")

    # MERGE activities
    act_selects = []
    for ac in act_rows:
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
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.activities` T
        USING ({' UNION ALL '.join(act_selects)}) S
        ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
          location_slug = S.location_slug, region = S.region, country = S.country,
          destination_name = S.destination_name, activity_type = S.activity_type,
          minimum_age = S.minimum_age, duration_hours = S.duration_hours,
          intensity_level = S.intensity_level, best_time_of_day = S.best_time_of_day,
          is_family_friendly = S.is_family_friendly, is_stroller_friendly = S.is_stroller_friendly,
          cash_cost_adult = S.cash_cost_adult, cash_cost_child = S.cash_cost_child,
          booking_affiliate_url = S.booking_affiliate_url, needs_advance_booking = S.needs_advance_booking,
          included_in_cost = S.included_in_cost, nearby_dining_ids = S.nearby_dining_ids,
          seo_meta_title = S.seo_meta_title, seo_meta_description = S.seo_meta_description,
          latitude = S.latitude, longitude = S.longitude, street_address = S.street_address,
          post_title = S.post_title, content_review = S.content_review, insider_tips = S.insider_tips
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
    log(f"  Merged {len(act_rows)} rows into `activities`.")

    # MERGE flight_routes
    rt_selects = []
    for rt in CURATED_NYC_ROUTES:
        rt_selects.append(f"""
        SELECT
          {sql_lit(rt['route_id'])} AS route_id,
          {sql_lit(rt['airline_sync_id'])} AS airline_sync_id,
          {sql_lit(rt['orig'])} AS origin_airport_code,
          {sql_lit(rt['orig_city'])} AS origin_city_name,
          {sql_lit(rt['dest'])} AS destination_airport_code,
          {sql_lit(rt['dest_city'])} AS destination_city_name,
          {sql_lit(rt['direct'])} AS is_direct_flight,
          CAST({sql_lit(rt['hrs'])} AS FLOAT64) AS flight_duration_hours,
          {sql_lit(rt['season'])} AS seasonality,
          {sql_lit(rt['pts'])} AS best_points_to_use,
          {sql_lit(rt['notes'])} AS award_sweet_spot_notes
        """)
    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.flight_routes` T
        USING ({' UNION ALL '.join(rt_selects)}) S
        ON T.route_id = S.route_id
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
    log(f"  Merged {len(CURATED_NYC_ROUTES)} inbound NYC routes into `flight_routes`.")

    # Link active credit_cards to `new-york-usa`
    bq.query(f"""
        UPDATE `{PROJECT_ID}.{DATASET_ID}.credit_cards`
        SET associated_destination_slugs = ARRAY(
          SELECT DISTINCT slug
          FROM UNNEST(ARRAY_CONCAT(IFNULL(associated_destination_slugs, ARRAY<STRING>[]), ARRAY<STRING>[{sql_lit(LOC_SLUG)}])) AS slug
          WHERE slug IS NOT NULL AND slug != ''
          ORDER BY slug
        )
        WHERE is_active = TRUE
    """).result()
    log("  Appended 'new-york-usa' to active `credit_cards.associated_destination_slugs`.")

    log("NEW YORK CITY FLAGSHIP CATALOG POPULATED IN BIGQUERY!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
