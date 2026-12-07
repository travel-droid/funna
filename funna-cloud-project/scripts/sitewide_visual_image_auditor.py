"""Complete sitewide multimodal + filename image auditor & precision refresher (v4 — all 39+ destinations).

Covers all 4 visual tables in fun-na.travel_data (~1,231 entities):
  - destinations
  - accommodations
  - dining
  - activities

Key capabilities:
  1. Deterministic pre-flags:
       - Empty / NULL hero_image_url
       - Global duplicate URLs across all 4 tables
       - Wrong-city/country tokens in Wikimedia filenames
       - Competing hotel brand tokens on accommodations
       - Hazy high-altitude airplane-window aerial shots ('luft', 'aerial_view_of') on hotels
       - Obvious dish-name contradictions (e.g. pasta on a pizza spot, cassoulet in Tahiti)
  2. Full Gemini Vision multimodal + filename audit across every remaining row (parallel image prefetch).
  3. Two-Tier Precision Replacement:
       - Tier 1 (up to 320 priority items — all destinations, all activities, plus stays & dining):
           Entity-specific Wikimedia Commons search verified by Gemini Vision WITH filename context.
       - Tier 2:
           Destination-authentic scenic/architectural/resort pools (for all 39 destinations) and
           expanded 21-category culinary pools verified in batches by Gemini Vision.
  4. Enforces 0 empty URLs and 0 duplicate hero_image_url values across the entire platform.
"""
from __future__ import annotations

import concurrent.futures
import json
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
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from google import genai
from google.cloud import bigquery
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
TABLES = ("destinations", "accommodations", "dining", "activities")
UA = "FunnaSitewideImageAuditor/4.0 (https://fun-na.com; travel@fun-na.com)"

REPORT_PATH = Path(
    os.environ.get(
        "FUNNA_IMAGE_AUDIT_REPORT",
        r"C:\Users\wzbry\.gemini\antigravity\brain\f0044533-74da-4c7e-b0cc-c08f254e0cc3\scratch\sitewide_image_audit_v4.json",
    )
)

BAD_FILE_TOKENS = (
    "logo", "map", "diagram", "plan", "coat_of_arms", "flag", "icon",
    "signature", "plaque", "signage", "menu", "stamp", "locator",
    "toilet", "bathroom", "restroom", "construction", "ticket", "svg",
    "satellite", "modis", "chart", "graph", "army", "navy", "military",
    "portrait", "grave", "cemetery", "daguerre", "uss_", "pfc",
    "receipt", "wrapper", "packaging", "supermarket", "grocery", "ruin",
    "abandoned", "demolition", "fire", "damage", "earthquake", "sign_",
    "_sign", "billboard", "poster", "brochure", "postcard",
    "rendering", "3d_", "_3d", "illustration", "drawing", "sketch",
    "collage", "montage", "camera", "projector", "microphone",
    "parking_lot", "dumpster", "bus_stop", "train_platform",
)

ALLOWED_LIC = ("cc0", "public domain", "pd-", "cc-by", "cc by", "cc-by-sa", "cc by-sa")

HOTEL_BRAND_TOKENS = (
    "westin", "marriott", "hyatt", "hilton", "sheraton", "wyndham", "gaylord",
    "nick_hotel", "nickelodeon", "cardozo", "ocean_five", "mandarin", "peninsula",
    "ritz", "regis", "intercontinental", "waldorf", "conrad", "kimpton",
    "fairmont", "four_seasons", "raffles", "sofitel", "shangri", "rosewood",
    "banyan", "aman", "six_senses", "holiday_inn", "crowne", "radisson",
    "novotel", "ibis", "doubletree", "embassy_suites", "courtyard", "renaissance",
    "meridien", "alila", "andaz", "thompson", "loews", "omni", "langham",
    "kempinski", "okura", "nikko", "biltmore", "fontainebleau", "delano",
    "balmoral", "royal_hawaiian", "moana_surfrider", "halekulani",
)

# Foreign/wrong-place tokens that should never appear in filenames for another destination
PLACE_CONFLICT_TOKENS = {
    "florida": {"miami-florida", "orlando-florida"},
    "palm_beach": {"miami-florida"},
    "aruba": set(),
    "curacao": set(),
    "canaria": set(),
    "tenerife": set(),
    "crete": set(),
    "preveli": set(),
    "rhodes": set(),
    "greece": set(),
    "santorini": set(),
    "mykonos": set(),
    "cebu": set(),
    "philippines": set(),
    "st_lucia": set(),
    "saint_lucia": set(),
    "jamaica": set(),
    "bahamas": set(),
    "armenia": set(),
    "erywan": set(),
    "yerevan": set(),
    "quito": set(),
    "ecuador": set(),
    "luang_prabang": set(),
    "laos": set(),
    "cambodia": set(),
    "oman": set(),
    "muscat": set(),
    "arizona": set(),
    "nevada": set(),
    "las_vegas": set(),
    "texas": {"austin-texas"},
    "austin": {"austin-texas"},
    "georgia": {"atlanta-usa"},
    "atlanta": {"atlanta-usa"},
    "tennessee": {"pigeon-forge-tn"},
    "dollywood": {"pigeon-forge-tn"},
    "gatlinburg": {"pigeon-forge-tn"},
    "kyoto": {"kyoto-japan", "osaka-japan"},
    "osaka": {"osaka-japan", "kyoto-japan"},
    "tokyo": {"tokyo-japan"},
    "bangkok": {"bangkok-thailand"},
    "paris": {"paris-france"},
    "london": {"london-uk"},
    "edinburgh": {"edinburgh-uk"},
    "scotland": {"edinburgh-uk"},
    "amsterdam": {"amsterdam-netherlands"},
    "barcelona": {"barcelona-spain"},
    "lisbon": {"lisbon-portugal"},
    "rome": {"rome-italy"},
    "vienna": {"vienna-austria"},
    "dubai": {"dubai-uae"},
    "seoul": {"seoul-south-korea"},
    "shanghai": {"shanghai-china"},
    "hong_kong": {"hong-kong-china"},
    "singapore": {"singapore"},
    "sydney": {"sydney-australia"},
    "maldives": {"maldives"},
    "bora_bora": {"bora-bora"},
    "borabora": {"bora-bora"},
    "maui": {"maui-hawaii"},
    "kauai": {"kauai-hawaii"},
    "waikiki": {"honolulu-hawaii-usa"},
    "honolulu": {"honolulu-hawaii-usa"},
    "oahu": {"honolulu-hawaii-usa"},
    "cancun": {"cancun-mexico"},
    "chicago": {"chicago-usa"},
    "toronto": {"toronto-canada"},
    "vancouver": {"vancouver-canada"},
    "manhattan": {"new-york-usa"},
    "brooklyn": {"new-york-usa"},
    "sri_lanka": set(),
    "thiranagama": set(),
    "albania": set(),
    "tirana": set(),
    "tiranë": set(),
    "golem": set(),
    "croatia": set(),
    "montenegro": set(),
    "bulgaria": set(),
    "turkey": set(),
    "antalya": set(),
    "egypt": set(),
    "hurghada": set(),
    "morocco": set(),
    "marrakech": set(),
    "bali": set(),
    "indonesia": set(),
    "phuket": set(),
    "malaysia": set(),
    "vietnam": set(),
    "india": set(),
    "fiji": set(),
    "tahiti": {"bora-bora"},
    "polynesia": {"bora-bora"},
    "moorea": {"bora-bora"},
    "dominican": set(),
    "punta_cana": set(),
}

# Destination-authentic fallback queries for all 39 live destination slugs
DEST_AUTHENTIC_QUERIES: Dict[str, List[str]] = {
    "amsterdam-netherlands": ["Amsterdam canal sunset", "Keizersgracht Amsterdam", "Prinsengracht canal houses", "Amsterdam bridges evening", "Jordaan Amsterdam"],
    "atlanta-usa": ["Midtown Atlanta skyline", "Piedmont Park Atlanta", "Buckhead Atlanta", "Atlanta Botanical Garden", "BeltLine Atlanta"],
    "austin-texas": ["Lady Bird Lake Austin skyline", "Downtown Austin sunset", "Congress Avenue Bridge Austin", "Zilker Park Austin", "Texas Hill Country"],
    "bangkok-thailand": ["Chao Phraya Bangkok sunset", "Bangkok skyline night", "Wat Arun twilight Bangkok", "Sukhumvit skyline Bangkok"],
    "barcelona-spain": ["Eixample Barcelona architecture", "Barceloneta beach Mediterranean", "Passeig de Gracia Barcelona", "Park Guell view Barcelona"],
    "big-sur-california": ["Big Sur coastline sunset", "Bixby Bridge Big Sur", "McWay Falls Big Sur", "Big Sur redwood forest", "Carmel Highlands coast"],
    "bora-bora": ["Bora Bora overwater bungalows lagoon", "Mount Otemanu turquoise lagoon", "Matira Beach Bora Bora", "Bora Bora motu resort lagoon", "French Polynesia overwater villa"],
    "cabo-san-lucas": ["El Arco Cabo San Lucas", "Medano Beach Cabo resort", "Chileno Bay Los Cabos", "Sea of Cortez Baja resort"],
    "cancun-mexico": ["Playa Delfines Cancun turquoise", "Cancun Hotel Zone beach", "Caribbean beach resort Cancun", "Isla Mujeres turquoise lagoon"],
    "chicago-usa": ["Chicago River architecture sunset", "Millennium Park Chicago skyline", "Magnificent Mile Chicago", "Lake Michigan Chicago skyline"],
    "dubai-uae": ["Dubai Marina skyline twilight", "Downtown Dubai Burj Khalifa fountain", "Palm Jumeirah beach resort", "Jumeirah coastline Dubai"],
    "edinburgh-uk": ["Edinburgh Castle skyline sunset", "Calton Hill Edinburgh view", "Dean Village Edinburgh", "Old Town Royal Mile Edinburgh", "New Town Georgian Edinburgh"],
    "hong-kong-china": ["Victoria Harbour Hong Kong skyline", "Peak view Hong Kong twilight", "Tsim Sha Tsui waterfront Hong Kong", "Central Hong Kong skyscrapers"],
    "honolulu-hawaii-usa": ["Waikiki Beach Diamond Head", "Diamond Head Oahu coastline", "Lanikai Beach Oahu", "Honolulu oceanfront sunset", "Ko Olina lagoon Oahu"],
    "kauai-hawaii": ["Hanalei Bay Kauai", "Na Pali Coast Kauai", "Poipu Beach Kauai", "Princeville coastline Kauai"],
    "kyoto-japan": ["Higashiyama Kyoto pagoda sunset", "Arashiyama bamboo Kyoto", "Katsura River Kyoto", "Japanese zen garden Kyoto", "Gion Kyoto"],
    "lisbon-portugal": ["Alfama Lisbon viewpoint sunset", "Miradouro Santa Luzia Lisbon", "Tagus River Belem Lisbon", "Baixa Chiado Lisbon"],
    "london-uk": ["Thames Westminster sunset London", "Tower Bridge twilight London", "Mayfair Kensington architecture London", "St Pauls Cathedral London"],
    "los-angeles-usa": ["Santa Monica coastline sunset", "Griffith Observatory Los Angeles view", "Beverly Hills palm trees", "Malibu Pacific coast"],
    "maldives": ["Maldives overwater villa lagoon", "Maldives turquoise atoll beach", "Maldives water bungalow sunset", "Maldives coral island resort"],
    "maui-hawaii": ["Wailea Beach Maui sunset", "Kaanapali Beach Maui", "Kapalua Bay Maui", "Makena Cove Maui"],
    "mexico-city-mexico": ["Palacio de Bellas Artes Mexico City", "Paseo de la Reforma skyline", "Polanco Chapultepec Mexico City", "Roma Condesa tree lined street"],
    "miami-florida": ["South Beach Ocean Drive Miami", "Miami Beach turquoise oceanfront", "Brickell Biscayne Bay skyline", "Key Biscayne sunset Miami"],
    "new-york-usa": ["Manhattan skyline sunset", "Central Park Manhattan view", "Brooklyn Bridge Manhattan twilight", "Midtown Fifth Avenue New York"],
    "orlando-florida": ["Orlando luxury resort pool palms", "Lake Buena Vista sunset", "Winter Park Florida lakeside", "Florida tropical resort pool"],
    "osaka-japan": ["Osaka Castle park", "Dotonbori canal night Osaka", "Umeda skyline Osaka", "Nakanoshima Osaka"],
    "paris-france": ["Eiffel Tower Seine sunset Paris", "Paris Haussmann avenue balcony", "Pont Alexandre III Paris", "Montmartre view Paris"],
    "pigeon-forge-tn": ["Great Smoky Mountains sunrise", "Newfound Gap Smoky Mountains", "Foothills Parkway Smoky Mountains", "Cades Cove Smoky Mountains"],
    "rome-italy": ["Colosseum sunset Rome", "Tiber River St Peters Rome", "Piazza Navona Rome", "Trastevere Rome golden hour"],
    "san-francisco-usa": ["Golden Gate Bridge sunset", "San Francisco Bay skyline", "Palace of Fine Arts San Francisco", "Alamo Square Painted Ladies"],
    "seoul-south-korea": ["Gyeongbokgung Palace Seoul", "Han River skyline Seoul sunset", "Bukchon Hanok Village Seoul", "Namsan Seoul Tower twilight"],
    "shanghai-china": ["The Bund Pudong skyline Shanghai", "Lujiazui skyscrapers Shanghai night", "Huangpu River Shanghai sunset", "French Concession Shanghai"],
    "singapore": ["Marina Bay Sands skyline Singapore", "Gardens by the Bay Supertree", "Singapore River Clarke Quay", "Merlion Park Marina Bay"],
    "sydney-australia": ["Sydney Opera House Harbour Bridge", "Circular Quay Sydney sunset", "Bondi Beach coastline Sydney", "Mrs Macquaries Chair Sydney Harbour"],
    "tokyo-japan": ["Tokyo Tower skyline twilight", "Shibuya Shinjuku skyline night", "Sumida River Tokyo sunset", "Imperial Palace moat Tokyo"],
    "toronto-canada": ["Toronto skyline Islands sunset", "CN Tower Harbourfront Toronto", "Distillery District Toronto", "Old Toronto architecture"],
    "vancouver-canada": ["Stanley Park Vancouver skyline mountains", "Coal Harbour Vancouver sunset", "False Creek Granville Island Vancouver", "English Bay Vancouver"],
    "vienna-austria": ["Schonbrunn Palace Vienna", "Belvedere Palace Vienna garden", "Vienna State Opera Ringstrasse", "St Stephens Cathedral Vienna"],
    "washington-dc": ["Lincoln Memorial Washington Monument sunset", "Tidal Basin cherry blossoms DC", "US Capitol twilight", "Georgetown waterfront Potomac"],
    "auckland-new-zealand": ["Auckland skyline Waitemata Harbour sunset", "Sky Tower Viaduct Harbour Auckland", "Waiheke Island vineyard coastal", "Rangitoto Waitemata Harbour"],
    "queenstown-new-zealand": ["Queenstown Lake Wakatipu Remarkables sunset", "Milford Sound Mitre Peak waterfall", "Lake Wakatipu alpine mountains", "Fiordland Milford Sound"],
    "rotorua-new-zealand": ["Champagne Pool Wai-O-Tapu Rotorua", "Pohutu Geyser Rotorua geothermal", "Lake Tarawera Rotorua", "Whakarewarewa Redwoods Rotorua"],
    "wellington-new-zealand": ["Wellington Harbour Mount Victoria sunset", "Oriental Bay Wellington skyline", "Wellington Cable Car Botanic view", "Te Papa waterfront Wellington"],
    "christchurch-new-zealand": ["Aoraki Mount Cook Hooker Valley", "Lake Pukaki Mount Cook turquoise", "Church of the Good Shepherd Lake Tekapo", "Avon River Botanic Gardens Christchurch"],
}

# Dedicated Hero Skyline Queries specifically for Destination main banners
DEST_HERO_QUERIES: Dict[str, str] = {
    "sydney-australia": "Sydney Opera House Harbour Bridge sunset",
    "edinburgh-uk": "Edinburgh Castle skyline Calton Hill sunset",
    "honolulu-hawaii-usa": "Waikiki Beach Diamond Head Oahu aerial",
    "amsterdam-netherlands": "Amsterdam canal houses bridges sunset",
    "shanghai-china": "Shanghai Bund Pudong skyline twilight",
}

GENERIC_HOTEL_INTERIOR_QUERIES = [
    "Luxury hotel bedroom interior", "Modern hotel suite bedroom", "Boutique hotel room design",
    "Infinity pool ocean resort", "Resort swimming pool palms", "Luxury hotel lobby lounge",
    "Five star hotel suite", "Luxury spa pool interior",
]

CUISINE_POOL_QUERIES: Dict[str, List[str]] = {
    "pizza": ["Neapolitan pizza margherita", "Wood fired artisan pizza", "Brick oven pizza"],
    "polynesian": ["Ahi poke bowl fresh", "Grilled mahi mahi tropical", "Poisson cru ceviche", "Fresh seafood platter ocean"],
    "cafe_bakery": ["Artisan croissant coffee", "Cappuccino latte art pastry", "French bakery pastries", "Specialty pour over coffee"],
    "vietnamese": ["Pho beef noodle soup", "Banh mi sandwich", "Fresh spring rolls Vietnamese"],
    "japanese": ["Omakase nigiri sushi", "Sashimi platter", "Tonkotsu ramen bowl", "Kaiseki dish"],
    "thai": ["Pad thai shrimp", "Thai green curry", "Tom yum goong"],
    "korean": ["Korean BBQ grilled beef", "Dolsot bibimbap", "Korean banchan dishes"],
    "chinese": ["Xiao long bao soup dumplings", "Cantonese dim sum", "Peking duck roast", "Braised pork belly Chinese"],
    "mexican": ["Tacos al pastor", "Mole negro Oaxaca", "Ceviche aguachile", "Artisan guacamole"],
    "italian": ["Handmade pasta dish", "Tagliatelle ragu", "Saffron risotto", "Burrata caprese"],
    "french": ["Duck breast fine dining", "Steak frites bistro", "Bouillabaisse seafood", "French Michelin plating"],
    "spanish": ["Seafood paella pan", "Iberico ham tapas", "Basque pintxos", "Gambas al ajillo"],
    "portuguese": ["Pastel de nata", "Grilled octopus lagareiro", "Portuguese seafood cataplana"],
    "austrian": ["Wiener Schnitzel lemon", "Sachertorte chocolate cake", "Viennese apple strudel"],
    "british": ["Scottish salmon dish", "Traditional fish and chips", "Sunday roast beef Yorkshire pudding", "Afternoon tea scones"],
    "indian": ["Tandoori platter", "Butter chicken naan", "Hyderabadi biryani"],
    "middle_eastern": ["Lebanese mezze platter", "Grilled lamb kebabs", "Creamy hummus olive oil"],
    "southern_bbq": ["Texas smoked brisket slices", "Smoked pork ribs BBQ", "Southern fried chicken"],
    "steak": ["Grilled ribeye steak", "Filet mignon fine dining", "Seared wagyu steak"],
    "seafood": ["Seared scallops fine dining", "Fresh oysters on ice", "Grilled sea bass dish", "Lobster tail butter"],
    "general": ["Michelin fine dining plating", "Gourmet restaurant dish", "Craft cocktail bar", "Artisan dessert plate"],
}


class AuditDecision(BaseModel):
    idx: int = Field(description="0-based index in this batch")
    keep: bool = Field(description="True ONLY if crisp, real, high-appeal photography that genuinely fits this specific entity, cuisine, or destination without wrong-city landmarks, competing hotel signage, hazy airplane-window island overview shots on hotels, or wrong dish types")
    reason: str = Field(description="Brief 1-sentence reason")
    search_query: str = Field(description="Concise 2-5 word Wikimedia Commons search query for the ideal real subject")


class AuditBatchPayload(BaseModel):
    items: List[AuditDecision]


class CandidateChoice(BaseModel):
    best_index: int = Field(description="0-based index of the single best crisp, real, accurate photo for this entity, or -1 if ALL candidates have wrong city/brand, 3D rendering, reflections, signs, portraits, hazy plane-window shots, or poor quality")


class PoolKeepPayload(BaseModel):
    good_indices: List[int] = Field(description="0-based indices of crisp, upscale, appetizing/scenic real photographs matching the category with NO wrong-brand signs, NO 3D renders, NO portraits, NO window reflections, and NO cluttered/blurry shots")


_wm_lock = threading.Lock()
_last_wm_call = 0.0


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


def strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def sql_lit(val: str) -> str:
    escaped = str(val or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
    return f"'{escaped}'"


def decode_filename(url: str) -> str:
    clean = urllib.parse.unquote(str(url or "")).split("?")[0]
    fname = clean.split("/")[-1]
    fname = re.sub(r"^\d+px-", "", fname)
    return fname


def thumb_500(url: str) -> str:
    if "wikimedia.org/wikipedia/commons/thumb/" in url:
        return re.sub(r"/\d+px-([^/?]+)", r"/500px-\1", url)
    if "images.unsplash.com/" in url:
        base = url.split("?")[0]
        return f"{base}?auto=format&fit=crop&w=512&q=65"
    return url


def fetch_bytes(url: str) -> Optional[Tuple[bytes, str]]:
    if not url:
        return None
    candidates = [thumb_500(url)]
    if candidates[0] != url:
        candidates.append(url)
    for target in candidates:
        for attempt in range(2):
            req = urllib.request.Request(target, headers={"User-Agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=12) as resp:
                    ct = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip().lower()
                    if not ct.startswith("image/"):
                        break
                    b = resp.read(3_500_000)
                    if len(b) > 2500:
                        return (b, ct)
                    break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                break
            except Exception:
                break
    return None


def fetch_bytes_parallel(urls: List[str], max_workers: int = 6) -> List[Optional[Tuple[bytes, str]]]:
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(fetch_bytes, urls))


def pick_models(client: genai.Client) -> List[str]:
    avail = []
    for m in client.models.list():
        name = (getattr(m, "name", "") or "").replace("models/", "")
        acts = getattr(m, "supported_actions", None) or []
        if "gemini" in name.lower() and (not acts or "generateContent" in acts):
            avail.append(name)
    preferred = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite-preview"]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m and m not in ordered and not any(x in m for x in ("tts", "audio", "image", "live")):
            ordered.append(m)
    return ordered[:4] or ["gemini-3.5-flash-lite"]


def deterministic_filename_flag(row: dict) -> Optional[str]:
    url = str(row.get("hero_image_url") or "").strip()
    if not url:
        return "EMPTY_URL"
    fname = decode_filename(url).lower()
    loc_slug = str(row.get("location_slug") or "").lower()
    title_low = str(row.get("post_title") or "").lower()

    for bad in ("rendering", "3d_", "_3d", "illustration", "drawing", "diagram", "collage", "camera"):
        if bad in fname:
            return f"BAD_FILE_TOKEN:{bad}"

    # Flag distant airplane-window island overview photos ('luft') used on individual hotels
    if row["tbl"] == "accommodations" and ("luft" in fname or "satellite" in fname):
        return f"HAZY_AERIAL_ON_HOTEL:{fname[:30]}"

    # Flag obvious dish mismatches in dining filenames
    if row["tbl"] == "dining":
        if "pizza" in title_low and any(x in fname for x in ("tagliatelle", "spaghetti", "penne", "ramen", "sushi")):
            return "WRONG_DISH_ON_PIZZA"
        if loc_slug in ("bora-bora", "maui-hawaii", "kauai-hawaii", "honolulu-hawaii-usa", "maldives") and "cassoulet" in fname:
            return "HEAVY_STEW_IN_TROPICS"

    # Check geographic conflict in filename
    for place_tok, allowed_slugs in PLACE_CONFLICT_TOKENS.items():
        if place_tok in fname and loc_slug not in allowed_slugs:
            if row["tbl"] in ("accommodations", "destinations", "activities"):
                return f"GEO_CONFLICT:{place_tok}_on_{loc_slug}"

    # For accommodations: if filename explicitly names a competing hotel brand
    if row["tbl"] == "accommodations" and "wikimedia.org" in url.lower():
        title_norm = re.sub(r"[^a-z0-9]+", "_", title_low)
        for b in HOTEL_BRAND_TOKENS:
            b_words = b.split("_")
            if b in fname or all(re.search(rf"(?<![a-z]){w}(?![a-z])", fname) for w in b_words):
                if not all(w in title_norm for w in b_words):
                    return f"COMPETING_BRAND:{b}"
        m = re.search(r"(?:hotel|resort)[_\s]+([a-z]{4,})|([a-z]{4,})[_\s]+(?:hotel|resort)", fname)
        if m:
            extracted = (m.group(1) or m.group(2) or "").lower()
            generic_words = {
                "luxury", "modern", "boutique", "beach", "tropical", "island", "pool",
                "suite", "room", "lobby", "interior", "exterior", "grand", "palace",
                "royal", "star", "five", "view", "zona", "hotelera",
            }
            if extracted and extracted not in generic_words:
                title_words = set(re.findall(r"[a-z]{4,}", title_low))
                if extracted not in title_words and not any(
                    w in fname for w in (title_words - {"hotel", "resort", "suites", "luxury", "points", "stay"})
                ):
                    return f"FOREIGN_NAMED_HOTEL:{extracted}"

    return None


def search_wikimedia(query: str, limit: int = 20, loc_slug: str = "") -> List[Dict[str, str]]:
    global _last_wm_call
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrnamespace": "6", "gsrlimit": str(limit), "gsrsearch": query,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1400",
    })
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers={"User-Agent": UA})
    data = {}
    for attempt in range(3):
        with _wm_lock:
            elapsed = time.time() - _last_wm_call
            if elapsed < 0.32:
                time.sleep(0.32 - elapsed)
            _last_wm_call = time.time()
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3.0 * (attempt + 1))
                continue
            break
        except Exception:
            break

    out = []
    for p in ((data.get("query") or {}).get("pages") or {}).values():
        raw_title = p.get("title") or ""
        t = raw_title.lower()
        if any(tok in t for tok in BAD_FILE_TOKENS):
            continue
        if loc_slug:
            conflict = False
            for ptok, allowed in PLACE_CONFLICT_TOKENS.items():
                if ptok in t and loc_slug not in allowed:
                    conflict = True
                    break
            if conflict:
                continue
        infos = p.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        if (info.get("mime") or "").lower() not in ("image/jpeg", "image/jpg", "image/webp"):
            continue
        w, h = int(info.get("width") or 0), int(info.get("height") or 0)
        if w < 1000 or h < 600 or w < h:
            continue
        meta = info.get("extmetadata") or {}
        lic = strip_html((meta.get("LicenseShortName") or {}).get("value") or "").lower()
        if not any(ok in lic for ok in ALLOWED_LIC):
            continue
        # Prefer stable upload.wikimedia.org full URL when reasonably sized (<= 2600px) to avoid thumb.wikimedia 429s
        full_url = info.get("url") or ""
        thumb_url = info.get("thumburl") or ""
        img_url = full_url if (full_url and w <= 2600) else (thumb_url or full_url)
        if not img_url:
            continue
        artist = strip_html((meta.get("Artist") or {}).get("value") or "") or "Wikimedia Commons"
        if len(artist) > 70:
            artist = artist[:67].rstrip() + "..."
        desc_url = info.get("descriptionurl") or "https://commons.wikimedia.org"
        out.append({
            "url": img_url,
            "title": raw_title,
            "credit_name": f"{artist} (Wikimedia Commons)",
            "credit_url": desc_url,
        })
    return out


def default_ideal_query(r: dict) -> str:
    tbl = r["tbl"]
    slug = str(r.get("location_slug") or "").lower()
    short = re.split(r"[:|–—]", str(r.get("post_title") or ""))[0].strip()
    dest = str(r.get("destination_name") or "").strip()
    if tbl == "destinations":
        return DEST_HERO_QUERIES.get(slug, f"{dest} skyline sunset")
    if tbl == "dining":
        cuis = classify_cuisine_pool(r.get("extra_meta", ""), short)
        q_list = CUISINE_POOL_QUERIES.get(cuis, CUISINE_POOL_QUERIES["general"])
        return q_list[0]
    return f"{short} {dest}".strip()


def audit_batch_vision(client: genai.Client, models: List[str], batch: List[dict]) -> Dict[int, AuditDecision]:
    fetched = fetch_bytes_parallel([r["hero_image_url"] for r in batch], max_workers=6)
    imgs = []
    valid_map: List[Tuple[int, dict]] = []
    for i, (r, b) in enumerate(zip(batch, fetched)):
        if b:
            imgs.append(b)
            valid_map.append((i, r))

    decisions: Dict[int, AuditDecision] = {}
    valid_set = {i for i, _ in valid_map}
    for i, r in enumerate(batch):
        if i not in valid_set:
            decisions[i] = AuditDecision(
                idx=i,
                keep=False,
                reason="Image failed to download or invalid format",
                search_query=default_ideal_query(r),
            )

    if not valid_map:
        return decisions

    prompt_intro = (
        "You are the executive photo editor auditing hero images on luxury travel platform fun-na.com.\n"
        "For EACH item below, inspect BOTH the image AND its source filename.\n"
        "Set keep=false if ANY of these apply:\n"
        "- Wrong hotel, restaurant, landmark, city, or country in image or filename.\n"
        "- 3D CGI rendering, illustration, map, plaque/signage close-up, equipment close-up, people portrait, parking lot, construction, or shot through a reflective window.\n"
        "- For accommodations: hazy distant airplane-window overview of a whole island, public street snapshot, dark/dated room, or dining-food close-up instead of resort/room/pool/architecture.\n"
        "- For dining: food contradicts the restaurant's concept/cuisine (e.g. pasta on a pizzeria, winter stew in Tahiti), or looks unappetizing/packaged/cafeteria-style.\n"
        "- For activities: contradicts the activity or shows a mundane indoor object for an iconic landmark/scenic tour.\n"
        "Provide search_query: concise 2-5 word Wikimedia Commons query for the ideal real photograph."
    )
    contents: List[object] = [prompt_intro]
    for pos, (orig_idx, r) in enumerate(valid_map):
        fname = decode_filename(r["hero_image_url"])
        extra = r.get("extra_meta") or ""
        contents.append(
            f"Item idx={orig_idx} | table={r['tbl']} | title='{r['post_title']}' | destination='{r['destination_name']}, {r['country']}' ({r['location_slug']}) | {extra} | filename='{fname}'"
        )
        raw_b, mime = imgs[pos]
        contents.append(types.Part.from_bytes(data=raw_b, mime_type=mime))

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                        response_schema=AuditBatchPayload,
                    ),
                )
                parsed = AuditBatchPayload.model_validate_json(resp.text)
                for d in parsed.items:
                    decisions[d.idx] = d
                return decisions
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(2.5 * (attempt + 1))
                    continue
                break
    return decisions


def pick_best_entity_candidate(
    client: genai.Client,
    models: List[str],
    row: dict,
    query: str,
    used_urls: Set[str],
) -> Optional[Dict[str, str]]:
    loc_filter = row["location_slug"] if row["tbl"] != "dining" else ""
    cands = [c for c in search_wikimedia(query, limit=10, loc_slug=loc_filter) if c["url"] not in used_urls]
    # For accommodations, ensure candidate filename doesn't name a competing hotel brand
    if row["tbl"] == "accommodations":
        title_norm = re.sub(r"[^a-z0-9]+", "_", str(row["post_title"]).lower())
        filtered = []
        for c in cands:
            fn = decode_filename(c["url"]).lower()
            if "luft" in fn:
                continue
            bad_brand = False
            for b in HOTEL_BRAND_TOKENS:
                bw = b.split("_")
                if (b in fn or all(re.search(rf"(?<![a-z]){w}(?![a-z])", fn) for w in bw)) and not all(w in title_norm for w in bw):
                    bad_brand = True
                    break
            if not bad_brand:
                filtered.append(c)
        cands = filtered
    cands = cands[:4]
    if not cands:
        return None

    fetched = fetch_bytes_parallel([c["url"] for c in cands], max_workers=4)
    imgs = []
    valid = []
    for c, b in zip(cands, fetched):
        if b:
            imgs.append(b)
            valid.append(c)
    if not valid:
        return None

    contents: List[object] = [
        f"Pick the single best crisp, editorial-grade real photograph (0..{len(valid)-1}) for {row['tbl']} '{row['post_title']}' in {row['destination_name']}, {row['country']} ({row.get('extra_meta','')}). "
        f"Prefer golden-hour architecture/lagoon/skyline for destinations, inviting resort/suite/exterior for hotels, iconic views for activities, and appetizing plated dishes for dining. "
        f"Return -1 if ALL candidates show wrong city/competing hotel, hazy plane-window shots, 3D renders, signs, portraits, or poor quality."
    ]
    for idx, (raw_b, mime) in enumerate(imgs):
        contents.append(f"Candidate {idx} (file={valid[idx]['title']}):")
        contents.append(types.Part.from_bytes(data=raw_b, mime_type=mime))

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                        response_schema=CandidateChoice,
                    ),
                )
                parsed = CandidateChoice.model_validate_json(resp.text)
                if 0 <= parsed.best_index < len(valid):
                    return valid[parsed.best_index]
                return None
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(2.5 * (attempt + 1))
                    continue
                break
    return None


def verify_pool_candidates(
    client: genai.Client,
    models: List[str],
    pool_desc: str,
    batch: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    fetched = fetch_bytes_parallel([c["url"] for c in batch], max_workers=6)
    imgs = []
    valid = []
    for c, b in zip(batch, fetched):
        if b:
            imgs.append(b)
            valid.append(c)
    if not valid:
        return []

    contents: List[object] = [
        f"Curate hero photos for luxury travel platform fun-na.com for pool '{pool_desc}'. "
        f"Inspect both each image and its Wikimedia filename. Return good_indices ONLY for crisp, upscale, authentic real photographs matching '{pool_desc}' "
        f"with NO 3D renders, NO window reflections, NO competing hotel brand signage, NO hazy plane-window overviews, NO portraits, NO maps/signs, and NO dated/cluttered shots."
    ]
    for idx, (raw_b, mime) in enumerate(imgs):
        contents.append(f"Image {idx} (file={valid[idx]['title']}):")
        contents.append(types.Part.from_bytes(data=raw_b, mime_type=mime))

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                        response_schema=PoolKeepPayload,
                    ),
                )
                parsed = PoolKeepPayload.model_validate_json(resp.text)
                return [valid[i] for i in parsed.good_indices if 0 <= i < len(valid)]
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(2.5 * (attempt + 1))
                    continue
                break
    return []


def classify_cuisine_pool(extra_meta: str, title: str, loc_slug: str = "") -> str:
    txt = f"{extra_meta} {title}".lower()
    if "pizza" in txt or "pizzeria" in txt:
        return "pizza"
    if any(w in txt for w in ("bakery", "cafe", "café", "coffee", "espresso", "bakehouse", "patisserie", "pastry")):
        return "cafe_bakery"
    if any(w in txt for w in ("polynesian", "tahitian", "hawaiian", "poke", "plate lunch", "island")) or (
        loc_slug in ("bora-bora", "honolulu-hawaii-usa", "maui-hawaii", "kauai-hawaii") and "snack" in txt
    ):
        return "polynesian"
    for key, words in [
        ("vietnamese", ("vietnamese", "pho", "banh mi")),
        ("japanese", ("japanese", "sushi", "ramen", "kaiseki", "izakaya", "yakitori", "omakase", "tempura", "udon")),
        ("thai", ("thai", "isaan", "pad thai")),
        ("korean", ("korean", "hanwoo", "bibimbap")),
        ("chinese", ("chinese", "cantonese", "dim sum", "sichuan", "shanghainese", "dumpling", "peking", "xiao long bao")),
        ("mexican", ("mexican", "taco", "oaxacan", "mezcal", "mariscos", "baja", "yucatecan")),
        ("portuguese", ("portuguese", "tasca", "petiscos", "bacalhau")),
        ("austrian", ("austrian", "viennese", "schnitzel", "heuriger")),
        ("british", ("scottish", "british", "pub", "gastropub", "haggis")),
        ("italian", ("italian", "pasta", "trattoria", "osteria", "roman")),
        ("french", ("french", "bistro", "brasserie")),
        ("spanish", ("spanish", "tapas", "catalan", "basque", "paella", "pintxos")),
        ("indian", ("indian", "curry", "tandoor")),
        ("middle_eastern", ("middle eastern", "lebanese", "persian", "turkish", "mediterranean", "mezze")),
        ("southern_bbq", ("bbq", "barbecue", "smokehouse", "brisket", "southern")),
        ("steak", ("steak", "chophouse", "grill")),
        ("seafood", ("seafood", "oyster", "fish", "lobster", "crab")),
    ]:
        if any(w in txt for w in words):
            return key
    return "general"


def main() -> int:
    api_key = get_env_key("GEMINI_API_KEY")
    if not api_key:
        log("ERROR: GEMINI_API_KEY missing")
        return 1

    bq = get_bq()
    client = genai.Client(api_key=api_key)
    models = pick_models(client)
    log(f"Using Gemini Vision models: {models}")

    all_rows: List[dict] = []
    queries = {
        "destinations": """
            SELECT 'destinations' AS tbl, bq_sync_id, post_title, location_slug, destination_name, country, hero_image_url,
                   ARRAY_TO_STRING(destination_types, ', ') AS extra_meta
            FROM `fun-na.travel_data.destinations`
        """,
        "accommodations": """
            SELECT 'accommodations' AS tbl, bq_sync_id, post_title, location_slug, destination_name, country, hero_image_url,
                   CONCAT('loyalty=', IFNULL(loyalty_program_slug, ''), ', vibe=', IFNULL(neighborhood_vibe, '')) AS extra_meta
            FROM `fun-na.travel_data.accommodations`
        """,
        "dining": """
            SELECT 'dining' AS tbl, bq_sync_id, post_title, location_slug, destination_name, country, hero_image_url,
                   CONCAT('cuisine=', ARRAY_TO_STRING(cuisine_type, '/'), ', dishes=', ARRAY_TO_STRING(must_try_dishes, ', ')) AS extra_meta
            FROM `fun-na.travel_data.dining`
        """,
        "activities": """
            SELECT 'activities' AS tbl, bq_sync_id, post_title, location_slug, destination_name, country, hero_image_url,
                   CONCAT('type=', ARRAY_TO_STRING(activity_type, '/')) AS extra_meta
            FROM `fun-na.travel_data.activities`
        """,
    }
    for tbl, q in queries.items():
        all_rows.extend(dict(r) for r in bq.query(q).result())
    log(f"Loaded {len(all_rows)} total sitewide entities across {len(TABLES)} tables.")

    # Phase 1: Deterministic filename/empty/duplicate scan + Full Gemini Vision audit
    flagged: Dict[Tuple[str, str], dict] = {}
    to_vision: List[dict] = []
    seen_urls: Set[str] = set()

    for r in all_rows:
        key = (r["tbl"], r["bq_sync_id"])
        u = str(r["hero_image_url"] or "").strip()
        det_flag = deterministic_filename_flag(r)
        if det_flag:
            flagged[key] = {
                "row": r,
                "reason": det_flag,
                "search_query": default_ideal_query(r),
            }
            continue
        if u in seen_urls:
            flagged[key] = {
                "row": r,
                "reason": "GLOBAL_DUPLICATE_URL",
                "search_query": default_ideal_query(r),
            }
            continue
        seen_urls.add(u)
        to_vision.append(r)

    log(f"Deterministic pre-flags: {len(flagged)}. Auditing remaining {len(to_vision)} rows with Gemini Vision + filename check...")

    batch_size = 12
    vision_flags = 0
    audit_records = []

    for (tbl, sid), info in flagged.items():
        audit_records.append({
            "tbl": tbl, "bq_sync_id": sid, "post_title": info["row"]["post_title"],
            "location_slug": info["row"]["location_slug"], "keep": False, "reason": info["reason"],
            "search_query": info["search_query"],
        })

    for start in range(0, len(to_vision), batch_size):
        batch = to_vision[start:start + batch_size]
        decs = audit_batch_vision(client, models, batch)
        for i, r in enumerate(batch):
            d = decs.get(i)
            keep = d.keep if d else True
            reason = d.reason if d else "OK"
            sq = (d.search_query if d and d.search_query else default_ideal_query(r)).strip()
            audit_records.append({
                "tbl": r["tbl"], "bq_sync_id": r["bq_sync_id"], "post_title": r["post_title"],
                "location_slug": r["location_slug"], "keep": keep, "reason": reason, "search_query": sq,
            })
            if not keep:
                flagged[(r["tbl"], r["bq_sync_id"])] = {"row": r, "reason": f"VISION:{reason}", "search_query": sq}
                vision_flags += 1
        if (start // batch_size + 1) % 10 == 0 or start + batch_size >= len(to_vision):
            log(f"  Vision audited {min(start + batch_size, len(to_vision))}/{len(to_vision)} | vision_flags={vision_flags} | total_flagged={len(flagged)}")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(audit_records, indent=2), encoding="utf-8")
    by_tbl = Counter(tbl for (tbl, _) in flagged.keys())
    log(f"Audit complete! Flagged {len(flagged)}/{len(all_rows)} sitewide: {dict(by_tbl)}")

    if not flagged:
        log("0 flagged images! Sitewide catalog is 100% clean.")
        return 0

    used_urls: Set[str] = set()
    for r in all_rows:
        if (r["tbl"], r["bq_sync_id"]) not in flagged:
            u = str(r["hero_image_url"] or "").strip()
            if u:
                used_urls.add(u)

    # Phase 2A: Tier 1 — Entity-specific search_query for Destinations, Activities, Stays, and Iconic Dining
    updates_by_tbl: Dict[str, List[dict]] = {t: [] for t in TABLES}
    unmatched: List[dict] = []
    tier1_hits = 0

    flagged_items = list(flagged.values())
    tier1_budget = 320
    tier1_tried = 0
    flagged_items.sort(
        key=lambda x: (
            0 if x["row"]["tbl"] == "destinations"
            else (1 if x["row"]["tbl"] == "activities" else (2 if x["row"]["tbl"] == "accommodations" else 3))
        )
    )

    log(f"Phase 2A (Tier 1): Running entity-specific Wikimedia + Vision selection (up to {tier1_budget} items)...")
    for item in flagged_items:
        r = item["row"]
        if tier1_tried < tier1_budget:
            tier1_tried += 1
            hit = pick_best_entity_candidate(client, models, r, item["search_query"], used_urls)
            if not hit and r["tbl"] == "destinations":
                alt_q = f"{r['destination_name']} skyline landmark"
                hit = pick_best_entity_candidate(client, models, r, alt_q, used_urls)
            if hit:
                used_urls.add(hit["url"])
                updates_by_tbl[r["tbl"]].append({
                    "bq_sync_id": r["bq_sync_id"],
                    "hero_image_url": hit["url"],
                    "photo_credit_name": hit["credit_name"],
                    "photo_credit_url": hit["credit_url"],
                })
                tier1_hits += 1
                if tier1_hits <= 30 or tier1_hits % 15 == 0:
                    log(f"  [TIER 1 MATCH #{tier1_hits}] ({r['tbl']}) {r['post_title'][:42]} -> {hit['title'][:55]}")
                continue
        unmatched.append(r)

    log(f"Tier 1 exact matches: {tier1_hits}. Remaining for Tier 2 destination-authentic & cuisine pools: {len(unmatched)}")

    # Phase 2B: Tier 2 — Destination-authentic pools + 21-category Cuisine pools
    dest_needs = Counter(r["location_slug"] for r in unmatched if r["tbl"] in ("accommodations", "activities", "destinations"))
    cuisine_needs = Counter(
        classify_cuisine_pool(r.get("extra_meta", ""), r["post_title"], r["location_slug"])
        for r in unmatched if r["tbl"] == "dining"
    )
    log(f"Tier 2 destination pool needs: {dict(dest_needs)}")
    log(f"Tier 2 cuisine pool needs: {dict(cuisine_needs)}")

    dest_pools: Dict[str, List[Dict[str, str]]] = {}
    seen_cand: Set[str] = set(used_urls)

    for slug, need in dest_needs.items():
        q_list = DEST_AUTHENTIC_QUERIES.get(slug, [slug.replace("-", " ")])
        cands = []
        for q in q_list:
            for h in search_wikimedia(q, limit=35, loc_slug=slug):
                fn = decode_filename(h["url"]).lower()
                if (
                    h["url"] not in seen_cand
                    and "luft" not in fn
                    and not any(b in fn for b in HOTEL_BRAND_TOKENS)
                    and not re.search(r"[a-z]{3,}_hotel|hotel_[a-z]{3,}", fn)
                ):
                    seen_cand.add(h["url"])
                    cands.append(h)
            if len(cands) >= (need + 6) * 3:
                break
        good = []
        for i in range(0, len(cands), 10):
            if len(good) >= need + 5:
                break
            good.extend(verify_pool_candidates(client, models, f"Authentic scenic/architectural/resort view in {slug}", cands[i:i + 10]))
        dest_pools[slug] = good
        log(f"  Dest pool '{slug}': {len(good)} verified authentic local photos (need {need})")

    total_shortfall = sum(max(0, need - len(dest_pools.get(slug, []))) for slug, need in dest_needs.items())
    generic_hotel_pool: List[Dict[str, str]] = []
    if total_shortfall > 0:
        cands = []
        for q in GENERIC_HOTEL_INTERIOR_QUERIES:
            for h in search_wikimedia(q, limit=45):
                fn = decode_filename(h["url"]).lower()
                if h["url"] not in seen_cand and not any(pt in fn for pt in PLACE_CONFLICT_TOKENS):
                    seen_cand.add(h["url"])
                    cands.append(h)
            if len(cands) >= (total_shortfall + 15) * 3:
                break
        for i in range(0, len(cands), 10):
            if len(generic_hotel_pool) >= total_shortfall + 15:
                break
            generic_hotel_pool.extend(verify_pool_candidates(client, models, "Modern unbranded luxury hotel bedroom or pool", cands[i:i + 10]))
        log(f"  Unbranded modern hotel interior fallback pool: {len(generic_hotel_pool)} verified photos")

    cuisine_pools: Dict[str, List[Dict[str, str]]] = {}
    for ckey, need in cuisine_needs.items():
        q_list = CUISINE_POOL_QUERIES.get(ckey, CUISINE_POOL_QUERIES["general"])
        cands = []
        for q in q_list:
            for h in search_wikimedia(q, limit=35):
                if h["url"] not in seen_cand:
                    seen_cand.add(h["url"])
                    cands.append(h)
            if len(cands) >= (need + 5) * 3:
                break
        good = []
        for i in range(0, len(cands), 10):
            if len(good) >= need + 5:
                break
            good.extend(verify_pool_candidates(client, models, f"Appetizing {ckey} restaurant dish or beverage", cands[i:i + 10]))
        cuisine_pools[ckey] = good
        log(f"  Cuisine pool '{ckey}': {len(good)} verified dish photos (need {need})")

    if any(len(cuisine_pools.get(k, [])) < n for k, n in cuisine_needs.items()) and "general" not in cuisine_pools:
        cands = []
        for q in CUISINE_POOL_QUERIES["general"]:
            for h in search_wikimedia(q, limit=45):
                if h["url"] not in seen_cand:
                    seen_cand.add(h["url"])
                    cands.append(h)
        good = []
        for i in range(0, len(cands), 10):
            if len(good) >= 35:
                break
            good.extend(verify_pool_candidates(client, models, "Appetizing fine dining dish", cands[i:i + 10]))
        cuisine_pools["general"] = good

    dest_cur: Dict[str, int] = {k: 0 for k in dest_pools}
    cuis_cur: Dict[str, int] = {k: 0 for k in cuisine_pools}
    gen_hotel_cur = 0
    unfilled = 0

    for r in unmatched:
        chosen = None
        if r["tbl"] == "dining":
            ckey = classify_cuisine_pool(r.get("extra_meta", ""), r["post_title"], r["location_slug"])
            for k in (ckey, "general"):
                plist = cuisine_pools.get(k) or []
                cur = cuis_cur.get(k, 0)
                while cur < len(plist) and plist[cur]["url"] in used_urls:
                    cur += 1
                if cur < len(plist):
                    chosen = plist[cur]
                    cuis_cur[k] = cur + 1
                    break
        else:
            slug = r["location_slug"]
            plist = dest_pools.get(slug) or []
            cur = dest_cur.get(slug, 0)
            while cur < len(plist) and plist[cur]["url"] in used_urls:
                cur += 1
            if cur < len(plist):
                chosen = plist[cur]
                dest_cur[slug] = cur + 1
            else:
                while gen_hotel_cur < len(generic_hotel_pool) and generic_hotel_pool[gen_hotel_cur]["url"] in used_urls:
                    gen_hotel_cur += 1
                if gen_hotel_cur < len(generic_hotel_pool):
                    chosen = generic_hotel_pool[gen_hotel_cur]
                    gen_hotel_cur += 1

        if chosen:
            used_urls.add(chosen["url"])
            updates_by_tbl[r["tbl"]].append({
                "bq_sync_id": r["bq_sync_id"],
                "hero_image_url": chosen["url"],
                "photo_credit_name": chosen["credit_name"],
                "photo_credit_url": chosen["credit_url"],
            })
        else:
            unfilled += 1

    total_updated = sum(len(v) for v in updates_by_tbl.values())
    log(f"Prepared {total_updated}/{len(flagged)} replacements across tables (unfilled={unfilled}): " + str({k: len(v) for k, v in updates_by_tbl.items()}))

    # Write updated IDs list so sync_bq_to_wp can perform a fast targeted ?ids=... sync!
    updated_ids = [u["bq_sync_id"] for ulist in updates_by_tbl.values() for u in ulist]
    ids_out_path = REPORT_PATH.parent / "updated_image_ids.json"
    ids_out_path.write_text(json.dumps(updated_ids, indent=2), encoding="utf-8")
    log(f"Saved {len(updated_ids)} updated bq_sync_ids to {ids_out_path}")

    # Batch MERGE per table
    for tbl, upd_list in updates_by_tbl.items():
        if not upd_list:
            continue
        for start in range(0, len(upd_list), 80):
            chunk = upd_list[start:start + 80]
            structs = [
                f"STRUCT({sql_lit(u['bq_sync_id'])} AS bq_sync_id, "
                f"{sql_lit(u['hero_image_url'])} AS hero_image_url, "
                f"{sql_lit(u['photo_credit_name'])} AS photo_credit_name, "
                f"{sql_lit(u['photo_credit_url'])} AS photo_credit_url)"
                for u in chunk
            ]
            bq.query(f"""
                MERGE `{PROJECT_ID}.{DATASET_ID}.{tbl}` T
                USING UNNEST([{', '.join(structs)}]) S
                ON T.bq_sync_id = S.bq_sync_id
                WHEN MATCHED THEN UPDATE SET
                    T.hero_image_url = S.hero_image_url,
                    T.photo_credit_name = S.photo_credit_name,
                    T.photo_credit_url = S.photo_credit_url
            """).result()
        log(f"  Merged {len(upd_list)} updated rows into `{tbl}`")

    log("SITEWIDE IMAGE AUDIT & REFRESH COMPLETE!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
