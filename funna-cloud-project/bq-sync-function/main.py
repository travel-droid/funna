from __future__ import annotations

import os
import re
import html as html_lib
import time
import base64
import threading
import unicodedata
import concurrent.futures
from datetime import date, datetime
from decimal import Decimal
import requests
import functions_framework
from google.cloud import bigquery

# --- CONFIGURATION ---
WP_BASE_URL = os.environ.get("WP_BASE_URL", "https://fun-na.com").rstrip('/')
WP_USER = os.environ.get("WP_USER")
WP_APP_PASS = os.environ.get("WP_APP_PASS")
PROJECT_ID = os.environ.get("PROJECT_ID", "fun-na")
DATASET_ID = "travel_data"
SYNC_WORKERS = int(os.environ.get("SYNC_WORKERS", "4"))

GEO_POST_TYPES = {"destinations", "accommodations", "dining", "activities"}

ARRAY_META_FIELDS = {
    "nearby_dining_ids", "related_activity_ids", "packing_list_product_ids",
    "packing_list_amazon_links",
    "transfer_partners", "gallery_image_urls", "amenity_highlights",
    "cuisine_type", "dietary_accommodations", "nearby_accommodation_ids",
    "must_order_items", "top_accommodation_ids", "top_dining_ids",
    "top_activity_ids", "location_packing_list_ids", "best_months_to_visit",
    "closest_airports", "activity_type", "included_in_cost",
    "required_gear_product_ids", "hub_airports", "best_points_to_use",
    "associated_destination_slugs", "destination_types", "travel_styles",
    "must_try_dishes", "recommended_card_ids",
}

BOOLEAN_META_FIELDS = {
    "kids_club_available", "is_all_inclusive", "waives_resort_fees_on_award", "has_club_lounge",
    "has_connecting_rooms", "has_dedicated_spa", "has_zero_entry_pool",
    "reservation_required", "is_family_friendly", "kids_menu_available",
    "visa_required_us_citizens", "is_stroller_friendly",
    "needs_advance_booking", "is_direct_flight", "is_active",
}

_thread_local = threading.local()
_tax_lock = threading.Lock()


def get_thread_session() -> requests.Session:
    sess = getattr(_thread_local, "session", None)
    if sess is None:
        sess = requests.Session()
        _thread_local.session = sess
    return sess


def request_with_retry(session: requests.Session, method: str, url: str, **kwargs) -> requests.Response:
    """Retry transient Cloud Run cold-start 502/503/504/429 responses up to 3 attempts."""
    last_exc = None
    for attempt in range(3):
        try:
            res = session.request(method, url, **kwargs)
            if res.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                return res
        except requests.RequestException as exc:
            last_exc = exc
            if attempt == 2:
                raise
        time.sleep(1.5 * (attempt + 1))
    if last_exc:
        raise last_exc
    raise RuntimeError(f"Exhausted retries for {url}")


def build_auth_headers():
    """Build Basic Auth headers from runtime WordPress credentials."""
    if not WP_USER or not WP_APP_PASS:
        raise ValueError("Missing WP_USER or WP_APP_PASS environment variable.")
    credentials = f"{WP_USER}:{WP_APP_PASS}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode("utf-8")
    return {
        "Authorization": f"Basic {encoded_credentials}",
        "Content-Type": "application/json",
    }


def slugify_term(name: str) -> str:
    """Match WordPress sanitize_title() behavior for ASCII taxonomy terms."""
    norm = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii")
    cleaned = norm.strip().lower().replace("&", "")
    cleaned = re.sub(r"['’ʻ`]", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    return cleaned


def slugify_clean(text: str, max_len: int = 65) -> str:
    """Convert any title/label to a clean, ASCII-normalized, hyphenated SEO slug (<= max_len)."""
    primary = re.split(r"\s*[:|–—]\s*|\s+-\s+", str(text or ""))[0].strip()
    norm = unicodedata.normalize("NFKD", primary).encode("ascii", "ignore").decode("ascii")
    cleaned = norm.strip().lower().replace("&", " and ")
    cleaned = re.sub(r"['’ʻ`]", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    cleaned = re.sub(r"-0\d+$", "", cleaned).strip("-")
    if len(cleaned) > max_len:
        trimmed = cleaned[:max_len].rsplit("-", 1)[0].strip("-")
        cleaned = trimmed or cleaned[:max_len].strip("-")
    return cleaned


AIRLINE_TITLE_LABELS = {
    "united": "United",
    "delta": "Delta",
    "american": "American",
    "southwest": "Southwest",
    "jetblue": "JetBlue",
    "alaska": "Alaska (Atmos Rewards)",
    "hawaiian": "Hawaiian (Atmos Rewards)",
    "aircanada": "Air Canada",
    "airfrance": "Air France",
    "klm": "KLM",
    "british": "British Airways",
    "virgin": "Virgin Atlantic",
    "iberia": "Iberia",
    "ana": "ANA",
    "jal": "Japan Airlines",
    "cathay": "Cathay Pacific",
    "singapore": "Singapore Airlines",
    "qatar": "Qatar Airways",
    "emirates": "Emirates",
    "airnz": "Air New Zealand",
    "qantas": "Qantas",
    "airtahiti": "Air Tahiti Nui",
}


def build_seo_slug(data: dict, post_type: str, bq_id: str) -> str:
    """Generate a clean, concise, hyphenated, non-duplicative SEO slug for any CPT."""
    raw_title = (
        data.get("post_title")
        or data.get("card_name")
        or data.get("airline_name")
        or ""
    )

    if post_type == "destinations":
        base = data.get("destination_name") or data.get("location_slug") or raw_title or re.sub(r"^dest_", "", bq_id)
        return slugify_clean(base) or slugify_term(bq_id)

    if post_type in ("accommodations", "dining", "activities"):
        name_slug = slugify_clean(raw_title)
        city_raw = data.get("destination_name") or data.get("city") or ""
        city_slug = slugify_clean(city_raw)
        if not name_slug:
            stripped = re.sub(r"^(acc|din|act)_", "", bq_id)
            name_slug = slugify_clean(stripped)
        elif city_slug and city_slug not in name_slug:
            name_slug = f"{name_slug}-{city_slug}"
        if len(name_slug) > 65:
            name_slug = name_slug[:65].rsplit("-", 1)[0].strip("-")
        return name_slug or slugify_term(bq_id)

    if post_type == "credit_cards":
        base = data.get("card_name") or raw_title or re.sub(r"^(card|cc)_", "", bq_id)
        return slugify_clean(base) or slugify_term(bq_id)

    if post_type == "airlines":
        base = data.get("airline_name") or raw_title or re.sub(r"^airline_", "", bq_id)
        return slugify_clean(base) or slugify_term(bq_id)

    if post_type == "flight_routes":
        orig = slugify_term(data.get("origin_airport_code") or "")
        dest = slugify_term(data.get("destination_airport_code") or "")
        air_id = re.sub(r"^airline_", "", str(data.get("airline_sync_id") or "")).strip()
        air_id = re.sub(r"_\d+$", "", air_id).strip()
        air = slugify_term(air_id)
        if orig and dest:
            return f"{orig}-to-{dest}-{air}" if air else f"{orig}-to-{dest}"
        return slugify_term(re.sub(r"^route_", "", bq_id)) or slugify_term(bq_id)

    return slugify_term(bq_id)


def serialize_meta_value(key, value):
    """Normalize BigQuery values to match WordPress REST meta schemas."""
    if value is None:
        if key in ARRAY_META_FIELDS:
            return []
        if key in BOOLEAN_META_FIELDS:
            return False
        return ""
    if isinstance(value, bool):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value if item is not None]
    return str(value)


def preload_taxonomy_terms(session: requests.Session, headers: dict, tax_rest_base: str) -> dict:
    """Fetch existing terms for a taxonomy into an in-memory cache keyed by (parent_id, slug)."""
    cache = {}
    page = 1
    while True:
        url = f"{WP_BASE_URL}/wp-json/wp/v2/{tax_rest_base}?per_page=100&page={page}"
        res = session.get(url, headers=headers, timeout=30)
        if res.status_code != 200:
            print(f"⚠️ Could not preload {tax_rest_base} page {page} ({res.status_code}): {res.text[:200]}")
            break
        batch = res.json()
        if not isinstance(batch, list) or not batch:
            break
        for term in batch:
            tid = int(term["id"])
            parent = int(term.get("parent") or 0)
            slug = str(term.get("slug") or "").lower()
            name_key = slugify_term(term.get("name") or "")
            if slug:
                cache[(parent, slug)] = tid
            if name_key:
                cache[(parent, name_key)] = tid
        total_pages = int(res.headers.get("X-WP-TotalPages", "1") or "1")
        if page >= total_pages:
            break
        page += 1
    print(f"Preloaded {len(set(cache.values()))} existing '{tax_rest_base}' terms.")
    return cache


def ensure_term(
    session: requests.Session,
    headers: dict,
    tax_rest_base: str,
    name: str,
    parent_id: int,
    cache: dict,
) -> int | None:
    """Thread-safe get-or-create for a single taxonomy term, caching by (parent_id, slug)."""
    clean_name = str(name or "").strip()
    if not clean_name:
        return None
    slug = slugify_term(clean_name)
    if not slug:
        return None

    key = (parent_id, slug)
    with _tax_lock:
        if key in cache:
            return cache[key]

        endpoint = f"{WP_BASE_URL}/wp-json/wp/v2/{tax_rest_base}"
        payload = {"name": clean_name, "slug": slug}
        if parent_id > 0:
            payload["parent"] = parent_id

        res = request_with_retry(session, "POST", endpoint, headers=headers, json=payload, timeout=30)
        if res.status_code in (200, 201):
            tid = int(res.json()["id"])
            cache[key] = tid
            print(f"  + Created {tax_rest_base} term '{clean_name}' (id={tid}, parent={parent_id})")
            return tid

        try:
            err_data = res.json()
            if err_data.get("code") == "term_exists":
                existing_id = err_data.get("data", {}).get("term_id")
                if existing_id:
                    tid = int(existing_id)
                    cache[key] = tid
                    return tid
        except Exception:
            pass

        print(f"⚠️ Failed to create {tax_rest_base} term '{clean_name}' ({res.status_code}): {res.text[:200]}")
        return None


def ensure_geo_terms(
    session: requests.Session,
    headers: dict,
    region: str,
    country: str,
    destination_name: str,
    geo_cache: dict,
) -> list[int]:
    """Ensure Region -> Country -> Destination hierarchy in geo_region and return term IDs."""
    term_ids = []
    region_clean = str(region or "").strip()
    country_clean = str(country or "").strip()
    dest_clean = str(destination_name or "").strip()

    region_id = 0
    if region_clean:
        rid = ensure_term(session, headers, "geo_region", region_clean, 0, geo_cache)
        if rid:
            region_id = rid
            term_ids.append(rid)

    country_id = region_id
    if country_clean:
        cid = ensure_term(session, headers, "geo_region", country_clean, region_id, geo_cache)
        if cid:
            country_id = cid
            if cid not in term_ids:
                term_ids.append(cid)

    if dest_clean and slugify_term(dest_clean) != slugify_term(country_clean):
        did = ensure_term(session, headers, "geo_region", dest_clean, country_id, geo_cache)
        if did and did not in term_ids:
            term_ids.append(did)

    return term_ids


def ensure_taxonomy_terms(
    session: requests.Session,
    headers: dict,
    tax_rest_base: str,
    types_list,
    term_cache: dict,
) -> list[int]:
    """Ensure flat taxonomy terms exist (with in-memory term ID caching) and return their term IDs."""
    if not types_list or not isinstance(types_list, (list, tuple)):
        return []
    term_ids = []
    for raw in types_list:
        label = str(raw or "").strip()
        if not label:
            continue
        tid = ensure_term(session, headers, tax_rest_base, label, 0, term_cache)
        if tid and tid not in term_ids:
            term_ids.append(tid)
    return term_ids


def ensure_destination_types(session: requests.Session, headers: dict, types_list, type_cache: dict) -> list[int]:
    return ensure_taxonomy_terms(session, headers, "destination_type", types_list, type_cache)


def ensure_activity_types(session: requests.Session, headers: dict, types_list, act_type_cache: dict) -> list[int]:
    return ensure_taxonomy_terms(session, headers, "activity_type", types_list, act_type_cache)


CANONICAL_TRAVEL_STYLE_SET = {
    "Beach & Tropical", "Outdoors & Adventure", "Ski & Winter Sports",
    "City Breaks", "Romantic Getaways", "Family Vacations",
    "Wellness & Retreats", "Cultural & Historical", "All-Inclusive & Cruises",
}

CANONICAL_ACTIVITY_TYPE_SET = {
    "Active & Adventure", "Kids & Family", "Wellness & Relaxation",
    "Culture & History", "Food & Nightlife", "Classes & Lessons",
}


def derive_travel_styles_for_row(data: dict, post_type: str) -> list[str]:
    existing = [str(x).strip() for x in (data.get("travel_styles") or []) if str(x).strip() in CANONICAL_TRAVEL_STYLE_SET]
    if existing:
        return existing
    dtypes = {str(x).strip().lower() for x in (data.get("destination_types") or []) if x}
    blob = f"{data.get('post_title') or ''} {data.get('content_intro_vibe') or ''} {data.get('weather_vibe') or ''} {data.get('category_tier') or ''}".lower()
    styles = []

    def add(s: str) -> None:
        if s not in styles:
            styles.append(s)

    if post_type == "accommodations":
        adults_only = any(t in blob for t in ("adults-only", "adults only", "hyatt zilara", "secrets "))
        if (not adults_only) and (data.get("is_family_friendly") or data.get("kids_club_available") or data.get("has_connecting_rooms") or data.get("has_zero_entry_pool")):
            add("Family Vacations")
        if data.get("is_all_inclusive") or any(t in blob for t in ("all-inclusive", "full-board", "hyatt ziva", "hyatt zilara", "secrets ", "alila ventana")):
            add("All-Inclusive & Cruises")
        if data.get("has_dedicated_spa") or "resort & wellness" in dtypes:
            add("Wellness & Retreats")
    else:
        if "family favorite" in dtypes:
            add("Family Vacations")
        if "resort & wellness" in dtypes:
            add("Wellness & Retreats")

    if "beach & island" in dtypes or any(t in blob for t in ("beachfront", "oceanfront", "overwater", "lagoon", "coral reef")):
        add("Beach & Tropical")
    if "nature & parks" in dtypes or any(t in blob for t in ("national park", "hiking", "fjord", "redwood", "glacier")):
        add("Outdoors & Adventure")
    if "mountain & ski" in dtypes or any(t in blob for t in ("ski", "alpine", "winter sports")):
        add("Ski & Winter Sports")
    if "major city" in dtypes or "food & wine" in dtypes:
        add("City Breaks")
    if any(t in blob for t in ("honeymoon", "romantic", "overwater", "cliffside", "palace", "park hyatt", "st. regis", "waldorf astoria", "ritz-carlton")):
        add("Romantic Getaways")
    if "cultural & historic" in dtypes or any(t in blob for t in ("temple", "palace", "museum", "heritage", "historic")):
        add("Cultural & Historical")

    return styles or ["City Breaks"]


def derive_activity_types_for_row(data: dict) -> list[str]:
    raw_list = [str(x).strip() for x in (data.get("activity_type") or []) if str(x).strip()]
    if raw_list and all(x in CANONICAL_ACTIVITY_TYPE_SET for x in raw_list):
        return raw_list[:2]
    raw_low = " | ".join(raw_list).lower()
    blob = f"{data.get('post_title') or ''} {data.get('content_review') or ''} {data.get('insider_tips') or ''}".lower()
    inten = str(data.get("intensity_level") or "").strip().lower()
    out = []

    def add(c: str) -> None:
        if c not in out:
            out.append(c)

    if any(k in blob or k in raw_low for k in ("class", "lesson", "workshop", "tea ceremony", "masterclass")):
        add("Classes & Lessons")
    if any(k in blob or k in raw_low for k in ("spa", "onsen", "thermal", "hot spring", "hammam", "wellness", "relax", "sunset sail")):
        add("Wellness & Relaxation")
    if any(k in raw_low for k in ("food", "drink", "nightlife", "show")) or any(k in blob for k in ("street food", "night market", "food tour", "tasting", "rooftop", "dinner show")):
        add("Food & Nightlife")
    if any(k in raw_low for k in ("family", "kids")) or ((data.get("is_family_friendly") or data.get("is_stroller_friendly")) and any(k in blob for k in ("kids", "family", "aquarium", "zoo", "theme park", "dollywood", "disney", "universal"))):
        add("Kids & Family")
    if any(k in raw_low for k in ("outdoor", "nature", "active", "adventure")) or inten == "active" or any(k in blob for k in ("hike", "trail", "snorkel", "dive", "kayak", "glacier", "fjord", "safari", "whale")):
        add("Active & Adventure")
    if any(k in raw_low for k in ("museum", "culture", "history", "tour")) or any(k in blob for k in ("museum", "palace", "temple", "shrine", "cathedral", "mosque", "castle", "heritage", "historic")):
        add("Culture & History")

    return (out or ["Culture & History"])[:2]


def sanitize_photo_attribution(raw_credit: str, credit_url: str = "", hero_url: str = "") -> str:
    cleaned = re.sub(r'<[^>]+display\s*:\s*none[^>]*>.*?</[a-z0-9]+>', ' ', str(raw_credit or ''), flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", cleaned)
    txt = re.sub(r"\s+", " ", html_lib.unescape(txt)).strip()
    words = txt.split(" ")
    if len(words) >= 2 and len(words) % 2 == 0 and words[: len(words) // 2] == words[len(words) // 2 :]:
        txt = " ".join(words[: len(words) // 2])
    if len(txt) >= 6 and len(txt) % 2 == 0 and txt[: len(txt) // 2] == txt[len(txt) // 2 :]:
        txt = txt[: len(txt) // 2]
    if not txt:
        return ""
    is_wiki = (
        "wikimedia.org" in str(credit_url or "").lower()
        or "wikimedia.org" in str(hero_url or "").lower()
        or "wikimedia" in txt.lower()
        or "wikipedia" in txt.lower()
        or "wikivoyage" in txt.lower()
    )
    lic = ""
    lic_match = re.search(
        r"\(((?:CC\s*BY(?:-SA)?(?:\s*[0-9.]+)?(?:\s+[a-z]{2,3})?|CC0(?:\s*1\.0)?|Public\s+domain|PD-[A-Za-z0-9-]+|CC))\)",
        txt,
        flags=re.I,
    )
    if lic_match:
        lic = re.sub(r"\s+", " ", lic_match.group(1)).strip()
        if lic.lower() == "public domain" or lic.lower().startswith("pd-"):
            lic = "Public Domain"
        txt = txt.replace(lic_match.group(0), " ")
    txt = re.sub(r"^Photo\s+by\s+", "", txt, flags=re.I)
    m_up = re.search(r"Original\s+uploader\s+was\s+(.+?)\s+at\s+[a-z0-9._-]+", txt, flags=re.I)
    if m_up:
        txt = m_up.group(1)
    txt = re.sub(r"^\(WT-[a-z-]+\)\s*", "", txt, flags=re.I)
    txt = re.sub(r"\s+at\s+(?:[a-z]{2,3}\.)?(?:wikipedia|wikivoyage|wikimedia)(?:\.org)?\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\s+at\s+English\s+(?:Wikipedia|Wikivoyage)\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\b(?:Camera|Object)\s+location.*$", "", txt, flags=re.I)
    txt = re.sub(r"\bTransferred\s+from\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\(\s*user:[^)]+\)", "", txt, flags=re.I)
    txt = re.sub(r",?\s*\bUser:\s*[A-Za-z0-9._-]+", "", txt, flags=re.I)
    txt = re.sub(r"\(\s*(?:talk|contribs|unsigned|Flickr|Own\s+work)\s*\)", "", txt, flags=re.I)
    txt = re.sub(r"\b(?:Own\s+work(?:\s+by)?|Self-photographed)\b", "", txt, flags=re.I)
    txt = re.sub(r"\b\d{4}-\d{2}-\d{2}(?:\s+\d{2}:\d{2}(?::\d{2})?)?\b", "", txt)
    txt = re.sub(r"\b\d{1,2}:\d{2}(?:,\s*\d{1,2}\s+[A-Za-z]+\s+\d{4})?\b", "", txt)
    txt = re.sub(r"(?:\s*(?:/|\||-|–|—)?\s*(?:via\s+)?\(?\s*Wikimedia\s+Commons\s*\)?)+", "", txt, flags=re.I)
    txt = re.sub(r"\s+on\s+Unsplash\s*$", "", txt, flags=re.I)
    txt = re.sub(r"^User:\s*", "", txt.strip(), flags=re.I)
    txt = re.sub(r"^User\s+(?=[A-Z0-9_])", "", txt.strip())
    txt = re.sub(r"\s+from\s+[A-Z][A-Za-z .,-]{3,35}$", "", txt.strip())
    txt = re.sub(r"\s+", " ", txt).strip(" \t\n\r,;:/|-–—()")
    if is_wiki:
        if not txt or txt.lower() in ("wikimedia", "commons", "wikimedia commons", "unknown", "unknown author"):
            txt = "Wikimedia Contributor"
        if len(txt) > 42:
            txt = txt[:40].rstrip() + "…"
        return f"{txt} ({lic or 'CC BY-SA'}) via Wikimedia Commons"
    return txt or "Unsplash Photographer"


def sync_row_to_wp(
    row_data,
    post_type: str,
    headers: dict,
    geo_cache: dict,
    type_cache: dict,
    travel_style_cache: dict,
    act_type_cache: dict,
    dest_types_by_slug: dict,
):
    """Handles the Create or Update logic for a single row."""
    session = get_thread_session()
    data = dict(row_data)

    bq_id = data.get("bq_sync_id") or data.get("route_id") or data.get("airline_code")
    if not bq_id:
        print(f"⚠️ Skipping row without unique ID in {post_type}")
        return False
    bq_id = str(bq_id)

    loc_slug = str(data.get("location_slug") or "").strip().lower()
    if post_type in GEO_POST_TYPES and not data.get("destination_types") and loc_slug in dest_types_by_slug:
        data["destination_types"] = dest_types_by_slug[loc_slug]
    if post_type in ("destinations", "accommodations"):
        data["travel_styles"] = derive_travel_styles_for_row(data, post_type)
    elif post_type == "activities":
        data["activity_type"] = derive_activity_types_for_row(data)
    if data.get("photo_credit_name"):
        data["photo_credit_name"] = sanitize_photo_attribution(
            data.get("photo_credit_name") or "",
            data.get("photo_credit_url") or "",
            data.get("hero_image_url") or "",
        )
    if post_type == "dining" and "reservation_platform" in data:
        rp = str(data.get("reservation_platform") or "").strip().lower()
        data["reservation_platform"] = rp if rp in ("resy", "tock", "opentable", "direct") else ""

    post_title = (
        data.get("post_title")
        or data.get("card_name")
        or data.get("airline_name")
    )
    if post_type == "flight_routes" and not post_title:
        orig_code = str(data.get("origin_airport_code") or "").strip().upper()
        dest_code = str(data.get("destination_airport_code") or "").strip().upper()
        orig_city = re.split(r"\s*\(", str(data.get("origin_city_name") or orig_code))[0].strip()
        dest_city = re.split(r"\s*\(", str(data.get("destination_city_name") or dest_code))[0].strip()
        air_key = re.sub(r"^airline_|_\d+$", "", str(data.get("airline_sync_id") or "")).strip().lower()
        carrier_lbl = AIRLINE_TITLE_LABELS.get(air_key, air_key.title())
        carrier_seg = f" {carrier_lbl}" if carrier_lbl else ""
        if orig_code and dest_code:
            post_title = f"{orig_city} ({orig_code}) to {dest_city} ({dest_code}){carrier_seg} Award Flight Guide"
    if not post_title:
        post_title = bq_id.replace('_', ' ').title()
    seo_slug = build_seo_slug(data, post_type, bq_id)
    wp_payload = {
        "title": str(post_title),
        "status": "publish",
        "slug": seo_slug,
        "meta": {key: serialize_meta_value(key, value) for key, value in data.items()},
    }

    if post_type in GEO_POST_TYPES:
        geo_ids = ensure_geo_terms(
            session,
            headers,
            data.get("region") or "",
            data.get("country") or "",
            data.get("destination_name") or "",
            geo_cache,
        )
        if geo_ids:
            wp_payload["geo_region"] = geo_ids

        type_ids = ensure_destination_types(
            session,
            headers,
            data.get("destination_types") or [],
            type_cache,
        )
        if type_ids:
            wp_payload["destination_type"] = type_ids

    if post_type in ("destinations", "accommodations"):
        style_ids = ensure_taxonomy_terms(
            session,
            headers,
            "travel_style",
            data.get("travel_styles") or [],
            travel_style_cache,
        )
        if style_ids:
            wp_payload["travel_style"] = style_ids

    if post_type == "activities":
        act_type_ids = ensure_activity_types(
            session,
            headers,
            data.get("activity_type") or [],
            act_type_cache,
        )
        if act_type_ids:
            wp_payload["activity_type"] = act_type_ids

    endpoint = f"{WP_BASE_URL}/wp-json/wp/v2/{post_type}"

    try:
        # 1. Primary lookup by exact bq_sync_id meta (via REST filter in functions.php)
        existing = []
        for lookup_url in (
            f"{endpoint}?bq_sync_id={bq_id}&status=any",
            f"{endpoint}?slug={seo_slug}&status=any",
            f"{endpoint}?slug={bq_id}&status=any",
        ):
            search_res = request_with_retry(session, "GET", lookup_url, headers=headers, timeout=30)
            if search_res.status_code != 200:
                print(f"❌ ERROR looking up {bq_id} ({search_res.status_code}): {search_res.text[:200]}")
                return False
            batch = search_res.json()
            if isinstance(batch, list) and len(batch) > 0:
                existing = batch
                break

        if existing:
            wp_id = existing[0]['id']
            res = request_with_retry(session, "POST", f"{endpoint}/{wp_id}", headers=headers, json=wp_payload, timeout=30)
            action = "UPDATED"
        else:
            res = request_with_retry(session, "POST", endpoint, headers=headers, json=wp_payload, timeout=30)
            action = "CREATED"

        if res.status_code in [200, 201]:
            return True

        print(f"❌ ERROR on {bq_id}: {res.text[:250]}")
        return False

    except Exception as e:
        print(f"⚠️ Connection Error on {bq_id}: {str(e)}")
        return False


@functions_framework.http
def sync_bq_to_wp(request):
    """Master Sync function for all travel tables (concurrent per table)."""
    try:
        headers = build_auth_headers()
    except ValueError as e:
        return {"status": "Error", "message": str(e)}, 500

    client = bigquery.Client(project=PROJECT_ID)
    init_session = requests.Session()

    geo_cache = preload_taxonomy_terms(init_session, headers, "geo_region")
    type_cache = preload_taxonomy_terms(init_session, headers, "destination_type")
    travel_style_cache = preload_taxonomy_terms(init_session, headers, "travel_style")
    act_type_cache = preload_taxonomy_terms(init_session, headers, "activity_type")

    dest_types_by_slug = {}
    try:
        dt_query = (
            f"SELECT LOWER(TRIM(location_slug)) AS norm_slug, destination_types "
            f"FROM `{PROJECT_ID}.{DATASET_ID}.destinations` "
            f"WHERE location_slug IS NOT NULL"
        )
        for r in client.query(dt_query).result():
            if r["norm_slug"] and r["destination_types"]:
                dest_types_by_slug[r["norm_slug"]] = list(r["destination_types"])
    except Exception as e:
        print(f"⚠️ Could not preload destination_types map: {e}")

    sync_map = {
        'destinations': 'destinations',
        'accommodations': 'accommodations',
        'dining': 'dining',
        'activities': 'activities',
        'airlines': 'airlines',
        'flight_routes': 'flight_routes',
        'credit_cards': 'credit_cards',
    }

    # Optional targeted sync: ?table=accommodations or ?tables=accommodations,destinations
    # Optional ID filter: ?ids=acc_1,acc_2 or JSON body {"ids": ["acc_1", "acc_2"]}
    requested_tables = None
    requested_ids = set()
    try:
        raw_t = request.args.get("tables") or request.args.get("table")
        if raw_t:
            requested_tables = [t.strip().lower() for t in str(raw_t).split(",") if t.strip()]
        raw_ids = request.args.get("ids")
        if raw_ids:
            requested_ids.update(i.strip() for i in str(raw_ids).split(",") if i.strip())
        body_json = request.get_json(silent=True) or {}
        if isinstance(body_json, dict):
            if not requested_tables and body_json.get("tables"):
                bt = body_json["tables"]
                requested_tables = [str(x).strip().lower() for x in (bt if isinstance(bt, list) else str(bt).split(",")) if str(x).strip()]
            if body_json.get("ids") and isinstance(body_json["ids"], list):
                requested_ids.update(str(i).strip() for i in body_json["ids"] if str(i).strip())
    except Exception:
        pass

    if requested_tables:
        sync_map = {k: v for k, v in sync_map.items() if k in requested_tables}
        if not sync_map:
            return {"status": "Error", "message": f"No valid tables matched: {requested_tables}"}, 400

    summary = {}
    has_errors = False

    for table_name, wp_post_type in sync_map.items():
        print(f"--- Starting Sync: {table_name} ---")
        query = f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{table_name}`"

        try:
            rows = [dict(r) for r in client.query(query).result()]
            if requested_ids:
                rows = [
                    r for r in rows
                    if str(r.get("bq_sync_id") or r.get("route_id") or r.get("airline_code") or "") in requested_ids
                ]
                if not rows:
                    summary[table_name] = "Skipped (0 matching ids)"
                    continue
            success_count = 0
            error_count = 0
            with concurrent.futures.ThreadPoolExecutor(max_workers=SYNC_WORKERS) as executor:
                futs = [
                    executor.submit(
                        sync_row_to_wp,
                        row,
                        wp_post_type,
                        headers,
                        geo_cache,
                        type_cache,
                        travel_style_cache,
                        act_type_cache,
                        dest_types_by_slug,
                    )
                    for row in rows
                ]
                for fut in concurrent.futures.as_completed(futs):
                    if fut.result():
                        success_count += 1
                    else:
                        error_count += 1
            if error_count > 0:
                has_errors = True
            summary[table_name] = f"Synced {success_count} records ({error_count} failed)"
            print(f"  -> {table_name}: {summary[table_name]}")

            if table_name == "flight_routes" and not requested_ids and request.args.get("prune_orphans") == "1":
                live_rids = {str(r.get("route_id") or "") for r in rows if r.get("route_id")}
                sess = get_thread_session()
                pruned = 0
                pg = 1
                to_delete = []
                while True:
                    res = request_with_retry(
                        sess,
                        "GET",
                        f"{WP_BASE_URL}/wp-json/wp/v2/flight_routes?per_page=100&page={pg}&status=any",
                        headers=headers,
                        timeout=30,
                    )
                    if res.status_code != 200:
                        break
                    batch = res.json()
                    if not isinstance(batch, list) or not batch:
                        break
                    for item in batch:
                        meta = item.get("meta") or {}
                        rid = str(meta.get("route_id") or meta.get("bq_sync_id") or "").strip()
                        if rid and rid not in live_rids:
                            to_delete.append((item["id"], rid))
                    if len(batch) < 100:
                        break
                    pg += 1
                for wp_id, rid in to_delete:
                    dres = request_with_retry(
                        sess,
                        "DELETE",
                        f"{WP_BASE_URL}/wp-json/wp/v2/flight_routes/{wp_id}?force=true",
                        headers=headers,
                        timeout=20,
                    )
                    if dres.status_code in (200, 204):
                        pruned += 1
                summary["flight_routes_pruned"] = pruned
                print(f"  -> Pruned {pruned} obsolete flight_routes from WordPress.")
        except Exception as e:
            has_errors = True
            summary[table_name] = f"Table Error: {str(e)}"

    # Flush WordPress transient caches + rewrite rules via theme REST endpoint
    try:
        flush_res = request_with_retry(
            init_session,
            "POST",
            f"{WP_BASE_URL}/wp-json/funna/v1/cache-flush",
            headers=headers,
            timeout=20,
        )
        summary["wp_cache_flush"] = flush_res.status_code
    except Exception as e:
        summary["wp_cache_flush"] = f"skipped ({e})"

    # Optional Cloudflare edge cache purge when CF_ZONE_ID & CF_API_TOKEN are configured
    cf_zone = os.environ.get("CF_ZONE_ID", "").strip()
    cf_token = os.environ.get("CF_API_TOKEN", "").strip()
    if cf_zone and cf_token:
        try:
            cf_res = init_session.post(
                f"https://api.cloudflare.com/client/v4/zones/{cf_zone}/purge_cache",
                headers={
                    "Authorization": f"Bearer {cf_token}",
                    "Content-Type": "application/json",
                },
                json={"purge_everything": True},
                timeout=20,
            )
            summary["cloudflare_purge"] = cf_res.status_code
        except Exception as e:
            summary["cloudflare_purge"] = f"error ({e})"

    status_code = 500 if has_errors else 200
    return {"status": "Complete with errors" if has_errors else "Complete", "details": summary}, status_code
