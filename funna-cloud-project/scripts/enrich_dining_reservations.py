#!/usr/bin/env python3
"""
Priority 3 Step 3: Enrich Dining Reservations (`reservation_platform` & `reservation_url`)
across BigQuery (`fun-na.travel_data.dining`) and WordPress REST API.

Detects known Resy, Tock, and OpenTable venues from grounded metadata, raw scraped tables
(`michelin_raw`, `eater_places`, `infatuation_places`), and verified U.S. Michelin/Eater icons
(including Bacchanalia in Atlanta -> `resy` and Benu in San Francisco -> `tock`), and constructs
clean reservation fallback URLs whenever `reservation_required = TRUE`.

Usage:
  py -3 funna-cloud-project/scripts/enrich_dining_reservations.py --dry-run
  py -3 funna-cloud-project/scripts/enrich_dining_reservations.py --execute
  py -3 funna-cloud-project/scripts/enrich_dining_reservations.py --execute --sync-wp
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.parse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from reconcile_compliance_and_data import (  # noqa: E402
    DATASET_ID,
    PROJECT_ID,
    fetch_wp_all,
    get_bigquery_client,
    get_wp_auth,
    sql_lit,
    wp_request,
)

WP_BASE_URL = os.environ.get("WP_BASE_URL", "https://fun-na.com").rstrip("/")

# Grounded roster of U.S. Michelin-starred & Eater flagship reservation platforms & canonical booking URLs
VERIFIED_DINING_RESERVATIONS: dict[str, tuple[str, str]] = {
    # Atlanta
    "dining_atlanta_bacchanalia": ("resy", "https://resy.com/cities/atl/bacchanalia"),
    "din_bacchanalia_atlanta": ("resy", "https://resy.com/cities/atl/bacchanalia"),
    "dining_atlanta_kimball_house": ("resy", "https://resy.com/cities/atl/kimball-house"),
    "dining_atlanta_hayakawa": ("resy", "https://resy.com/cities/atl/hayakawa"),
    "dining_atlanta_sotto_sotto": ("resy", "https://resy.com/cities/atl/sotto-sotto"),
    "dining_atlanta_lazy_betty": ("opentable", "https://www.opentable.com/r/lazy-betty-atlanta"),
    "dining_atlanta_atlas": ("opentable", "https://www.opentable.com/r/atlas-atlanta"),
    # San Francisco
    "dining_san_francisco_benu_soma": ("tock", "https://www.exploretock.com/benu"),
    "din_benu_san_francisco": ("tock", "https://www.exploretock.com/benu"),
    "dining_san_francisco_quince_jackson_square": ("tock", "https://www.exploretock.com/quince"),
    "dining_san_francisco_kiln_civic_center": ("tock", "https://www.exploretock.com/kiln"),
    "dining_san_francisco_foreign_cinema_mission": ("opentable", "https://www.opentable.com/foreign-cinema"),
    "dining_san_francisco_greens_restaurant_marina": ("opentable", "https://www.opentable.com/greens-restaurant"),
    "dining_san_francisco_a16_marina_district": ("opentable", "https://www.opentable.com/a16-san-francisco"),
    # New York City
    "din_atomix_nyc": ("tock", "https://www.exploretock.com/atomixnyc"),
    "din_per_se_nyc": ("tock", "https://www.exploretock.com/perse"),
    "din_eleven_madison_park_nyc": ("tock", "https://www.exploretock.com/elevenmadisonpark"),
    "din_rezdora_nyc": ("resy", "https://resy.com/cities/ny/rezdora"),
    "din_semma_nyc": ("resy", "https://resy.com/cities/ny/semma"),
    "din_dirt_candy_nyc": ("resy", "https://resy.com/cities/ny/dirt-candy"),
    "din_gramercy_tavern_nyc": ("resy", "https://resy.com/cities/ny/gramercy-tavern"),
    "din_the_four_horsemen_brooklyn": ("resy", "https://resy.com/cities/ny/the-four-horsemen"),
    "din_casa_mono_nyc": ("resy", "https://resy.com/cities/ny/casa-mono"),
    "din_le_bernardin_nyc": ("resy", "https://resy.com/cities/ny/le-bernardin"),
    "din_jean_georges_nyc": ("resy", "https://resy.com/cities/ny/jean-georges"),
    "din_keens_steakhouse_nyc": ("opentable", "https://www.opentable.com/r/keens-steakhouse-new-york"),
    # Chicago
    "dining_chicago_smyth_chicago": ("tock", "https://www.exploretock.com/smyth"),
    "dining_chicago_oriole_chicago": ("tock", "https://www.exploretock.com/oriole"),
    "dining_chicago_mako_chicago": ("tock", "https://www.exploretock.com/makochicago"),
    "dining_chicago_kasama_chicago": ("resy", "https://resy.com/cities/chi/kasama"),
    "dining_chicago_haisous_chicago": ("resy", "https://resy.com/cities/chi/haisous-vietnamese-kitchen"),
    "dining_chicago_boka_chicago": ("opentable", "https://www.opentable.com/boka"),
    # Austin
    "dining_austin_hestia": ("resy", "https://resy.com/cities/atx/hestia"),
    "dining_austin_fabrik": ("tock", "https://www.exploretock.com/fabrik"),
    "dining_austin_asti_trattoria": ("resy", "https://resy.com/cities/atx/asti-trattoria"),
    # Miami
    "dining_miami_cote_miami": ("resy", "https://resy.com/cities/mia/cote-miami"),
    "dining_miami_boia_de_miami": ("resy", "https://resy.com/cities/mia/boia-de"),
    "dining_miami_hiden_wynwood": ("tock", "https://www.exploretock.com/hiden"),
    "dining_miami_shingo_coral_gables": ("tock", "https://www.exploretock.com/shingo"),
    "dining_miami_ariete_coconut_grove": ("opentable", "https://www.opentable.com/r/ariete-coconut-grove"),
    # Los Angeles
    "dining_los_angeles_somni_weho": ("tock", "https://www.exploretock.com/somni"),
    "dining_los_angeles_vespertine_culver_city": ("tock", "https://www.exploretock.com/vespertine"),
    "dining_los_angeles_providence_melrose": ("opentable", "https://www.opentable.com/providence"),
    "dining_los_angeles_spago_beverly_hills": ("opentable", "https://www.opentable.com/spago-beverly-hills"),
    "dining_los_angeles_aoc_weho": ("opentable", "https://www.opentable.com/aoc-west-hollywood"),
    "dining_los_angeles_matsuhisa_beverly_hills": ("opentable", "https://www.opentable.com/r/matsuhisa-beverly-hills"),
    # Washington, D.C.
    "dining_washington_jont_washington_dc": ("tock", "https://www.exploretock.com/jont"),
    "dining_washington_minibar_jose_andres": ("tock", "https://www.exploretock.com/minibarbyjoseandres"),
    "dining_washington_inn_at_little_washington": ("tock", "https://www.exploretock.com/theinnatlittlewashington"),
    "dining_washington_the_dabney": ("resy", "https://resy.com/cities/dc/the-dabney"),
    "dining_washington_roses_luxury": ("resy", "https://resy.com/cities/dc/roses-luxury"),
    "dining_washington_fiola_dc": ("opentable", "https://www.opentable.com/fiola"),
    # Orlando
    "dining_orlando_kadence_winter_park": ("tock", "https://www.exploretock.com/kadence"),
    "dining_orlando_soseki_winter_park": ("tock", "https://www.exploretock.com/sosekifl"),
    "dining_orlando_sorekara_baldwin_park": ("tock", "https://www.exploretock.com/sorekara"),
    "dining_orlando_omo_by_jont_winter_park": ("tock", "https://www.exploretock.com/omobyjont"),
    "dining_orlando_camille_lake_baldwin": ("resy", "https://resy.com/cities/orl/camille"),
    # Hawaii & California Coast
    "dining_maui_mama_s_fish_house_paia": ("opentable", "https://www.opentable.com/mamas-fish-house"),
    "dining_maui_t_edes_grating_maui_wailea": ("opentable", "https://www.opentable.com/merrimans-kapalua"),
    "dining_tidepools": ("opentable", "https://www.opentable.com/tidepools-grand-hyatt-kauai"),
    "dining_big_sur_sierra_mar_big_sur": ("opentable", "https://www.opentable.com/sierra-mar-post-ranch-inn"),
}


def norm_key(name: str, city: str = "") -> str:
    short = re.split(r"\s*[:|–—]\s*", str(name or ""))[0].strip().lower()
    c = str(city or "").strip().lower()
    short = re.sub(r"[^a-z0-9]+", " ", short).strip()
    c = re.sub(r"[^a-z0-9]+", " ", c).strip()
    return f"{short}|{c}"


def load_raw_websites(client) -> dict[str, str]:
    """Load grounded restaurant website/booking URLs from michelin_raw, infatuation_places & eater_places."""
    out: dict[str, str] = {}
    queries = [
        f"SELECT name, city, website FROM `{PROJECT_ID}.{DATASET_ID}.michelin_raw` WHERE website IS NOT NULL AND TRIM(website) != ''",
        f"SELECT name, city, website FROM `{PROJECT_ID}.{DATASET_ID}.infatuation_places` WHERE website IS NOT NULL AND TRIM(website) != ''",
        f"SELECT name, '' AS city, website FROM `{PROJECT_ID}.{DATASET_ID}.eater_places` WHERE website IS NOT NULL AND TRIM(website) != ''",
    ]
    for q in queries:
        try:
            for r in client.query(q).result():
                w = str(r["website"] or "").strip()
                if not w.startswith(("https://", "http://")):
                    continue
                if w.startswith("http://"):
                    w = "https://" + w[len("http://") :]
                k_city = norm_key(r["name"], r["city"])
                k_plain = norm_key(r["name"], "")
                if k_city not in out:
                    out[k_city] = w
                if k_plain not in out:
                    out[k_plain] = w
        except Exception as exc:
            print(f"  [warn] Could not read raw website table: {exc}")
    return out


def infer_reservation(row: dict, raw_websites: dict[str, str]) -> tuple[str, str]:
    sid = str(row.get("bq_sync_id") or "").strip()
    title = str(row.get("post_title") or "").strip()
    short_title = re.split(r"\s*[:|–—]\s*", title)[0].strip() or title
    city = str(row.get("destination_name") or "").strip()
    country = str(row.get("country") or "").strip()
    res_req = bool(row.get("reservation_required"))

    # 1. Exact verified roster match (plus title+city safety fallback for Bacchanalia & Benu)
    if sid in VERIFIED_DINING_RESERVATIONS:
        return VERIFIED_DINING_RESERVATIONS[sid]
    low_title = short_title.lower()
    low_city = city.lower()
    if "bacchanalia" in low_title and "atlanta" in low_city:
        return ("resy", "https://resy.com/cities/atl/bacchanalia")
    if low_title == "benu" and "san francisco" in low_city:
        return ("tock", "https://www.exploretock.com/benu")

    # 2. Check existing non-empty fields if already populated
    cur_plat = str(row.get("reservation_platform") or "").strip().lower()
    cur_url = str(row.get("reservation_url") or "").strip()
    if cur_plat in ("resy", "tock", "opentable") and cur_url.startswith("https://"):
        return (cur_plat, cur_url)

    # 3. Inspect raw scraped website URLs & editorial know_before_you_go / content_review
    site_url = raw_websites.get(norm_key(short_title, city)) or raw_websites.get(norm_key(short_title, "")) or ""
    blob = f"{row.get('know_before_you_go') or ''} {row.get('content_review') or ''} {site_url}"

    m_url = re.search(r"https?://(?:www\.)?(resy\.com/[^\s\"'<>)]+|exploretock\.com/[^\s\"'<>)]+|opentable\.[a-z.]+/[^\s\"'<>)]+)", blob, flags=re.I)
    if m_url:
        found = m_url.group(0)
        if found.startswith("http://"):
            found = "https://" + found[len("http://") :]
        fl = found.lower()
        if "resy.com" in fl:
            return ("resy", found)
        if "exploretock.com" in fl:
            return ("tock", found)
        if "opentable." in fl:
            return ("opentable", found)

    q_venue = urllib.parse.quote_plus(f"{short_title} {city}".strip())
    if re.search(r"\b(?:on|via|through)\s+resy\b|\bresy\s+(?:reservations?|drops?|releases?)\b", blob, flags=re.I):
        return ("resy", f"https://resy.com/cities/?query={q_venue}")
    if re.search(r"\b(?:on|via|through)\s+tock\b|\btock\s+(?:reservations?|prepaid|tickets?|releases?)\b|\bexploretock\b", blob, flags=re.I):
        return ("tock", f"https://www.exploretock.com/search?query={q_venue}")
    if re.search(r"\b(?:on|via|through)\s+opentable\b|\bopentable\s+reservations?\b", blob, flags=re.I):
        return ("opentable", f"https://www.opentable.com/s?term={q_venue}")

    # 4. Fallback for reservation_required = TRUE
    if res_req:
        if site_url.startswith("https://") and not any(
            bad in site_url.lower() for bad in ("facebook.com", "instagram.com", "wikipedia.org", "yelp.com", "tripadvisor.")
        ):
            return ("direct", site_url)
        q_maps = urllib.parse.quote_plus(" ".join(p for p in (short_title, city, country) if p))
        return ("direct", f"https://www.google.com/maps/search/?api=1&query={q_maps}")

    return ("", "")


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich dining reservation_platform and reservation_url.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Preview reservation enrichment without mutating BigQuery/WP")
    mode.add_argument("--execute", action="store_true", help="Apply ALTER TABLE + MERGE updates to BigQuery")
    parser.add_argument("--sync-wp", action="store_true", help="Also push reservation meta directly to live WordPress dining posts")
    args = parser.parse_args()

    client = get_bigquery_client()
    table_fqn = f"`{PROJECT_ID}.{DATASET_ID}.dining`"

    if args.execute:
        print("1. Ensuring reservation_platform & reservation_url columns exist in BigQuery dining...")
        client.query(f"ALTER TABLE {table_fqn} ADD COLUMN IF NOT EXISTS reservation_platform STRING").result()
        client.query(f"ALTER TABLE {table_fqn} ADD COLUMN IF NOT EXISTS reservation_url STRING").result()

    print("2. Loading dining rows & raw website references from BigQuery...")
    rows = [dict(r) for r in client.query(f"SELECT * FROM {table_fqn} ORDER BY country, destination_name, post_title").result()]
    raw_websites = load_raw_websites(client)

    updates: list[tuple[str, str, str, str, str, str]] = []
    counts = {"resy": 0, "tock": 0, "opentable": 0, "direct": 0, "none": 0, "us_amex_eligible": 0}

    for r in rows:
        sid = str(r.get("bq_sync_id") or "").strip()
        if not sid:
            continue
        plat, url = infer_reservation(r, raw_websites)
        counts[plat if plat else "none"] = counts.get(plat if plat else "none", 0) + 1
        cnt_up = str(r.get("country") or "").strip().upper()
        is_us = cnt_up in ("UNITED STATES", "USA", "US", "UNITED STATES OF AMERICA")
        if is_us and plat in ("resy", "tock"):
            counts["us_amex_eligible"] += 1

        old_p = str(r.get("reservation_platform") or "").strip()
        old_u = str(r.get("reservation_url") or "").strip()
        if old_p != plat or old_u != url:
            updates.append((sid, str(r.get("post_title") or ""), str(r.get("destination_name") or ""), str(r.get("country") or ""), plat, url))

    print(f"\n=== DINING RESERVATION ENRICHMENT SUMMARY ({'EXECUTE' if args.execute else 'DRY-RUN'}) ===")
    print(f"  Total dining rows scanned : {len(rows)}")
    print(f"  Resy venues               : {counts['resy']}")
    print(f"  Tock venues               : {counts['tock']}")
    print(f"  OpenTable venues          : {counts['opentable']}")
    print(f"  Direct / Maps lookup      : {counts['direct']}")
    print(f"  Walk-in (no CTA)          : {counts['none']}")
    print(f"  U.S. Amex Resy/Tock Badge : {counts['us_amex_eligible']}")
    print(f"  Rows needing BQ update    : {len(updates)}")

    print("\n--- Key Verification Targets & Sample Enrichments ---")
    for r in rows:
        sid = str(r.get("bq_sync_id") or "").strip()
        plat, url = infer_reservation(r, raw_websites)
        if plat in ("resy", "tock") or "bacchanalia" in sid or "benu" in sid:
            print(f"  {sid:42s} | {str(r.get('destination_name') or ''):14s} | {plat:9s} | {url}")

    if args.execute and updates:
        print(f"\n3. Applying {len(updates)} updates to BigQuery dining in batches...")
        batch_size = 60
        for idx in range(0, len(updates), batch_size):
            chunk = updates[idx : idx + batch_size]
            selects = [
                f"SELECT {sql_lit(sid)} AS bq_sync_id, {sql_lit(plat)} AS reservation_platform, {sql_lit(url)} AS reservation_url"
                for (sid, _t, _c, _cnt, plat, url) in chunk
            ]
            union_sql = "\nUNION ALL\n".join(selects)
            merge_sql = f"""
            MERGE {table_fqn} T
            USING (
                {union_sql}
            ) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN
              UPDATE SET
                reservation_platform = S.reservation_platform,
                reservation_url = S.reservation_url
            """
            client.query(merge_sql).result()
        print("  -> BigQuery dining reservation enrichment complete.")

    if args.execute and args.sync_wp:
        import concurrent.futures

        print("\n4. Syncing reservation_platform & reservation_url directly to live WordPress dining posts...")
        wp_base, headers = get_wp_auth()
        wp_posts = fetch_wp_all(wp_base, headers, "dining")
        by_sid = {}
        for p in wp_posts:
            meta = p.get("meta") or {}
            psid = str(meta.get("bq_sync_id") or "").strip()
            if psid:
                by_sid[psid] = p

        tasks = []
        for r in rows:
            sid = str(r.get("bq_sync_id") or "").strip()
            if sid not in by_sid:
                continue
            plat, url = infer_reservation(r, raw_websites)
            wp_post = by_sid[sid]
            wmeta = wp_post.get("meta") or {}
            if str(wmeta.get("reservation_platform") or "") == plat and str(wmeta.get("reservation_url") or "") == url:
                continue
            tasks.append((sid, wp_post["id"], plat, url))

        def _push_one(item: tuple[str, int, str, str]) -> bool:
            sid_i, wp_id_i, plat_i, url_i = item
            try:
                wp_request(
                    f"{wp_base}/wp-json/wp/v2/dining/{wp_id_i}",
                    headers,
                    method="POST",
                    payload={"meta": {"reservation_platform": plat_i, "reservation_url": url_i}},
                )
                return True
            except Exception as exc:
                print(f"  [warn] WP update failed for {sid_i}: {exc}")
                return False

        synced = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for ok_item in pool.map(_push_one, tasks):
                if ok_item:
                    synced += 1
        print(f"  -> Synced {synced} / {len(tasks)} WordPress dining posts.")


if __name__ == "__main__":
    main()
