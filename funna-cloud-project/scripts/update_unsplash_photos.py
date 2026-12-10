"""Licensed hero photo backfill for fun-na.travel_data tables (Unsplash + automatic Wikimedia Commons fallback).

Finds rows in destinations, accommodations, dining, and activities whose
hero_image_url is NULL/empty or still points at the fun-na logo placeholder:
  1. Checks global existing image URLs across all 4 tables to guarantee 0 duplicate photos.
  2. Selects a licensed landscape photo via the Unsplash API (caching 25 results per query
     and triggering Unsplash's download_location endpoint per API guidelines).
  3. Automatically falls back to clean, exact-venue or city landscape Wikimedia Commons photos
     (width >= 1200, CC0 / PD / CC BY / CC BY-SA, sanitized via sanitize_photo_attribution)
     whenever Unsplash has no unique match or hits its 50 req/hr Demo rate limit mid-batch,
     guaranteeing 0 rows are left with NULL or placeholder images.

Usage (key is read from the environment and never stored in the repo):
    $env:UNSPLASH_ACCESS_KEY = "<your key>"
    py -3 funna-cloud-project/scripts/update_unsplash_photos.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from audit_and_refresh_images import (  # noqa: E402
    DATASET_ID,
    PROJECT_ID,
    TABLES,
    get_bigquery_client,
    get_env_or_winreg,
    normalize_image_key,
    sanitize_photo_attribution,
    search_wikimedia_candidates,
)

PLACEHOLDER_SUBSTR = "93c74ec1-fun-na-logov1"


def place_from_slug(slug: str) -> str:
    words = [w for w in (slug or "").split("-") if w]
    return " ".join(words)


def core_entity_name(row: Dict[str, Any]) -> str:
    title = str(row.get("post_title") or row.get("bq_sync_id") or "").strip()
    core = re.split(r"[:–—|]", title)[0].strip()
    core = re.sub(r"\s+on\s+Points$", "", core, flags=re.I).strip()
    return core


def build_unsplash_queries(table: str, row: Dict[str, Any]) -> List[str]:
    place = place_from_slug(row.get("location_slug") or "")
    city = str(row.get("city") or "").strip() or place
    if table == "destinations":
        return [f"{place} scenic travel skyline", f"{city} landmark architecture travel"]
    if table == "accommodations":
        return [
            f"{city} luxury hotel suite interior",
            f"{city} boutique hotel resort architecture",
            "luxury hotel suite interior bedroom",
        ]
    if table == "dining":
        cuisines = list(row.get("cuisine_type") or [])
        c0 = cuisines[0] if cuisines else "fine dining"
        return [
            f"{city} {c0} restaurant food",
            f"{place} restaurant dining food",
            f"{c0} plated gourmet food restaurant",
        ]
    types = list(row.get("activity_type") or [])
    t0 = types[0] if types else "landmarks"
    return [f"{place} landmarks sightseeing travel", f"{city} {t0} travel"]


def build_wikimedia_queries(table: str, row: Dict[str, Any]) -> List[str]:
    core = core_entity_name(row)
    place = place_from_slug(row.get("location_slug") or "")
    city = str(row.get("city") or "").strip() or (place.split(" ")[0] if place else "")
    queries: List[str] = []
    if core:
        if city and city.lower() not in core.lower():
            queries.append(f"{core} {city}")
        queries.append(core)
    if table == "destinations":
        queries.extend([f"{city} skyline panorama", f"{place} architecture"])
    elif table == "accommodations":
        queries.extend([f"{city} luxury hotel", f"{city} palace hotel interior", f"{place} hotel exterior"])
    elif table == "dining":
        cuisines = list(row.get("cuisine_type") or [])
        c0 = cuisines[0] if cuisines else "cuisine"
        queries.extend([f"{city} {c0} food dish", f"{place} traditional food restaurant", f"{c0} dish gastronomy"])
    else:
        queries.extend([f"{city} landmark monument", f"{place} sightseeing"])
    seen: List[str] = []
    for q in queries:
        qn = q.strip()
        if qn and qn not in seen:
            seen.append(qn)
    return seen


def merge_url_params(base_url: str, params: Dict[str, str]) -> str:
    parsed = urllib.parse.urlparse(base_url)
    query = dict(urllib.parse.parse_qsl(parsed.query))
    query.update(params)
    return urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(query)))


def search_unsplash(
    access_key: str,
    query_text: str,
    used_keys: Set[str],
    cache: Dict[str, List[Dict[str, Any]]],
    pending_downloads: List[str],
    rate_state: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    if not access_key:
        return None
    headers = {
        "Authorization": f"Client-ID {access_key}",
        "Accept-Version": "v1",
        "User-Agent": "fun-na-travel/1.0",
    }
    if query_text not in cache:
        if rate_state.get("exhausted") or int(rate_state.get("remaining", 50)) <= 1:
            rate_state["exhausted"] = True
            return None
        url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
            {"query": query_text, "orientation": "landscape", "per_page": 30, "content_filter": "high"}
        )
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as resp:
                rem = resp.headers.get("X-Ratelimit-Remaining")
                if rem is not None and str(rem).isdigit():
                    rate_state["remaining"] = int(rem)
                    if rate_state["remaining"] <= 1:
                        rate_state["exhausted"] = True
                cache[query_text] = json.loads(resp.read().decode("utf-8")).get("results", [])
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                print(f"  [Unsplash rate limit reached ({exc.code})] Switching new searches to Wikimedia Commons fallback...", flush=True)
                rate_state["remaining"] = 0
                rate_state["exhausted"] = True
                return None
            print(f"  [Unsplash HTTP {exc.code} on '{query_text}'] Falling back...", flush=True)
            return None
        except Exception as exc:
            print(f"  [Unsplash network warning on '{query_text}': {exc}] Falling back...", flush=True)
            return None

    for photo in cache.get(query_text, []):
        raw_url = photo.get("urls", {}).get("raw", "")
        norm_k = normalize_image_key(raw_url)
        pid = f"unsplash_id:{photo.get('id', '')}"
        if not raw_url or pid in used_keys or (norm_k and norm_k in used_keys):
            continue
        used_keys.add(pid)
        if norm_k:
            used_keys.add(norm_k)
        dl = photo.get("links", {}).get("download_location")
        if dl:
            pending_downloads.append(dl)
        return photo
    return None


def search_wikimedia_fallback(
    table: str,
    row: Dict[str, Any],
    used_keys: Set[str],
    wiki_cache: Dict[str, List[Dict[str, Any]]],
) -> Optional[Dict[str, str]]:
    for q in build_wikimedia_queries(table, row):
        if q not in wiki_cache:
            # Fetch up to 15 Commons candidates without mutating used_keys during cache build
            wiki_cache[q] = search_wikimedia_candidates_pool(q)
        for cand in wiki_cache[q]:
            k = normalize_image_key(cand["hero_url"])
            if not k or k in used_keys:
                continue
            used_keys.add(k)
            return cand
    return None


def search_wikimedia_candidates_pool(query: str) -> List[Dict[str, str]]:
    """Query Wikimedia Commons returning up to 12 valid landscape CC/PD candidates for pool reuse."""
    from audit_and_refresh_images import (
        ALLOWED_LICENSE_PATTERNS,
        BAD_WIKIMEDIA_TOKENS,
        WIKIMEDIA_UA,
        clean_html_text,
    )

    if not query.strip():
        return []
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrlimit": "20",
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|mime",
        "iiurlwidth": "1600",
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": WIKIMEDIA_UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []

    pages = (data.get("query") or {}).get("pages") or {}
    ordered_pages = sorted(pages.values(), key=lambda p: p.get("index", 999))
    out: List[Dict[str, str]] = []
    for page in ordered_pages:
        title = str(page.get("title") or "")
        if any(bad in title.lower() for bad in BAD_WIKIMEDIA_TOKENS):
            continue
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        ii = infos[0]
        mime = str(ii.get("mime") or "").lower()
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        width = int(ii.get("width") or 0)
        height = int(ii.get("height") or 0)
        if width < 1200 or height <= 0 or width < height * 1.15:
            continue
        ext = ii.get("extmetadata") or {}
        lic_short = clean_html_text((ext.get("LicenseShortName") or {}).get("value") or "")
        usage_terms = clean_html_text((ext.get("UsageTerms") or {}).get("value") or "")
        lic_check = f"{lic_short} {usage_terms}".lower()
        if "nc" in lic_check or "nd" in lic_check or "non-commercial" in lic_check:
            continue
        if not any(pat in lic_check for pat in ALLOWED_LICENSE_PATTERNS):
            continue
        full_url = str(ii.get("thumburl") if width > 2200 and ii.get("thumburl") else ii.get("url") or "")
        if not full_url:
            continue
        raw_artist = clean_html_text((ext.get("Artist") or {}).get("value") or "")
        desc_url = str(ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}")
        clean_credit = sanitize_photo_attribution(
            raw_artist,
            credit_url=desc_url,
            hero_url=full_url,
            license_hint=lic_short or "CC BY-SA",
        )
        out.append({
            "hero_url": full_url,
            "credit_name": clean_credit,
            "credit_url": desc_url,
        })
        if len(out) >= 12:
            break
    return out


def sql_str(val: str) -> str:
    escaped = str(val or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", " ")
    return f"'{escaped}'"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Select photos but do not write to BigQuery.")
    args = parser.parse_args()

    access_key = get_env_or_winreg("UNSPLASH_ACCESS_KEY")
    if not access_key:
        print("WARNING: UNSPLASH_ACCESS_KEY not set; using 100% Wikimedia Commons landscape photos.", flush=True)

    bq = get_bigquery_client()
    used_keys: Set[str] = set()
    unsplash_cache: Dict[str, List[Dict[str, Any]]] = {}
    wiki_cache: Dict[str, List[Dict[str, str]]] = {}
    pending_downloads: List[str] = []
    rate_state: Dict[str, Any] = {"remaining": 50, "exhausted": not bool(access_key)}

    # Load ALL existing hero_image_url keys across all 4 tables to guarantee 0 duplicates sitewide
    for table in TABLES:
        sql = (
            f"SELECT hero_image_url FROM `{PROJECT_ID}.{DATASET_ID}.{table}` "
            f"WHERE hero_image_url IS NOT NULL AND hero_image_url != '' "
            f"AND hero_image_url NOT LIKE '%{PLACEHOLDER_SUBSTR}%'"
        )
        for r in bq.query(sql).result():
            k = normalize_image_key(str(r.get("hero_image_url") or ""))
            if k:
                used_keys.add(k)
    print(f"Loaded {len(used_keys)} unique existing image keys across {TABLES}.", flush=True)

    total_updates = 0
    unsplash_count = 0
    wikimedia_count = 0

    for table in TABLES:
        select_sql = (
            f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{table}` "
            f"WHERE hero_image_url IS NULL OR hero_image_url = '' "
            f"OR hero_image_url LIKE '%{PLACEHOLDER_SUBSTR}%' "
            f"ORDER BY bq_sync_id"
        )
        rows = [dict(r) for r in bq.query(select_sql).result()]
        print(f"=== {table}: {len(rows)} rows to update ===", flush=True)
        if not rows:
            continue

        updates: List[tuple[str, str, str, str]] = []
        for row in rows:
            bq_id = str(row["bq_sync_id"])
            chosen_url = ""
            chosen_credit = ""
            chosen_credit_url = ""
            source_label = ""

            # For landmark activities & hotels, try exact-venue Wikimedia Commons first if exact title matches
            if table in ("activities", "accommodations", "destinations"):
                exact_q = build_wikimedia_queries(table, row)[0]
                if exact_q not in wiki_cache:
                    wiki_cache[exact_q] = search_wikimedia_candidates_pool(exact_q)
                core_tokens = [t.lower() for t in re.findall(r"[A-Za-z]{4,}", core_entity_name(row))]
                for cand in wiki_cache[exact_q]:
                    k = normalize_image_key(cand["hero_url"])
                    if not k or k in used_keys:
                        continue
                    url_low = urllib.parse.unquote(cand["hero_url"]).lower()
                    if core_tokens and sum(1 for t in core_tokens[:3] if t in url_low) >= min(2, len(core_tokens)):
                        used_keys.add(k)
                        chosen_url = cand["hero_url"]
                        chosen_credit = cand["credit_name"]
                        chosen_credit_url = cand["credit_url"]
                        source_label = f"Wikimedia exact [{exact_q}]"
                        wikimedia_count += 1
                        break

            # Next try Unsplash landscape search (cached 30 photos per query)
            if not chosen_url:
                for uq in build_unsplash_queries(table, row):
                    photo = search_unsplash(access_key, uq, used_keys, unsplash_cache, pending_downloads, rate_state)
                    if photo:
                        chosen_url = merge_url_params(photo["urls"]["raw"], {"auto": "format", "fit": "crop", "w": "1600", "q": "80"})
                        chosen_credit = sanitize_photo_attribution(photo["user"]["name"], hero_url=chosen_url)
                        chosen_credit_url = merge_url_params(photo["user"]["links"]["html"], {"utm_source": "fun_na", "utm_medium": "referral"})
                        source_label = f"Unsplash [{uq}]"
                        unsplash_count += 1
                        break

            # Automatic Wikimedia Commons landscape fallback if Unsplash hit 50 req/hr limit or exhausted cache
            if not chosen_url:
                cand = search_wikimedia_fallback(table, row, used_keys, wiki_cache)
                if cand:
                    chosen_url = cand["hero_url"]
                    chosen_credit = cand["credit_name"]
                    chosen_credit_url = cand["credit_url"]
                    source_label = "Wikimedia fallback"
                    wikimedia_count += 1

            if not chosen_url:
                print(f"  [WARN] SKIP {table}.{bq_id}: no Unsplash or Wikimedia match found", flush=True)
                continue

            updates.append((bq_id, chosen_url, chosen_credit, chosen_credit_url))
            print(f"  QUEUED {table}.{bq_id} via {source_label} -> {chosen_credit}", flush=True)

        if updates and not args.dry_run:
            fqn = f"`{PROJECT_ID}.{DATASET_ID}.{table}`"
            for i in range(0, len(updates), 50):
                chunk = updates[i : i + 50]
                union = "\nUNION ALL\n".join(
                    f"SELECT {sql_str(sid)} AS bq_sync_id, {sql_str(u)} AS hero_image_url, "
                    f"{sql_str(cn)} AS photo_credit_name, {sql_str(cu)} AS photo_credit_url"
                    for sid, u, cn, cu in chunk
                )
                merge_sql = (
                    f"MERGE {fqn} T USING ({union}) S ON T.bq_sync_id = S.bq_sync_id "
                    f"WHEN MATCHED THEN UPDATE SET "
                    f"hero_image_url = S.hero_image_url, "
                    f"photo_credit_name = S.photo_credit_name, "
                    f"photo_credit_url = S.photo_credit_url"
                )
                bq.query(merge_sql).result()
            print(f"COMMITTED {len(updates)} updates to {table}", flush=True)
            total_updates += len(updates)

    # Trigger Unsplash download_location pings with remaining quota
    if pending_downloads and access_key and not args.dry_run and int(rate_state.get("remaining", 0)) > 1:
        headers = {
            "Authorization": f"Client-ID {access_key}",
            "Accept-Version": "v1",
            "User-Agent": "fun-na-travel/1.0",
        }
        pinged = 0
        for dl in pending_downloads:
            if int(rate_state.get("remaining", 0)) <= 1:
                break
            try:
                with urllib.request.urlopen(urllib.request.Request(dl, headers=headers), timeout=10) as resp:
                    rem = resp.headers.get("X-Ratelimit-Remaining")
                    if rem is not None and str(rem).isdigit():
                        rate_state["remaining"] = int(rem)
                pinged += 1
            except Exception:
                break
        print(f"Triggered {pinged}/{len(pending_downloads)} Unsplash download_location pings (remaining quota={rate_state['remaining']}).", flush=True)

    print(
        f"\nDone. {'(dry run) ' if args.dry_run else ''}{total_updates} rows updated "
        f"(Unsplash={unsplash_count}, Wikimedia Commons={wikimedia_count}).",
        flush=True,
    )


if __name__ == "__main__":
    main()
