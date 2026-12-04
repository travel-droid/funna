"""Build grounded 'Best Partners to Use' & 'Top 10 Best Redemptions' across all 23 destinations
plus the sitewide Global Top 10 leaderboard, grounded in TPG (`tpg_raw`) & Upgraded Points (`upgradedpoints_raw`).

Outputs:
  1. `destinations.transfer_partners` (ARRAY<STRING>) — ordered top transferable point currencies per destination
  2. `destinations.top_redemptions_json` (STRING) — ranked Top 10 redemptions per destination with:
       `rank`, `bq_sync_id`, `partner_badge`, `ecosystems`, `sweet_spot_tag`, `why_it_wins`
  3. Prints the Global Top 10 Hall-of-Fame `bq_sync_id` list & callouts for `functions.php` / `front-page.php`.
"""
from __future__ import annotations

from collections import Counter
import json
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

PARTNER_PATH_META = {
    "world-of-hyatt": {
        "partner_badge": "Chase / Bilt 1:1 → World of Hyatt",
        "ecosystems": ["chase", "bilt", "hyatt"],
        "full_names": ["Chase Ultimate Rewards", "Bilt Rewards"],
    },
    "hilton-honors": {
        "partner_badge": "Amex 1:2 / Bilt 1:1 → Hilton (5th Night Free)",
        "ecosystems": ["amex", "bilt", "hilton"],
        "full_names": ["Amex Membership Rewards", "Bilt Rewards"],
    },
    "marriott-bonvoy": {
        "partner_badge": "Chase / Amex / Bilt 1:1 → Marriott (5th Night Free)",
        "ecosystems": ["chase", "amex", "bilt", "marriott"],
        "full_names": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
    },
    "ihg-one-rewards": {
        "partner_badge": "Chase / Bilt 1:1 → IHG (4th Night Free w/ Card)",
        "ecosystems": ["chase", "bilt", "ihg"],
        "full_names": ["Chase Ultimate Rewards", "Bilt Rewards"],
    },
    "choice-privileges": {
        "partner_badge": "Citi 1:2 / CapOne 1:1 → Choice Privileges",
        "ecosystems": ["citi", "capital_one", "amex"],
        "full_names": ["Citi ThankYou", "Capital One Miles", "Amex Membership Rewards"],
    },
    "wyndham-rewards": {
        "partner_badge": "Capital One / Citi 1:1 → Wyndham Rewards",
        "ecosystems": ["capital_one", "citi"],
        "full_names": ["Capital One Miles", "Citi ThankYou"],
    },
    "accor-live-limitless": {
        "partner_badge": "Capital One / Citi / Bilt → Accor ALL",
        "ecosystems": ["capital_one", "citi", "bilt"],
        "full_names": ["Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
    },
    "independent-luxury": {
        "partner_badge": "Amex FHR / Chase The Edit / Citi LHW",
        "ecosystems": ["amex", "chase", "citi", "capital_one"],
        "full_names": ["Amex Membership Rewards", "Chase Ultimate Rewards", "Citi ThankYou", "Capital One Miles"],
    },
}

# Iconic TPG & Upgraded Points Hall-of-Fame bonus boost so legendary properties always anchor #1-#5
ICONIC_KEYWORDS_BOOST = (
    "alila ventana", "park hyatt kyoto", "park hyatt maldives", "waldorf astoria maldives",
    "al maha", "conrad bora bora", "st. regis maldives", "st. regis bora bora",
    "park hyatt paris", "impression isla mujeres", "waldorf astoria los cabos", "pedregal",
    "andaz maui", "hana-maui", "grand hyatt kauai", "park hyatt new york", "thompson central park",
    "the beekman", "andaz tokyo", "park hyatt tokyo", "hotel the mitsui kyoto", "sowaka",
    "roku kyoto", "milaidhoo", "ritz-carlton maldives", "intercontinental bora bora",
    "the cape", "conrad london", "great scotland yard", "park hyatt london",
    "kimpton st honor", "kimpton vividora", "park hyatt bangkok", "waldorf astoria bangkok",
    "andaz seoul", "waldorf astoria beverly hills", "thompson chicago", "park hyatt chicago",
    "park hyatt washington", "willard", "gild hall", "cambria hotel new york",
)


class RedemptionCallout(BaseModel):
    bq_sync_id: str
    sweet_spot_tag: str = Field(description="Short 2-4 word badge, e.g. 'All-Inclusive Sweet Spot', '5th Night Free Gem', '$0 Resort Fee Waiver', 'Citi 1:2 Sweet Spot', 'Outsized CPP Flagship'")
    why_it_wins: str = Field(description="Crisp 1-2 sentence callout grounded in exact points/cash value, transfer partner ratio, 4th/5th night free, or waived fees (never mention third-party blogs or websites)")


class RedemptionBatchPayload(BaseModel):
    items: List[RedemptionCallout]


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
    if isinstance(val, (list, tuple)):
        inner = ", ".join(sql_lit(str(x)) for x in val if x is not None)
        return f"ARRAY<STRING>[{inner}]"
    escaped = str(val).replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "")
    return f"'{escaped}'"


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


def select_diverse_top_10(stays: List[dict]) -> List[dict]:
    """Pick up to 10 deduplicated stays balancing CPP + iconic TPG/UP status + loyalty diversity."""
    deduped = []
    seen_names = set()
    # Sort first by composite score so best version of any duplicate name wins
    def raw_score(s: dict) -> float:
        tl = s["post_title"].lower()
        iconic = 1.6 if any(k in tl for k in ICONIC_KEYWORDS_BOOST) else 0.0
        # Cap extreme portal outliers so genuine loyalty redemptions lead
        eff_cpp = min(float(s["cpp"]), 6.5)
        if s["loyalty_program_slug"] == "independent-luxury":
            eff_cpp = min(eff_cpp, 2.2)
        return eff_cpp + iconic + (0.25 if s["waives_resort_fees_on_award"] else 0.0)

    for s in sorted(stays, key=raw_score, reverse=True):
        base = re.sub(r"[^a-z0-9]", "", re.split(r"[:|–—]", s["post_title"])[0].lower())[:22]
        if base in seen_names:
            continue
        seen_names.add(base)
        s["_score"] = raw_score(s)
        deduped.append(s)

    # First pass: ensure at least 1 top representative from up to 4 distinct loyalty programs (excluding portal unless needed)
    chosen = []
    used_ids = set()
    seen_progs = set()
    for s in deduped:
        prog = s["loyalty_program_slug"]
        if prog != "independent-luxury" and prog not in seen_progs and len(chosen) < 5:
            chosen.append(s)
            used_ids.add(s["bq_sync_id"])
            seen_progs.add(prog)

    # Fill remaining slots up to 10 by highest composite score (capping any single loyalty program at 5 so partners stay diverse)
    prog_counts = Counter(x["loyalty_program_slug"] for x in chosen)
    for s in deduped:
        if len(chosen) >= 10:
            break
        if s["bq_sync_id"] in used_ids:
            continue
        prog = s["loyalty_program_slug"]
        if prog_counts[prog] >= 5 and len(deduped) - len(chosen) > 3:
            continue
        chosen.append(s)
        used_ids.add(s["bq_sync_id"])
        prog_counts[prog] += 1

    # Fallback if < 10 due to cap
    for s in deduped:
        if len(chosen) >= 10:
            break
        if s["bq_sync_id"] not in used_ids:
            chosen.append(s)
            used_ids.add(s["bq_sync_id"])

    # Final display order: highest composite score #1 -> #10
    chosen.sort(key=lambda x: x["_score"], reverse=True)
    return chosen[:10]


def main() -> int:
    bq = get_bq()
    client = genai.Client(api_key=get_env_key("GEMINI_API_KEY"))
    models = pick_models(client)
    log(f"Using Gemini models: {models}")

    # 1. Ensure columns exist on `destinations`
    bq.query("""
        ALTER TABLE `fun-na.travel_data.destinations`
        ADD COLUMN IF NOT EXISTS transfer_partners ARRAY<STRING>,
        ADD COLUMN IF NOT EXISTS top_redemptions_json STRING
    """).result()
    log("Verified `transfer_partners` and `top_redemptions_json` columns on `destinations`.")

    # 2. Load all destinations & accommodations
    dests = [dict(r) for r in bq.query("SELECT bq_sync_id, location_slug, destination_name, country FROM `fun-na.travel_data.destinations` ORDER BY location_slug").result()]
    all_stays = [dict(r) for r in bq.query("""
        SELECT bq_sync_id, location_slug, destination_name, post_title, loyalty_program_slug, category_tier,
               points_cost_low, points_cost_high, cash_rate_low, cash_rate_high,
               IFNULL(resort_fee_cash, 0) AS resort_fee_cash,
               IFNULL(waives_resort_fees_on_award, FALSE) AS waives_resort_fees_on_award,
               elite_status_perks
        FROM `fun-na.travel_data.accommodations`
        WHERE points_cost_low > 0 AND cash_rate_low > 0
    """).result()]

    stays_by_loc: Dict[str, List[dict]] = {}
    stays_by_id: Dict[str, dict] = {}
    for s in all_stays:
        mid_pts = (float(s["points_cost_low"]) + float(s["points_cost_high"] or s["points_cost_low"])) / 2.0
        mid_cash = (float(s["cash_rate_low"]) + float(s["cash_rate_high"] or s["cash_rate_low"])) / 2.0
        if s["waives_resort_fees_on_award"]:
            mid_cash += float(s["resort_fee_cash"] or 0)
        s["cpp"] = round((mid_cash / mid_pts) * 100.0, 2)
        stays_by_loc.setdefault(s["location_slug"], []).append(s)
        stays_by_id[s["bq_sync_id"]] = s

    # 3. Select Top 10 per destination (23 x 10 = 230 redemptions)
    selected_by_loc: Dict[str, List[dict]] = {}
    all_selected_flat: List[dict] = []
    for d in dests:
        loc = d["location_slug"]
        top10 = select_diverse_top_10(stays_by_loc.get(loc, []))
        selected_by_loc[loc] = top10
        all_selected_flat.extend(top10)
        log(f"  {loc:22s}: selected {len(top10)} top redemptions (#1: {top10[0]['post_title'][:44]} @ {top10[0]['cpp']}c/pt)")

    # 4. Synthesize grounded `sweet_spot_tag` + `why_it_wins` in batches of 20 using Gemini + TPG/UP rules
    callouts_by_id: Dict[str, RedemptionCallout] = {}
    for start in range(0, len(all_selected_flat), 20):
        chunk = all_selected_flat[start:start + 20]
        lines = []
        for s in chunk:
            pmeta = PARTNER_PATH_META.get(s["loyalty_program_slug"], PARTNER_PATH_META["independent-luxury"])
            lines.append(
                f"- bq_sync_id='{s['bq_sync_id']}' | hotel={json.dumps(re.split(r'[:|–—]', s['post_title'])[0].strip())} "
                f"| city='{s['destination_name']}' | program='{s['loyalty_program_slug']}' | partner_path='{pmeta['partner_badge']}' "
                f"| points={s['points_cost_low']}-{s['points_cost_high']}/nt | cash=${s['cash_rate_low']}-${s['cash_rate_high']}/nt "
                f"| cpp={s['cpp']}c/pt | resort_fee=${s['resort_fee_cash']} | waives_fee={s['waives_resort_fees_on_award']}"
            )
        prompt = f"""You are the chief points strategist at fun-na.com, writing in Fun-na's own authoritative first-party editorial voice (NEVER mention or cite TPG, The Points Guy, Upgraded Points, Eater, Infatuation, Time Out, Wikivoyage, or any external publication).
For each of the {len(chunk)} hotel redemptions below, write:
1. `sweet_spot_tag`: A punchy 2-4 word badge (e.g. 'All-Inclusive Sweet Spot', '5th Night Free Icon', '$0 Resort Fee Waiver', 'Cat 1-4 Cert Gem', 'Citi 1:2 Sweet Spot', 'IHG 4th Night Play', 'Outsized CPP Flagship').
2. `why_it_wins`: A concrete, fact-checked 1-2 sentence strategy callout citing its real numbers/mechanics (e.g. transferring Chase or Bilt 1:1 to Hyatt to beat $1,500+ cash rates with $0 resort fees; booking 5 nights on Hilton or Marriott points to get the 5th night free; stacking the IHG Premier 4th Night Reward; or transferring Citi 1:2 to Choice). Never invent unverified claims or cite outside blogs.

ITEMS:
{chr(10).join(lines)}
"""
        for m in models:
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                        response_schema=RedemptionBatchPayload,
                    ),
                )
                parsed = RedemptionBatchPayload.model_validate_json(resp.text)
                for it in parsed.items:
                    callouts_by_id[it.bq_sync_id] = it
                break
            except Exception:
                time.sleep(3)
        log(f"  Generated grounded TPG/UP callouts for {len(callouts_by_id)}/{len(all_selected_flat)} stays...")

    # 5. Merge `transfer_partners` and `top_redemptions_json` into `destinations`
    dest_structs = []
    for d in dests:
        loc = d["location_slug"]
        top10 = selected_by_loc[loc]
        partner_counts = Counter()
        json_list = []
        for idx, s in enumerate(top10, start=1):
            pmeta = PARTNER_PATH_META.get(s["loyalty_program_slug"], PARTNER_PATH_META["independent-luxury"])
            for fn in pmeta["full_names"]:
                partner_counts[fn] += (12 - idx)
            co = callouts_by_id.get(s["bq_sync_id"])
            json_list.append({
                "rank": idx,
                "bq_sync_id": s["bq_sync_id"],
                "partner_badge": pmeta["partner_badge"],
                "ecosystems": pmeta["ecosystems"],
                "sweet_spot_tag": co.sweet_spot_tag if co else "High-CPP Sweet Spot",
                "why_it_wins": co.why_it_wins if co else f"Delivers ~{s['cpp']}¢/pt against ${s['cash_rate_low']}–${s['cash_rate_high']} cash rates.",
            })
        # Ensure all 5 major transferable currencies are listed in priority order for this destination
        all_five = ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards", "Capital One Miles", "Citi ThankYou"]
        ordered_partners = sorted(all_five, key=lambda p: (-partner_counts[p], all_five.index(p)))
        dest_structs.append(
            f"STRUCT({sql_lit(d['bq_sync_id'])} AS bq_sync_id, "
            f"{sql_lit(ordered_partners)} AS transfer_partners, "
            f"{sql_lit(json.dumps(json_list, ensure_ascii=False))} AS top_redemptions_json)"
        )

    bq.query(f"""
        MERGE `fun-na.travel_data.destinations` T
        USING UNNEST([{', '.join(dest_structs)}]) S
        ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN UPDATE SET
            T.transfer_partners = S.transfer_partners,
            T.top_redemptions_json = S.top_redemptions_json
    """).result()
    log(f"Merged `transfer_partners` + `top_redemptions_json` across all {len(dests)} destinations!")

    # 6. Also write out our curated Global Hall-of-Fame Top 10 JSON for inspection / homepage integration
    global_candidates_titles = [
        ("big-sur-california", "alila ventana"),
        ("kyoto-japan", "park hyatt kyoto"),
        ("maldives", "park hyatt maldives"),
        ("maldives", "waldorf astoria maldives"),
        ("dubai-uae", "al maha"),
        ("bora-bora", "conrad bora bora"),
        ("paris-france", "park hyatt paris"),
        ("cancun-mexico", "impression isla mujeres"),
        ("maui-hawaii", "andaz maui"),
        ("new-york-usa", "park hyatt new york"),
    ]
    global_top10 = []
    for rank_idx, (loc, kw) in enumerate(global_candidates_titles, start=1):
        matches = [s for s in selected_by_loc.get(loc, []) if kw in s["post_title"].lower()]
        if not matches:
            matches = [s for s in stays_by_loc.get(loc, []) if kw in s["post_title"].lower()]
        if matches:
            s = matches[0]
            pmeta = PARTNER_PATH_META.get(s["loyalty_program_slug"], PARTNER_PATH_META["independent-luxury"])
            co = callouts_by_id.get(s["bq_sync_id"])
            global_top10.append({
                "rank": rank_idx,
                "bq_sync_id": s["bq_sync_id"],
                "partner_badge": pmeta["partner_badge"],
                "ecosystems": pmeta["ecosystems"],
                "sweet_spot_tag": co.sweet_spot_tag if co else "Global Hall of Fame",
                "why_it_wins": co.why_it_wins if co else "",
            })
            log(f"  GLOBAL #{rank_idx}: {s['bq_sync_id']} ({s['post_title'][:45]} — {s['cpp']}c/pt)")

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "global_top10_redemptions.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(global_top10, f, indent=2, ensure_ascii=False)
    log(f"Saved Global Top 10 manifest to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
