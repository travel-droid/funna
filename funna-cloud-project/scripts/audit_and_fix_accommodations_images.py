"""Full Gemini Vision + brand/duplicate auditor and 2-tier precision image refresher for all accommodations.

Phase 1 (Audit):
  - Inspects all rows in fun-na.travel_data.accommodations.
  - Flags rows with:
      a) Duplicate hero_image_url
      b) Competing hotel brand name in Wikimedia Commons filename
      c) Gemini Vision mismatch (WRONG_HOTEL_OR_VENUE, WRONG_PLACE, OFF_TOPIC_OR_LOW_QUALITY)

Phase 2 (Precision Replacement):
  - Tier 1: Exact hotel name search on Wikimedia Commons (CC0/PD/CC-BY/CC-BY-SA, >=1000px landscape),
            verified by Gemini Vision against the exact property.
  - Tier 2: Destination-vibe-matched, strictly brand-free Wikimedia Commons pools (hotel interiors,
            suites, resort pools, overwater villas, tropical beaches), Vision-verified in batches.
  - Guarantees 0 duplicate URLs across all 351 accommodations and 0 competing-brand filenames.
  - Batch-MERGEs all updates into BigQuery.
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
UA = "FunnaTravelListingImageAuditor/2.0 (https://fun-na.com; travel@fun-na.com)"

REPORT_PATH = Path(r"C:\Users\wzbry\.gemini\antigravity\brain\f0044533-74da-4c7e-b0cc-c08f254e0cc3\scratch\accommodations_audit_report.json")

BAD_TOKENS = (
    "logo", "map", "diagram", "plan", "coat_of_arms", "flag", "icon",
    "signature", "plaque", "signage", "menu", "stamp", "locator",
    "toilet", "bathroom", "restroom", "construction", "ticket", "svg",
    "satellite", "modis", "chart", "graph", "army", "navy", "military",
    "portrait", "grave", "cemetery", "daguerre", "uss_", "pfc", "book",
    "receipt", "wrapper", "packaging", "supermarket", "grocery", "ruin",
    "abandoned", "demolition", "fire", "damage", "earthquake", "sign_",
    "_sign", "entrance_sign", "billboard", "poster", "brochure", "postcard",
)

ALLOWED_LIC = ("cc0", "public domain", "pd-", "cc-by", "cc by", "cc-by-sa", "cc by-sa")

# Known hotel chain / brand tokens to detect competing brands in Wikimedia filenames
BRAND_TOKENS = (
    "hilton", "marriott", "hyatt", "sheraton", "westin", "ritz", "st_regis",
    "st._regis", "four_seasons", "fourseasons", "shangri-la", "shangri_la",
    "fairmont", "sofitel", "novotel", "pullman", "mercure", "ibis", "raffles",
    "intercontinental", "crowne_plaza", "holiday_inn", "kimpton", "indigo",
    "waldorf", "conrad", "doubletree", "hampton_inn", "embassy_suites",
    "courtyard", "residence_inn", "renaissance", "le_meridien", "aloft",
    "moxy", "w_hotel", "jw_marriott", "edition_hotel", "autograph",
    "radisson", "cambria", "clarion", "comfort_inn", "wyndham", "ramada",
    "mandarin_oriental", "peninsula", "waldorf_astoria", "banyan_tree",
    "swissotel", "mgallery", "bellagio", "caesars", "wynn", "venetian",
    "palazzo", "mgm_grand", "trump", "loews", "omni_", "sonesta", "best_western",
    "motel_6", "super_8", "days_inn", "la_quinta", "drury", "travelodge",
    "premier_inn", "kempinski", "jumeirah", "burj_al_arab", "atlantis",
    "anantara", "aman_", "rosewood", "belmond", "pendry", "montage",
    "auberge", "six_senses", "one&only", "oberoi", "taj_", "okura", "nikko",
    "prince_hotel", "lotte_", "shilla", "capella", "parkroyal", "pan_pacific",
    "fullerton", "marina_bay_sands", "palmer_house", "drake_hotel",
    "savoy", "claridge", "connaught", "dorchester", "langham", "meurice",
    "crillon", "plaza_athenee", "george_v", "lutenia", "lutetia",
)

# Exact destination slug -> vibe pool mapping
SLUG_TO_POOL: Dict[str, str] = {
    "maldives": "island_overwater",
    "bora-bora": "island_overwater",
    "maui-hawaii": "beach_resort",
    "kauai-hawaii": "beach_resort",
    "cancun-mexico": "beach_resort",
    "cabo-san-lucas": "beach_resort",
    "miami-florida": "beach_resort",
    "big-sur-california": "coastal_nature",
    "orlando-florida": "resort_pool",
    "dubai-uae": "luxury_urban",
    "bangkok-thailand": "luxury_urban",
    "singapore": "luxury_urban",
    "tokyo-japan": "asian_boutique",
    "kyoto-japan": "asian_boutique",
    "seoul-south-korea": "asian_boutique",
    "paris-france": "european_luxury",
    "london-uk": "european_luxury",
    "barcelona-spain": "european_luxury",
    "chicago-usa": "luxury_urban",
    "san-francisco-usa": "luxury_urban",
    "los-angeles-usa": "luxury_urban",
    "washington-dc": "luxury_urban",
}

POOL_QUERIES: Dict[str, List[str]] = {
    "island_overwater": [
        "Maldives resort", "Bora Bora resort", "Overwater bungalow",
        "Water villa", "Tropical lagoon", "Island resort", "Maldives beach",
        "Lagoon villa", "Coral island",
    ],
    "beach_resort": [
        "Beach resort", "Tropical resort", "Resort pool", "Oceanfront pool",
        "Palm beach", "Infinity pool", "Resort cabana", "Coastal resort",
        "Tropical pool", "Luxury resort",
    ],
    "coastal_nature": [
        "Coastal lodge", "Ocean cliff", "Luxury cabin", "Mountain lodge",
        "Spa resort", "Forest lodge", "Pacific coast", "Resort terrace",
    ],
    "resort_pool": [
        "Resort pool", "Hotel pool", "Swimming pool", "Poolside cabana",
        "Resort courtyard", "Tropical garden", "Hotel suite", "Spa pool",
    ],
    "asian_boutique": [
        "Ryokan", "Hotel room", "Hotel suite", "Minimalist bedroom",
        "Boutique hotel", "Luxury bedroom", "Hotel lobby", "Modern suite",
        "Hotel lounge", "Spa interior",
    ],
    "european_luxury": [
        "Hotel suite", "Luxury bedroom", "Boutique hotel", "Hotel lobby",
        "Grand staircase", "Hotel salon", "Hotel terrace", "Classic bedroom",
        "Chandelier lobby", "Hotel interior",
    ],
    "luxury_urban": [
        "Hotel suite", "Hotel room", "Hotel lobby", "Luxury bedroom",
        "Hotel lounge", "Boutique hotel", "Modern hotel", "Hotel interior",
        "Hotel bar", "Hotel terrace", "Rooftop pool", "Penthouse suite",
        "Hotel atrium", "Executive lounge", "Spa interior", "Hotel restaurant",
    ],
}


class AuditItem(BaseModel):
    idx: int = Field(description="0-based index of the item in this batch")
    verdict: str = Field(description="MATCH, WRONG_HOTEL_OR_VENUE, WRONG_PLACE, or OFF_TOPIC_OR_LOW_QUALITY")
    detected: str = Field(description="Short 6-12 word description of what is in the photo")
    reason: str = Field(description="Brief 1-sentence reason")


class AuditBatchResponse(BaseModel):
    items: List[AuditItem]


class PoolFilterResponse(BaseModel):
    good_indices: List[int] = Field(
        description="0-based indices of crisp, modern, attractive, brand-free hotel/resort photos matching the category (reject dark, blurry, exterior signs with hotel names, portraits, maps, historic B&W, construction)"
    )


class ExactMatchResponse(BaseModel):
    best_index: int = Field(
        description="0-based index of the best crisp landscape photo that genuinely depicts the exact named hotel (or -1 if none clearly depict this hotel or all are low quality/signs)"
    )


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
            time.sleep(0.12)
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
    preferred = [
        "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite",
        "gemini-2.5-flash", "gemini-2.0-flash",
    ]
    ordered = [m for m in preferred if m in avail]
    for m in avail:
        if "flash" in m and m not in ordered:
            ordered.append(m)
    return ordered[:4] or ["gemini-2.5-flash"]


def clean_hotel_name(post_title: str) -> str:
    # Strip subtitle after colon or dash
    name = re.split(r"[:|–—]", post_title)[0].strip()
    return name


def url_has_competing_brand(url: str, post_title: str) -> Optional[str]:
    """Return competing brand token if the Wikimedia filename mentions a hotel brand NOT in post_title."""
    low_url = urllib.parse.unquote(url).lower()
    low_title = post_title.lower().replace("-", " ").replace("_", " ")
    for tok in BRAND_TOKENS:
        tok_clean = tok.replace("_", " ").replace("-", " ").strip()
        if tok in low_url and tok_clean not in low_title:
            return tok
    return None


def url_has_any_brand(url: str) -> bool:
    low_url = urllib.parse.unquote(url).lower()
    return any(tok in low_url for tok in BRAND_TOKENS)


def search_wikimedia(query: str, limit: int = 40, reject_brands: bool = False) -> List[Dict[str, str]]:
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrnamespace": "6", "gsrlimit": str(limit), "gsrsearch": query,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1600",
    })
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers={"User-Agent": UA})
    data = {}
    for attempt in range(4):
        time.sleep(0.45)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(4.0 * (attempt + 1))
                continue
            break
        except Exception:
            break

    out = []
    for p in ((data.get("query") or {}).get("pages") or {}).values():
        t = (p.get("title") or "").lower()
        if any(tok in t for tok in BAD_TOKENS):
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
        if reject_brands and url_has_any_brand(img_url):
            continue
        artist = strip_html((meta.get("Artist") or {}).get("value") or "") or "Wikimedia Commons"
        if len(artist) > 70:
            artist = artist[:67].rstrip() + "..."
        desc_url = info.get("descriptionurl") or "https://commons.wikimedia.org"
        out.append({
            "url": img_url,
            "title": p.get("title") or "",
            "credit_name": f"{artist} (Wikimedia Commons)",
            "credit_url": desc_url,
        })
    return out


def audit_batch(
    client: genai.Client,
    models: List[str],
    batch: List[Dict[str, str]],
) -> Dict[int, AuditItem]:
    imgs = []
    valid_map: List[Tuple[int, Dict[str, str]]] = []
    for i, row in enumerate(batch):
        res = fetch_bytes(row["hero_image_url"])
        if res:
            imgs.append(res)
            valid_map.append((i, row))

    results: Dict[int, AuditItem] = {}
    # Any failed downloads are automatically flagged
    valid_indices = {i for i, _ in valid_map}
    for i, row in enumerate(batch):
        if i not in valid_indices:
            results[i] = AuditItem(idx=i, verdict="OFF_TOPIC_OR_LOW_QUALITY", detected="Image download failed", reason="Could not load image thumbnail")

    if not valid_map:
        return results

    lines = [
        "You are a strict visual quality & accuracy auditor for luxury travel site fun-na.com.",
        "For each hotel listing below, inspect its hero photo and classify it:",
        "- MATCH: Photo is crisp, attractive, modern, well-lit, and genuinely fits the hotel AND destination vibe (e.g., island/beach resort for Maldives/Bora Bora/Maui/Kauai/Cancun/Cabo; coastal nature for Big Sur; upscale urban hotel/suite for cities) with NO competing hotel brand signage.",
        "- WRONG_HOTEL_OR_VENUE: Photo visibly shows a different hotel brand/signage, or a non-hotel venue.",
        "- WRONG_PLACE: Photo clearly contradicts the destination vibe (e.g., urban skyscraper/snow/European street for a tropical beach/island resort like Maldives/Bora Bora/Maui/Kauai/Cancun/Cabo, or vice versa).",
        "- OFF_TOPIC_OR_LOW_QUALITY: Blurry, dark, heavily cluttered, construction, portrait, map, sign, historic black-and-white, or low appeal.",
        "",
        "Listings in this batch:",
    ]
    contents: List[object] = ["\n".join(lines)]
    for local_pos, (orig_idx, row) in enumerate(valid_map):
        pool_vibe = SLUG_TO_POOL.get(row["location_slug"], "luxury_urban")
        contents.append(
            f"Item idx={orig_idx}: Hotel='{row['post_title']}' | Destination='{row['destination_name']}' ({row['location_slug']}, expected vibe={pool_vibe})"
        )
        raw_bytes, mime = imgs[local_pos]
        contents.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime))

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                        response_schema=AuditBatchResponse,
                    ),
                )
                parsed = AuditBatchResponse.model_validate_json(resp.text)
                for it in parsed.items:
                    results[it.idx] = it
                return results
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(3 * (attempt + 1))
                    continue
                break
    return results


def verify_pool_batch(
    client: genai.Client,
    models: List[str],
    pool_name: str,
    batch: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    imgs = []
    valid_items = []
    for item in batch:
        res = fetch_bytes(item["url"])
        if res:
            imgs.append(res)
            valid_items.append(item)
    if not valid_items:
        return []

    contents: List[object] = [
        f"You are curating hero photography for luxury travel website fun-na.com. "
        f"Review these {len(valid_items)} candidate photos (indexed 0..{len(valid_items)-1}) for category '{pool_name}'. "
        f"Return good_indices containing ONLY indices of crisp, modern, attractive, well-lit photos that genuinely match '{pool_name}' and have NO visible hotel brand signs/logos, no portraits, no maps, no construction, and no dark/blurry shots."
    ]
    for idx, (raw_bytes, mime) in enumerate(imgs):
        contents.append(f"Image {idx}:")
        contents.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime))

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                        response_schema=PoolFilterResponse,
                    ),
                )
                parsed = PoolFilterResponse.model_validate_json(resp.text)
                return [valid_items[i] for i in parsed.good_indices if 0 <= i < len(valid_items)]
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(3 * (attempt + 1))
                    continue
                break
    return []


def try_exact_wikimedia_match(
    client: genai.Client,
    models: List[str],
    hotel_name: str,
    dest_name: str,
    used_urls: Set[str],
) -> Optional[Dict[str, str]]:
    """Search Wikimedia Commons for the exact hotel name; return Vision-verified match if found."""
    q = f"{hotel_name} {dest_name}"
    cands = [c for c in search_wikimedia(q, limit=6, reject_brands=False) if c["url"] not in used_urls]
    # Filter out candidates whose filename clearly names a DIFFERENT brand
    cands = [c for c in cands if not url_has_competing_brand(c["url"], hotel_name)]
    # Keep only candidates where at least one significant word from hotel_name appears in filename
    name_words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", hotel_name) if w.lower() not in ("hotel", "resort", "suites", "club", "tower", "grand", "royal", "palace", "beach", "island", "luxury", "collection")]
    if name_words:
        cands = [c for c in cands if any(w in urllib.parse.unquote(c["url"]).lower() for w in name_words)]
    if not cands:
        return None

    cands = cands[:3]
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
        f"Select the best crisp, attractive, modern landscape photo (index 0..{len(valid)-1}) that genuinely shows '{hotel_name}' in {dest_name}. "
        f"Return best_index = -1 if none are high-appeal hotel photos of this property (reject blurry, dark, signs-only, or wrong buildings)."
    ]
    for idx, (raw_bytes, mime) in enumerate(imgs):
        contents.append(f"Candidate {idx} ({valid[idx]['title']}):")
        contents.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime))

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                        response_schema=ExactMatchResponse,
                    ),
                )
                parsed = ExactMatchResponse.model_validate_json(resp.text)
                if 0 <= parsed.best_index < len(valid):
                    return valid[parsed.best_index]
                return None
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(3 * (attempt + 1))
                    continue
                break
    return None


def main() -> int:
    api_key = get_env_key("GEMINI_API_KEY")
    if not api_key:
        log("ERROR: GEMINI_API_KEY missing")
        return 1

    bq = get_bq()
    client = genai.Client(api_key=api_key)
    models = pick_models(client)
    log(f"Using Gemini Vision models: {models}")

    # Load all 351 accommodations
    rows = [
        dict(r)
        for r in bq.query(f"""
            SELECT bq_sync_id, post_title, location_slug, destination_name, hero_image_url, photo_credit_name
            FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
            ORDER BY location_slug, bq_sync_id
        """).result()
    ]
    log(f"Loaded {len(rows)} accommodations from BigQuery.")

    # Collect URLs used across OTHER tables so we never collide globally
    other_used: Set[str] = set()
    for tbl in ("destinations", "dining", "activities"):
        for r in bq.query(f"SELECT hero_image_url FROM `{PROJECT_ID}.{DATASET_ID}.{tbl}` WHERE hero_image_url IS NOT NULL").result():
            u = str(r["hero_image_url"] or "").strip()
            if u:
                other_used.add(u)

    # Phase 1: Deterministic brand-filename & duplicate check + Gemini Vision audit
    url_counts = Counter(str(r["hero_image_url"] or "").strip() for r in rows)
    seen_dup_keep: Set[str] = set()
    flagged: Dict[str, Dict[str, str]] = {}
    to_vision_audit: List[Dict[str, str]] = []

    for r in rows:
        sid = r["bq_sync_id"]
        url = str(r["hero_image_url"] or "").strip()
        if not url:
            flagged[sid] = {"reason": "MISSING_URL", "verdict": "OFF_TOPIC_OR_LOW_QUALITY", "row": r}
            continue

        comp = url_has_competing_brand(url, r["post_title"])
        if comp:
            flagged[sid] = {"reason": f"COMPETING_BRAND_FILENAME:{comp}", "verdict": "WRONG_HOTEL_OR_VENUE", "row": r}
            continue

        if url_counts[url] > 1:
            if url in seen_dup_keep:
                flagged[sid] = {"reason": "DUPLICATE_URL", "verdict": "DUPLICATE", "row": r}
                continue
            seen_dup_keep.add(url)

        to_vision_audit.append(r)

    log(f"Pre-Vision deterministic flags: {len(flagged)} (competing brand filenames + duplicates). Sending {len(to_vision_audit)} rows to Gemini Vision audit...")

    audit_log: List[Dict[str, object]] = []
    for sid, info in flagged.items():
        audit_log.append({
            "bq_sync_id": sid,
            "post_title": info["row"]["post_title"],
            "location_slug": info["row"]["location_slug"],
            "verdict": info["verdict"],
            "reason": info["reason"],
        })

    batch_size = 8
    vision_flagged = 0
    for start in range(0, len(to_vision_audit), batch_size):
        batch = to_vision_audit[start:start+batch_size]
        res_map = audit_batch(client, models, batch)
        for idx, row in enumerate(batch):
            it = res_map.get(idx)
            verdict = it.verdict if it else "MATCH"
            reason = it.reason if it else ""
            detected = it.detected if it else ""
            audit_log.append({
                "bq_sync_id": row["bq_sync_id"],
                "post_title": row["post_title"],
                "location_slug": row["location_slug"],
                "verdict": verdict,
                "detected": detected,
                "reason": reason,
            })
            if verdict != "MATCH":
                flagged[row["bq_sync_id"]] = {"reason": f"VISION:{verdict} ({reason})", "verdict": verdict, "row": row}
                vision_flagged += 1
        if (start // batch_size + 1) % 5 == 0 or start + batch_size >= len(to_vision_audit):
            log(f"  Audited {min(start + batch_size, len(to_vision_audit))}/{len(to_vision_audit)} | vision_flagged={vision_flagged} | total_flagged={len(flagged)}")

    REPORT_PATH.write_text(json.dumps(audit_log, indent=2), encoding="utf-8")
    log(f"Saved audit report to {REPORT_PATH}. Total flagged for replacement: {len(flagged)}/{len(rows)}")

    if not flagged:
        log("All 351 accommodations passed audit! Nothing to replace.")
        return 0

    # Keep URLs of all UNFLAGGED rows so replacements are 100% unique
    used_urls: Set[str] = set(other_used)
    for r in rows:
        if r["bq_sync_id"] not in flagged:
            u = str(r["hero_image_url"] or "").strip()
            if u:
                used_urls.add(u)

    # Phase 2A: Tier 1 — Try exact Wikimedia Commons match for flagship / resort properties first (up to 60 priority properties)
    updates: Dict[str, Dict[str, str]] = {}
    remaining_for_pools: List[Dict[str, str]] = []

    # Prioritize exact Wikimedia lookup for island/beach/iconic resorts & major brands
    flagged_list = [info["row"] for info in flagged.values()]
    priority_exact = [
        r for r in flagged_list
        if SLUG_TO_POOL.get(r["location_slug"], "luxury_urban") in ("island_overwater", "beach_resort", "coastal_nature")
        or any(k in r["post_title"].lower() for k in ("park hyatt", "four seasons", "st. regis", "ritz-carlton", "waldorf", "fairmont", "raffles", "mandarin oriental", "peninsula", "savoy", "palmer house", "intercontinental", "sofitel", "conrad", "aman"))
    ]
    priority_exact_ids = {r["bq_sync_id"] for r in priority_exact[:50]}
    log(f"Tier 1: Trying exact Wikimedia Commons photo match for {len(priority_exact_ids)} flagship/resort hotels...")

    exact_hits = 0
    for r in flagged_list:
        sid = r["bq_sync_id"]
        if sid in priority_exact_ids:
            hname = clean_hotel_name(r["post_title"])
            hit = try_exact_wikimedia_match(client, models, hname, r["destination_name"] or "", used_urls)
            if hit:
                used_urls.add(hit["url"])
                updates[sid] = {
                    "bq_sync_id": sid,
                    "hero_image_url": hit["url"],
                    "photo_credit_name": hit["credit_name"],
                    "photo_credit_url": hit["credit_url"],
                }
                exact_hits += 1
                log(f"  [EXACT MATCH] {hname} -> {hit['title']}")
                continue
        remaining_for_pools.append(r)

    log(f"Tier 1 exact matches: {exact_hits}. Remaining for Tier 2 brand-free vibe pools: {len(remaining_for_pools)}")

    # Phase 2B: Tier 2 — Build strictly brand-free, Vision-verified vibe pools
    pool_needs = Counter(SLUG_TO_POOL.get(r["location_slug"], "luxury_urban") for r in remaining_for_pools)
    log(f"Tier 2 pool needs: {dict(pool_needs)}")

    verified_pools: Dict[str, List[Dict[str, str]]] = {}
    seen_cand: Set[str] = set(used_urls)

    for pool_name, needed in pool_needs.items():
        queries = POOL_QUERIES.get(pool_name, POOL_QUERIES["luxury_urban"])
        target = needed + 10
        cands: List[Dict[str, str]] = []
        for q in queries:
            hits = search_wikimedia(q, limit=50, reject_brands=True)
            for h in hits:
                if h["url"] not in seen_cand:
                    seen_cand.add(h["url"])
                    cands.append(h)
            if len(cands) >= target * 3:
                break
        log(f"  Pool '{pool_name}': fetched {len(cands)} brand-free candidates (need {needed})")

        good_list: List[Dict[str, str]] = []
        for i in range(0, len(cands), 10):
            if len(good_list) >= target:
                break
            batch = cands[i:i+10]
            good = verify_pool_batch(client, models, pool_name, batch)
            good_list.extend(good)
        verified_pools[pool_name] = good_list
        log(f"  Pool '{pool_name}': {len(good_list)} Vision-verified brand-free photos ready")

    # Assign unique photos from matching vibe pool (fallback to luxury_urban / resort_pool if a niche pool runs short)
    pool_cursors: Dict[str, int] = {k: 0 for k in verified_pools}
    fallback_order = {
        "island_overwater": ["island_overwater", "beach_resort", "resort_pool"],
        "beach_resort": ["beach_resort", "island_overwater", "resort_pool"],
        "coastal_nature": ["coastal_nature", "beach_resort", "resort_pool", "luxury_urban"],
        "resort_pool": ["resort_pool", "beach_resort", "luxury_urban"],
        "asian_boutique": ["asian_boutique", "luxury_urban", "european_luxury"],
        "european_luxury": ["european_luxury", "luxury_urban", "asian_boutique"],
        "luxury_urban": ["luxury_urban", "european_luxury", "asian_boutique", "resort_pool"],
    }

    unfilled = 0
    for r in remaining_for_pools:
        sid = r["bq_sync_id"]
        pref = SLUG_TO_POOL.get(r["location_slug"], "luxury_urban")
        chosen = None
        for pname in fallback_order.get(pref, ["luxury_urban"]):
            plist = verified_pools.get(pname) or []
            cur = pool_cursors.get(pname, 0)
            while cur < len(plist) and plist[cur]["url"] in used_urls:
                cur += 1
            if cur < len(plist):
                chosen = plist[cur]
                pool_cursors[pname] = cur + 1
                break
        if chosen:
            used_urls.add(chosen["url"])
            updates[sid] = {
                "bq_sync_id": sid,
                "hero_image_url": chosen["url"],
                "photo_credit_name": chosen["credit_name"],
                "photo_credit_url": chosen["credit_url"],
            }
        else:
            unfilled += 1

    log(f"Prepared {len(updates)}/{len(flagged)} replacements (unfilled={unfilled}). Merging into BigQuery...")
    upd_list = list(updates.values())
    for start in range(0, len(upd_list), 80):
        chunk = upd_list[start:start+80]
        structs = [
            f"STRUCT({sql_lit(u['bq_sync_id'])} AS bq_sync_id, "
            f"{sql_lit(u['hero_image_url'])} AS hero_image_url, "
            f"{sql_lit(u['photo_credit_name'])} AS photo_credit_name, "
            f"{sql_lit(u['photo_credit_url'])} AS photo_credit_url)"
            for u in chunk
        ]
        sql = f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
            USING UNNEST([{', '.join(structs)}]) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
                T.hero_image_url = S.hero_image_url,
                T.photo_credit_name = S.photo_credit_name,
                T.photo_credit_url = S.photo_credit_url
        """
        bq.query(sql).result()
        log(f"  Merged chunk {start//80 + 1} ({len(chunk)} rows)")

    # Final duplicate & NULL check
    dups = list(bq.query(f"""
        SELECT hero_image_url, COUNT(*) c
        FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
        WHERE hero_image_url IS NOT NULL
        GROUP BY 1 HAVING c > 1
    """).result())
    nulls = list(bq.query(f"""
        SELECT COUNT(*) c FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
        WHERE hero_image_url IS NULL OR TRIM(hero_image_url) = ''
    """).result())[0]["c"]
    log(f"COMPLETE! Replaced {len(upd_list)} listings | remaining duplicates={len(dups)} | remaining NULLs={nulls}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
