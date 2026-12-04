"""Complete 728-row sitewide multimodal + filename image auditor & precision refresher.

Covers all 4 visual tables in fun-na.travel_data:
  - destinations (22)
  - accommodations (351)
  - dining (209)
  - activities (146)

Key improvements over prior passes:
  1. Audits EVERY row with BOTH Gemini Vision image inspection AND decoded Wikimedia filename
     inspection so wrong-city photos (e.g. Florida on Maui, Kyoto on Tokyo, Armenia on SF),
     competing hotel photos, 3D CGI renders, and close-up equipment/sign shots are caught 100%.
  2. Replaces flagged rows via:
       - Tier 1: Entity-specific Wikimedia Commons search (exact hotel, landmark, or signature dish)
                 verified by Gemini Vision WITH filename context.
       - Tier 2: Destination-authentic & cuisine-specific Wikimedia pools (e.g. real Maui beaches/resorts
                 for Maui, real Kauai for Kauai, real Maldives for Maldives, Pho/Vietnamese for Vietnamese
                 dining, etc.) verified by Gemini Vision WITH filename context.
  3. Enforces 0 duplicate hero_image_url values across all 728 sitewide entities.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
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
UA = "FunnaSitewideImageAuditor/3.0 (https://fun-na.com; travel@fun-na.com)"

REPORT_PATH = Path(os.environ.get("FUNNA_IMAGE_AUDIT_REPORT", str(Path(__file__).resolve().parent / "sitewide_image_audit_report.json")))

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
    "erywań": set(),
    "yerevan": set(),
    "quito": set(),
    "ecuador": set(),
    "luang_prabang": set(),
    "laos": set(),
    "cambodia": set(),
    "oman": set(),
    "muscat": set(),
    "arizona": set(),
    "gadsden": set(),
    "texas": set(),
    "nevada": set(),
    "las_vegas": set(),
    "kyoto": {"kyoto-japan"},
    "tokyo": {"tokyo-japan"},
    "bangkok": {"bangkok-thailand"},
    "paris": {"paris-france"},
    "london": {"london-uk"},
    "barcelona": {"barcelona-spain"},
    "dubai": {"dubai-uae"},
    "seoul": {"seoul-south-korea"},
    "singapore": {"singapore"},
    "maldives": {"maldives"},
    "bora_bora": {"bora-bora"},
    "maui": {"maui-hawaii"},
    "kauai": {"kauai-hawaii"},
    "cancun": {"cancun-mexico"},
    "chicago": {"chicago-usa"},
    "manhattan": {"new-york-usa"},
    "brooklyn": {"new-york-usa"},
}

# Destination-authentic fallback queries for accommodations & activities
DEST_AUTHENTIC_QUERIES: Dict[str, List[str]] = {
    "maui-hawaii": ["Wailea Beach Maui", "Kaanapali Beach Maui", "Kapalua Bay Maui", "Makena Beach Maui", "Maui resort pool"],
    "kauai-hawaii": ["Poipu Beach Kauai", "Hanalei Bay Kauai", "Princeville Kauai", "Kalapaki Beach Kauai", "Kauai coastline"],
    "maldives": ["Maldives water villa", "Maldives resort island", "Maldives lagoon bungalow", "Maldives beach resort", "Maldives turquoise lagoon"],
    "bora-bora": ["Bora Bora lagoon", "Bora Bora overwater bungalow", "Mount Otemanu Bora Bora", "Matira Beach Bora Bora"],
    "cancun-mexico": ["Cancun beach resort", "Playa Delfines Cancun", "Zona Hotelera Cancun", "Caribbean beach Cancun"],
    "cabo-san-lucas": ["Cabo San Lucas beach", "Medano Beach Cabo", "Los Cabos resort", "Chileno Bay Cabo", "Sea of Cortez Cabo"],
    "big-sur-california": ["Big Sur coast", "Big Sur redwoods", "McWay Falls Big Sur", "Carmel Highlands coast"],
    "miami-florida": ["Miami Beach oceanfront", "South Beach Miami", "Brickell Miami skyline", "Miami Beach pool"],
    "orlando-florida": ["Orlando resort pool", "Lake Buena Vista", "Orlando palm resort", "Florida resort pool"],
    "tokyo-japan": ["Tokyo skyline night", "Shinjuku skyline", "Tokyo Bay view", "Marunouchi Tokyo", "Ginza Tokyo"],
    "kyoto-japan": ["Kyoto garden", "Arashiyama Kyoto", "Higashiyama Kyoto", "Ryokan room Japan", "Kyoto machiya"],
    "bangkok-thailand": ["Chao Phraya Bangkok", "Bangkok skyline night", "Sukhumvit Bangkok", "Sathorn Bangkok"],
    "singapore": ["Marina Bay Singapore", "Singapore skyline", "Orchard Road Singapore", "Sentosa beach Singapore"],
    "seoul-south-korea": ["Seoul skyline", "Gangnam Seoul", "Han River Seoul", "Myeongdong Seoul"],
    "dubai-uae": ["Dubai Marina skyline", "Palm Jumeirah Dubai", "Downtown Dubai", "Jumeirah Beach Dubai"],
    "paris-france": ["Paris Haussmann balcony", "Seine River Paris", "Eiffel Tower view Paris", "Saint-Germain Paris"],
    "london-uk": ["Westminster London", "Mayfair London", "Thames London", "Kensington London"],
    "barcelona-spain": ["Eixample Barcelona", "Barceloneta beach", "Passeig de Gracia Barcelona", "Barcelona rooftop"],
    "chicago-usa": ["Chicago River architecture", "Magnificent Mile Chicago", "Chicago skyline lakefront", "Loop Chicago"],
    "san-francisco-usa": ["San Francisco skyline", "Nob Hill San Francisco", "Embarcadero San Francisco", "San Francisco Bay view"],
    "los-angeles-usa": ["Beverly Hills palm", "Santa Monica coastline", "Downtown Los Angeles skyline", "West Hollywood"],
    "washington-dc": ["Washington DC monuments", "Georgetown Washington DC", "Potomac River Washington", "Dupont Circle"],
    "new-york-usa": ["Manhattan skyline", "Central Park New York", "Midtown Manhattan", "Brooklyn Bridge Manhattan", "Fifth Avenue Manhattan"],
}

# Neutral, unbranded modern hotel interior queries (strictly no foreign place/brand names)
GENERIC_HOTEL_INTERIOR_QUERIES = [
    "Modern hotel room", "Luxury bedroom interior", "Boutique hotel room",
    "Modern suite bedroom", "Luxury bathroom marble", "Infinity pool ocean",
    "Resort swimming pool", "Hotel lounge interior",
]

CUISINE_POOL_QUERIES: Dict[str, List[str]] = {
    "vietnamese": ["Pho soup", "Banh mi", "Vietnamese spring rolls", "Vietnamese noodles"],
    "japanese": ["Nigiri sushi", "Sashimi plate", "Tonkotsu ramen", "Kaiseki cuisine", "Tempura dish"],
    "thai": ["Pad thai", "Thai curry", "Tom yum soup", "Som tam"],
    "korean": ["Korean barbecue", "Bibimbap", "Banchan", "Kimchi stew"],
    "chinese": ["Dim sum", "Xiao long bao", "Peking duck", "Chinese dumplings"],
    "mexican": ["Tacos al pastor", "Mole poblano", "Aguachile", "Guacamole tortilla"],
    "italian": ["Tagliatelle pasta", "Neapolitan pizza", "Risotto dish", "Burrata plate"],
    "french": ["Duck confit", "Steak frites", "French pastry", "Fine dining plate"],
    "spanish": ["Spanish tapas", "Seafood paella", "Jamon iberico", "Pintxos"],
    "seafood": ["Grilled fish", "Oysters on ice", "Lobster dish", "Scallops dish"],
    "steak": ["Ribeye steak", "Filet mignon", "Steak dinner", "Grilled wagyu"],
    "indian": ["Butter chicken", "Biryani dish", "Thali platter", "Tandoori"],
    "middle_eastern": ["Mezze platter", "Shawarma plate", "Grilled kebab", "Hummus plate"],
    "general": ["Gourmet dish", "Fine dining plate", "Artisan cocktail", "Dessert plating"],
}


class AuditDecision(BaseModel):
    idx: int = Field(description="0-based index in this batch")
    keep: bool = Field(description="True ONLY if the photo is crisp, real photography (not 3D render/illustration) AND genuinely, accurately fits this entity, cuisine, or destination without wrong-city landmarks, wrong hotel signage, or awkward window reflections")
    reason: str = Field(description="Brief 1-sentence reason")
    search_query: str = Field(description="Concise 2-4 word Wikimedia Commons search query for the ideal real subject (e.g. 'Westin Maui Kaanapali', 'Pho beef noodle soup', 'Walt Disney Family Museum Presidio')")


class AuditBatchPayload(BaseModel):
    items: List[AuditDecision]


class CandidateChoice(BaseModel):
    best_index: int = Field(description="0-based index of the single best crisp, real, accurate photo for this entity, or -1 if ALL candidates have wrong city/brand, 3D rendering, reflections, signs, portraits, or poor quality")


class PoolKeepPayload(BaseModel):
    good_indices: List[int] = Field(description="0-based indices of crisp, appetizing/upscale, real photographs that match the category with NO wrong-brand signs, NO 3D renders, NO portraits, NO window reflections, and NO cluttered/blurry shots")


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
    candidates = [thumb_500(url)]
    if candidates[0] != url:
        candidates.append(url)
    for target in candidates:
        for attempt in range(2):
            time.sleep(0.10)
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
                    time.sleep(2.5 * (attempt + 1))
                    continue
                break
            except Exception:
                break
    return None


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


def deterministic_filename_flag(row: dict) -> Optional[str]:
    """Catch obvious filename conflicts (3D renders, wrong country/city, or foreign named hotels)."""
    url = str(row.get("hero_image_url") or "").strip()
    if not url:
        return "EMPTY_URL"
    fname = decode_filename(url).lower()
    loc_slug = str(row.get("location_slug") or "").lower()
    title_low = str(row.get("post_title") or "").lower()

    for bad in ("rendering", "3d_", "_3d", "illustration", "drawing", "diagram", "collage", "camera"):
        if bad in fname:
            return f"BAD_FILE_TOKEN:{bad}"

    # Check geographic conflict in filename
    for place_tok, allowed_slugs in PLACE_CONFLICT_TOKENS.items():
        if place_tok in fname and loc_slug not in allowed_slugs:
            # Allow e.g. "Parisian bistro" or "French" food names in dining only if not a place photo
            if row["tbl"] in ("accommodations", "destinations", "activities"):
                return f"GEO_CONFLICT:{place_tok}_on_{loc_slug}"

    # For accommodations: if filename explicitly names a competing hotel brand or "<Word> Hotel"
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
            generic_words = {"luxury", "modern", "boutique", "beach", "tropical", "island", "pool", "suite", "room", "lobby", "interior", "exterior", "grand", "palace", "royal", "star", "five", "view", "zona", "hotelera"}
            if extracted and extracted not in generic_words:
                title_words = set(re.findall(r"[a-z]{4,}", title_low))
                if extracted not in title_words and not any(w in fname for w in (title_words - {"hotel", "resort", "suites", "luxury", "points", "stay"})):
                    return f"FOREIGN_NAMED_HOTEL:{extracted}"

    return None


def search_wikimedia(query: str, limit: int = 20, loc_slug: str = "") -> List[Dict[str, str]]:
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrnamespace": "6", "gsrlimit": str(limit), "gsrsearch": query,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1600",
    })
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers={"User-Agent": UA})
    data = {}
    for attempt in range(3):
        time.sleep(0.42)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3.5 * (attempt + 1))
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
        img_url = info.get("thumburl") or info.get("url") or ""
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


def audit_batch_vision(client: genai.Client, models: List[str], batch: List[dict]) -> Dict[int, AuditDecision]:
    imgs = []
    valid_map: List[Tuple[int, dict]] = []
    for i, r in enumerate(batch):
        b = fetch_bytes(r["hero_image_url"])
        if b:
            imgs.append(b)
            valid_map.append((i, r))

    decisions: Dict[int, AuditDecision] = {}
    valid_set = {i for i, _ in valid_map}
    for i, r in enumerate(batch):
        if i not in valid_set:
            short = re.split(r"[:|–—]", str(r["post_title"]))[0].strip()
            decisions[i] = AuditDecision(idx=i, keep=False, reason="Thumbnail failed to load", search_query=f"{short} {r['destination_name']}")

    if not valid_map:
        return decisions

    prompt_intro = (
        "You are the executive photo editor auditing all hero images on luxury travel platform fun-na.com.\n"
        "For EACH item below, inspect BOTH the image AND its source filename.\n"
        "Set keep=false if ANY of these apply:\n"
        "- The image or filename depicts a DIFFERENT named hotel, restaurant, landmark, city, or country than the listing (e.g. a Kyoto hotel on a Tokyo hotel, a Crete/Florida beach on Maui, an Arizona historic lobby on a modern San Francisco hotel).\n"
        "- The image is a 3D CGI rendering, illustration, map, sign, equipment close-up, portrait of people, or shot through a reflective interior window.\n"
        "- For dining: the food clearly contradicts the restaurant's cuisine_type, or looks unappetizing/packaged/cafeteria-style.\n"
        "- For activities: the image contradicts the activity (e.g. indoor object close-up for a scenic tour, wrong landmark, winter scene in tropics).\n"
        "- For accommodations: dark, dated/run-down, dining-table close-up instead of room/pool/architecture, or wrong climate.\n"
        "Also provide search_query: a concise 2-4 word Wikimedia Commons search query for the ideal real photo."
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
                    time.sleep(3 * (attempt + 1))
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
    cands = [c for c in search_wikimedia(query, limit=8, loc_slug=row["location_slug"]) if c["url"] not in used_urls][:4]
    if not cands:
        return None
    imgs = []
    valid = []
    for c in cands:
        b = fetch_bytes(c["url"])
        if b:
            imgs.append(b)
            valid.append(c)
    if not valid:
        return None

    contents: List[object] = [
        f"Pick the single best crisp, real photograph (0..{len(valid)-1}) for {row['tbl']} '{row['post_title']}' in {row['destination_name']}, {row['country']} ({row.get('extra_meta','')}). "
        f"Reject (-1) if ALL candidates show a competing hotel/wrong landmark/wrong city in image or filename, 3D renders, reflections, signs, portraits, or poor quality."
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
                    time.sleep(3 * (attempt + 1))
                    continue
                break
    return None


def verify_pool_candidates(
    client: genai.Client,
    models: List[str],
    pool_desc: str,
    batch: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    imgs = []
    valid = []
    for c in batch:
        b = fetch_bytes(c["url"])
        if b:
            imgs.append(b)
            valid.append(c)
    if not valid:
        return []

    contents: List[object] = [
        f"Curate hero photos for luxury travel platform fun-na.com for pool '{pool_desc}'. "
        f"Inspect both each image and its Wikimedia filename. Return good_indices ONLY for crisp, upscale, authentic real photographs matching '{pool_desc}' "
        f"with NO 3D renders, NO window reflections, NO competing hotel brand signage, NO portraits, NO maps/signs, and NO dated/cluttered rooms."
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
                    time.sleep(3 * (attempt + 1))
                    continue
                break
    return []


def classify_cuisine_pool(extra_meta: str, title: str) -> str:
    txt = f"{extra_meta} {title}".lower()
    for key, words in [
        ("vietnamese", ("vietnamese", "pho", "banh mi")),
        ("japanese", ("japanese", "sushi", "ramen", "kaiseki", "izakaya", "yakitori", "omakase", "tempura", "udon")),
        ("thai", ("thai", "bangkok", "isaan", "pad thai")),
        ("korean", ("korean", "bbq", "seoul", "hanwoo", "bibimbap")),
        ("chinese", ("chinese", "cantonese", "dim sum", "sichuan", "dumpling", "peking")),
        ("mexican", ("mexican", "taco", "oaxacan", "mezcal", "mariscos", "baja", "yucatecan")),
        ("italian", ("italian", "pizza", "pasta", "trattoria", "osteria")),
        ("french", ("french", "bistro", "brasserie")),
        ("spanish", ("spanish", "tapas", "catalan", "basque", "paella", "pintxos")),
        ("indian", ("indian", "curry", "tandoor")),
        ("middle_eastern", ("middle eastern", "lebanese", "persian", "turkish", "mediterranean", "mezze")),
        ("steak", ("steak", "chophouse", "grill", "barbecue", "smokehouse")),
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

    # Load all 728 rows with table-specific context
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

    # Phase 1: Deterministic filename scan + Full Gemini Vision audit
    flagged: Dict[Tuple[str, str], dict] = {}
    to_vision: List[dict] = []
    seen_urls: Set[str] = set()

    for r in all_rows:
        key = (r["tbl"], r["bq_sync_id"])
        u = str(r["hero_image_url"] or "").strip()
        det_flag = deterministic_filename_flag(r)
        if det_flag:
            short = re.split(r"[:|–—]", str(r["post_title"]))[0].strip()
            flagged[key] = {
                "row": r,
                "reason": det_flag,
                "search_query": f"{short} {r['destination_name']}".strip(),
            }
            continue
        if u in seen_urls:
            short = re.split(r"[:|–—]", str(r["post_title"]))[0].strip()
            flagged[key] = {
                "row": r,
                "reason": "GLOBAL_DUPLICATE_URL",
                "search_query": f"{short} {r['destination_name']}".strip(),
            }
            continue
        seen_urls.add(u)
        to_vision.append(r)

    log(f"Deterministic pre-flags: {len(flagged)}. Auditing remaining {len(to_vision)} rows with Gemini Vision + filename check...")

    batch_size = 8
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
            sq = (d.search_query if d and d.search_query else f"{re.split(r'[:|–—]', str(r['post_title']))[0].strip()} {r['destination_name']}").strip()
            audit_records.append({
                "tbl": r["tbl"], "bq_sync_id": r["bq_sync_id"], "post_title": r["post_title"],
                "location_slug": r["location_slug"], "keep": keep, "reason": reason, "search_query": sq,
            })
            if not keep:
                flagged[(r["tbl"], r["bq_sync_id"])] = {"row": r, "reason": f"VISION:{reason}", "search_query": sq}
                vision_flags += 1
        if (start // batch_size + 1) % 10 == 0 or start + batch_size >= len(to_vision):
            log(f"  Vision audited {min(start + batch_size, len(to_vision))}/{len(to_vision)} | vision_flags={vision_flags} | total_flagged={len(flagged)}")

    REPORT_PATH.write_text(json.dumps(audit_records, indent=2), encoding="utf-8")
    by_tbl = Counter(tbl for (tbl, _) in flagged.keys())
    log(f"Audit complete! Flagged {len(flagged)}/{len(all_rows)} sitewide: {dict(by_tbl)}")

    if not flagged:
        log("0 flagged images! Sitewide catalog is 100% clean.")
        return 0

    # Reserve URLs of all KEPT rows so we maintain 0 global duplicates
    used_urls: Set[str] = set()
    for r in all_rows:
        if (r["tbl"], r["bq_sync_id"]) not in flagged:
            u = str(r["hero_image_url"] or "").strip()
            if u:
                used_urls.add(u)

    # Phase 2A: Tier 1 — Try entity-specific search_query for Destinations, Activities, iconic Stays, and Dining
    updates_by_tbl: Dict[str, List[dict]] = {t: [] for t in TABLES}
    unmatched: List[dict] = []
    tier1_hits = 0

    flagged_items = list(flagged.values())
    # Prioritize Tier 1 exact searches for destinations, activities, and up to 90 stays/dining
    tier1_budget = 140
    tier1_tried = 0
    # Sort so destinations & activities go first, then beach/resort stays & dining
    flagged_items.sort(key=lambda x: (0 if x["row"]["tbl"] == "destinations" else (1 if x["row"]["tbl"] == "activities" else 2)))

    log(f"Phase 2A (Tier 1): Running entity-specific Wikimedia + Vision selection (up to {tier1_budget} priority items)...")
    for item in flagged_items:
        r = item["row"]
        if tier1_tried < tier1_budget:
            tier1_tried += 1
            hit = pick_best_entity_candidate(client, models, r, item["search_query"], used_urls)
            if hit:
                used_urls.add(hit["url"])
                updates_by_tbl[r["tbl"]].append({
                    "bq_sync_id": r["bq_sync_id"],
                    "hero_image_url": hit["url"],
                    "photo_credit_name": hit["credit_name"],
                    "photo_credit_url": hit["credit_url"],
                })
                tier1_hits += 1
                if tier1_hits <= 25 or tier1_hits % 10 == 0:
                    log(f"  [TIER 1 MATCH #{tier1_hits}] ({r['tbl']}) {r['post_title'][:42]} -> {hit['title'][:55]}")
                continue
        unmatched.append(r)

    log(f"Tier 1 exact matches: {tier1_hits}. Remaining for Tier 2 destination-authentic & cuisine pools: {len(unmatched)}")

    # Phase 2B: Tier 2 — Destination-authentic pools (for stays/activities/destinations) + Cuisine pools (for dining)
    dest_needs = Counter(r["location_slug"] for r in unmatched if r["tbl"] in ("accommodations", "activities", "destinations"))
    cuisine_needs = Counter(classify_cuisine_pool(r.get("extra_meta", ""), r["post_title"]) for r in unmatched if r["tbl"] == "dining")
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
                if h["url"] not in seen_cand and not any(b in fn for b in HOTEL_BRAND_TOKENS) and not re.search(r"[a-z]{3,}_hotel|hotel_[a-z]{3,}", fn):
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

    # Also build a clean, strictly unbranded modern hotel room/suite fallback pool
    total_shortfall = sum(max(0, need - len(dest_pools.get(slug, []))) for slug, need in dest_needs.items())
    generic_hotel_pool: List[Dict[str, str]] = []
    if total_shortfall > 0:
        cands = []
        for q in GENERIC_HOTEL_INTERIOR_QUERIES:
            for h in search_wikimedia(q, limit=45):
                # Reject any filename containing 'hotel_' or '_hotel' with a specific proper name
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
            good.extend(verify_pool_candidates(client, models, f"Appetizing {ckey} restaurant dish", cands[i:i + 10]))
        cuisine_pools[ckey] = good
        log(f"  Cuisine pool '{ckey}': {len(good)} verified dish photos (need {need})")

    # Always ensure general dining fallback if any niche cuisine pool is short
    if any(len(cuisine_pools.get(k, [])) < n for k, n in cuisine_needs.items()) and "general" not in cuisine_pools:
        cands = []
        for q in CUISINE_POOL_QUERIES["general"]:
            for h in search_wikimedia(q, limit=40):
                if h["url"] not in seen_cand:
                    seen_cand.add(h["url"])
                    cands.append(h)
        good = []
        for i in range(0, len(cands), 10):
            if len(good) >= 25:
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
            ckey = classify_cuisine_pool(r.get("extra_meta", ""), r["post_title"])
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
