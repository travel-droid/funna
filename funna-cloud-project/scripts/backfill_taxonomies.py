#!/usr/bin/env python3
"""
Priority 4 Step 1: Deterministic `travel_style` (9 canonical terms) & `activity_type`
(6 canonical terms) BigQuery + WordPress Taxonomy Backfill.

Canonical `travel_style` terms (attached to `destinations` & `accommodations`):
  1. Beach & Tropical
  2. Outdoors & Adventure
  3. Ski & Winter Sports
  4. City Breaks
  5. Romantic Getaways
  6. Family Vacations
  7. Wellness & Retreats
  8. Cultural & Historical
  9. All-Inclusive & Cruises

Canonical `activity_type` terms (attached to `activities`):
  1. Active & Adventure
  2. Kids & Family
  3. Wellness & Relaxation
  4. Culture & History
  5. Food & Nightlife
  6. Classes & Lessons

Usage:
  py -3 funna-cloud-project/scripts/backfill_taxonomies.py --dry-run
  py -3 funna-cloud-project/scripts/backfill_taxonomies.py --execute
  py -3 funna-cloud-project/scripts/backfill_taxonomies.py --execute --sync-wp
"""
from __future__ import annotations

import argparse
import concurrent.futures
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

CANONICAL_TRAVEL_STYLES: dict[str, str] = {
    "Beach & Tropical": "Compare top Beach & Tropical destinations and oceanfront points resorts ranked by Cents-Per-Point value, waived resort fees, and 1:1 flight sweet spots.",
    "Outdoors & Adventure": "Plan Outdoors & Adventure trips on points: national park gateways, coastal redwood retreats, fjord lodges, and ranked Cents-Per-Point basecamp stays.",
    "Ski & Winter Sports": "Discover Ski & Winter Sports destinations and alpine points hotels ranked by Cents-Per-Point value across top North American, European, and Southern Alps hubs.",
    "City Breaks": "Explore City Breaks on points: ranked Cents-Per-Point luxury hotels, Michelin dining, walkable neighborhoods, and nonstop award flights to global capitals.",
    "Romantic Getaways": "Book Romantic Getaways & honeymoons on points: overwater villas, adults-only resorts, palace hotels, and fine-dining destinations ranked by points value.",
    "Family Vacations": "Plan Family Vacations on points: kid-friendly resorts with connecting rooms, zero-entry pools, kids clubs, theme-park access, and waived award resort fees.",
    "Wellness & Retreats": "Compare Wellness & Retreats on points: luxury spa resorts, thermal hot-spring retreats, and tranquil sanctuaries ranked by real Cents-Per-Point value.",
    "Cultural & Historical": "Explore Cultural & Historical destinations on points: heritage capitals, temples, museums, and central luxury award hotels ranked by Cents-Per-Point value.",
    "All-Inclusive & Cruises": "Maximize points on All-Inclusive Resorts & Cruise Gateways: full-board Hyatt/Marriott/Hilton awards and premier pre-cruise port hotels ranked by ¢/pt value.",
}

CANONICAL_ACTIVITY_TYPES: dict[str, str] = {
    "Active & Adventure": "Discover Active & Adventure tours and outdoor experiences across global destinations with trail durations, intensity ratings, gear checklists, and ticket links.",
    "Kids & Family": "Plan stress-free Kids & Family activities with stroller accessibility, minimum-age notes, group ticket estimators, and nearby family-friendly dining.",
    "Wellness & Relaxation": "Unwind with curated Wellness & Relaxation experiences—geothermal hot springs, hammams, serene gardens, and sunset sails across top travel destinations.",
    "Culture & History": "Explore Culture & History guides for iconic museums, temples, palaces, and UNESCO landmarks with crowd-skipping timing tips and skip-the-line tickets.",
    "Food & Nightlife": "Taste local culture with curated Food & Nightlife experiences: street-food markets, wine tastings, culinary tours, and iconic evening shows worldwide.",
    "Classes & Lessons": "Book memorable hands-on Classes & Lessons while traveling—authentic local cooking classes, artisan workshops, tea ceremonies, and beginner surf lessons.",
}

CRUISE_GATEWAY_SLUGS = {
    "miami", "miami-fl", "vancouver", "vancouver-canada", "barcelona", "barcelona-spain",
    "sydney", "sydney-australia", "auckland", "auckland-nz", "singapore", "honolulu",
    "honolulu-hi", "rome", "rome-italy", "athens", "istanbul", "istanbul-turkey",
    "lisbon", "lisbon-portugal", "amsterdam", "amsterdam-netherlands", "orlando", "orlando-fl",
}

SKI_GATEWAY_SLUGS = {
    "queenstown", "queenstown-nz", "christchurch", "christchurch-nz", "vancouver",
    "vancouver-canada", "munich", "munich-germany", "vienna", "vienna-austria",
    "tokyo", "denver", "zurich", "geneva", "milan", "sapporo",
}


def slugify_wp_term(name: str) -> str:
    norm = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii")
    cleaned = norm.strip().lower().replace("&", "")
    cleaned = re.sub(r"['’ʻ`]", "", cleaned)
    return re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")


def infer_accommodation_flags_and_styles(acc: dict[str, Any], dest_types_by_slug: dict[str, list[str]]) -> tuple[bool, bool, list[str]]:
    """Deterministically compute (is_family_friendly, is_all_inclusive, travel_styles) for an accommodation row."""
    loc_slug = str(acc.get("location_slug") or "").strip().lower()
    raw_dtypes = list(acc.get("destination_types") or dest_types_by_slug.get(loc_slug) or [])
    dt_low = {str(x).strip().lower() for x in raw_dtypes if x}

    title = str(acc.get("post_title") or "")
    tier = str(acc.get("category_tier") or "")
    vibe = str(acc.get("content_intro_vibe") or "")
    nbhd = str(acc.get("neighborhood_vibe") or "")
    perks = str(acc.get("elite_status_perks") or "")
    amenities = " ".join(str(x) for x in (acc.get("amenity_highlights") or []))
    blob = f"{title} {tier} {vibe} {nbhd} {perks} {amenities}".lower()

    is_adults_only = any(
        tok in blob for tok in ("adults-only", "adults only", "adult-only", "adult retreat", "hyatt zilara", "secrets ")
    )
    is_all_inc = bool(acc.get("is_all_inclusive")) or any(
        tok in blob
        for tok in (
            "all-inclusive", "all inclusive", "full-board", "full board",
            "hyatt ziva", "hyatt zilara", "secrets ", "dreams ", "alila ventana", "al maha",
        )
    )
    kids_club = bool(acc.get("kids_club_available"))
    conn_rooms = bool(acc.get("has_connecting_rooms"))
    zero_pool = bool(acc.get("has_zero_entry_pool"))
    has_spa = bool(acc.get("has_dedicated_spa"))
    try:
        max_occ = int(float(acc.get("max_room_occupancy") or 0))
    except (TypeError, ValueError):
        max_occ = 0

    is_family = (not is_adults_only) and (
        bool(acc.get("is_family_friendly")) or kids_club or conn_rooms or zero_pool or max_occ >= 4 or "family favorite" in dt_low
    )

    styles: list[str] = []

    def add(s: str) -> None:
        if s in CANONICAL_TRAVEL_STYLES and s not in styles:
            styles.append(s)

    # 1. Explicit BigQuery flags mandated by spec
    if is_family:
        add("Family Vacations")
    if is_all_inc or any(loc_slug.startswith(cg) for cg in CRUISE_GATEWAY_SLUGS if "port" in blob or "harbor" in blob or "waterfront" in blob or "bay" in blob or "marina" in blob):
        add("All-Inclusive & Cruises")
    if has_spa or "resort & wellness" in dt_low or any(t in blob for t in ("full-service spa", "thermal", "onsen", "hammam", "wellness", "sanctuary")):
        add("Wellness & Retreats")

    # 2. Beach, Outdoors, Ski, City, Romantic, Cultural
    if "beach & island" in dt_low or any(t in blob for t in ("beachfront", "oceanfront", "overwater", "lagoon", "coral reef", "private beach", "wailea", "ka'anapali", "cancun", "cabo", "maldives", "bora bora")):
        add("Beach & Tropical")

    if "nature & parks" in dt_low or any(t in blob for t in ("national park", "redwood", "hiking", "fjord", "canyon", "safari", "desert reserve", "smoky mountains", "rainforest", "glacier")):
        add("Outdoors & Adventure")

    if "mountain & ski" in dt_low or any(loc_slug.startswith(sg) for sg in SKI_GATEWAY_SLUGS if any(k in blob for k in ("alpine", "mountain", "ski", "alps", "remarkables", "whistler", "winter"))) or any(t in blob for t in ("ski-in", "ski resort", "alpine ski", "winter sports")):
        add("Ski & Winter Sports")

    if "major city" in dt_low and not any(t in blob for t in ("private island", "overwater", "desert reserve")):
        add("City Breaks")

    if is_adults_only or any(
        t in blob
        for t in (
            "honeymoon", "romantic", "couples", "overwater", "cliffside", "palace",
            "park hyatt", "st. regis", "waldorf astoria", "ritz-carlton", "alila", "edition", "conrad", "one&only", "post ranch",
        )
    ):
        add("Romantic Getaways")

    if "cultural & historic" in dt_low or any(t in blob for t in ("historic", "heritage", "unesco", "temple", "palace", "old town", "museum", "cathedral", "imperial", "ottoman")):
        add("Cultural & Historical")

    if not styles:
        add("City Breaks")

    return is_family, is_all_inc, styles


def infer_destination_travel_styles(dest: dict[str, Any], stay_styles_for_slug: set[str]) -> list[str]:
    loc_slug = str(dest.get("location_slug") or "").strip().lower()
    dest_name = str(dest.get("destination_name") or "").strip().lower()
    raw_dtypes = [str(x).strip().lower() for x in (dest.get("destination_types") or []) if x]
    vibe = f"{dest.get('post_title') or ''} {dest.get('content_intro_vibe') or ''} {dest.get('weather_vibe') or ''}".lower()

    styles: list[str] = []

    def add(s: str) -> None:
        if s in CANONICAL_TRAVEL_STYLES and s not in styles:
            styles.append(s)

    if "beach & island" in raw_dtypes or any(t in vibe for t in ("lagoon", "overwater", "tropical beach", "coral reef", "oceanfront", "island")):
        add("Beach & Tropical")
    if "nature & parks" in raw_dtypes or any(t in vibe for t in ("national park", "hiking", "fjord", "glacier", "redwood", "geothermal", "rainforest", "canyon", "adventure")):
        add("Outdoors & Adventure")
    if "mountain & ski" in raw_dtypes or loc_slug in SKI_GATEWAY_SLUGS or dest_name in SKI_GATEWAY_SLUGS or any(t in vibe for t in ("ski", "alpine", "southern alps", "winter sports", "bavarian alps")):
        add("Ski & Winter Sports")
    if "major city" in raw_dtypes or "food & wine" in raw_dtypes:
        add("City Breaks")
    if any(t in vibe for t in ("romantic", "honeymoon", "overwater", "cliffside", "palace", "couples", "parisian", "lagoon")) or "Romantic Getaways" in stay_styles_for_slug:
        add("Romantic Getaways")
    if "family favorite" in raw_dtypes or "Family Vacations" in stay_styles_for_slug:
        add("Family Vacations")
    if "resort & wellness" in raw_dtypes or any(t in vibe for t in ("spa", "wellness", "thermal", "onsen", "hot spring", "hammam", "retreat")) or "Wellness & Retreats" in stay_styles_for_slug:
        add("Wellness & Retreats")
    if "cultural & historic" in raw_dtypes or any(t in vibe for t in ("temple", "palace", "museum", "heritage", "historic", "ancient", "imperial", "cathedral", "mosque")):
        add("Cultural & Historical")
    if "All-Inclusive & Cruises" in stay_styles_for_slug or loc_slug in CRUISE_GATEWAY_SLUGS or dest_name in CRUISE_GATEWAY_SLUGS or "all-inclusive" in vibe or "cruise" in vibe:
        add("All-Inclusive & Cruises")

    if not styles:
        add("City Breaks")

    return styles


def normalize_activity_types(act: dict[str, Any]) -> list[str]:
    """Normalize raw `activities.activity_type` + narrative fields into 1–2 of the 6 canonical `activity_type` terms."""
    raw_list = [str(x).strip() for x in (act.get("activity_type") or []) if str(x).strip()]
    raw_low = " | ".join(raw_list).lower()
    title = str(act.get("post_title") or "")
    review = str(act.get("content_review") or "")
    tips = str(act.get("insider_tips") or "")
    inten = str(act.get("intensity_level") or "").strip().lower()
    blob = f"{title} {review} {tips}".lower()

    is_family = bool(act.get("is_family_friendly"))
    is_stroller = bool(act.get("is_stroller_friendly"))
    try:
        min_age = int(float(act.get("minimum_age") or 0))
    except (TypeError, ValueError):
        min_age = 0

    cats: list[str] = []

    def add(c: str) -> None:
        if c in CANONICAL_ACTIVITY_TYPES and c not in cats:
            cats.append(c)

    # 1. Classes & Lessons (highest specificity first so workshops/cooking classes always populate this hub)
    if any(
        kw in blob or kw in raw_low
        for kw in (
            "class", "lesson", "workshop", "tea ceremony", "calligraphy",
            "masterclass", "hands-on", "learn to", "cooking school", "culinary studio",
            "craft", "pottery", "glassblowing", "surf school",
        )
    ):
        add("Classes & Lessons")

    # 2. Wellness & Relaxation
    if any(
        kw in blob or kw in raw_low
        for kw in (
            "spa", "onsen", "thermal", "hot spring", "geothermal", "hammam", "bathhouse",
            "massage", "wellness", "relax", "botanical garden", "zen garden", "sunset sail",
            "sunset catamaran", "mud bath",
        )
    ):
        add("Wellness & Relaxation")

    # 3. Food & Nightlife
    if (
        any(r in raw_low for r in ("food", "drink", "nightlife", "show"))
        or any(
            kw in blob
            for kw in (
                "street food", "night market", "food market", "food tour", "tasting",
                "vineyard", "winery", "brewery", "izakaya", "hawker", "rooftop bar",
                "jazz", "cabaret", "dinner show", "broadway", "west end", "luau",
            )
        )
    ):
        add("Food & Nightlife")

    # 4. Kids & Family
    if (
        any(r in raw_low for r in ("family", "kids"))
        or (
            (is_family or is_stroller)
            and min_age <= 6
            and any(
                kw in blob
                for kw in (
                    "kids", "family", "children", "stroller", "aquarium", "zoo",
                    "theme park", "dollywood", "disney", "universal", "coaster",
                    "pirates", "stampede", "interactive", "science", "ferry", "tram", "cable car",
                )
            )
        )
    ):
        add("Kids & Family")

    # 5. Active & Adventure
    if (
        any(r in raw_low for r in ("outdoor", "nature", "active", "adventure"))
        or inten == "active"
        or any(
            kw in blob
            for kw in (
                "hike", "hiking", "trail", "snorkel", "scuba", "dive", "kayak", "rafting",
                "glacier", "fjord", "volcano", "canyon", "redwood", "safari", "whale",
                "zipline", "surf", "bike", "cycling", "summit", "waterfall", "cenote",
            )
        )
    ):
        add("Active & Adventure")

    # 6. Culture & History
    if (
        any(r in raw_low for r in ("museum", "culture", "history", "historic", "tour"))
        or any(
            kw in blob
            for kw in (
                "museum", "palace", "temple", "shrine", "cathedral", "basilica", "mosque",
                "castle", "fortress", "ruins", "unesco", "heritage", "historic", "old town",
                "gallery", "monument", "memorial", "architecture", "opera",
            )
        )
    ):
        add("Culture & History")

    if not cats:
        add("Active & Adventure" if inten in ("active", "moderate") else "Culture & History")

    return cats[:2]


def ensure_wp_canonical_terms(wp_base: str, headers: dict[str, str], tax_rest_base: str, canonical_map: dict[str, str], prune_non_canonical: bool = False) -> dict[str, int]:
    """Ensure every canonical term exists in WordPress with its curated SEO description and return {name: term_id}."""
    from reconcile_compliance_and_data import fetch_wp_all, wp_request

    existing = fetch_wp_all(wp_base, headers, tax_rest_base)
    by_slug = {str(t.get("slug") or "").lower(): t for t in existing}
    canonical_slugs = {slugify_wp_term(name): (name, desc) for name, desc in canonical_map.items()}

    term_ids_by_name: dict[str, int] = {}
    for slug, (name, desc) in canonical_slugs.items():
        if slug in by_slug:
            t = by_slug[slug]
            tid = int(t["id"])
            if str(t.get("name") or "") != name or str(t.get("description") or "") != desc:
                wp_request(
                    f"{wp_base}/wp-json/wp/v2/{tax_rest_base}/{tid}",
                    headers,
                    method="POST",
                    payload={"name": name, "slug": slug, "description": desc},
                )
            term_ids_by_name[name] = tid
        else:
            created = wp_request(
                f"{wp_base}/wp-json/wp/v2/{tax_rest_base}",
                headers,
                method="POST",
                payload={"name": name, "slug": slug, "description": desc},
            )
            term_ids_by_name[name] = int(created["id"])

    if prune_non_canonical:
        for slug, t in by_slug.items():
            if slug not in canonical_slugs:
                tid = int(t["id"])
                try:
                    wp_request(
                        f"{wp_base}/wp-json/wp/v2/{tax_rest_base}/{tid}?force=true",
                        headers,
                        method="DELETE",
                    )
                    print(f"  - Pruned legacy {tax_rest_base} term '{t.get('name')}' (slug={slug}, id={tid})")
                except Exception as exc:
                    print(f"  [warn] Could not delete legacy term {slug}: {exc}")

    return term_ids_by_name


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill deterministic travel_style & activity_type taxonomies.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Print distribution & mapping audit without mutating BQ/WP")
    mode.add_argument("--execute", action="store_true", help="Apply schema & row updates to BigQuery")
    parser.add_argument("--sync-wp", action="store_true", help="Also create canonical WP terms and assign them across all live WP posts")
    args = parser.parse_args()

    from reconcile_compliance_and_data import (
        DATASET_ID,
        PROJECT_ID,
        fetch_wp_all,
        get_bigquery_client,
        get_wp_auth,
        sql_lit,
        wp_request,
    )

    client = get_bigquery_client()
    dest_fqn = f"`{PROJECT_ID}.{DATASET_ID}.destinations`"
    acc_fqn = f"`{PROJECT_ID}.{DATASET_ID}.accommodations`"
    act_fqn = f"`{PROJECT_ID}.{DATASET_ID}.activities`"

    if args.execute:
        print("1. Ensuring travel_styles, is_family_friendly, and is_all_inclusive columns exist in BigQuery...")
        client.query(f"ALTER TABLE {dest_fqn} ADD COLUMN IF NOT EXISTS travel_styles ARRAY<STRING>").result()
        client.query(f"ALTER TABLE {acc_fqn} ADD COLUMN IF NOT EXISTS travel_styles ARRAY<STRING>").result()
        client.query(f"ALTER TABLE {acc_fqn} ADD COLUMN IF NOT EXISTS is_family_friendly BOOL").result()
        client.query(f"ALTER TABLE {acc_fqn} ADD COLUMN IF NOT EXISTS is_all_inclusive BOOL").result()

    print("2. Loading destinations, accommodations, and activities from BigQuery...")
    dest_rows = [dict(r) for r in client.query(f"SELECT * FROM {dest_fqn}").result()]
    acc_rows = [dict(r) for r in client.query(f"SELECT * FROM {acc_fqn}").result()]
    act_rows = [dict(r) for r in client.query(f"SELECT * FROM {act_fqn}").result()]

    dest_types_by_slug = {
        str(d.get("location_slug") or "").strip().lower(): list(d.get("destination_types") or [])
        for d in dest_rows
        if d.get("location_slug")
    }

    style_counts_acc = {k: 0 for k in CANONICAL_TRAVEL_STYLES}
    style_counts_dest = {k: 0 for k in CANONICAL_TRAVEL_STYLES}
    act_counts = {k: 0 for k in CANONICAL_ACTIVITY_TYPES}

    acc_updates: list[tuple[str, bool, bool, list[str]]] = []
    stay_styles_by_slug: dict[str, set[str]] = {}
    acc_styles_by_sid: dict[str, tuple[bool, bool, list[str]]] = {}

    for a in acc_rows:
        sid = str(a.get("bq_sync_id") or "").strip()
        if not sid:
            continue
        is_fam, is_all_inc, styles = infer_accommodation_flags_and_styles(a, dest_types_by_slug)
        acc_styles_by_sid[sid] = (is_fam, is_all_inc, styles)
        lslug = str(a.get("location_slug") or "").strip().lower()
        stay_styles_by_slug.setdefault(lslug, set()).update(styles)
        for s in styles:
            style_counts_acc[s] += 1
        cur_styles = list(a.get("travel_styles") or [])
        if cur_styles != styles or a.get("is_family_friendly") != is_fam or a.get("is_all_inclusive") != is_all_inc:
            acc_updates.append((sid, is_fam, is_all_inc, styles))

    dest_updates: list[tuple[str, list[str]]] = []
    dest_styles_by_sid: dict[str, list[str]] = {}
    for d in dest_rows:
        sid = str(d.get("bq_sync_id") or "").strip()
        if not sid:
            continue
        lslug = str(d.get("location_slug") or "").strip().lower()
        styles = infer_destination_travel_styles(d, stay_styles_by_slug.get(lslug, set()))
        dest_styles_by_sid[sid] = styles
        for s in styles:
            style_counts_dest[s] += 1
        if list(d.get("travel_styles") or []) != styles:
            dest_updates.append((sid, styles))

    act_updates: list[tuple[str, list[str]]] = []
    act_types_by_sid: dict[str, list[str]] = {}
    for ac in act_rows:
        sid = str(ac.get("bq_sync_id") or "").strip()
        if not sid:
            continue
        cats = normalize_activity_types(ac)
        act_types_by_sid[sid] = cats
        for c in cats:
            act_counts[c] += 1
        if list(ac.get("activity_type") or []) != cats:
            act_updates.append((sid, cats))

    print(f"\n=== TAXONOMY BACKFILL SUMMARY ({'EXECUTE' if args.execute else 'DRY-RUN'}) ===")
    print(f"  Destinations scanned   : {len(dest_rows)} ({len(dest_updates)} updates)")
    print(f"  Accommodations scanned : {len(acc_rows)} ({len(acc_updates)} updates)")
    print(f"  Activities scanned     : {len(act_rows)} ({len(act_updates)} updates)")

    print("\n--- 9 Canonical `travel_style` Distribution (Destinations / Stays) ---")
    for name in CANONICAL_TRAVEL_STYLES:
        slug = slugify_wp_term(name)
        print(f"  /travel-style/{slug + '/':26s} | {name:25s} -> {style_counts_dest[name]:3d} destinations, {style_counts_acc[name]:3d} stays")

    print("\n--- 6 Canonical `activity_type` Distribution (Activities) ---")
    for name in CANONICAL_ACTIVITY_TYPES:
        slug = slugify_wp_term(name)
        print(f"  /activity-type/{slug + '/':25s} | {name:25s} -> {act_counts[name]:3d} activities")

    if args.execute:
        if dest_updates:
            print(f"\n3a. Updating {len(dest_updates)} BigQuery destinations.travel_styles rows...")
            for i in range(0, len(dest_updates), 50):
                chunk = dest_updates[i : i + 50]
                union = "\nUNION ALL\n".join(
                    f"SELECT {sql_lit(sid)} AS bq_sync_id, {sql_lit(st)} AS travel_styles" for sid, st in chunk
                )
                client.query(
                    f"MERGE {dest_fqn} T USING ({union}) S ON T.bq_sync_id = S.bq_sync_id "
                    f"WHEN MATCHED THEN UPDATE SET travel_styles = S.travel_styles"
                ).result()

        if acc_updates:
            print(f"3b. Updating {len(acc_updates)} BigQuery accommodations rows...")
            for i in range(0, len(acc_updates), 50):
                chunk = acc_updates[i : i + 50]
                union = "\nUNION ALL\n".join(
                    f"SELECT {sql_lit(sid)} AS bq_sync_id, {sql_lit(fam)} AS is_family_friendly, "
                    f"{sql_lit(all_inc)} AS is_all_inclusive, {sql_lit(st)} AS travel_styles"
                    for sid, fam, all_inc, st in chunk
                )
                client.query(
                    f"MERGE {acc_fqn} T USING ({union}) S ON T.bq_sync_id = S.bq_sync_id "
                    f"WHEN MATCHED THEN UPDATE SET "
                    f"is_family_friendly = S.is_family_friendly, "
                    f"is_all_inclusive = S.is_all_inclusive, "
                    f"travel_styles = S.travel_styles"
                ).result()

        if act_updates:
            print(f"3c. Updating {len(act_updates)} BigQuery activities.activity_type rows...")
            for i in range(0, len(act_updates), 50):
                chunk = act_updates[i : i + 50]
                union = "\nUNION ALL\n".join(
                    f"SELECT {sql_lit(sid)} AS bq_sync_id, {sql_lit(cats)} AS activity_type" for sid, cats in chunk
                )
                client.query(
                    f"MERGE {act_fqn} T USING ({union}) S ON T.bq_sync_id = S.bq_sync_id "
                    f"WHEN MATCHED THEN UPDATE SET activity_type = S.activity_type"
                ).result()
        print("  -> BigQuery taxonomy backfill complete.")

    if args.execute and args.sync_wp:
        print("\n4. Syncing canonical `travel_style` & `activity_type` terms and assignments to WordPress...")
        wp_base, headers = get_wp_auth()
        ts_ids = ensure_wp_canonical_terms(wp_base, headers, "travel_style", CANONICAL_TRAVEL_STYLES, prune_non_canonical=True)
        at_ids = ensure_wp_canonical_terms(wp_base, headers, "activity_type", CANONICAL_ACTIVITY_TYPES, prune_non_canonical=True)
        print(f"  -> Active WP travel_style terms ({len(ts_ids)}): {ts_ids}")
        print(f"  -> Active WP activity_type terms ({len(at_ids)}): {at_ids}")

        wp_jobs: list[tuple[str, dict[str, Any]]] = []

        for cpt, map_ref in (("destinations", dest_styles_by_sid), ("accommodations", acc_styles_by_sid)):
            posts = fetch_wp_all(wp_base, headers, cpt)
            for p in posts:
                meta = p.get("meta") or {}
                sid = str(meta.get("bq_sync_id") or "").strip()
                if not sid or sid not in map_ref:
                    continue
                if cpt == "destinations":
                    styles = map_ref[sid]
                    extra_meta = {"travel_styles": styles}
                else:
                    fam, all_inc, styles = map_ref[sid]
                    extra_meta = {"travel_styles": styles, "is_family_friendly": fam, "is_all_inclusive": all_inc}
                wanted_tids = sorted(ts_ids[s] for s in styles if s in ts_ids)
                cur_tids = sorted(int(x) for x in (p.get("travel_style") or []))
                if cur_tids != wanted_tids or list(meta.get("travel_styles") or []) != styles:
                    wp_jobs.append((f"{wp_base}/wp-json/wp/v2/{cpt}/{p['id']}", {"travel_style": wanted_tids, "meta": extra_meta}))

        act_posts = fetch_wp_all(wp_base, headers, "activities")
        for p in act_posts:
            meta = p.get("meta") or {}
            sid = str(meta.get("bq_sync_id") or "").strip()
            if not sid or sid not in act_types_by_sid:
                continue
            cats = act_types_by_sid[sid]
            wanted_tids = sorted(at_ids[c] for c in cats if c in at_ids)
            cur_tids = sorted(int(x) for x in (p.get("activity_type") or []))
            if cur_tids != wanted_tids or list(meta.get("activity_type") or []) != cats:
                wp_jobs.append((f"{wp_base}/wp-json/wp/v2/activities/{p['id']}", {"activity_type": wanted_tids, "meta": {"activity_type": cats}}))

        def _push(job: tuple[str, dict[str, Any]]) -> bool:
            url_i, payload_i = job
            try:
                wp_request(url_i, headers, method="POST", payload=payload_i)
                return True
            except Exception as exc:
                print(f"  [warn] WP sync failed for {url_i}: {exc}")
                return False

        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for ok_j in pool.map(_push, wp_jobs):
                if ok_j:
                    done += 1
        print(f"  -> Synced {done} / {len(wp_jobs)} WordPress posts across destinations, accommodations, and activities.")


if __name__ == "__main__":
    main()
