#!/usr/bin/env python3
"""
Idempotent BigQuery upsert for fun-na.com personal credit card referral URLs.

- Inspects live rows in `fun-na.travel_data.credit_cards` first so existing `bq_sync_id`
  rows update in place (preserving `wp_post_id` and avoiding duplicate WordPress posts).
- Upserts the 8 verified 2026 personal referral cards with `is_active = TRUE` and
  `last_verified_timestamp = CURRENT_TIMESTAMP()`.
- Deactivates (`is_active = FALSE`) any remaining secondary cards still pointing to
  `fun-na.com` / `/contact/` so visitors never hit placeholder links.

Usage:
  python update_card_referrals.py --dry-run
  python update_card_referrals.py --execute
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import urllib.request
import google.auth
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery
from google.oauth2.credentials import Credentials

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
TABLE_FQN = f"{PROJECT_ID}.{DATASET_ID}.credit_cards"

CHASE_TRANSFER_PARTNERS = [
    "world-of-hyatt",
    "marriott-bonvoy",
    "ihg-one-rewards",
    "MileagePlus",
    "Aeroplan",
    "Flying Blue",
    "Executive Club",
    "Flying Club",
    "KrisFlyer",
    "Rapid Rewards",
]

AMEX_TRANSFER_PARTNERS = [
    "hilton-honors",
    "marriott-bonvoy",
    "choice-privileges",
    "SkyMiles",
    "ANA Mileage Club",
    "Aeroplan",
    "Flying Blue",
    "Flying Club",
    "Executive Club",
    "KrisFlyer",
    "Skywards",
    "Asia Miles",
]

BILT_TRANSFER_PARTNERS = [
    "world-of-hyatt",
    "ihg-one-rewards",
    "accor-live-limitless",
    "Atmos Rewards",
    "MileagePlus",
    "Aeroplan",
    "Flying Blue",
    "Executive Club",
    "Flying Club",
    "Asia Miles",
    "JAL Mileage Bank",
    "Iberia Plus",
    "Privilege Club",
    "Skywards",
]

CAPITAL_ONE_TRANSFER_PARTNERS = [
    "accor-live-limitless",
    "choice-privileges",
    "wyndham-rewards",
    "Aeroplan",
    "Flying Blue",
    "Executive Club",
    "Flying Club",
    "JAL Mileage Bank",
    "KrisFlyer",
    "Asia Miles",
    "Skywards",
]

CITI_TRANSFER_PARTNERS = [
    "choice-privileges",
    "wyndham-rewards",
    "accor-live-limitless",
    "AAdvantage",
    "Flying Blue",
    "Flying Club",
    "KrisFlyer",
    "Privilege Club",
    "Skywards",
    "Asia Miles",
    "TrueBlue",
]


def build_referral_cards(
    all_dest_slugs: list[str],
    hilton_dest_slugs: list[str],
    marriott_dest_slugs: list[str] | None = None,
    hyatt_dest_slugs: list[str] | None = None,
    ihg_dest_slugs: list[str] | None = None,
) -> list[dict]:
    hilton_slugs = hilton_dest_slugs if hilton_dest_slugs else all_dest_slugs
    marriott_slugs = marriott_dest_slugs if marriott_dest_slugs else all_dest_slugs
    hyatt_slugs = hyatt_dest_slugs if hyatt_dest_slugs else all_dest_slugs
    ihg_slugs = ihg_dest_slugs if ihg_dest_slugs else all_dest_slugs
    return [
        {
            "bq_sync_id": "card_chase_sapphire_reserve",
            "card_name": "Chase Sapphire Reserve®",
            "issuer": "Chase",
            "points_ecosystem": "Chase Ultimate Rewards",
            "referral_url": "https://www.referyourchasecard.com/19y/6EMW0R8ADH",
            "current_bonus": "100,000 bonus points",
            "spend_requirement": "$6,000 in first 3 months",
            "annual_fee": 795,
            "transfer_partners": CHASE_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "$300 flexible annual travel credit, Chase Sapphire Lounge & Priority Pass access, and 1:1 point transfers to World of Hyatt, United, Air Canada Aeroplan, and Flying Blue.",
            "best_for_tag": "Best Premium Lounge & Hyatt Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_chase_sapphire_preferred",
            "card_name": "Chase Sapphire Preferred®",
            "issuer": "Chase",
            "points_ecosystem": "Chase Ultimate Rewards",
            "referral_url": "https://www.referyourchasecard.com/19y/6EMW0R8ADH",
            "current_bonus": "75,000 bonus points",
            "spend_requirement": "$5,000 in first 3 months",
            "annual_fee": 95,
            "transfer_partners": CHASE_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "Earn 3x on dining, $100 Annual Chase Travel Hotel Credit, primary rental car coverage, 1:1 point transfers to United, Aeroplan & Flying Blue, and 4:3 transfers to World of Hyatt.",
            "best_for_tag": "Best Overall Starter Travel Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_chase_freedom_unlimited",
            "card_name": "Chase Freedom Unlimited®",
            "issuer": "Chase",
            "points_ecosystem": "Chase Ultimate Rewards",
            "referral_url": "https://www.referyourchasecard.com/18n/19QYOZ8ZSE",
            "current_bonus": "$200 cash back bonus",
            "spend_requirement": "$500 in first 3 months",
            "annual_fee": 0,
            "transfer_partners": [],
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "3% on dining & drugstores, 1.5% on everything else — pairs with Sapphire to convert cash back into transferable Ultimate Rewards points.",
            "best_for_tag": "Best $0-Fee Everyday & Dining",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_chase_freedom_flex",
            "card_name": "Chase Freedom Flex®",
            "issuer": "Chase",
            "points_ecosystem": "Chase Ultimate Rewards",
            "referral_url": "https://www.referyourchasecard.com/18n/X66EXN8FWT",
            "current_bonus": "$200 cash back bonus",
            "spend_requirement": "$500 in first 3 months",
            "annual_fee": 0,
            "transfer_partners": [],
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "5% on quarterly bonus categories plus 3% on dining & drugstores — pairs with Sapphire for full airline & hotel transfers.",
            "best_for_tag": "Best $0-Fee 5% Bonus Categories",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_amex_platinum",
            "card_name": "The Platinum Card® from American Express",
            "issuer": "American Express",
            "points_ecosystem": "Amex Membership Rewards",
            "referral_url": "https://americanexpress.com/en-us/referral/platinum-card?ref=WILLIBNN4j&XL=MNINS",
            "current_bonus": "As high as 175,000 Membership Rewards® points",
            "spend_requirement": "$8,000 in first 6 months (Welcome offers vary and you may not be eligible for an offer)",
            "annual_fee": 895,
            "transfer_partners": AMEX_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "5x points on flights booked directly with airlines, Centurion & Delta Sky Club lounge access, Fine Hotels + Resorts perks, and Hilton & Marriott Gold elite status.",
            "best_for_tag": "Best for Lounges & Luxury Perks",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_amex_gold",
            "card_name": "American Express® Gold Card",
            "issuer": "American Express",
            "points_ecosystem": "Amex Membership Rewards",
            "referral_url": "https://americanexpress.com/en-us/referral/gold-card?ref=JENNIBke9c&XLINK=MYCP",
            "current_bonus": "As high as 100,000 Membership Rewards® points",
            "spend_requirement": "$8,000 in first 6 months (Welcome offers vary and you may not be eligible for an offer)",
            "annual_fee": 325,
            "transfer_partners": AMEX_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "4x Membership Rewards points at restaurants worldwide and U.S. supermarkets, 3x on flights booked directly with airlines, plus annual dining, Resy, and Uber Cash credits.",
            "best_for_tag": "Best for Dining & Groceries",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_hilton_honors_aspire",
            "card_name": "Hilton Honors American Express Aspire Card",
            "issuer": "American Express",
            "points_ecosystem": "Hilton Honors",
            "referral_url": "https://americanexpress.com/en-us/referral/hilton-honors?ref=WILLIB5oZe&XL=MNINS",
            "current_bonus": "150,000 Hilton Honors bonus points",
            "spend_requirement": "$6,000 in first 6 months (Welcome offers vary)",
            "annual_fee": 550,
            "transfer_partners": ["hilton-honors"],
            "associated_destination_slugs": hilton_slugs,
            "highlight_perk": "Automatic top-tier Hilton Diamond status, annual Free Night Reward valid at Waldorf Astoria & Conrad resorts, $400 Hilton Resort credit, and $200 flight credit.",
            "best_for_tag": "Best Luxury Resort & Free Night Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_hilton_honors_amex",
            "card_name": "Hilton Honors American Express Card",
            "issuer": "American Express",
            "points_ecosystem": "Hilton Honors",
            "referral_url": "https://americanexpress.com/en-us/referral/hilton-honors?ref=WILLIB5oZe&XL=MNINS",
            "current_bonus": "70,000 bonus points + Free Night Reward",
            "spend_requirement": "$2,000 in first 6 months (Welcome offers vary)",
            "annual_fee": 0,
            "transfer_partners": ["hilton-honors"],
            "associated_destination_slugs": hilton_slugs,
            "highlight_perk": "$0 annual fee with automatic Hilton Honors Silver status (unlocking 5th Night Free on standard point stays), 7x at Hilton, and 5x at U.S. restaurants, supermarkets & gas.",
            "best_for_tag": "Best $0-Fee Hilton Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_bilt_blue",
            "card_name": "Bilt Blue Card",
            "issuer": "Bilt",
            "points_ecosystem": "Bilt Rewards",
            "referral_url": "https://www.bilt.com/card?invite=UDVHSWSM",
            "current_bonus": "$100 Bilt Cash + up to 1.25x pts on rent & mortgage",
            "spend_requirement": "Upon approval ($0 annual fee)",
            "annual_fee": 0,
            "transfer_partners": BILT_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "$0 annual fee with up to 1.25x points on both rent and mortgage payments ($0 transaction fees), up to 4x at Bilt partner restaurants, and transfers to Atmos Rewards (Alaska & Hawaiian), World of Hyatt (1:1 through Dec 31, 2026; 4:3 starting Jan 1, 2027), JAL, United, Aeroplan, and Flying Blue.",
            "best_for_tag": "Best $0-Fee Rent & Mortgage Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_bilt_obsidian",
            "card_name": "Bilt Obsidian Card",
            "issuer": "Bilt",
            "points_ecosystem": "Bilt Rewards",
            "referral_url": "https://www.bilt.com/card?invite=UDVHSWSM",
            "current_bonus": "$200 Bilt Cash + up to 1.25x pts on rent & mortgage",
            "spend_requirement": "Upon approval (+ $100 annual Bilt Cash credit)",
            "annual_fee": 95,
            "transfer_partners": BILT_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "Up to 1.25x points on rent and mortgage payments ($0 transaction fees), $100 annual Bilt Cash credit (offsetting the $95 fee), up to 6x at Bilt partner restaurants, 3x on your choice of dining or groceries (up to $25k/yr on grocery), and 2x on travel.",
            "best_for_tag": "Best $95 Rent, Mortgage & 3x Food Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_bilt_palladium",
            "card_name": "Bilt Palladium Card",
            "issuer": "Bilt",
            "points_ecosystem": "Bilt Rewards",
            "referral_url": "https://www.bilt.com/card?invite=UDVHSWSM",
            "current_bonus": "50,000 Bilt Points + Gold Status + $300 Bilt Cash",
            "spend_requirement": "$4,000 non-housing spend in first 90 days",
            "annual_fee": 495,
            "transfer_partners": BILT_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "Up to 1.25x points on rent and mortgage payments ($0 transaction fees), flat 2x points on all everyday purchases, Priority Pass airport lounge access, up to $600 in annual Bilt Cash / Bilt Travel hotel credits, and Bilt Gold Status.",
            "best_for_tag": "Best 2x Catch-All + Mortgage & Lounge Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_marriott_bonvoy_boundless",
            "card_name": "Marriott Bonvoy Boundless® Credit Card",
            "issuer": "Chase",
            "points_ecosystem": "Marriott Bonvoy",
            "referral_url": "https://creditcards.chase.com/travel-credit-cards/marriott-bonvoy/boundless",
            "current_bonus": "3 Free Night Awards (up to 50,000 points each)",
            "spend_requirement": "$3,000 in first 3 months",
            "annual_fee": 95,
            "transfer_partners": ["marriott-bonvoy"],
            "associated_destination_slugs": marriott_slugs,
            "highlight_perk": "Annual Free Night Award (up to 35,000 points, top-off eligible) every account anniversary, up to 17x total points at Marriott Bonvoy hotels, automatic Silver Elite status, and 15 Elite Night Credits each year.",
            "best_for_tag": "Best $95 Marriott Free-Night Keeper",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_marriott_bonvoy_brilliant",
            "card_name": "Marriott Bonvoy Brilliant® American Express® Card",
            "issuer": "American Express",
            "points_ecosystem": "Marriott Bonvoy",
            "referral_url": "https://www.americanexpress.com/us/credit-cards/card/marriott-bonvoy-brilliant/",
            "current_bonus": "100,000 Marriott Bonvoy® bonus points",
            "spend_requirement": "$6,000 in first 6 months (Welcome offers vary)",
            "annual_fee": 650,
            "transfer_partners": ["marriott-bonvoy"],
            "associated_destination_slugs": marriott_slugs,
            "highlight_perk": "Automatic Marriott Bonvoy Platinum Elite status (free breakfast, lounge access & 4pm late checkout), up to $300 annual dining statement credits ($25/mo), Annual Free Night Award (up to 85,000 points), Priority Pass lounges, and 25 Elite Night Credits.",
            "best_for_tag": "Best for Instant Marriott Platinum & 85k Free Night",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_marriott_bonvoy_bevy",
            "card_name": "Marriott Bonvoy Bevy® American Express® Card",
            "issuer": "American Express",
            "points_ecosystem": "Marriott Bonvoy",
            "referral_url": "https://www.americanexpress.com/us/credit-cards/card/marriott-bonvoy-bevy/",
            "current_bonus": "150,000 Marriott Bonvoy® bonus points",
            "spend_requirement": "$5,000 in first 6 months (Welcome offers vary)",
            "annual_fee": 250,
            "transfer_partners": ["marriott-bonvoy"],
            "associated_destination_slugs": marriott_slugs,
            "highlight_perk": "Automatic Marriott Bonvoy Gold Elite status, 6x at Marriott hotels, 4x at restaurants worldwide and U.S. supermarkets (up to $15,000/yr combined), 1,000 bonus points per paid stay, 15 Elite Night Credits, and a 50,000-pt Free Night Award after $15,000 annual spend.",
            "best_for_tag": "Best Mid-Tier Marriott Earner & Gold Status",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_marriott_bonvoy_bold",
            "card_name": "Marriott Bonvoy Bold® Credit Card",
            "issuer": "Chase",
            "points_ecosystem": "Marriott Bonvoy",
            "referral_url": "https://creditcards.chase.com/travel-credit-cards/marriott-bonvoy/bold",
            "current_bonus": "45,000 Marriott Bonvoy® bonus points",
            "spend_requirement": "$1,000 in first 3 months",
            "annual_fee": 0,
            "transfer_partners": ["marriott-bonvoy"],
            "associated_destination_slugs": marriott_slugs,
            "highlight_perk": "$0 annual fee entry into Marriott Bonvoy with up to 14x total points at Marriott hotels, automatic Silver Elite status, 5 Elite Night Credits each year, and $0 foreign transaction fees.",
            "best_for_tag": "Best $0-Fee Marriott Starter Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_world_of_hyatt",
            "card_name": "The World of Hyatt Credit Card",
            "issuer": "Chase",
            "points_ecosystem": "World of Hyatt",
            "referral_url": "https://creditcards.chase.com/travel-credit-cards/world-of-hyatt-credit-card",
            "current_bonus": "4 Free Night Awards (Category 1–4 Hyatt hotels)",
            "spend_requirement": "$5,000 in first 3 months",
            "annual_fee": 95,
            "transfer_partners": ["world-of-hyatt"],
            "associated_destination_slugs": hyatt_slugs,
            "highlight_perk": "Annual Category 1–4 Free Night Award every cardmember anniversary (plus a 2nd Free Night after $15,000 calendar-year spend), up to 9x total points at Hyatt, automatic Discoverist status, and 5 tier-qualifying night credits each year.",
            "best_for_tag": "Best $95 Annual Hyatt Free-Night Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_ihg_one_rewards_premier",
            "card_name": "IHG One Rewards Premier Credit Card",
            "issuer": "Chase",
            "points_ecosystem": "IHG One Rewards",
            "referral_url": "https://creditcards.chase.com/travel-credit-cards/ihg-rewards-club/premier",
            "current_bonus": "140,000 IHG One Rewards bonus points",
            "spend_requirement": "$3,000 in first 3 months",
            "annual_fee": 150,
            "transfer_partners": ["ihg-one-rewards"],
            "associated_destination_slugs": ihg_slugs,
            "highlight_perk": "4th Night Free on IHG point stays, Annual Anniversary Free Night (up to 50,000 points, top-off eligible), automatic IHG Platinum Elite status, up to 24x total points at IHG, and Global Entry / TSA PreCheck credit.",
            "best_for_tag": "Best for IHG 4th-Night-Free & 50k Free Night",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_capital_one_venture_x",
            "card_name": "Capital One Venture X Rewards Credit Card",
            "issuer": "Capital One",
            "points_ecosystem": "Capital One Miles",
            "referral_url": "https://www.capitalone.com/credit-cards/venture-x/",
            "current_bonus": "75,000 bonus miles",
            "spend_requirement": "$4,000 in first 3 months",
            "annual_fee": 395,
            "transfer_partners": CAPITAL_ONE_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "$300 annual Capital One Travel credit, 10,000 anniversary bonus miles every year, flat 2x miles on all everyday purchases, Capital One Lounge & Priority Pass access, and 1:1 transfers to Aeroplan, Flying Blue, British Airways, Virgin Atlantic, and JAL.",
            "best_for_tag": "Best Positive-Carry 2x Lounge Card",
            "is_active": True,
        },
        {
            "bq_sync_id": "card_citi_strata_premier",
            "card_name": "Citi Strata Premier® Card",
            "issuer": "Citi",
            "points_ecosystem": "Citi ThankYou",
            "referral_url": "https://www.citi.com/credit-cards/citi-strata-premier-credit-card",
            "current_bonus": "60,000 ThankYou® bonus points",
            "spend_requirement": "$4,000 in first 3 months",
            "annual_fee": 95,
            "transfer_partners": CITI_TRANSFER_PARTNERS,
            "associated_destination_slugs": all_dest_slugs,
            "highlight_perk": "$100 annual hotel savings benefit on $500+ Citi Travel stays, 3x on air travel, hotels, restaurants, supermarkets & gas/EV charging, plus 1:1 transfers to American Airlines AAdvantage, Virgin Atlantic, Flying Blue, and Choice Privileges (1:2).",
            "best_for_tag": "Best $95 Card for AAdvantage & 3x Everyday",
            "is_active": True,
        },
    ]


MERGE_SQL = f"""
MERGE `{TABLE_FQN}` AS T
USING (
  SELECT
    @bq_sync_id AS bq_sync_id,
    @card_name AS card_name,
    @issuer AS issuer,
    @points_ecosystem AS points_ecosystem,
    @referral_url AS referral_url,
    @current_bonus AS current_bonus,
    @spend_requirement AS spend_requirement,
    @annual_fee AS annual_fee,
    @transfer_partners AS transfer_partners,
    @associated_destination_slugs AS associated_destination_slugs,
    @highlight_perk AS highlight_perk,
    @best_for_tag AS best_for_tag,
    @is_active AS is_active
) AS S
ON T.bq_sync_id = S.bq_sync_id
WHEN MATCHED THEN
  UPDATE SET
    card_name = S.card_name,
    issuer = S.issuer,
    points_ecosystem = S.points_ecosystem,
    referral_url = CASE
      WHEN T.referral_url IS NOT NULL
        AND STARTS_WITH(LOWER(TRIM(T.referral_url)), 'https://')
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
    is_active = S.is_active,
    last_verified_timestamp = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN
  INSERT (
    bq_sync_id,
    card_name,
    issuer,
    points_ecosystem,
    referral_url,
    current_bonus,
    spend_requirement,
    annual_fee,
    transfer_partners,
    associated_destination_slugs,
    highlight_perk,
    best_for_tag,
    is_active,
    last_verified_timestamp
  )
  VALUES (
    S.bq_sync_id,
    S.card_name,
    S.issuer,
    S.points_ecosystem,
    S.referral_url,
    S.current_bonus,
    S.spend_requirement,
    S.annual_fee,
    S.transfer_partners,
    S.associated_destination_slugs,
    S.highlight_perk,
    S.best_for_tag,
    S.is_active,
    CURRENT_TIMESTAMP()
  )
"""

DEACTIVATE_PLACEHOLDERS_SQL = f"""
UPDATE `{TABLE_FQN}`
SET
  is_active = FALSE,
  last_verified_timestamp = CURRENT_TIMESTAMP()
WHERE
  referral_url IS NULL
  OR TRIM(referral_url) = ''
  OR LOWER(referral_url) LIKE '%fun-na.com%'
  OR LOWER(referral_url) LIKE '%/contact%'
"""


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
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Upsert personal credit card referral links in BigQuery.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview changes without modifying BigQuery (default).")
    mode.add_argument("--execute", action="store_true", help="Execute BigQuery MERGE and placeholder deactivation.")
    parser.add_argument("--sync-wp-ids", action="store_true", help="Backfill wp_post_id in BigQuery from live WordPress REST API.")
    args = parser.parse_args()

    execute = bool(args.execute)
    client = get_bigquery_client()

    if args.sync_wp_ids:
        req = urllib.request.Request(
            "https://fun-na.com/wp-json/wp/v2/credit_cards?per_page=50",
            headers={"User-Agent": "funna-referral-audit/1.0"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            wp_posts = json.loads(resp.read().decode("utf-8"))
        pairs = []
        for p in wp_posts:
            sid = str((p.get("meta") or {}).get("bq_sync_id") or "").strip()
            pid = int(p.get("id") or 0)
            if sid and pid > 0:
                pairs.append(f"STRUCT('{sid}' AS bq_sync_id, {pid} AS wp_post_id)")
        if pairs:
            sql = f"""
            MERGE `{TABLE_FQN}` T
            USING UNNEST([{', '.join(pairs)}]) S
            ON T.bq_sync_id = S.bq_sync_id
            WHEN MATCHED AND (T.wp_post_id IS NULL OR T.wp_post_id != S.wp_post_id) THEN
              UPDATE SET wp_post_id = S.wp_post_id
            """
            job = client.query(sql)
            job.result()
            print(f"Synced wp_post_id for {job.num_dml_affected_rows} rows (from {len(pairs)} WP posts).")
        if not execute and not args.dry_run:
            return

    print(f"=== Inspecting Live `{TABLE_FQN}` ===")
    inspect_sql = f"""
    SELECT
      bq_sync_id, wp_post_id, card_name, issuer, points_ecosystem,
      annual_fee, current_bonus, referral_url, is_active
    FROM `{TABLE_FQN}`
    ORDER BY bq_sync_id
    """
    existing_rows = {r["bq_sync_id"]: dict(r) for r in client.query(inspect_sql).result()}
    print(f"Found {len(existing_rows)} existing rows in `{TABLE_FQN}`:")
    for sid, r in existing_rows.items():
        print(
            f"  - {sid}: name={r['card_name']!r}, wp_post_id={r['wp_post_id']}, "
            f"fee=${r['annual_fee']}, active={r['is_active']}, url={r['referral_url']!r}"
        )

    dest_sql = f"""
    SELECT DISTINCT LOWER(TRIM(location_slug)) AS slug
    FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
    WHERE location_slug IS NOT NULL AND TRIM(location_slug) != ''
    ORDER BY slug
    """
    all_dest_slugs = [r["slug"] for r in client.query(dest_sql).result()]

    def slugs_for_chain(chain_slug: str) -> list[str]:
        sql = f"""
        SELECT DISTINCT LOWER(TRIM(location_slug)) AS slug
        FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
        WHERE LOWER(TRIM(loyalty_program_slug)) = '{chain_slug}'
          AND location_slug IS NOT NULL AND TRIM(location_slug) != ''
        ORDER BY slug
        """
        return [r["slug"] for r in client.query(sql).result()]

    hilton_dest_slugs = slugs_for_chain("hilton-honors")
    marriott_dest_slugs = slugs_for_chain("marriott-bonvoy")
    hyatt_dest_slugs = slugs_for_chain("world-of-hyatt")
    ihg_dest_slugs = slugs_for_chain("ihg-one-rewards")
    print(
        f"\nLoaded {len(all_dest_slugs)} live destination slugs "
        f"(Hilton={len(hilton_dest_slugs)}, Marriott={len(marriott_dest_slugs)}, "
        f"Hyatt={len(hyatt_dest_slugs)}, IHG={len(ihg_dest_slugs)})."
    )

    target_cards = build_referral_cards(
        all_dest_slugs,
        hilton_dest_slugs,
        marriott_dest_slugs=marriott_dest_slugs,
        hyatt_dest_slugs=hyatt_dest_slugs,
        ihg_dest_slugs=ihg_dest_slugs,
    )
    target_ids = {c["bq_sync_id"] for c in target_cards}

    print(f"\n=== Planned Referral Upserts ({'EXECUTE' if execute else 'DRY-RUN'}) ===")
    for c in target_cards:
        action = "UPDATE IN PLACE" if c["bq_sync_id"] in existing_rows else "INSERT NEW"
        wp_id = existing_rows.get(c["bq_sync_id"], {}).get("wp_post_id")
        print(
            f"  [{action}] {c['bq_sync_id']} (wp_post_id={wp_id}) -> {c['card_name']} "
            f"| ${c['annual_fee']}/yr | {c['current_bonus']} | {c['referral_url']}"
        )

    to_deactivate = [
        sid for sid, r in existing_rows.items()
        if sid not in target_ids and (
            not r.get("referral_url")
            or "fun-na.com" in str(r.get("referral_url")).lower()
            or "/contact" in str(r.get("referral_url")).lower()
        )
    ]
    print(f"\n=== Planned Secondary Placeholder Deactivations ({len(to_deactivate)}) ===")
    for sid in to_deactivate:
        print(f"  [DEACTIVATE is_active=FALSE] {sid} ({existing_rows[sid]['card_name']})")

    if not execute:
        print("\nDry-run complete. Re-run with --execute to apply changes to BigQuery.")
        return

    print("\nExecuting MERGE statements...")
    for c in target_cards:
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("bq_sync_id", "STRING", c["bq_sync_id"]),
                bigquery.ScalarQueryParameter("card_name", "STRING", c["card_name"]),
                bigquery.ScalarQueryParameter("issuer", "STRING", c["issuer"]),
                bigquery.ScalarQueryParameter("points_ecosystem", "STRING", c["points_ecosystem"]),
                bigquery.ScalarQueryParameter("referral_url", "STRING", c["referral_url"]),
                bigquery.ScalarQueryParameter("current_bonus", "STRING", c["current_bonus"]),
                bigquery.ScalarQueryParameter("spend_requirement", "STRING", c["spend_requirement"]),
                bigquery.ScalarQueryParameter("annual_fee", "INT64", c["annual_fee"]),
                bigquery.ArrayQueryParameter("transfer_partners", "STRING", c["transfer_partners"]),
                bigquery.ArrayQueryParameter("associated_destination_slugs", "STRING", c["associated_destination_slugs"]),
                bigquery.ScalarQueryParameter("highlight_perk", "STRING", c["highlight_perk"]),
                bigquery.ScalarQueryParameter("best_for_tag", "STRING", c["best_for_tag"]),
                bigquery.ScalarQueryParameter("is_active", "BOOL", c["is_active"]),
            ]
        )
        client.query(MERGE_SQL, job_config=job_config).result()
        print(f"  ✓ Merged {c['bq_sync_id']} -> {c['referral_url']}")

    deact_job = client.query(DEACTIVATE_PLACEHOLDERS_SQL)
    deact_job.result()
    print(f"  ✓ Deactivated {deact_job.num_dml_affected_rows} placeholder `/contact/` card rows.")

    print("\n=== Post-Execution Verification ===")
    final_rows = list(client.query(inspect_sql).result())
    active_count = sum(1 for r in final_rows if r["is_active"])
    inactive_count = sum(1 for r in final_rows if not r["is_active"])
    bad_active = [
        r["bq_sync_id"] for r in final_rows
        if r["is_active"] and ("fun-na.com" in str(r["referral_url"]).lower() or "/contact" in str(r["referral_url"]).lower())
    ]
    print(f"Total rows: {len(final_rows)} | Active: {active_count} | Inactive: {inactive_count} | Active with /contact/: {len(bad_active)}")
    for r in final_rows:
        status_tag = "ACTIVE  " if r["is_active"] else "INACTIVE"
        print(f"  [{status_tag}] {r['bq_sync_id']}: ${r['annual_fee']}/yr | {r['card_name']} -> {r['referral_url']}")

    if bad_active:
        print(f"ERROR: Active cards still have placeholder URLs: {bad_active}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
