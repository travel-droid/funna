"""Grounded credit_cards populator for fun-na.com.

Queries scraped reference articles in fun-na.travel_data.tpg_raw and
fun-na.travel_data.upgradedpoints_raw alongside live destination, accommodation,
and airline metadata, synthesizes 8-10 flagship US travel/hotel credit cards in
a single structured Gemini call, and merges them idempotently into
fun-na.travel_data.credit_cards.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import List, Optional

import google.auth
from google import genai
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery
from google.genai import errors as genai_errors
from google.genai import types
from google.oauth2.credentials import Credentials
from pydantic import BaseModel, Field

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
REFERRAL_URL = "https://fun-na.com/contact/"

PARTNER_SYNONYMS = {
    "world of hyatt": "world-of-hyatt",
    "hyatt": "world-of-hyatt",
    "world-of-hyatt": "world-of-hyatt",
    "marriott bonvoy": "marriott-bonvoy",
    "marriott": "marriott-bonvoy",
    "marriott-bonvoy": "marriott-bonvoy",
    "hilton honors": "hilton-honors",
    "hilton": "hilton-honors",
    "hilton-honors": "hilton-honors",
    "united mileageplus": "MileagePlus",
    "united": "MileagePlus",
    "mileageplus": "MileagePlus",
    "southwest rapid rewards": "Rapid Rewards",
    "southwest": "Rapid Rewards",
    "rapid rewards": "Rapid Rewards",
    "air france klm flying blue": "Flying Blue",
    "air france/klm flying blue": "Flying Blue",
    "flying blue": "Flying Blue",
    "british airways executive club": "Executive Club",
    "british airways": "Executive Club",
    "executive club": "Executive Club",
    "singapore airlines krisflyer": "KrisFlyer",
    "singapore krisflyer": "KrisFlyer",
    "krisflyer": "KrisFlyer",
    "delta skymiles": "SkyMiles",
    "delta": "SkyMiles",
    "skymiles": "SkyMiles",
    "ana mileage club": "ANA Mileage Club",
    "ana": "ANA Mileage Club",
    "emirates skywards": "Skywards",
    "emirates": "Skywards",
    "skywards": "Skywards",
    "hawaiianmiles": "HawaiianMiles",
    "hawaiian airlines": "HawaiianMiles",
    "american airlines aadvantage": "AAdvantage",
    "aadvantage": "AAdvantage",
}


class ExtractedCard(BaseModel):
    bq_sync_id: str = Field(
        description="Deterministic lowercase snake_case ID, e.g. card_chase_sapphire_preferred, card_amex_platinum"
    )
    card_name: str = Field(description="Official US card name, e.g. Chase Sapphire Preferred Card")
    issuer: str = Field(description="Issuer name: Chase, American Express, Capital One, or Citi")
    points_ecosystem: str = Field(
        description="Ecosystem name: Chase Ultimate Rewards, Amex Membership Rewards, Capital One Miles, Citi ThankYou, World of Hyatt, Marriott Bonvoy, or Hilton Honors"
    )
    current_bonus: str = Field(
        description="Current grounded welcome offer summary, e.g. '75,000 bonus points' or 'As high as 175,000 Membership Rewards points'"
    )
    spend_requirement: str = Field(
        description="Grounded minimum spend requirement and window, e.g. '$5,000 in the first 3 months'"
    )
    annual_fee: int = Field(description="Current annual fee in USD integer, e.g. 95, 325, 395, 550, 895")
    transfer_partners: List[str] = Field(
        description="List of transfer/loyalty partner identifiers chosen strictly from the allowed partner list"
    )
    associated_destination_slugs: List[str] = Field(
        description="2 to 6 matching destination location_slugs chosen strictly from the allowed destination slugs"
    )
    highlight_perk: str = Field(
        description="Original 1-2 sentence Fun-na editorial summary of standout card perks and points strategy value (never copied verbatim)"
    )
    best_for_tag: str = Field(
        description="Short editorial badge, e.g. 'Best for Beginners', 'Best for Dining & Groceries', 'Best for Luxury Lounges', 'Best for Families & Hyatt'"
    )


class ExtractedCatalog(BaseModel):
    cards: List[ExtractedCard] = Field(description="8 to 10 flagship US travel and hotel rewards credit cards")


def list_flash_candidates(client: genai.Client) -> List[str]:
    """Inspect client.models.list() and return ranked fast/Flash Gemini models (newest first)."""
    excluded = ("tts", "image", "audio", "embedding", "vision", "live", "robotics", "computer-use", "aqa")
    candidates = []

    for m in client.models.list():
        raw_name = getattr(m, "name", "") or ""
        model_id = raw_name.replace("models/", "")
        lower = model_id.lower()
        if not lower.startswith("gemini-"):
            continue
        if not ("flash" in lower or "fast" in lower):
            continue
        if any(bad in lower for bad in excluded):
            continue

        actions = getattr(m, "supported_actions", None)
        if actions and "generateContent" not in actions:
            continue

        ver_match = re.match(r"gemini-(\d+)(?:\.(\d+))?", lower)
        if not ver_match:
            continue
        major = int(ver_match.group(1))
        minor = int(ver_match.group(2) or 0)
        if major < 2:
            continue

        # Prefer higher (major, minor), standard flash before lite, stable/latest before dated snapshots
        is_full_flash = 0 if "lite" in lower else 1
        is_clean_alias = 1 if not re.search(r"-\d{2}-\d{2}|-00\d$", lower) else 0
        candidates.append(((major, minor, is_full_flash, is_clean_alias), model_id))

    if not candidates:
        return ["gemini-2.5-flash"]

    candidates.sort(reverse=True)
    ordered = []
    for _, mid in candidates:
        if mid not in ordered:
            ordered.append(mid)
    print(f"Discovered Flash models on key (top candidates): {ordered[:6]} -> primary '{ordered[0]}'")
    return ordered


def fetch_grounding_context(bq: bigquery.Client):
    tpg_sql = f"""
        SELECT url, title, CAST(modified_at AS STRING) AS modified_at, SUBSTR(content_text, 1, 12000) AS excerpt
        FROM `{PROJECT_ID}.{DATASET_ID}.tpg_raw`
        WHERE LOWER(url) LIKE '%/credit-cards/%'
        ORDER BY
          CASE
            WHEN LOWER(url) LIKE '%/reviews/%' AND NOT LOWER(url) LIKE '%business%'
                 AND REGEXP_CONTAINS(LOWER(url), 'sapphire-preferred|sapphire-reserve|amex-gold|american-express-gold|amex-platinum|american-express-platinum|venture-x|strata-premier|world-of-hyatt|boundless|aspire') THEN 0
            WHEN NOT LOWER(url) LIKE '%business%'
                 AND REGEXP_CONTAINS(LOWER(url), 'sapphire-preferred|sapphire-reserve|amex-gold|american-express-gold|amex-platinum|american-express-platinum|venture-x|strata-premier|world-of-hyatt|boundless|aspire') THEN 1
            ELSE 2
          END,
          modified_at DESC
        LIMIT 25
    """
    up_sql = f"""
        SELECT url, title, CAST(modified_at AS STRING) AS modified_at, SUBSTR(content_text, 1, 15000) AS excerpt
        FROM `{PROJECT_ID}.{DATASET_ID}.upgradedpoints_raw`
        WHERE LOWER(url) LIKE '%credit-card%' OR LOWER(content_text) LIKE '%top partner offers%'
        ORDER BY
          CASE
            WHEN LOWER(url) LIKE '%/reviews/%' AND NOT LOWER(url) LIKE '%business%'
                 AND REGEXP_CONTAINS(LOWER(url), 'sapphire-preferred|sapphire-reserve|american-express-gold|amex-gold|american-express-platinum|amex-platinum|venture-x|strata-premier|world-of-hyatt|boundless|aspire') THEN 0
            WHEN LOWER(url) LIKE '%credit-card%' AND NOT LOWER(url) LIKE '%business%'
                 AND REGEXP_CONTAINS(LOWER(url), 'sapphire|platinum|gold|venture-x|strata|hyatt|boundless|aspire') THEN 1
            WHEN LOWER(url) LIKE '%credit-card%' THEN 2
            ELSE 3
          END,
          modified_at DESC
        LIMIT 15
    """
    dest_sql = f"""
        SELECT DISTINCT location_slug, hotel_points_sweet_spots, flight_points_sweet_spots
        FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
        ORDER BY location_slug
    """
    acc_sql = f"""
        SELECT DISTINCT loyalty_program_slug, transfer_partners
        FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
    """
    air_sql = f"""
        SELECT DISTINCT points_program_name, transfer_partners
        FROM `{PROJECT_ID}.{DATASET_ID}.airlines`
    """

    tpg_rows = [dict(r) for r in bq.query(tpg_sql).result()]
    up_rows = [dict(r) for r in bq.query(up_sql).result()]
    dest_rows = [dict(r) for r in bq.query(dest_sql).result()]
    acc_rows = [dict(r) for r in bq.query(acc_sql).result()]
    air_rows = [dict(r) for r in bq.query(air_sql).result()]

    valid_dest_slugs = sorted({r["location_slug"] for r in dest_rows if r.get("location_slug")})
    valid_partners = set()
    for r in acc_rows:
        if r.get("loyalty_program_slug"):
            valid_partners.add(r["loyalty_program_slug"])
        for p in r.get("transfer_partners") or []:
            valid_partners.add(p)
    for r in air_rows:
        if r.get("points_program_name"):
            valid_partners.add(r["points_program_name"])
        for p in r.get("transfer_partners") or []:
            valid_partners.add(p)

    return tpg_rows, up_rows, dest_rows, sorted(valid_dest_slugs), sorted(valid_partners)


def normalize_partners(raw_partners: List[str], valid_set: set) -> List[str]:
    out = []
    seen = set()
    lower_map = {v.lower(): v for v in valid_set}
    for p in raw_partners:
        cleaned = p.strip()
        key = cleaned.lower()
        mapped = PARTNER_SYNONYMS.get(key) or lower_map.get(key)
        if mapped and mapped in valid_set and mapped not in seen:
            seen.add(mapped)
            out.append(mapped)
    return out


def bq_literal(val: str) -> str:
    escaped = str(val).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def bq_array_literal(items: List[str]) -> str:
    if not items:
        return "ARRAY<STRING>[]"
    return "[" + ", ".join(bq_literal(x) for x in items) + "]"


def merge_cards_to_bigquery(bq: bigquery.Client, cards: List[dict]):
    struct_rows = []
    for c in cards:
        struct_rows.append(
            f"STRUCT("
            f"{bq_literal(c['bq_sync_id'])} AS bq_sync_id, "
            f"{bq_literal(c['card_name'])} AS card_name, "
            f"{bq_literal(c['issuer'])} AS issuer, "
            f"{bq_literal(c['points_ecosystem'])} AS points_ecosystem, "
            f"{bq_literal(c['referral_url'])} AS referral_url, "
            f"{bq_literal(c['current_bonus'])} AS current_bonus, "
            f"{bq_literal(c['spend_requirement'])} AS spend_requirement, "
            f"{int(c['annual_fee'])} AS annual_fee, "
            f"{bq_array_literal(c['transfer_partners'])} AS transfer_partners, "
            f"{bq_array_literal(c['associated_destination_slugs'])} AS associated_destination_slugs, "
            f"{bq_literal(c['highlight_perk'])} AS highlight_perk, "
            f"{bq_literal(c['best_for_tag'])} AS best_for_tag"
            f")"
        )

    merge_sql = f"""
        MERGE `{PROJECT_ID}.{DATASET_ID}.credit_cards` T
        USING UNNEST([{", ".join(struct_rows)}]) S
        ON T.bq_sync_id = S.bq_sync_id
        WHEN MATCHED THEN
          UPDATE SET
            card_name = S.card_name,
            issuer = S.issuer,
            points_ecosystem = S.points_ecosystem,
            referral_url = CASE
              WHEN T.referral_url IS NOT NULL
                AND TRIM(T.referral_url) != ''
                AND LOWER(T.referral_url) NOT LIKE '%fun-na.com%'
                AND LOWER(T.referral_url) NOT LIKE '%/contact%'
              THEN T.referral_url
              ELSE S.referral_url
            END,
            current_bonus = S.current_bonus,
            spend_requirement = S.spend_requirement,
            annual_fee = S.annual_fee,
            transfer_partners = S.transfer_partners,
            associated_destination_slugs = S.associated_destination_slugs,
            highlight_perk = S.highlight_perk,
            best_for_tag = S.best_for_tag,
            is_active = CASE
              WHEN T.referral_url IS NOT NULL
                AND TRIM(T.referral_url) != ''
                AND LOWER(T.referral_url) NOT LIKE '%fun-na.com%'
                AND LOWER(T.referral_url) NOT LIKE '%/contact%'
              THEN TRUE
              ELSE FALSE
            END,
            last_verified_timestamp = CURRENT_TIMESTAMP()
        WHEN NOT MATCHED THEN
          INSERT (
            bq_sync_id, wp_post_id, card_name, issuer, points_ecosystem,
            referral_url, current_bonus, spend_requirement, annual_fee,
            transfer_partners, associated_destination_slugs, highlight_perk,
            best_for_tag, is_active, last_verified_timestamp
          )
          VALUES (
            S.bq_sync_id, NULL, S.card_name, S.issuer, S.points_ecosystem,
            S.referral_url, S.current_bonus, S.spend_requirement, S.annual_fee,
            S.transfer_partners, S.associated_destination_slugs, S.highlight_perk,
            S.best_for_tag,
            (S.referral_url IS NOT NULL AND TRIM(S.referral_url) != '' AND LOWER(S.referral_url) NOT LIKE '%fun-na.com%' AND LOWER(S.referral_url) NOT LIKE '%/contact%'),
            CURRENT_TIMESTAMP()
          )
    """
    bq.query(merge_sql).result()


def get_bigquery_client() -> bigquery.Client:
    """Create a BigQuery client using ADC, falling back to gcloud CLI user auth."""
    try:
        creds, _ = google.auth.default()
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    except DefaultCredentialsError:
        gcloud_bin = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        if not gcloud_bin:
            raise
        token = subprocess.check_output([gcloud_bin, "auth", "print-access-token"], text=True).strip()
        return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=token))


def main():
    parser = argparse.ArgumentParser(description="Populate fun-na.travel_data.credit_cards from grounded raw tables.")
    parser.add_argument("--model", default=None, help="Override Gemini model ID (auto-detects newest Flash model by default).")
    parser.add_argument("--dry-run", action="store_true", help="Print extracted JSON and token usage without writing to BigQuery.")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    genai_client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=60_000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    model_candidates = [args.model] if args.model else list_flash_candidates(genai_client)

    bq_client = get_bigquery_client()
    tpg_rows, up_rows, dest_rows, valid_dest_slugs, valid_partners = fetch_grounding_context(bq_client)
    print(f"Loaded {len(tpg_rows)} tpg_raw pages, {len(up_rows)} upgradedpoints_raw pages, {len(valid_dest_slugs)} destinations, {len(valid_partners)} partner values.")

    corpus_blocks = []
    for r in tpg_rows:
        corpus_blocks.append(f"[TPG | {r['modified_at']} | {r['url']}]\nTitle: {r['title']}\n{r['excerpt']}")
    for r in up_rows:
        corpus_blocks.append(f"[UP | {r['modified_at']} | {r['url']}]\nTitle: {r['title']}\n{r['excerpt']}")

    prompt = f"""You are the lead points-strategy analyst for fun-na.com ("Premium Explorer" editorial voice: crisp, authoritative, practical, family- & luxury-travel savvy).

Extract and synthesize 9 flagship personal US travel & hotel credit cards grounded directly in the scraped 2026 reference corpus below:
1. Chase Sapphire Preferred Card (bq_sync_id: card_chase_sapphire_preferred)
2. Chase Sapphire Reserve (bq_sync_id: card_chase_sapphire_reserve)
3. American Express Gold Card (bq_sync_id: card_amex_gold)
4. The Platinum Card from American Express (bq_sync_id: card_amex_platinum)
5. Capital One Venture X Rewards Credit Card (bq_sync_id: card_capital_one_venture_x)
6. Citi Strata Premier Card (bq_sync_id: card_citi_strata_premier)
7. World of Hyatt Credit Card (bq_sync_id: card_world_of_hyatt)
8. Marriott Bonvoy Boundless Credit Card (bq_sync_id: card_marriott_bonvoy_boundless)
9. Hilton Honors American Express Aspire Card (bq_sync_id: card_hilton_honors_aspire)

STRICT RULES:
- Ground annual_fee, current_bonus, and spend_requirement in the 2026 scraped articles below (preferring the most recent modified_at figures when articles differ, e.g. updated 2025/2026 annual fees such as Amex Platinum $895, Amex Gold $325, Chase Sapphire Preferred $95, Venture X $395, etc.).
- Write 100% ORIGINAL, polished highlight_perk (1-2 crisp sentences, zero repeated words) and best_for_tag copy in fun-na.com's voice. NEVER copy-paste sentences or affiliate URLs from TPG or Upgraded Points.
- Choose `associated_destination_slugs` ONLY from this exact list based on each destination's hotel/flight sweet spots:
  {json.dumps(dest_rows, indent=2)}
- Choose `transfer_partners` ONLY from this exact allowed partner list, and ONLY include programs that the specific card's issuer genuinely transfers to or earns directly (e.g., Chase -> 'world-of-hyatt', 'marriott-bonvoy', 'Flying Blue', 'MileagePlus', 'Rapid Rewards', 'Executive Club', 'KrisFlyer'; Amex -> 'hilton-honors', 'marriott-bonvoy', 'ANA Mileage Club', 'Flying Blue', 'SkyMiles', 'HawaiianMiles', 'Executive Club', 'KrisFlyer', 'Skywards'; Capital One -> 'Flying Blue', 'Executive Club', 'KrisFlyer', 'Skywards'; Citi -> 'AAdvantage', 'Flying Blue', 'KrisFlyer', 'Skywards'):
  {json.dumps(valid_partners)}

SCRAPED REFERENCE CORPUS:
{"=" * 60}
{chr(10).join(corpus_blocks)}
"""

    response = None
    model_id = model_candidates[0]
    last_err = None
    for candidate in model_candidates[:6]:
        try:
            model_id = candidate
            print(f"Requesting structured synthesis from '{candidate}'...", flush=True)
            response = genai_client.models.generate_content(
                model=candidate,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ExtractedCatalog,
                    temperature=0.1,
                ),
            )
            break
        except Exception as err:
            last_err = err
            code = getattr(err, "code", None)
            is_transient = isinstance(err, genai_errors.APIError) and code in (404, 408, 429, 500, 503, 504)
            is_timeout = "timeout" in str(err).lower() or "timed out" in str(err).lower()
            if args.model or not (is_transient or is_timeout):
                raise
            print(f"Model '{candidate}' unavailable ({code or type(err).__name__}); trying next Flash model...", flush=True)
    if response is None and last_err is not None:
        raise last_err

    parsed: Optional[ExtractedCatalog] = response.parsed
    if parsed is None:
        parsed = ExtractedCatalog.model_validate_json(response.text)

    valid_dest_set = set(valid_dest_slugs)
    valid_partner_set = set(valid_partners)

    normalized_cards = []
    for card in parsed.cards:
        item = card.model_dump()
        item["bq_sync_id"] = re.sub(r"[^a-z0-9_]", "_", item["bq_sync_id"].lower()).strip("_")
        item["referral_url"] = REFERRAL_URL
        item["is_active"] = True
        item["associated_destination_slugs"] = [
            s for s in item["associated_destination_slugs"] if s in valid_dest_set
        ]
        item["transfer_partners"] = normalize_partners(item["transfer_partners"], valid_partner_set)
        normalized_cards.append(item)

    usage = getattr(response, "usage_metadata", None)
    in_tok = getattr(usage, "prompt_token_count", 0) or 0
    out_tok = getattr(usage, "candidates_token_count", 0) or 0
    est_cost = (in_tok / 1_000_000) * 0.15 + (out_tok / 1_000_000) * 0.60

    print(f"\nModel used: {model_id}")
    print(f"Token usage: prompt={in_tok:,}, output={out_tok:,} (est. Flash cost ~${est_cost:.4f})")
    print(json.dumps(normalized_cards, indent=2))

    if args.dry_run:
        print("\n[DRY RUN] Skipping BigQuery MERGE.")
        return

    merge_cards_to_bigquery(bq_client, normalized_cards)
    print(f"\n[LIVE] Successfully merged {len(normalized_cards)} cards into {PROJECT_ID}.{DATASET_ID}.credit_cards.")


if __name__ == "__main__":
    main()
