"""Generate 6 grounded, high-quality Q&A pairs for every destination in BigQuery.

Grounding sources per destination:
  1. fun-na.travel_data.wikivoyage_pages (local logistics, transit, neighborhoods, weather, safety)
  2. fun-na.travel_data.v_clean_points_content (TPG + Upgraded Points articles on points & award strategies)
  3. Live fun-na.travel_data.destinations + accommodations + flight_routes (exact synced hotels, points, airports)

Outputs strict JSON [{"q": "...", "a": "..."}, ...] into destinations.faq_json via MERGE.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Dict, List

from google import genai
from google.cloud import bigquery
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"


class FaqItem(BaseModel):
    q: str = Field(description="Clear, specific traveler question mentioning the destination name")
    a: str = Field(description="Concise, factually grounded 2-4 sentence answer using concrete details from the provided sources")


class DestinationFaqPayload(BaseModel):
    faqs: List[FaqItem] = Field(description="Exactly 6 distinct, high-value Q&A pairs covering timing/weather, hotel points sweet spots, award flights, airport transit/getting around, best neighborhoods/family tips, and visa/currency/logistics")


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


def sql_lit(v: str) -> str:
    return "'" + str(v or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").replace("\r", "") + "'"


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


def fetch_grounding(bq: bigquery.Client, dest: dict) -> str:
    city = str(dest["destination_name"] or "").strip()
    loc_slug = str(dest["location_slug"] or "").strip()
    city_esc = city.replace("'", "\\'")
    # Special Wikivoyage title aliases
    wv_aliases = {
        "Washington": "Washington, D.C.",
        "Los Cabos": "Los Cabos",
        "Cancun": "Cancún",
        "Big Sur": "Big Sur",
    }
    wv_title = wv_aliases.get(city, city).replace("'", "\\'")

    parts: List[str] = []

    # 1. Wikivoyage page text
    wv_rows = list(bq.query(f"""
        SELECT title, SUBSTR(plain_text, 1, 3500) AS snippet
        FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_pages`
        WHERE LOWER(title) IN (LOWER('{city_esc}'), LOWER('{wv_title}'))
        LIMIT 1
    """).result())
    if not wv_rows:
        wv_rows = list(bq.query(f"""
            SELECT title, SUBSTR(plain_text, 1, 3500) AS snippet
            FROM `{PROJECT_ID}.{DATASET_ID}.wikivoyage_pages`
            WHERE LOWER(title) LIKE LOWER('%{city_esc}%')
            ORDER BY LENGTH(title) ASC
            LIMIT 1
        """).result())
    if wv_rows:
        parts.append(f"[WIKIVOYAGE: {wv_rows[0]['title']}]\n{wv_rows[0]['snippet']}")

    # 2. TPG & Upgraded Points articles from v_clean_points_content
    pts_rows = list(bq.query(f"""
        SELECT source, title, SUBSTR(content_text, 1, 1400) AS snippet
        FROM `{PROJECT_ID}.{DATASET_ID}.v_clean_points_content`
        WHERE LOWER(title) LIKE LOWER('%{city_esc}%')
           OR LOWER(meta_description) LIKE LOWER('%{city_esc}%')
        ORDER BY content_timestamp DESC
        LIMIT 4
    """).result())
    for pr in pts_rows:
        parts.append(f"[{pr['source']} — {pr['title']}]\n{pr['snippet']}")

    # 3. Synced top accommodations for this destination
    stay_rows = list(bq.query(f"""
        SELECT post_title, loyalty_program_slug, points_cost_low, points_cost_high, waives_resort_fees_on_award
        FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
        WHERE location_slug = {sql_lit(loc_slug)}
        ORDER BY points_cost_low ASC
        LIMIT 8
    """).result())
    if stay_rows:
        stay_lines = [
            f"- {re.split(r'[:|–—]', str(s['post_title']))[0].strip()} ({s['loyalty_program_slug']}, {s['points_cost_low']}-{s['points_cost_high']} pts/nt, waives_resort_fees={s['waives_resort_fees_on_award']})"
            for s in stay_rows
        ]
        parts.append("[LIVE SYNCED HOTELS ON FUN-NA.COM]\n" + "\n".join(stay_lines))

    # 4. Synced flight routes
    airports = dest.get("closest_airports") or []
    if airports:
        ap_sql = ", ".join(sql_lit(a) for a in airports)
        rt_rows = list(bq.query(f"""
            SELECT origin_airport_code, destination_airport_code, flight_duration_hours, award_sweet_spot_notes, best_points_to_use
            FROM `{PROJECT_ID}.{DATASET_ID}.flight_routes`
            WHERE destination_airport_code IN ({ap_sql})
            LIMIT 5
        """).result())
        if rt_rows:
            rt_lines = [
                f"- {r['origin_airport_code']}->{r['destination_airport_code']} ({r['flight_duration_hours']}h) | points={r['best_points_to_use']} | {str(r['award_sweet_spot_notes'] or '')[:160]}"
                for r in rt_rows
            ]
            parts.append("[LIVE SYNCED AWARD FLIGHT ROUTES]\n" + "\n".join(rt_lines))

    return "\n\n".join(parts)


def generate_faqs(client: genai.Client, models: List[str], dest: dict, grounding: str) -> List[Dict[str, str]]:
    city = dest["destination_name"]
    country = dest["country"]
    best_months = ", ".join(dest.get("best_months_to_visit") or [])
    airports = ", ".join(dest.get("closest_airports") or [])
    currency = dest.get("currency_code") or ""
    visa = "Yes" if dest.get("visa_required_us_citizens") else "No (standard short tourist stay)"

    prompt = f"""You are the senior travel & points editor for fun-na.com.
Write EXACTLY 6 high-quality, factually grounded FAQ pairs for {city}, {country}.

Destination metadata:
- Best months to visit: {best_months}
- Closest airports: {airports}
- Local currency: {currency}
- Visa required for US citizens: {visa}
- Weather vibe: {dest.get('weather_vibe') or ''}
- Getting around: {dest.get('getting_around_mode') or ''}
- Flight points sweet spots: {dest.get('flight_points_sweet_spots') or ''}
- Hotel points sweet spots: {dest.get('hotel_points_sweet_spots') or ''}

STRICT FACTUAL RULES:
- Ground every claim in the TPG, Upgraded Points, Wikivoyage, and live synced hotel/route data below.
- ONLY World of Hyatt and Hilton Honors waive resort fees on award stays; NEVER claim Marriott, IHG, Accor, Choice, or Wyndham waive resort fees.
- Do NOT invent fake point costs; cite realistic ranges from the synced hotels and articles below.
- Cover these 6 distinct high-intent topics (1 Q&A each):
  1. Best time to visit {city} (months, weather, shoulder season value)
  2. Best hotel points redemptions & loyalty sweet spots in {city}
  3. Best ways to fly to {city} using credit card points / airline miles
  4. Getting from the airport to {city} and getting around locally
  5. Best neighborhoods or areas to stay in {city} (including family-friendly tips)
  6. Practical logistics for {city} (visa/entry for US travelers, currency/cards, tipping or safety)
- Keep each answer crisp, helpful, scannable (2-4 sentences), and completely free of markdown asterisks or bullet lists.

GROUNDING CONTEXT:
{grounding[:9500]}
"""

    for m in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                        response_schema=DestinationFaqPayload,
                    ),
                )
                parsed = DestinationFaqPayload.model_validate_json(resp.text)
                cleaned = [
                    {"q": item.q.strip(), "a": item.a.strip()}
                    for item in parsed.faqs
                    if item.q.strip() and item.a.strip()
                ]
                if len(cleaned) >= 5:
                    return cleaned
            except Exception as e:
                if "503" in str(e) or "429" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(3 * (attempt + 1))
                    continue
                log(f"  [WARN] {m} error on {city}: {e}")
                break
    return []


def main() -> int:
    api_key = get_env_key("GEMINI_API_KEY")
    if not api_key:
        log("ERROR: GEMINI_API_KEY missing")
        return 1

    bq = get_bq()
    client = genai.Client(api_key=api_key)
    models = pick_models(client)
    log(f"Using Gemini models: {models}")

    dests = [dict(r) for r in bq.query(f"""
        SELECT bq_sync_id, destination_name, country, location_slug, best_months_to_visit,
               closest_airports, currency_code, visa_required_us_citizens, weather_vibe,
               getting_around_mode, flight_points_sweet_spots, hotel_points_sweet_spots
        FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
        ORDER BY destination_name
    """).result()]
    log(f"Loaded {len(dests)} destinations.")

    updates = []
    for idx, d in enumerate(dests, 1):
        city = d["destination_name"]
        grounding = fetch_grounding(bq, d)
        faqs = generate_faqs(client, models, d, grounding)
        if len(faqs) >= 5:
            updates.append({
                "bq_sync_id": d["bq_sync_id"],
                "faq_json": json.dumps(faqs, ensure_ascii=False),
            })
            log(f"[{idx:2d}/{len(dests)}] {city:16s} -> {len(faqs)} grounded Q&As (grounding={len(grounding)} chars)")
        else:
            log(f"[{idx:2d}/{len(dests)}] {city:16s} -> FAILED (<5 FAQs)")

    if updates:
        structs = [
            f"STRUCT({sql_lit(u['bq_sync_id'])} AS bq_sync_id, {sql_lit(u['faq_json'])} AS faq_json)"
            for u in updates
        ]
        bq.query(f"""
            MERGE `{PROJECT_ID}.{DATASET_ID}.destinations` T
            USING UNNEST([{', '.join(structs)}]) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED THEN UPDATE SET T.faq_json = S.faq_json
        """).result()
        log(f"MERGED {len(updates)}/{len(dests)} destinations into BigQuery!")

    # Final verification
    counts = []
    for r in bq.query(f"SELECT destination_name, faq_json FROM `{PROJECT_ID}.{DATASET_ID}.destinations` ORDER BY destination_name").result():
        arr = json.loads(r["faq_json"] or "[]")
        counts.append((r["destination_name"], len(arr)))
    under_5 = [c for c in counts if c[1] < 5]
    log(f"DONE! All 22 destinations min_faqs={min(c[1] for c in counts)}, under_5={len(under_5)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
