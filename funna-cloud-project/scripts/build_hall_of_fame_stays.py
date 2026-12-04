"""Build out 25 iconic TPG & Upgraded Points sweet-spot Stay pages missing across our 23 destinations.

Ensures every hall-of-fame redemption referenced in our 'Best Partners to Use — Top 10 Redemptions'
sections (and every destination on fun-na.com, including Bora Bora -> 11 stays) has a complete,
grounded Stay page in `fun-na.travel_data.accommodations`.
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
from typing import Any, Dict, List

from google import genai
from google.cloud import bigquery
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"

LOYALTY_PARTNERS_MAP = {
    "world-of-hyatt": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "marriott-bonvoy": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    "hilton-honors": ["Amex Membership Rewards", "Bilt Rewards"],
    "ihg-one-rewards": ["Chase Ultimate Rewards", "Bilt Rewards"],
    "accor-live-limitless": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    "choice-privileges": ["Citi ThankYou", "Capital One Miles", "Amex Membership Rewards"],
    "wyndham-rewards": ["Capital One Miles", "Citi ThankYou"],
    "independent-luxury": ["Citi ThankYou", "Amex Membership Rewards", "Chase Ultimate Rewards"],
}

HALL_OF_FAME_STAYS = [
    # Kyoto (3)
    {"slug": "park_hyatt_kyoto", "loc": "kyoto-japan", "name": "Park Hyatt Kyoto", "loyalty": "world-of-hyatt", "tier": "Category 8", "pts_low": 35000, "pts_high": 45000, "cash_low": 1650, "cash_high": 2800, "fee": 0, "waives": True, "addr": "360 Kodaiji Masuyacho, Higashiyama Ward, Kyoto 605-0826, Japan", "city": "Kyoto", "cc": "JP", "lat": 34.9977, "lng": 135.7810, "nbhd": "Higashiyama / Ninenzaka"},
    {"slug": "hotel_the_mitsui_kyoto", "loc": "kyoto-japan", "name": "HOTEL THE MITSUI KYOTO, a Luxury Collection Hotel & Spa", "loyalty": "marriott-bonvoy", "tier": "Luxury Collection", "pts_low": 84000, "pts_high": 112000, "cash_low": 980, "cash_high": 1850, "fee": 0, "waives": False, "addr": "284 Nijoaburanokojicho, Nakagyo Ward, Kyoto 604-0051, Japan", "city": "Kyoto", "cc": "JP", "lat": 35.0138, "lng": 135.7525, "nbhd": "Nijo Castle / Nakagyo"},
    {"slug": "sowaka_kyoto_slh", "loc": "kyoto-japan", "name": "Sowaka Kyoto", "loyalty": "hilton-honors", "tier": "SLH Luxury Ryokan", "pts_low": 105000, "pts_high": 130000, "cash_low": 950, "cash_high": 1750, "fee": 0, "waives": True, "addr": "480 Kiyomizu-Yasaka Koshin-do, Higashiyama Ward, Kyoto 605-0821, Japan", "city": "Kyoto", "cc": "JP", "lat": 35.0005, "lng": 135.7795, "nbhd": "Gion / Higashiyama"},
    # Tokyo (2)
    {"slug": "andaz_tokyo_toranomon_hills", "loc": "tokyo-japan", "name": "Andaz Tokyo Toranomon Hills", "loyalty": "world-of-hyatt", "tier": "Category 8", "pts_low": 35000, "pts_high": 45000, "cash_low": 920, "cash_high": 1600, "fee": 0, "waives": True, "addr": "1-23-4 Toranomon, Minato City, Tokyo 105-0001, Japan", "city": "Tokyo", "cc": "JP", "lat": 35.6669, "lng": 139.7495, "nbhd": "Toranomon Hills / Minato"},
    {"slug": "the_tokyo_edition_toranomon", "loc": "tokyo-japan", "name": "The Tokyo EDITION, Toranomon", "loyalty": "marriott-bonvoy", "tier": "Boutique Skyscraper Luxury", "pts_low": 88000, "pts_high": 116000, "cash_low": 900, "cash_high": 1550, "fee": 0, "waives": False, "addr": "4-1-1 Toranomon, Minato City, Tokyo 105-0001, Japan", "city": "Tokyo", "cc": "JP", "lat": 35.6648, "lng": 139.7443, "nbhd": "Toranomon / Tokyo Tower View"},
    # Dubai (2)
    {"slug": "al_maha_desert_resort_dubai", "loc": "dubai-uae", "name": "Al Maha, a Luxury Collection Desert Resort & Spa, Dubai", "loyalty": "marriott-bonvoy", "tier": "All-Inclusive Desert Villa", "pts_low": 88000, "pts_high": 118000, "cash_low": 1450, "cash_high": 2400, "fee": 0, "waives": False, "addr": "Dubai Desert Conservation Reserve, Dubai-Al Ain Rd, Dubai, UAE", "city": "Dubai", "cc": "AE", "lat": 24.8322, "lng": 55.6606, "nbhd": "Dubai Desert Conservation Reserve"},
    {"slug": "waldorf_astoria_dubai_palm", "loc": "dubai-uae", "name": "Waldorf Astoria Dubai Palm Jumeirah", "loyalty": "hilton-honors", "tier": "Beachfront Resort", "pts_low": 80000, "pts_high": 95000, "cash_low": 490, "cash_high": 960, "fee": 0, "waives": True, "addr": "Crescent Rd, The Palm Jumeirah, Dubai, UAE", "city": "Dubai", "cc": "AE", "lat": 25.1344, "lng": 55.1509, "nbhd": "Palm Jumeirah East Crescent"},
    # Maldives (2)
    {"slug": "ritz_carlton_maldives_fari", "loc": "maldives", "name": "The Ritz-Carlton Maldives, Fari Islands", "loyalty": "marriott-bonvoy", "tier": "Ultra-Luxury Overwater", "pts_low": 98000, "pts_high": 128000, "cash_low": 2100, "cash_high": 3800, "fee": 0, "waives": False, "addr": "Fari Islands, North Malé Atoll 20013, Maldives", "city": "North Malé Atoll", "cc": "MV", "lat": 4.4628, "lng": 73.6062, "nbhd": "Fari Islands / North Malé Atoll"},
    {"slug": "milaidhoo_maldives_slh", "loc": "maldives", "name": "Milaidhoo Maldives", "loyalty": "hilton-honors", "tier": "SLH Overwater Pool Villa", "pts_low": 130000, "pts_high": 150000, "cash_low": 2000, "cash_high": 3500, "fee": 0, "waives": True, "addr": "Milaidhoo Island, Baa Atoll 20002, Maldives", "city": "Baa Atoll", "cc": "MV", "lat": 5.2669, "lng": 73.1286, "nbhd": "Baa Atoll UNESCO Biosphere"},
    # Bora Bora (2 — brings Bora Bora from 9 -> 11 stays!)
    {"slug": "intercontinental_bora_bora_thalasso", "loc": "bora-bora", "name": "InterContinental Bora Bora Resort & Thalasso Spa", "loyalty": "ihg-one-rewards", "tier": "IHG Overwater Icon", "pts_low": 120000, "pts_high": 150000, "cash_low": 1450, "cash_high": 2400, "fee": 0, "waives": False, "addr": "Motu Piti Aau, Bora Bora 98730, French Polynesia", "city": "Bora Bora", "cc": "PF", "lat": -16.4981, "lng": -151.7031, "nbhd": "Motu Piti Aau / Mount Otemanu View"},
    {"slug": "le_bora_bora_pearl_resorts", "loc": "bora-bora", "name": "Le Bora Bora by Pearl Resorts", "loyalty": "independent-luxury", "tier": "Relais & Châteaux / FHR", "pts_low": 65000, "pts_high": 95000, "cash_low": 1150, "cash_high": 1850, "fee": 0, "waives": False, "addr": "Motu Tevairoa, Bora Bora 98730, French Polynesia", "city": "Bora Bora", "cc": "PF", "lat": -16.4735, "lng": -151.7712, "nbhd": "Motu Tevairoa"},
    # Cancun / Isla Mujeres (1)
    {"slug": "impression_isla_mujeres_secrets", "loc": "cancun-mexico", "name": "Impression Isla Mujeres by Secrets", "loyalty": "world-of-hyatt", "tier": "Category H All-Inclusive", "pts_low": 42000, "pts_high": 58000, "cash_low": 1250, "cash_high": 2100, "fee": 0, "waives": True, "addr": "Carretera Garrafón Km 5.5, Isla Mujeres, Q.R. 77400, Mexico", "city": "Isla Mujeres", "cc": "MX", "lat": 21.2036, "lng": -86.7186, "nbhd": "Isla Mujeres Southern Cliffs"},
    # London (3)
    {"slug": "conrad_london_st_james", "loc": "london-uk", "name": "Conrad London St. James", "loyalty": "hilton-honors", "tier": "Westminster Luxury", "pts_low": 80000, "pts_high": 90000, "cash_low": 470, "cash_high": 820, "fee": 0, "waives": True, "addr": "22-28 Broadway, Westminster, London SW1H 0BH, United Kingdom", "city": "London", "cc": "GB", "lat": 51.4995, "lng": -0.1333, "nbhd": "Westminster / St. James's Park"},
    {"slug": "great_scotland_yard_hotel_london", "loc": "london-uk", "name": "Great Scotland Yard Hotel, The Unbound Collection by Hyatt", "loyalty": "world-of-hyatt", "tier": "Category 6", "pts_low": 21000, "pts_high": 29000, "cash_low": 460, "cash_high": 790, "fee": 0, "waives": True, "addr": "3-5 Great Scotland Yard, London SW1A 2HN, United Kingdom", "city": "London", "cc": "GB", "lat": 51.5065, "lng": -0.1257, "nbhd": "Whitehall / Westminster"},
    {"slug": "park_hyatt_london_river_thames", "loc": "london-uk", "name": "Park Hyatt London River Thames", "loyalty": "world-of-hyatt", "tier": "Category 7", "pts_low": 25000, "pts_high": 35000, "cash_low": 560, "cash_high": 940, "fee": 0, "waives": True, "addr": "7 Nine Elms Ln, Nine Elms, London SW8 5PH, United Kingdom", "city": "London", "cc": "GB", "lat": 51.4836, "lng": -0.1277, "nbhd": "Nine Elms / River Thames"},
    # Paris (2)
    {"slug": "kimpton_st_honore_paris", "loc": "paris-france", "name": "Kimpton St Honoré Paris", "loyalty": "ihg-one-rewards", "tier": "IHG Flagship Luxury", "pts_low": 70000, "pts_high": 98000, "cash_low": 650, "cash_high": 1150, "fee": 0, "waives": False, "addr": "27-29 Bd des Capucines, 75002 Paris, France", "city": "Paris", "cc": "FR", "lat": 48.8703, "lng": 2.3304, "nbhd": "Opéra / Place Vendôme"},
    {"slug": "maison_astor_paris_curio", "loc": "paris-france", "name": "Maison Astor Paris, Curio Collection by Hilton", "loyalty": "hilton-honors", "tier": "8th Arrondissement Boutique", "pts_low": 80000, "pts_high": 90000, "cash_low": 460, "cash_high": 790, "fee": 0, "waives": True, "addr": "11 Rue d'Astorg, 75008 Paris, France", "city": "Paris", "cc": "FR", "lat": 48.8726, "lng": 2.3197, "nbhd": "Madeleine / Faubourg Saint-Honoré"},
    # Barcelona (1)
    {"slug": "kimpton_vividora_barcelona", "loc": "barcelona-spain", "name": "Kimpton Vividora Hotel", "loyalty": "ihg-one-rewards", "tier": "IHG 4th Night Sweet Spot", "pts_low": 46000, "pts_high": 70000, "cash_low": 340, "cash_high": 620, "fee": 0, "waives": False, "addr": "Carrer del Duc, 15, Ciutat Vella, 08002 Barcelona, Spain", "city": "Barcelona", "cc": "ES", "lat": 41.3842, "lng": 2.1731, "nbhd": "Gothic Quarter"},
    # Bangkok (2)
    {"slug": "park_hyatt_bangkok", "loc": "bangkok-thailand", "name": "Park Hyatt Bangkok", "loyalty": "world-of-hyatt", "tier": "Category 5", "pts_low": 17000, "pts_high": 23000, "cash_low": 380, "cash_high": 640, "fee": 0, "waives": True, "addr": "Central Embassy, 88 Wireless Rd, Lumpini, Pathum Wan, Bangkok 10330, Thailand", "city": "Bangkok", "cc": "TH", "lat": 13.7438, "lng": 100.5469, "nbhd": "Ploenchit / Wireless Road"},
    {"slug": "waldorf_astoria_bangkok", "loc": "bangkok-thailand", "name": "Waldorf Astoria Bangkok", "loyalty": "hilton-honors", "tier": "Hilton Flagship Luxury", "pts_low": 75000, "pts_high": 85000, "cash_low": 390, "cash_high": 650, "fee": 0, "waives": True, "addr": "151 Ratchadamri Rd, Lumpini, Pathum Wan, Bangkok 10330, Thailand", "city": "Bangkok", "cc": "TH", "lat": 13.7423, "lng": 100.5403, "nbhd": "Ratchadamri"},
    # Seoul (1)
    {"slug": "andaz_seoul_gangnam", "loc": "seoul-south-korea", "name": "Andaz Seoul Gangnam", "loyalty": "world-of-hyatt", "tier": "Category 5", "pts_low": 17000, "pts_high": 23000, "cash_low": 340, "cash_high": 580, "fee": 0, "waives": True, "addr": "854 Nonhyeon-ro, Gangnam District, Seoul, South Korea", "city": "Seoul", "cc": "KR", "lat": 37.5254, "lng": 127.0286, "nbhd": "Apgujeong / Gangnam"},
    # Los Angeles (1)
    {"slug": "waldorf_astoria_beverly_hills", "loc": "los-angeles-usa", "name": "Waldorf Astoria Beverly Hills", "loyalty": "hilton-honors", "tier": "Hilton Ultra-Luxury", "pts_low": 110000, "pts_high": 120000, "cash_low": 980, "cash_high": 1650, "fee": 55, "waives": True, "addr": "9850 Wilshire Blvd, Beverly Hills, CA 90210", "city": "Beverly Hills", "cc": "US", "lat": 34.0663, "lng": -118.4126, "nbhd": "Beverly Hills"},
    # Chicago (1)
    {"slug": "thompson_chicago", "loc": "chicago-usa", "name": "Thompson Chicago", "loyalty": "world-of-hyatt", "tier": "Category 4 Cert Gem", "pts_low": 12000, "pts_high": 18000, "cash_low": 280, "cash_high": 520, "fee": 30, "waives": True, "addr": "21 E Bellevue Pl, Chicago, IL 60611", "city": "Chicago", "cc": "US", "lat": 41.9019, "lng": -87.6274, "nbhd": "Gold Coast"},
    # Washington DC (2)
    {"slug": "park_hyatt_washington_dc", "loc": "washington-dc", "name": "Park Hyatt Washington D.C.", "loyalty": "world-of-hyatt", "tier": "Category 6", "pts_low": 21000, "pts_high": 29000, "cash_low": 460, "cash_high": 820, "fee": 0, "waives": True, "addr": "1201 24th St NW, Washington, DC 20037", "city": "Washington", "cc": "US", "lat": 38.9056, "lng": -77.0514, "nbhd": "West End / Georgetown Edge"},
    {"slug": "intercontinental_willard_dc", "loc": "washington-dc", "name": "InterContinental The Willard Washington D.C.", "loyalty": "ihg-one-rewards", "tier": "Historic Presidential Icon", "pts_low": 55000, "pts_high": 82000, "cash_low": 440, "cash_high": 780, "fee": 35, "waives": False, "addr": "1401 Pennsylvania Ave NW, Washington, DC 20004", "city": "Washington", "cc": "US", "lat": 38.8967, "lng": -77.0322, "nbhd": "Penn Quarter / White House"},
]


class FAQItem(BaseModel):
    q: str
    a: str


class StayEdItem(BaseModel):
    slug: str
    post_title: str = Field(description="MUST start with the exact hotel name followed by ': ' and a short editorial hook")
    max_room_occupancy: int
    kids_club_available: bool
    distance_from_airport_mins: int
    has_club_lounge: bool
    has_connecting_rooms: bool
    has_dedicated_spa: bool
    has_zero_entry_pool: bool
    amenity_highlights: List[str]
    elite_status_perks: str
    on_property_dining: str
    content_intro_vibe: str
    content_pros_cons: str
    content_room_recommendation: str
    seo_meta_title: str
    seo_meta_description: str
    faqs: List[FAQItem]


class StayEdBatch(BaseModel):
    items: List[StayEdItem]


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


def main() -> int:
    bq = get_bq()
    client = genai.Client(api_key=get_env_key("GEMINI_API_KEY"))
    models = pick_models(client)
    log(f"Using Gemini models: {models}")

    # Load destination metadata (region, country, destination_name)
    dest_meta = {
        r["location_slug"]: dict(r)
        for r in bq.query("SELECT location_slug, region, country, destination_name FROM `fun-na.travel_data.destinations`").result()
    }

    # Load existing dining & activities for Haversine nearby pairings
    din_by_loc: Dict[str, List[dict]] = {}
    for r in bq.query("SELECT bq_sync_id, location_slug, latitude, longitude FROM `fun-na.travel_data.dining` WHERE latitude IS NOT NULL AND longitude IS NOT NULL").result():
        din_by_loc.setdefault(r["location_slug"], []).append(dict(r))

    act_by_loc: Dict[str, List[dict]] = {}
    for r in bq.query("SELECT bq_sync_id, location_slug, latitude, longitude FROM `fun-na.travel_data.activities` WHERE latitude IS NOT NULL AND longitude IS NOT NULL").result():
        act_by_loc.setdefault(r["location_slug"], []).append(dict(r))

    # Pull TPG & Upgraded Points context mentioning these hotels
    pts_ctx_rows = list(bq.query("""
        SELECT UPPER(source) AS src, title, SUBSTR(content_text, 1, 1600) AS txt
        FROM `fun-na.travel_data.v_clean_points_content`
        WHERE REGEXP_CONTAINS(LOWER(title), r'park hyatt kyoto|al maha|andaz tokyo|ritz-carlton maldives|milaidhoo|impression isla mujeres|conrad london|great scotland yard|waldorf astoria beverly hills|park hyatt washington|kimpton vividora|thompson chicago|best-ways-to-redeem-(hyatt|hilton)|best-marriott-luxury')
        ORDER BY content_timestamp DESC
        LIMIT 14
    """).result())
    pts_ctx = "\n\n".join(f"[{r['src']} — {r['title']}]\n{r['txt']}" for r in pts_ctx_rows)

    ed_map: Dict[str, StayEdItem] = {}
    for start in range(0, len(HALL_OF_FAME_STAYS), 9):
        chunk = HALL_OF_FAME_STAYS[start:start + 9]
        lines = [
            f"- slug='{h['slug']}' | exact_name={json.dumps(h['name'])} | destination='{h['loc']}' | loyalty='{h['loyalty']}' "
            f"| tier='{h['tier']}' | points={h['pts_low']}-{h['pts_high']}/nt | cash=${h['cash_low']}-${h['cash_high']}/nt "
            f"| resort_fee=${h['fee']} | waives={h['waives']} | nbhd='{h['nbhd']}'"
            for h in chunk
        ]
        prompt = f"""You are the senior hotel & loyalty editor at fun-na.com, writing 100% in Fun-na's own independent editorial voice (NEVER mention TPG, The Points Guy, Upgraded Points, or any third-party blog/publication).
Write grounded, original editorial profiles for each of these {len(chunk)} hall-of-fame points redemptions.
STRICT RULES:
- `post_title` MUST begin with `exact_name` verbatim followed by `: ` and a 4-8 word hook (e.g. 'Park Hyatt Kyoto: Higashiyama Hillside Sanctuary on Hyatt Points').
- Highlight real property hallmarks (e.g. Al Maha's full-board gourmet meals + 2 daily desert safari excursions + private pool Bedouin suite included on Marriott points; Park Hyatt Kyoto's Ninenzaka hillside views of Yasaka Pagoda; Impression Isla Mujeres private catamaran arrival & gourmet all-inclusive; Park Hyatt Washington D.C. Globalist breakfast at Michelin-starred Blue Duck Tavern; HOTEL THE MITSUI KYOTO natural thermal spring onsen; Thompson Chicago Category 1-4 certificate value; Milaidhoo & Sowaka SLH Hilton Honors 5th Night Free & Free Night Certificate value).
- Keep `elite_status_perks` 100% accurate for each hotel's exact `loyalty` program (note Ritz-Carlton excludes complimentary Marriott Platinum breakfast; Hilton SLH grants free continental/full breakfast for Gold/Diamond + 5th Night Free!).

HOTELS:
{chr(10).join(lines)}

TPG & UPGRADED POINTS CONTEXT:
{pts_ctx[:14000]}
"""
        for m in models:
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                        response_schema=StayEdBatch,
                    ),
                )
                parsed = StayEdBatch.model_validate_json(resp.text)
                for it in parsed.items:
                    ed_map[it.slug] = it
                break
            except Exception as e:
                time.sleep(3)
        log(f"  Synthesized {len(ed_map)}/{len(HALL_OF_FAME_STAYS)} hall-of-fame stays...")

    selects = []
    for h in HALL_OF_FAME_STAYS:
        ed = ed_map[h["slug"]]
        dm = dest_meta[h["loc"]]
        pt = ed.post_title.strip()
        if not pt.lower().startswith(h["name"].lower()):
            hook = pt.split(":", 1)[-1].strip() if ":" in pt else "Points Sweet Spot & Review"
            pt = f"{h['name']}: {hook}"

        loc_din = din_by_loc.get(h["loc"], [])
        loc_act = act_by_loc.get(h["loc"], [])
        near_din = [
            d["bq_sync_id"]
            for d in sorted(loc_din, key=lambda x: haversine_km(h["lat"], h["lng"], float(x["latitude"]), float(x["longitude"])))[:3]
        ]
        near_act = [
            a["bq_sync_id"]
            for a in sorted(loc_act, key=lambda x: haversine_km(h["lat"], h["lng"], float(x["latitude"]), float(x["longitude"])))[:3]
        ]
        faq_str = json.dumps([{"q": f.q, "a": f.a} for f in ed.faqs[:3]], ensure_ascii=False)

        selects.append(f"""
        SELECT
          {sql_lit('acc_' + h['slug'])} AS bq_sync_id,
          {sql_lit(h['loc'])} AS location_slug,
          {sql_lit(dm['region'])} AS region,
          {sql_lit(dm['country'])} AS country,
          {sql_lit(dm['destination_name'])} AS destination_name,
          {sql_lit(h['loyalty'])} AS loyalty_program_slug,
          {sql_lit(near_din)} AS nearby_dining_ids,
          {sql_lit(near_act)} AS related_activity_ids,
          ARRAY<STRING>[] AS packing_list_product_ids,
          CAST({h['pts_low']} AS INT64) AS points_cost_low,
          CAST({h['pts_high']} AS INT64) AS points_cost_high,
          CAST({h['cash_low']} AS INT64) AS cash_rate_low,
          CAST({h['cash_high']} AS INT64) AS cash_rate_high,
          {sql_lit(h['tier'])} AS category_tier,
          {sql_lit(LOYALTY_PARTNERS_MAP[h['loyalty']])} AS transfer_partners,
          CAST({max(2, min(6, ed.max_room_occupancy))} AS INT64) AS max_room_occupancy,
          {sql_lit(ed.elite_status_perks)} AS elite_status_perks,
          {sql_lit(bool(ed.kids_club_available))} AS kids_club_available,
          CAST({max(15, min(90, ed.distance_from_airport_mins))} AS INT64) AS distance_from_airport_mins,
          CAST({h['fee']} AS INT64) AS resort_fee_cash,
          {sql_lit(h['waives'])} AS waives_resort_fees_on_award,
          ARRAY<STRING>[] AS gallery_image_urls,
          {sql_lit(ed.on_property_dining)} AS on_property_dining,
          {sql_lit(bool(ed.has_club_lounge))} AS has_club_lounge,
          {sql_lit(bool(ed.has_connecting_rooms))} AS has_connecting_rooms,
          {sql_lit(bool(ed.has_dedicated_spa))} AS has_dedicated_spa,
          {sql_lit(bool(ed.has_zero_entry_pool))} AS has_zero_entry_pool,
          {sql_lit(ed.amenity_highlights[:5])} AS amenity_highlights,
          {sql_lit(ed.seo_meta_title[:65])} AS seo_meta_title,
          {sql_lit(ed.seo_meta_description[:155])} AS seo_meta_description,
          {sql_lit(faq_str)} AS faq_json,
          CAST({sql_lit(h['lat'])} AS FLOAT64) AS latitude,
          CAST({sql_lit(h['lng'])} AS FLOAT64) AS longitude,
          {sql_lit(h['addr'])} AS street_address,
          {sql_lit(h['city'])} AS city,
          {sql_lit(h['cc'])} AS country_code,
          {sql_lit(h['nbhd'])} AS neighborhood_vibe,
          {sql_lit(pt)} AS post_title,
          {sql_lit(ed.content_intro_vibe)} AS content_intro_vibe,
          {sql_lit(ed.content_pros_cons)} AS content_pros_cons,
          {sql_lit(ed.content_room_recommendation)} AS content_room_recommendation
        """)

    bq.query(f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
        USING ({' UNION ALL '.join(selects)}) S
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
    log(f"Successfully merged {len(HALL_OF_FAME_STAYS)} Hall-of-Fame sweet-spot Stay pages into BigQuery!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
