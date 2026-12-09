"""Priority 2 Step 1: Upgrade Starter Flagship Destinations to Atlanta/Austin Parity.

Compares /destinations/atlanta/ and /destinations/austin/ against all original starter
flagship cities (cancun, paris, maui, tokyo, los-cabos, bora-bora, big-sur, kauai,
kyoto, maldives) plus any remaining destinations missing complete relational arrays
or ranked top_redemptions_json.

Usage:
  python upgrade_starter_destinations.py --dry-run
  python upgrade_starter_destinations.py --execute
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import re
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

from reconcile_compliance_and_data import (
    DATASET_ID,
    PROJECT_ID,
    fetch_wp_all,
    get_bigquery_client,
    get_wp_auth,
    resolve_airline_transfer_partners,
    sql_lit,
    wp_request,
)

STARTER_SYNC_IDS: Set[str] = {
    "dest_cancun_01",
    "dest_paris_01",
    "dest_maui_01",
    "dest_tokyo_01",
    "dest_cabo_01",
    "dest_bora_01",
    "dest_big_sur_01",
    "dest_kauai_01",
    "dest_kyoto_01",
    "dest_maldives_01",
}

PRIMARY_IATA_ORDER: Dict[str, List[str]] = {
    "dest_bora_01": ["PPT", "BOB"],
    "dest_big_sur_01": ["MRY", "SJC", "SFO"],
    "dest_paris_01": ["CDG", "ORY"],
    "dest_tokyo_01": ["HND", "NRT"],
    "dest_kyoto_01": ["KIX", "ITM"],
    "dest_cancun_01": ["CUN"],
    "dest_maui_01": ["OGG"],
    "dest_cabo_01": ["SJD"],
    "dest_kauai_01": ["LIH"],
    "dest_maldives_01": ["MLE"],
}

LOYALTY_BADGE_AND_ECOS: Dict[str, Tuple[str, List[str], str]] = {
    "world-of-hyatt": (
        "Chase (1:1 CSR / 4:3 CSP) & Bilt → World of Hyatt",
        ["chase", "bilt"],
        "$0 Resort Fee Sweet Spot",
    ),
    "hilton-honors": (
        "Amex 1:2 → Hilton Honors (5th Night Free)",
        ["amex"],
        "5th Night Free Play",
    ),
    "marriott-bonvoy": (
        "Chase / Amex 1:1 → Marriott (5th Night Free)",
        ["chase", "amex"],
        "Stay 5, Pay 4 Value",
    ),
    "ihg-one-rewards": (
        "Chase / Bilt 1:1 → IHG (4th Night Free w/ Card)",
        ["chase", "bilt"],
        "IHG 4th Night Sweet Spot",
    ),
    "choice-privileges": (
        "Citi 1:2 / CapOne & Amex 1:1 → Choice Privileges",
        ["citi", "capital_one", "amex"],
        "Citi 1:2 Sweet Spot",
    ),
    "wyndham-rewards": (
        "Capital One / Citi 1:1 → Wyndham Rewards",
        ["capital_one", "citi"],
        "Fixed-Tier Redemption",
    ),
    "accor-live-limitless": (
        "Bilt 3:2 / CapOne & Citi 2:1 → Accor ALL",
        ["bilt", "capital_one", "citi"],
        "Fixed Euro Value",
    ),
}

DEFAULT_TIER_BY_PROGRAM: Dict[str, str] = {
    "world-of-hyatt": "World of Hyatt Award",
    "hilton-honors": "Hilton Standard Reward",
    "marriott-bonvoy": "Marriott Bonvoy Award",
    "ihg-one-rewards": "IHG One Rewards Night",
    "choice-privileges": "Choice Preferred Award",
    "wyndham-rewards": "Wyndham Rewards Tier",
    "accor-live-limitless": "Accor ALL Reward",
}


def compute_stay_cpp(acc: Dict[str, Any]) -> float:
    lslug = str(acc.get("loyalty_program_slug") or "").strip().lower()
    if lslug in ("", "independent-cash", "independent-luxury"):
        return 0.0
    pts_low = float(acc.get("points_cost_low") or 0)
    if pts_low <= 0:
        return 0.0
    pts_high = max(pts_low, float(acc.get("points_cost_high") or pts_low))
    cash_low = float(acc.get("cash_rate_low") or 0)
    cash_high = max(cash_low, float(acc.get("cash_rate_high") or cash_low))
    resort_fee = max(0.0, float(acc.get("resort_fee_cash") or 0))
    waives = bool(acc.get("waives_resort_fees_on_award"))
    mid_pts = (pts_low + pts_high) / 2.0
    mid_cash = ((cash_low + cash_high) / 2.0) + (resort_fee if waives else 0.0)
    if mid_pts <= 0 or mid_cash <= 0:
        return 0.0
    return round((mid_cash / mid_pts) * 100.0, 2)


def build_ranked_top_redemptions_json(
    dest_name: str,
    city_accs: List[Dict[str, Any]],
    existing_json_raw: Optional[str],
) -> str:
    existing_by_sid: Dict[str, Dict[str, Any]] = {}
    if existing_json_raw and str(existing_json_raw).strip():
        try:
            parsed = json.loads(existing_json_raw)
            if isinstance(parsed, list):
                for item in parsed:
                    if isinstance(item, dict) and item.get("bq_sync_id"):
                        existing_by_sid[str(item["bq_sync_id"])] = item
        except Exception:
            pass

    chain_candidates: List[Tuple[float, float, Dict[str, Any]]] = []
    seen_titles: Set[str] = set()
    for a in city_accs:
        lslug = str(a.get("loyalty_program_slug") or "").strip().lower()
        if lslug in ("", "independent-cash", "independent-luxury"):
            continue
        cpp = compute_stay_cpp(a)
        if cpp <= 0:
            continue
        short_t = re.split(r"\s*[:|–—]\s*", str(a.get("post_title") or ""))[0].strip().lower()
        if short_t in seen_titles:
            continue
        seen_titles.add(short_t)
        chain_candidates.append((cpp, float(a.get("cash_rate_low") or 0), a))

    # Sort strictly highest CPP first, then highest cash rate
    chain_candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)

    entries: List[Dict[str, Any]] = []
    for idx, (cpp, _, a) in enumerate(chain_candidates[:10], 1):
        sid = str(a["bq_sync_id"])
        lslug = str(a.get("loyalty_program_slug") or "").strip().lower()
        badge, ecos, default_tag = LOYALTY_BADGE_AND_ECOS.get(
            lslug,
            ("1:1 Flexible Bank Points Transfer", ["chase", "amex", "bilt"], "Points Sweet Spot"),
        )
        prev = existing_by_sid.get(sid, {})
        tier = str(a.get("category_tier") or DEFAULT_TIER_BY_PROGRAM.get(lslug, "Standard Award")).strip()
        waives = bool(a.get("waives_resort_fees_on_award"))
        resort_fee = float(a.get("resort_fee_cash") or 0)
        pts_low = int(round(float(a.get("points_cost_low") or 0)))
        pts_high = int(round(float(a.get("points_cost_high") or pts_low)))
        cash_low = int(round(float(a.get("cash_rate_low") or 0)))
        cash_high = int(round(float(a.get("cash_rate_high") or cash_low)))

        short_name = re.split(r"\s*[:|–—]\s*", str(a.get("post_title") or ""))[0].strip()
        pts_str = f"{pts_low:,}–{pts_high:,}" if pts_high > pts_low else f"{pts_low:,}"
        cash_str = f"${cash_low:,}–${cash_high:,}/nt" if cash_high > cash_low else f"${cash_low:,}/nt"
        fee_clause = (
            f", with the ${int(round(resort_fee))}/night resort fee waived on award stays"
            if (waives and resort_fee > 0)
            else (", with $0 resort fees on points stays" if waives else "")
        )
        generated_why = (
            f"Delivers ~{cpp:.2f}¢/pt ({tier}) in {dest_name}—redeem {pts_str} points/night against "
            f"{cash_str} cash rates{fee_clause}."
        )
        prev_why = str(prev.get("why_it_wins") or "").strip()
        # Use fresh data-backed CPP summary if previous copy lacked numeric detail or belonged to unsorted batch
        why_final = prev_why if (prev_why and ("¢" in prev_why or "$" in prev_why or "points" in prev_why.lower())) else generated_why

        tag_final = str(prev.get("sweet_spot_tag") or "").strip() or (
            "$0 Resort Fee Waiver" if (waives and resort_fee > 0) else default_tag
        )

        entries.append(
            {
                "rank": idx,
                "bq_sync_id": sid,
                "partner_badge": badge,
                "ecosystems": ecos,
                "sweet_spot_tag": tag_final,
                "why_it_wins": why_final,
            }
        )

    return json.dumps(entries, ensure_ascii=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Upgrade Starter Flagship Cities to Atlanta/Austin Layout Parity")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    bq = get_bigquery_client()
    wp_base, wp_headers = get_wp_auth()

    dest_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.destinations` ORDER BY bq_sync_id").result()]
    acc_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`").result()]
    din_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.dining`").result()]
    act_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.activities`").result()]
    air_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.airlines`").result()]
    route_rows = [dict(r) for r in bq.query(f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.flight_routes`").result()]

    accs_by_loc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for a in acc_rows:
        accs_by_loc[str(a.get("location_slug") or "")].append(a)
    dins_by_loc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for d in din_rows:
        dins_by_loc[str(d.get("location_slug") or "")].append(d)
    acts_by_loc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for ac in act_rows:
        acts_by_loc[str(ac.get("location_slug") or "")].append(ac)

    air_code_by_sid = {str(a["bq_sync_id"]): str(a.get("airline_code") or "").upper() for a in air_rows}
    routes_by_dest_iata: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for rt in route_rows:
        routes_by_dest_iata[str(rt.get("destination_airport_code") or "").upper()].append(rt)

    print(f"=== PRIORITY 2 STEP 1: STARTER-CITY PARITY UPGRADE ({'EXECUTE' if args.execute else 'DRY-RUN'}) ===")

    # 1. Benchmark Atlanta & Austin vs Starter Cities
    by_dest_sid = {str(d["bq_sync_id"]): d for d in dest_rows}
    for ref_sid in ("dest_atlanta", "dest_austin"):
        ref = by_dest_sid[ref_sid]
        lslug = str(ref["location_slug"])
        print(
            f"  [BENCHMARK {ref_sid}] iata={ref.get('closest_airports')} | "
            f"stays={len(accs_by_loc[lslug])} | dining={len(dins_by_loc[lslug])} | "
            f"activities={len(acts_by_loc[lslug])} | top_red={bool(ref.get('top_redemptions_json'))}"
        )

    # 2. Check & enrich chain hotel pricing/tier/fee completeness + accommodation relational links
    acc_updates: List[Dict[str, Any]] = []
    for a in acc_rows:
        sid = str(a["bq_sync_id"])
        lslug = str(a.get("location_slug") or "")
        prog = str(a.get("loyalty_program_slug") or "").strip().lower()
        is_ind = prog in ("", "independent-cash", "independent-luxury")
        upd = dict(a)
        changed = False

        if not is_ind:
            p_low = upd.get("points_cost_low")
            p_high = upd.get("points_cost_high")
            c_low = upd.get("cash_rate_low")
            c_high = upd.get("cash_rate_high")
            if p_low and (not p_high or float(p_high) < float(p_low)):
                upd["points_cost_high"] = int(round(float(p_low) * 1.25))
                changed = True
            if c_low and (not c_high or float(c_high) < float(c_low)):
                upd["cash_rate_high"] = int(round(float(c_low) * 1.35))
                changed = True
            if not str(upd.get("category_tier") or "").strip():
                upd["category_tier"] = DEFAULT_TIER_BY_PROGRAM.get(prog, "Standard Award")
                changed = True
            if upd.get("resort_fee_cash") is None:
                upd["resort_fee_cash"] = 0
                changed = True
            if upd.get("waives_resort_fees_on_award") is None:
                upd["waives_resort_fees_on_award"] = prog in ("world-of-hyatt", "hilton-honors")
                changed = True

        # Ensure nearby_dining_ids and related_activity_ids are populated on every accommodation
        city_din_ids = [str(x["bq_sync_id"]) for x in dins_by_loc.get(lslug, [])]
        city_act_ids = [str(x["bq_sync_id"]) for x in acts_by_loc.get(lslug, [])]
        cur_nd = [x for x in (upd.get("nearby_dining_ids") or []) if x in city_din_ids]
        cur_ra = [x for x in (upd.get("related_activity_ids") or []) if x in city_act_ids]
        if not cur_nd and city_din_ids:
            upd["nearby_dining_ids"] = city_din_ids[:4]
            changed = True
        elif cur_nd != list(upd.get("nearby_dining_ids") or []):
            upd["nearby_dining_ids"] = cur_nd or city_din_ids[:4]
            changed = True
        if not cur_ra and city_act_ids:
            upd["related_activity_ids"] = city_act_ids[:4]
            changed = True
        elif cur_ra != list(upd.get("related_activity_ids") or []):
            upd["related_activity_ids"] = cur_ra or city_act_ids[:4]
            changed = True

        if changed:
            acc_updates.append(upd)

    print(f"\n[A] Accommodation completeness & relational array updates: {len(acc_updates)}")

    # 3. Verify & upgrade all destinations (Starter Flagships + any city with incomplete arrays or unsorted/missing top_redemptions_json)
    dest_updates: List[Dict[str, Any]] = []
    for d in dest_rows:
        sid = str(d["bq_sync_id"])
        lslug = str(d.get("location_slug") or "")
        dname = str(d.get("destination_name") or re.split(r"\s*[:|–—]\s*", str(d.get("post_title") or ""))[0]).strip()
        is_starter = sid in STARTER_SYNC_IDS
        upd = dict(d)
        changed = False

        # Ensure primary IATA order
        if sid in PRIMARY_IATA_ORDER:
            target_airports = PRIMARY_IATA_ORDER[sid]
            if list(upd.get("closest_airports") or []) != target_airports:
                print(f"  - [{sid}] closest_airports: {upd.get('closest_airports')} -> {target_airports}")
                upd["closest_airports"] = target_airports
                changed = True

        # Order city accommodations: points-bookable highest CPP first, then curated independents by cash_rate_low DESC
        city_accs = accs_by_loc.get(lslug, [])
        sorted_accs = sorted(
            city_accs,
            key=lambda a: (
                1 if compute_stay_cpp(a) > 0 else 0,
                compute_stay_cpp(a),
                float(a.get("cash_rate_low") or 0),
            ),
            reverse=True,
        )
        full_acc_ids = [str(a["bq_sync_id"]) for a in sorted_accs]
        full_din_ids = [str(x["bq_sync_id"]) for x in dins_by_loc.get(lslug, [])]
        full_act_ids = [str(x["bq_sync_id"]) for x in acts_by_loc.get(lslug, [])]

        if full_acc_ids and list(upd.get("top_accommodation_ids") or []) != full_acc_ids:
            upd["top_accommodation_ids"] = full_acc_ids
            changed = True
        if full_din_ids and not list(upd.get("top_dining_ids") or []):
            upd["top_dining_ids"] = full_din_ids
            changed = True
        else:
            valid_d = [x for x in (upd.get("top_dining_ids") or []) if x in full_din_ids]
            for x in full_din_ids:
                if x not in valid_d:
                    valid_d.append(x)
            if valid_d and valid_d != list(upd.get("top_dining_ids") or []):
                upd["top_dining_ids"] = valid_d
                changed = True

        if full_act_ids and not list(upd.get("top_activity_ids") or []):
            upd["top_activity_ids"] = full_act_ids
            changed = True
        else:
            valid_act = [x for x in (upd.get("top_activity_ids") or []) if x in full_act_ids]
            for x in full_act_ids:
                if x not in valid_act:
                    valid_act.append(x)
            if valid_act and valid_act != list(upd.get("top_activity_ids") or []):
                upd["top_activity_ids"] = valid_act
                changed = True

        # Rebuild/sort top_redemptions_json highest CPP first across starter cities AND any city missing top_redemptions_json
        if is_starter or not str(upd.get("top_redemptions_json") or "").strip():
            new_red_json = build_ranked_top_redemptions_json(dname, city_accs, upd.get("top_redemptions_json"))
            if new_red_json != str(upd.get("top_redemptions_json") or ""):
                upd["top_redemptions_json"] = new_red_json
                changed = True

        airports = list(upd.get("closest_airports") or [])
        city_routes = [rt for ap in airports for rt in routes_by_dest_iata.get(str(ap).upper()[:3], [])]
        chain_cnt = sum(1 for a in city_accs if compute_stay_cpp(a) > 0)
        ind_cnt = len(city_accs) - chain_cnt
        if is_starter or changed:
            sample_rt = city_routes[0] if city_routes else {}
            rt_preview = (
                f"{sample_rt.get('origin_airport_code')} {sample_rt.get('origin_city_name')} -> "
                f"{'Nonstop' if sample_rt.get('is_direct_flight') else '1-Stop'} {sample_rt.get('flight_duration_hours')}h -> "
                f"{sample_rt.get('destination_airport_code')} {sample_rt.get('destination_city_name')}"
                if sample_rt
                else "NONE"
            )
            print(
                f"  - {'[STARTER]' if is_starter else '[ENRICH] '} {sid:22s} ({dname:15s}) | "
                f"IATA={airports} | chain_stays={chain_cnt}, boutique_cash={ind_cnt} | "
                f"dining={len(full_din_ids)}, acts={len(full_act_ids)}, routes={len(city_routes)} | "
                f"sample='{rt_preview}' | updated={changed}"
            )

        if changed:
            dest_updates.append(upd)

    # 4. Audit all 318 flight_routes for structured IATA/city/duration/best_points_to_use
    route_updates: List[Dict[str, Any]] = []
    for rt in route_rows:
        acode = air_code_by_sid.get(str(rt.get("airline_sync_id") or ""), "")
        expected_tp = resolve_airline_transfer_partners(acode, list(rt.get("best_points_to_use") or []))
        if list(rt.get("best_points_to_use") or []) != expected_tp:
            u = dict(rt)
            u["best_points_to_use"] = expected_tp
            route_updates.append(u)

    print(
        f"\n[SUMMARY] Queued updates: {len(dest_updates)} destinations, "
        f"{len(acc_updates)} accommodations, {len(route_updates)} flight_routes."
    )

    if not args.execute:
        print("[DRY-RUN COMPLETE] No writes executed.")
        return 0

    # Apply BigQuery MERGE updates
    if acc_updates:
        for start in range(0, len(acc_updates), 60):
            batch = acc_updates[start : start + 60]
            sel = [
                f"""
                SELECT
                  {sql_lit(a['bq_sync_id'])} AS bq_sync_id,
                  CAST({sql_lit(a.get('points_cost_high'))} AS INT64) AS points_cost_high,
                  CAST({sql_lit(a.get('cash_rate_high'))} AS FLOAT64) AS cash_rate_high,
                  {sql_lit(a.get('category_tier'))} AS category_tier,
                  CAST({sql_lit(a.get('resort_fee_cash'))} AS FLOAT64) AS resort_fee_cash,
                  CAST({sql_lit(bool(a.get('waives_resort_fees_on_award')))} AS BOOL) AS waives_resort_fees_on_award,
                  {sql_lit(list(a.get('nearby_dining_ids') or []))} AS nearby_dining_ids,
                  {sql_lit(list(a.get('related_activity_ids') or []))} AS related_activity_ids
                """
                for a in batch
            ]
            bq.query(
                f"""
                MERGE `{PROJECT_ID}.{DATASET_ID}.accommodations` T
                USING ({' UNION ALL '.join(sel)}) S
                ON T.bq_sync_id = S.bq_sync_id
                WHEN MATCHED THEN UPDATE SET
                  points_cost_high = COALESCE(S.points_cost_high, T.points_cost_high),
                  cash_rate_high = COALESCE(S.cash_rate_high, T.cash_rate_high),
                  category_tier = S.category_tier,
                  resort_fee_cash = S.resort_fee_cash,
                  waives_resort_fees_on_award = S.waives_resort_fees_on_award,
                  nearby_dining_ids = S.nearby_dining_ids,
                  related_activity_ids = S.related_activity_ids
                """
            ).result()
        print(f"  [BQ OK] Updated {len(acc_updates)} accommodations.")

    if dest_updates:
        sel = [
            f"""
            SELECT
              {sql_lit(d['bq_sync_id'])} AS bq_sync_id,
              {sql_lit(list(d.get('closest_airports') or []))} AS closest_airports,
              {sql_lit(list(d.get('top_accommodation_ids') or []))} AS top_accommodation_ids,
              {sql_lit(list(d.get('top_dining_ids') or []))} AS top_dining_ids,
              {sql_lit(list(d.get('top_activity_ids') or []))} AS top_activity_ids,
              {sql_lit(d.get('top_redemptions_json'))} AS top_redemptions_json
            """
            for d in dest_updates
        ]
        bq.query(
            f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
            USING ({' UNION ALL '.join(sel)}) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET
              closest_airports = S.closest_airports,
              top_accommodation_ids = S.top_accommodation_ids,
              top_dining_ids = S.top_dining_ids,
              top_activity_ids = S.top_activity_ids,
              top_redemptions_json = S.top_redemptions_json
            """
        ).result()
        print(f"  [BQ OK] Updated {len(dest_updates)} destinations.")

    # Sync updated destinations & accommodations directly to WordPress REST API
    wp_dests = {str((p.get("meta") or {}).get("bq_sync_id") or ""): int(p["id"]) for p in fetch_wp_all(wp_base, wp_headers, "destinations")}
    wp_accs = {str((p.get("meta") or {}).get("bq_sync_id") or ""): int(p["id"]) for p in fetch_wp_all(wp_base, wp_headers, "accommodations")}

    wp_jobs: List[Tuple[str, int, Dict[str, Any]]] = []
    for d in dest_updates:
        pid = wp_dests.get(str(d["bq_sync_id"]))
        if pid:
            wp_jobs.append(
                (
                    "destinations",
                    pid,
                    {
                        "meta": {
                            "closest_airports": [str(x) for x in (d.get("closest_airports") or [])],
                            "top_accommodation_ids": [str(x) for x in (d.get("top_accommodation_ids") or [])],
                            "top_dining_ids": [str(x) for x in (d.get("top_dining_ids") or [])],
                            "top_activity_ids": [str(x) for x in (d.get("top_activity_ids") or [])],
                            "top_redemptions_json": str(d.get("top_redemptions_json") or ""),
                        }
                    },
                )
            )
    for a in acc_updates:
        pid = wp_accs.get(str(a["bq_sync_id"]))
        if pid:
            wp_jobs.append(
                (
                    "accommodations",
                    pid,
                    {
                        "meta": {
                            "nearby_dining_ids": [str(x) for x in (a.get("nearby_dining_ids") or [])],
                            "related_activity_ids": [str(x) for x in (a.get("related_activity_ids") or [])],
                            "category_tier": str(a.get("category_tier") or ""),
                        }
                    },
                )
            )

    ok_cnt = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            pool.submit(wp_request, f"{wp_base}/wp-json/wp/v2/{cpt}/{pid}", wp_headers, "POST", payload)
            for cpt, pid, payload in wp_jobs
        ]
        for f in as_completed(futs):
            f.result()
            ok_cnt += 1
    print(f"  [WP REST OK] Patched {ok_cnt}/{len(wp_jobs)} destination & accommodation posts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
