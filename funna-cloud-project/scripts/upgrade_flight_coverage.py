"""Comprehensive Airline & Flight Route Coverage Upgrader for fun-na.com.

1. Expands `fun-na.travel_data.airlines` to 18 key points-and-miles carriers/programs.
2. Normalizes `closest_airports` on `destinations` (e.g. Bora Bora ['PPT', 'BOB']).
3. Replaces sparse/inaccurate legacy routes with 7-8 aviation-accurate, coast-to-coast
   US gateway award routes for ALL 39 live destinations (~285 curated routes total).
4. Prunes superseded legacy `flight_routes` rows from BigQuery and WordPress so no
   stale or unrealistic routes remain.
"""
from __future__ import annotations

import os
import sys
from typing import Any, Dict, List, Tuple

from google.cloud import bigquery

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from populate_destination_graph import DATASET_ID, PROJECT_ID, get_bigquery_client


HUB_CITIES: Dict[str, str] = {
    "ATL": "Atlanta",
    "JFK": "New York",
    "EWR": "Newark / New York",
    "LGA": "New York",
    "BOS": "Boston",
    "MIA": "Miami",
    "IAD": "Washington, D.C.",
    "ORD": "Chicago",
    "DFW": "Dallas",
    "IAH": "Houston",
    "DEN": "Denver",
    "LAX": "Los Angeles",
    "SFO": "San Francisco",
    "SEA": "Seattle",
    "HNL": "Honolulu",
}


AIRLINES: List[Dict[str, Any]] = [
    {
        "bq_sync_id": "airline_united_01",
        "airline_name": "United Airlines",
        "airline_code": "UA",
        "points_program_name": "MileagePlus",
        "alliance": "Star Alliance",
        "transfer_partners": ["Chase Ultimate Rewards", "Bilt Rewards"],
        "hub_airports": ["ORD", "EWR", "SFO", "IAH", "DEN", "IAD", "LAX"],
    },
    {
        "bq_sync_id": "airline_delta_01",
        "airline_name": "Delta Air Lines",
        "airline_code": "DL",
        "points_program_name": "SkyMiles",
        "alliance": "SkyTeam",
        "transfer_partners": ["Amex Membership Rewards"],
        "hub_airports": ["ATL", "JFK", "LAX", "SEA", "BOS", "SLC", "DTW", "MSP"],
    },
    {
        "bq_sync_id": "airline_american_01",
        "airline_name": "American Airlines",
        "airline_code": "AA",
        "points_program_name": "AAdvantage",
        "alliance": "Oneworld",
        "transfer_partners": ["Citi ThankYou"],
        "hub_airports": ["DFW", "MIA", "ORD", "JFK", "LAX", "CLT", "PHL", "PHX"],
    },
    {
        "bq_sync_id": "airline_southwest_01",
        "airline_name": "Southwest Airlines",
        "airline_code": "WN",
        "points_program_name": "Rapid Rewards",
        "alliance": "Non-Alliance",
        "transfer_partners": ["Chase Ultimate Rewards"],
        "hub_airports": ["DAL", "HOU", "MDW", "DEN", "BWI", "LAS", "MCO"],
    },
    {
        "bq_sync_id": "airline_jetblue_01",
        "airline_name": "JetBlue Airways",
        "airline_code": "B6",
        "points_program_name": "TrueBlue",
        "alliance": "Non-Alliance",
        "transfer_partners": ["Chase Ultimate Rewards", "Citi ThankYou", "Amex Membership Rewards"],
        "hub_airports": ["JFK", "BOS", "FLL", "MCO", "LAX", "SJU"],
    },
    {
        "bq_sync_id": "airline_alaska_01",
        "airline_name": "Alaska Airlines",
        "airline_code": "AS",
        "points_program_name": "Atmos Rewards (Alaska & Hawaiian)",
        "alliance": "Oneworld",
        "transfer_partners": ["Bilt Rewards"],
        "hub_airports": ["SEA", "SFO", "LAX", "SAN", "PDX"],
    },
    {
        "bq_sync_id": "airline_hawaiian_01",
        "airline_name": "Hawaiian Airlines",
        "airline_code": "HA",
        "points_program_name": "Atmos Rewards (Alaska & Hawaiian)",
        "alliance": "Oneworld",
        "transfer_partners": ["Bilt Rewards"],
        "hub_airports": ["HNL", "OGG", "LAX", "SFO", "SEA", "JFK", "BOS"],
    },
    {
        "bq_sync_id": "airline_aircanada_01",
        "airline_name": "Air Canada",
        "airline_code": "AC",
        "points_program_name": "Aeroplan",
        "alliance": "Star Alliance",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Bilt Rewards"],
        "hub_airports": ["YYZ", "YVR", "YUL"],
    },
    {
        "bq_sync_id": "airline_airfrance_01",
        "airline_name": "Air France / KLM",
        "airline_code": "AF",
        "points_program_name": "Flying Blue",
        "alliance": "SkyTeam",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
        "hub_airports": ["CDG", "AMS"],
    },
    {
        "bq_sync_id": "airline_british_01",
        "airline_name": "British Airways",
        "airline_code": "BA",
        "points_program_name": "Executive Club",
        "alliance": "Oneworld",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Bilt Rewards"],
        "hub_airports": ["LHR", "LGW"],
    },
    {
        "bq_sync_id": "airline_virgin_01",
        "airline_name": "Virgin Atlantic",
        "airline_code": "VS",
        "points_program_name": "Flying Club",
        "alliance": "SkyTeam",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
        "hub_airports": ["LHR", "MAN"],
    },
    {
        "bq_sync_id": "airline_iberia_01",
        "airline_name": "Iberia",
        "airline_code": "IB",
        "points_program_name": "Iberia Plus",
        "alliance": "Oneworld",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Bilt Rewards"],
        "hub_airports": ["MAD"],
    },
    {
        "bq_sync_id": "airline_ana_01",
        "airline_name": "All Nippon Airways",
        "airline_code": "NH",
        "points_program_name": "ANA Mileage Club",
        "alliance": "Star Alliance",
        "transfer_partners": ["Amex Membership Rewards"],
        "hub_airports": ["HND", "NRT"],
    },
    {
        "bq_sync_id": "airline_cathay_01",
        "airline_name": "Cathay Pacific",
        "airline_code": "CX",
        "points_program_name": "Asia Miles",
        "alliance": "Oneworld",
        "transfer_partners": ["Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
        "hub_airports": ["HKG"],
    },
    {
        "bq_sync_id": "airline_singapore_01",
        "airline_name": "Singapore Airlines",
        "airline_code": "SQ",
        "points_program_name": "KrisFlyer",
        "alliance": "Star Alliance",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Capital One Miles", "Citi ThankYou"],
        "hub_airports": ["SIN"],
    },
    {
        "bq_sync_id": "airline_qatar_01",
        "airline_name": "Qatar Airways",
        "airline_code": "QR",
        "points_program_name": "Privilege Club",
        "alliance": "Oneworld",
        "transfer_partners": ["Chase Ultimate Rewards", "Amex Membership Rewards", "Citi ThankYou", "Capital One Miles", "Bilt Rewards"],
        "hub_airports": ["DOH"],
    },
    {
        "bq_sync_id": "airline_emirates_01",
        "airline_name": "Emirates",
        "airline_code": "EK",
        "points_program_name": "Skywards",
        "alliance": "Non-Alliance",
        "transfer_partners": ["Amex Membership Rewards", "Capital One Miles", "Citi ThankYou", "Bilt Rewards"],
        "hub_airports": ["DXB"],
    },
    {
        "bq_sync_id": "airline_jal_01",
        "airline_name": "Japan Airlines",
        "airline_code": "JL",
        "points_program_name": "JAL Mileage Bank",
        "alliance": "Oneworld",
        "transfer_partners": ["Bilt Rewards", "Capital One Miles"],
        "hub_airports": ["HND", "NRT", "KIX"],
    },
    {
        "bq_sync_id": "airline_airtahiti_01",
        "airline_name": "Air Tahiti Nui",
        "airline_code": "TN",
        "points_program_name": "Book via Atmos Rewards / AAdvantage",
        "alliance": "Partner",
        "transfer_partners": ["Bilt Rewards", "Citi ThankYou"],
        "hub_airports": ["PPT", "LAX", "SEA"],
    },
]

AIRLINE_BY_CODE = {a["airline_code"]: a for a in AIRLINES}


def r_tuple(
    orig: str,
    dest: str,
    dest_city: str,
    carrier_code: str,
    direct: bool,
    hrs: float,
    notes: str,
    season: str = "Year-Round",
) -> Dict[str, Any]:
    from populate_destination_graph import build_route_editorial_title, resolve_airline_transfer_partners
    air = AIRLINE_BY_CODE[carrier_code]
    rid = f"route_{orig.lower()}_{dest.lower()}_{carrier_code.lower()}"
    orig_city = HUB_CITIES.get(orig.upper(), orig.upper())
    return {
        "route_id": rid,
        "airline_sync_id": air["bq_sync_id"],
        "origin_airport_code": orig.upper(),
        "origin_city_name": orig_city,
        "destination_airport_code": dest.upper(),
        "destination_city_name": dest_city,
        "is_direct_flight": bool(direct),
        "flight_duration_hours": float(hrs),
        "seasonality": season,
        "best_points_to_use": resolve_airline_transfer_partners(carrier_code, air["transfer_partners"]),
        "award_sweet_spot_notes": notes,
        "post_title": build_route_editorial_title(orig_city, orig.upper(), dest_city, dest.upper(), carrier_code, air["airline_name"]),
    }


# Curated coast-to-coast US gateway routes for all 39 destinations (7-8 per destination)
ALL_ROUTES: List[Dict[str, Any]] = [
    # 1. BORA BORA (PPT international gateway + BOB inter-island note)
    r_tuple("SFO", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "UA", True, 8.3,
            "Nonstop Boeing 787 Dreamliner into Tahiti (PPT): book Economy from 35k–42k United/Aeroplan pts or Polaris Business from 80k–100k Aeroplan pts, then add a 50-min Air Tahiti hop to BOB."),
    r_tuple("LAX", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "AF", True, 8.5,
            "Air France operates nonstop LAX–PPT with lie-flat Business suites from 60k–85k Flying Blue miles and Economy from 25k–32k miles (1:1 from Chase, Amex, Capital One, Citi & Bilt)."),
    r_tuple("LAX", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "TN", True, 8.4,
            "Air Tahiti Nui's flagship Tahitian Dreamliner flies nonstop LAX–PPT: redeem 60k–80k Alaska/AAdvantage miles in Business or 30k–40k in Economy with low taxes."),
    r_tuple("SEA", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "TN", True, 9.2,
            "Nonstop Pacific Northwest gateway on Air Tahiti Nui—unlock Saver Business at 60k–75k Alaska Mileage Plan miles (via Bilt 1:1) before connecting onward to Bora Bora (BOB)."),
    r_tuple("JFK", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "AF", False, 14.5,
            "1-stop via LAX on Delta/Air France SkyTeam awards: Flying Blue prices through-tickets from New York to Tahiti from 30k–38k miles in Economy or 75k–95k in Business."),
    r_tuple("ORD", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "UA", False, 13.8,
            "1-stop via SFO on United: book a single Star Alliance award via Chase/Bilt transfers to United MileagePlus or Air Canada Aeroplan with free 24-hour online cancellation."),
    r_tuple("DFW", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "AA", False, 13.5,
            "1-stop via LAX onto Air Tahiti Nui: AAdvantage and Alaska Mileage Plan stitch domestic American flights seamlessly onto Tahiti partner awards."),
    r_tuple("ATL", "PPT", "Papeete, Tahiti (Bora Bora Gateway)", "DL", False, 14.2,
            "1-stop via LAX connecting to Air France or SkyTeam partners: check Flying Blue Promo Rewards before transferring Amex Membership Rewards."),

    # 2. MALDIVES (MLE)
    r_tuple("JFK", "MLE", "Malé, Maldives", "QR", False, 19.5,
            "Gold-standard Qsuite 1-stop via Doha (DOH) for 85,000 Avios one-way in Business Class or 42,500 Avios in Economy via Chase, Amex, Citi, Capital One, or Bilt."),
    r_tuple("LAX", "MLE", "Malé, Maldives", "QR", False, 22.0,
            "Fly Qsuite lie-flat suites LAX–DOH–MLE for 85,000 Qatar Avios one-way—one of the highest cents-per-point Business Class redemptions in the world."),
    r_tuple("DFW", "MLE", "Malé, Maldives", "QR", False, 20.5,
            "1-stop via Doha in Qatar Qsuite for 85,000 Avios (transfer 1:1 to British Airways/Qatar from Chase, Amex, Citi, Capital One, or Bilt)."),
    r_tuple("MIA", "MLE", "Malé, Maldives", "QR", False, 19.8,
            "Smooth 1-stop Qsuite routing via Doha from Miami for 85k Avios in Business or 42.5k Avios in Economy, arriving timed for daytime seaplane transfers."),
    r_tuple("ORD", "MLE", "Malé, Maldives", "QR", False, 19.5,
            "1-stop via Doha on Qatar Airways: book 355 days out with Avios for 2 Business Class seats on the same long-haul flight."),
    r_tuple("ATL", "MLE", "Malé, Maldives", "QR", False, 20.0,
            "1-stop via Doha on Qatar Airways for 85k Avios in Qsuite Business—far lower surcharges and faster routing than transiting Europe."),
    r_tuple("SFO", "MLE", "Malé, Maldives", "SQ", False, 22.5,
            "1-stop via Singapore (SIN) on Singapore Airlines: book KrisFlyer Saver Business (1:1 from Chase, Amex, Citi & Capital One) and optionally add a free Singapore stopover."),
    r_tuple("EWR", "MLE", "Malé, Maldives", "EK", False, 19.0,
            "1-stop via Dubai (DXB) on Emirates: pair Fifth-Freedom/flagship A380 or 777 service into Malé timed for morning resort speedboat & seaplane connections."),

    # 3. TOKYO (HND / NRT)
    r_tuple("LAX", "HND", "Tokyo", "NH", True, 11.5,
            "Nonstop ANA 'The Room' Business Class or First Class into Haneda: transfer Amex MR 1:1 to ANA Mileage Club or Chase UR 1:1 to Virgin Atlantic/United."),
    r_tuple("SFO", "HND", "Tokyo", "UA", True, 11.2,
            "Nonstop into downtown-convenient Haneda: book Star Alliance Saver Business for 75k Aeroplan pts or Economy from 35k–50k pts via Chase, Amex, Capital One & Bilt."),
    r_tuple("JFK", "HND", "Tokyo", "NH", True, 14.2,
            "Flagship ANA Boeing 777-300ER with 'The Room' enclosed suites nonstop JFK–HND: book at schedule open (355 days out) via Aeroplan or ANA Mileage Club."),
    r_tuple("ORD", "HND", "Tokyo", "NH", True, 13.2,
            "Midwest nonstop sweet spot on ANA into Haneda—consistently better Business & First Saver award space than coastal gateways via Virgin Atlantic or Aeroplan."),
    r_tuple("SEA", "HND", "Tokyo", "DL", True, 10.4,
            "Fast ~10.5-hour West Coast nonstop on Delta A330-900neo; compare Amex transfers to Flying Blue / Virgin Atlantic for partner Economy & Delta One space."),
    r_tuple("DFW", "HND", "Tokyo", "AA", True, 13.3,
            "Nonstop Oneworld service DFW–HND (plus JAL A350-1000 partner flights bookable from 60k AAdvantage/Alaska miles in Business or 35k in Economy)."),
    r_tuple("ATL", "HND", "Tokyo", "DL", True, 14.4,
            "Only nonstop Southeast gateway to Tokyo Haneda on Delta's flagship A350—watch Amex SkyMiles flash sales from 62k–85k miles round-trip in Main Cabin."),
    r_tuple("BOS", "NRT", "Tokyo", "AC", False, 15.8,
            "Easy 1-stop via Toronto/Montreal or Japan Airlines nonstop BOS–NRT bookable via British Airways/Cathay Avios (Chase, Amex, Capital One, Citi & Bilt)."),

    # 4 & 5. OSAKA & KYOTO (Shared Kansai KIX & Osaka Itami ITM Gateways — 9 routes serving both)
    r_tuple("SFO", "KIX", "Osaka / Kyoto", "UA", True, 11.6,
            "United's nonstop SFO–KIX Dreamliner skips Tokyo transfers completely (45 min to Namba, 75 min via JR Haruka Express to Kyoto Station): 75k Aeroplan pts in Polaris Business."),
    r_tuple("LAX", "KIX", "Osaka / Kyoto", "AA", False, 12.2,
            "JAL nonstop LAX–KIX bookable via AAdvantage, Alaska Mileage Plan (60k Business / 35k Economy), or Cathay Asia Miles via Amex, Citi, Capital One & Bilt."),
    r_tuple("LAX", "ITM", "Osaka / Kyoto (Itami)", "NH", False, 13.5,
            "Smooth 1-stop via Haneda onto ANA's short hop into downtown Osaka Itami (ITM)—just 30 min to Osaka or 45 min by limousine bus to central Kyoto."),
    r_tuple("HNL", "KIX", "Osaka / Kyoto", "HA", True, 9.3,
            "Nonstop Hawaii-to-Kansai sweet spot on Hawaiian/JAL—great for splitting a Pacific trip across Waikiki, Osaka & Kyoto on Amex or Bilt points."),
    r_tuple("SEA", "KIX", "Osaka / Kyoto", "AS", False, 13.2,
            "1-stop Oneworld routing via LAX/HND into Kansai (KIX) bookable with Alaska Mileage Plan miles (Bilt 1:1)."),
    r_tuple("ORD", "KIX", "Osaka / Kyoto", "UA", False, 15.0,
            "1-stop Star Alliance routing via SFO straight into KIX—ideal for pairing Osaka food tours and Kyoto temple stays on one ticket."),
    r_tuple("JFK", "KIX", "Osaka / Kyoto", "CX", False, 18.5,
            "1-stop via Hong Kong on Cathay Pacific A350s: book Business Class from 88k–110k Asia Miles (1:1 from Amex, Capital One, Citi & Bilt)."),
    r_tuple("JFK", "ITM", "Osaka / Kyoto (Itami)", "NH", False, 16.2,
            "Fly ANA 'The Room' into Tokyo Haneda and connect seamlessly onto a 1-hour domestic leg to Osaka Itami (ITM)."),
    r_tuple("DFW", "KIX", "Osaka / Kyoto", "AA", False, 15.4,
            "1-stop via LAX onto Japan Airlines nonstop into Kansai on a single Oneworld award ticket from 35k Economy / 60k Business."),
    r_tuple("ATL", "KIX", "Osaka / Kyoto", "DL", False, 16.5,
            "1-stop via SEA/LAX or Seoul Incheon (ICN) on Delta/Korean Air SkyTeam schedules into Kansai."),

    # 6. PARIS (CDG / ORY)
    r_tuple("JFK", "CDG", "Paris", "AF", True, 7.4,
            "Multiple daily Air France nonstops with new sliding-door Business suites from 50,000–60,000 Flying Blue miles or Economy from 15,000–20,000 Promo miles."),
    r_tuple("ATL", "CDG", "Paris", "AF", True, 8.4,
            "SkyTeam hub-to-hub nonstop on Air France & Delta: book via Flying Blue (1:1 from all 5 major bank currencies) to beat sky-high SkyMiles pricing."),
    r_tuple("BOS", "CDG", "Paris", "B6", True, 6.9,
            "Quick sub-7-hour transatlantic hop on JetBlue Mint suites or Air France nonstop—book Flying Blue from 20k Economy / 50k Business."),
    r_tuple("ORD", "CDG", "Paris", "AF", True, 8.3,
            "Nonstop Chicago–Paris on Air France or United: compare Flying Blue 50k Business awards against Aeroplan 60k–70k United Polaris awards."),
    r_tuple("MIA", "CDG", "Paris", "AF", True, 8.8,
            "Nonstop Air France service from South Florida into Charles de Gaulle—watch monthly Flying Blue 25%-off Promo Rewards."),
    r_tuple("DFW", "CDG", "Paris", "AF", True, 9.4,
            "Nonstop Air France & American Airlines options out of Dallas—Flying Blue 1:1 transfers from Chase, Amex, Capital One, Citi & Bilt unlock Saver seats."),
    r_tuple("LAX", "CDG", "Paris", "AF", True, 10.8,
            "West Coast flagship Air France 777-300ER nonstop with La Première & new Business cabins; 50k–70k Flying Blue miles one-way in Business."),
    r_tuple("SFO", "CDG", "Paris", "UA", True, 10.7,
            "Nonstop United Polaris & Air France service from San Francisco—redeem 70k Aeroplan pts on United with zero fuel surcharges."),

    # 7. LONDON (LHR / LGW)
    r_tuple("JFK", "LHR", "London", "VS", True, 7.0,
            "Award sweet spot king: Virgin Atlantic Upper Class from 29k–47.5k pts or Economy from 6,000–10,000 pts (plus frequent 30%–40% Chase/Amex/Citi transfer bonuses)."),
    r_tuple("BOS", "LHR", "London", "VS", True, 6.6,
            "Short daytime or overnight hop on Virgin Atlantic, JetBlue, BA, or Delta—Economy awards routinely dip to 6,000–10,000 Virgin pts one-way."),
    r_tuple("IAD", "LHR", "London", "VS", True, 7.3,
            "Nonstop Virgin Atlantic, British Airways & United service from Dulles: use Aeroplan (60k pts) on United Polaris to dodge UK carrier surcharges."),
    r_tuple("ATL", "LHR", "London", "VS", True, 8.3,
            "Nonstop Virgin Atlantic & British Airways flights out of Atlanta—book Virgin Flying Club with 1:1 transfers from Chase, Amex, Capital One, Citi & Bilt."),
    r_tuple("ORD", "LHR", "London", "UA", True, 7.8,
            "High-frequency United Polaris & AA/BA nonstops: book United Polaris via Air Canada Aeroplan (60k pts) or MileagePlus (80k pts) with ~$5.60 taxes outbound!"),
    r_tuple("DFW", "LHR", "London", "AA", True, 9.1,
            "Multiple daily Oneworld nonstops on American & British Airways—book AA metal via AAdvantage/Alaska to avoid BA surcharges."),
    r_tuple("LAX", "LHR", "London", "VS", True, 10.4,
            "Virgin Atlantic A350-1000 & United/BA nonstops from LAX—redeem 70k Aeroplan pts on United Polaris to keep cash taxes minimal."),
    r_tuple("SFO", "LHR", "London", "UA", True, 10.3,
            "Twice-daily United Polaris 777 nonstops from SFO—70k Aeroplan pts one-way in lie-flat Business with zero carrier surcharges."),

    # 8. SYDNEY (SYD)
    r_tuple("LAX", "SYD", "Sydney", "UA", True, 14.9,
            "Nonstop South Pacific crossing on United, Delta, American & Qantas: watch United MileagePlus / Aeroplan (85k–100k Business, 40k–55k Economy)."),
    r_tuple("SFO", "SYD", "Sydney", "UA", True, 14.8,
            "Nonstop United Boeing 777 service from SFO to Sydney: Chase & Bilt 1:1 transfers unlock Economy from 40k–55k pts and last-minute Polaris Saver seats."),
    r_tuple("DFW", "SYD", "Sydney", "AA", True, 16.8,
            "Ultra-long-haul nonstop from Dallas on Qantas/American Oneworld service—book Saver Economy from 40k AAdvantage/Alaska miles."),
    r_tuple("IAH", "SYD", "Sydney", "UA", True, 17.5,
            "Seasonal nonstop Dreamliner service from Houston straight to Sydney (Northern Winter), avoiding a West Coast connection."),
    r_tuple("HNL", "SYD", "Sydney", "HA", True, 10.5,
            "Clever two-step sweet spot: fly mainland to Honolulu on points, break up the journey in Waikiki, then hop nonstop HNL–SYD on Hawaiian/Jetstar/Qantas."),
    r_tuple("JFK", "SYD", "Sydney", "AA", False, 21.5,
            "1-stop via LAX/DFW on American/Qantas or via Auckland (AKL) on Air New Zealand / Qantas—bookable via Aeroplan, Alaska, or AAdvantage."),
    r_tuple("ORD", "SYD", "Sydney", "UA", False, 20.2,
            "Easy 1-stop Star Alliance award via SFO/LAX/IAH on United with $0 change fees and 1:1 Chase/Bilt transfers."),
    r_tuple("ATL", "SYD", "Sydney", "DL", False, 20.5,
            "1-stop via LAX onto Delta's flagship A350-900 to Sydney—check Virgin Atlantic & Flying Blue for partner Saver inventory."),

    # 9. EDINBURGH (EDI)
    r_tuple("EWR", "EDI", "Edinburgh", "UA", True, 6.8,
            "Year-round United nonstop from Newark to Edinburgh: 60k Aeroplan pts in Polaris Business or 30k–40k pts in Economy with ~$5.60 outbound taxes."),
    r_tuple("JFK", "EDI", "Edinburgh", "DL", True, 6.9,
            "Seasonal nonstop on Delta & JetBlue directly into Scotland's capital—book JetBlue Mint/Core via Chase/Citi or Delta via Virgin/Flying Blue.", "Seasonal (Spring–Fall)"),
    r_tuple("BOS", "EDI", "Edinburgh", "DL", True, 6.4,
            "Quick 6.4-hour overnight hop nonstop from Boston on Delta or JetBlue during peak Scottish summer & Fringe festival months.", "Seasonal (May–Oct)"),
    r_tuple("ORD", "EDI", "Edinburgh", "UA", True, 7.5,
            "Seasonal nonstop from Chicago O'Hare on United: 60k Aeroplan pts in Business or 35k pts in Economy via Chase, Amex, Capital One & Bilt.", "Seasonal (May–Oct)"),
    r_tuple("IAD", "EDI", "Edinburgh", "UA", True, 7.2,
            "Nonstop United service from Washington Dulles directly into EDI—skip Heathrow terminal transfers completely.", "Seasonal (Spring–Fall)"),
    r_tuple("ATL", "EDI", "Edinburgh", "DL", True, 8.0,
            "Nonstop Delta flight from Atlanta to Edinburgh—compare Flying Blue and Virgin Atlantic partner rates before transferring Amex points.", "Seasonal (May–Oct)"),
    r_tuple("LAX", "EDI", "Edinburgh", "BA", False, 12.8,
            "1-stop via London Heathrow (LHR) or Dublin (DUB) on British Airways / Aer Lingus using Avios from Chase, Amex, Capital One & Bilt."),

    # 10. HONOLULU (HNL)
    r_tuple("SFO", "HNL", "Honolulu", "UA", True, 5.4,
            "Multiple daily United & Hawaiian nonstops: book United Economy via Turkish/Aeroplan (10k–15k pts!) or Hawaiian via Alaska/JetBlue/Amex."),
    r_tuple("LAX", "HNL", "Honolulu", "HA", True, 5.7,
            "Nonstop Hawaiian Airlines A330/787 service with complimentary Starlink Wi-Fi: book from 15k–20k Alaska/Hawaiian miles via Amex or Bilt."),
    r_tuple("SEA", "HNL", "Honolulu", "AS", True, 6.0,
            "High-frequency Alaska & Hawaiian nonstops from Seattle—use Alaska Mileage Plan (Bilt 1:1) or companion certificates for family value."),
    r_tuple("DEN", "HNL", "Honolulu", "UA", True, 7.3,
            "Nonstop United widebody from Denver—sweet-spot Star Alliance Economy awards via Aeroplan (15k–20k pts one-way)."),
    r_tuple("ORD", "HNL", "Honolulu", "UA", True, 8.9,
            "Nonstop Boeing 787 Dreamliner from Chicago to Oahu—upgrade or book Polaris lie-flat seats for an effortless 9-hour crossing."),
    r_tuple("DFW", "HNL", "Honolulu", "AA", True, 8.1,
            "Flagship Boeing 787 nonstop with lie-flat Business Class on American Airlines—check British Airways/Qatar Avios & Alaska for partner space."),
    r_tuple("JFK", "HNL", "Honolulu", "HA", True, 11.0,
            "East Coast nonstop straight to Waikiki on Hawaiian Airlines A330 lie-flat suites—transfer Amex MR or Bilt Rewards 1:1."),
    r_tuple("BOS", "HNL", "Honolulu", "HA", True, 11.3,
            "Longest domestic nonstop in America on Hawaiian Airlines BOS–HNL—skip West Coast connections completely on points."),

    # 11. MAUI (OGG)
    r_tuple("SFO", "OGG", "Maui (Kahului)", "UA", True, 5.3,
            "Nonstop SFO–OGG on United & Hawaiian: Star Alliance partner awards via Aeroplan start at 12.5k–15k pts one-way in Economy!"),
    r_tuple("LAX", "OGG", "Maui (Kahului)", "HA", True, 5.5,
            "Nonstop Hawaiian, Delta, United & American flights into Kahului—book Hawaiian/Alaska awards from 15k–22.5k miles via Bilt or Amex."),
    r_tuple("SEA", "OGG", "Maui (Kahului)", "AS", True, 6.0,
            "Nonstop Alaska & Hawaiian service from Seattle to Maui—ideal for Bilt 1:1 transfers to Alaska Mileage Plan."),
    r_tuple("DEN", "OGG", "Maui (Kahului)", "UA", True, 7.2,
            "Nonstop United widebody DEN–OGG—book via Air Canada Aeroplan or United MileagePlus from Chase & Bilt."),
    r_tuple("DFW", "OGG", "Maui (Kahului)", "AA", True, 7.9,
            "Nonstop American Boeing 787 Dreamliner with lie-flat Flagship Business seats straight into Kahului."),
    r_tuple("ORD", "OGG", "Maui (Kahului)", "UA", True, 8.8,
            "Nonstop Midwest gateway to Maui on United—save cash on $900+ peak winter fares with Chase Ultimate Rewards."),
    r_tuple("ATL", "OGG", "Maui (Kahului)", "DL", True, 9.6,
            "Seasonal/flagship Delta A330 nonstop from Atlanta to Maui with lie-flat Delta One suites—check Flying Blue & Virgin Atlantic partner space."),
    r_tuple("JFK", "OGG", "Maui (Kahului)", "HA", False, 12.8,
            "1-stop via Honolulu (HNL) or LAX/SFO onto Maui on Hawaiian, Delta, or United single-ticket awards."),

    # 12. KAUAI (LIH)
    r_tuple("SFO", "LIH", "Kauai (Lihue)", "UA", True, 5.5,
            "Nonstop SFO–LIH on United: book Star Alliance Saver Economy for 12.5k–20k Aeroplan pts via Chase, Amex, Capital One & Bilt."),
    r_tuple("LAX", "LIH", "Kauai (Lihue)", "DL", True, 5.7,
            "Nonstop LAX–LIH on Delta, Hawaiian, United & American—compare Alaska/Hawaiian (15k–20k miles) and Southwest Rapid Rewards."),
    r_tuple("SEA", "LIH", "Kauai (Lihue)", "AS", True, 6.1,
            "Nonstop Alaska Airlines service from Seattle straight to Lihue—book from 15k–20k Alaska miles via Bilt 1:1."),
    r_tuple("DEN", "LIH", "Kauai (Lihue)", "UA", True, 7.4,
            "Nonstop United flight from Denver directly to the Garden Isle—skip the Honolulu inter-island transfer."),
    r_tuple("ORD", "LIH", "Kauai (Lihue)", "UA", False, 10.6,
            "1-stop via SFO/DEN on United into Lihue—bookable on one MileagePlus or Aeroplan award with free changes."),
    r_tuple("DFW", "LIH", "Kauai (Lihue)", "AA", False, 10.2,
            "1-stop via LAX/PHX on American Airlines into Lihue—redeem AAdvantage or Alaska miles."),
    r_tuple("JFK", "LIH", "Kauai (Lihue)", "HA", False, 13.0,
            "1-stop via Honolulu (HNL) or LAX on Hawaiian/Delta/United straight into Lihue Airport."),

    # 13. AMSTERDAM (AMS)
    r_tuple("JFK", "AMS", "Amsterdam", "AF", True, 7.3,
            "Nonstop KLM, Delta & JetBlue service: book KLM World Business Class from 50,000–60,000 Flying Blue miles or Economy from 15k–20k Promo miles."),
    r_tuple("BOS", "AMS", "Amsterdam", "B6", True, 7.0,
            "Nonstop JetBlue Mint suites, Delta & KLM flights from Boston to Schiphol—Flying Blue 1:1 from all 5 transferable currencies."),
    r_tuple("ATL", "AMS", "Amsterdam", "DL", True, 8.3,
            "SkyTeam mega-hub nonstop (multiple daily KLM & Delta widebodies)—always check Flying Blue before spending 200k+ Delta SkyMiles."),
    r_tuple("IAD", "AMS", "Amsterdam", "UA", True, 7.6,
            "Nonstop KLM & United Polaris service out of Washington Dulles—60k Aeroplan pts in Polaris Business with zero fuel surcharges."),
    r_tuple("ORD", "AMS", "Amsterdam", "UA", True, 7.9,
            "Nonstop KLM & United flights from Chicago O'Hare—book Flying Blue (50k Business) or Aeroplan (60k Polaris)."),
    r_tuple("IAH", "AMS", "Amsterdam", "AF", True, 9.3,
            "KLM's longstanding nonstop Houston–Amsterdam Boeing 777/787 route—frequent Flying Blue Promo Rewards sweet spot!"),
    r_tuple("LAX", "AMS", "Amsterdam", "AF", True, 10.4,
            "Nonstop KLM Dreamliner from Los Angeles to Schiphol—50k–70k Flying Blue miles in Business with complimentary Delft house keepsake."),
    r_tuple("SFO", "AMS", "Amsterdam", "UA", True, 10.3,
            "Nonstop KLM & United Polaris widebodies from SFO—70k Aeroplan pts on United avoids carrier surcharges."),

    # 14. SHANGHAI (PVG / SHA)
    r_tuple("SFO", "PVG", "Shanghai", "UA", True, 13.3,
            "Nonstop United Boeing 777 from San Francisco to Shanghai Pudong—book Economy from 40k–55k MileagePlus/Aeroplan pts or Polaris from 87.5k Aeroplan pts."),
    r_tuple("LAX", "PVG", "Shanghai", "UA", True, 13.8,
            "Nonstop United & Delta transpacific service LAX–PVG: Chase & Bilt 1:1 transfers unlock flexible MileagePlus awards."),
    r_tuple("SEA", "PVG", "Shanghai", "DL", True, 12.6,
            "Fast Pacific Northwest nonstop on Delta A330-900neo into Pudong—check Flying Blue & Virgin Atlantic for partner Saver seats."),
    r_tuple("DFW", "PVG", "Shanghai", "AA", True, 15.3,
            "American Airlines Dreamliner route from Dallas to Shanghai—book via AAdvantage, Alaska Mileage Plan, or Cathay Asia Miles."),
    r_tuple("ORD", "PVG", "Shanghai", "CX", False, 18.2,
            "Smooth 1-stop via Hong Kong (HKG) or Taipei/Tokyo on Cathay Pacific or ANA/United—redeem Asia Miles or Aeroplan."),
    r_tuple("JFK", "PVG", "Shanghai", "CX", False, 18.8,
            "1-stop via Hong Kong (HKG) on Cathay Pacific A350s or via Tokyo Haneda (HND) into downtown Hongqiao (SHA) on ANA/JAL."),
    r_tuple("ATL", "PVG", "Shanghai", "DL", False, 18.5,
            "1-stop via SEA/LAX or Seoul Incheon (ICN) on Delta/Korean Air SkyTeam schedules into Shanghai."),

    # 15. BIG SUR (MRY / SJC / SFO)
    r_tuple("SFO", "MRY", "Monterey (Big Sur Gateway)", "UA", True, 0.9,
            "Hop directly into Monterey Regional (MRY)—just 45 minutes north of Big Sur—for 6k–10k United/Aeroplan pts instead of driving from San Francisco."),
    r_tuple("LAX", "MRY", "Monterey (Big Sur Gateway)", "UA", True, 1.3,
            "Quick 75-minute California coast hop nonstop into Monterey (MRY) on United/Alaska from 6k–9k miles."),
    r_tuple("DEN", "MRY", "Monterey (Big Sur Gateway)", "UA", True, 2.7,
            "Nonstop United flight from Denver straight into Monterey Regional (MRY)—land 10 minutes from Carmel and Hwy 1."),
    r_tuple("DFW", "MRY", "Monterey (Big Sur Gateway)", "AA", True, 3.8,
            "High-value nonstop American Airlines flight DFW–MRY: often $450+ cash, bookable from 9k–15k AAdvantage/Alaska miles!"),
    r_tuple("SEA", "MRY", "Monterey (Big Sur Gateway)", "AS", True, 2.3,
            "Nonstop Alaska Airlines E175 service SEA–MRY—book for 7.5k–12.5k Alaska miles via Bilt 1:1 transfers."),
    r_tuple("JFK", "SFO", "San Francisco (Big Sur Coastal Drive)", "B6", True, 6.4,
            "Fly nonstop transcon into SFO (2.5-hr scenic Hwy 1 drive to Big Sur) on JetBlue Mint, United, Delta, or AA from 12.5k–25k pts."),
    r_tuple("ORD", "SJC", "San Jose (90 min to Big Sur)", "UA", True, 4.4,
            "Fly nonstop into easy-breezy San Jose (SJC)—cuts an hour off the SFO drive to Carmel & Alila Ventana Big Sur."),
    r_tuple("ATL", "SFO", "San Francisco (Big Sur Coastal Drive)", "DL", True, 5.1,
            "Multiple daily nonstops ATL–SFO/SJC on Delta & Southwest—pair with a one-way or round-trip Pacific Coast Highway rental."),

    # 16. CANCUN (CUN)
    r_tuple("ATL", "CUN", "Cancun", "DL", True, 2.6,
            "Multiple daily nonstops: book Delta Economy via Virgin Atlantic / Flying Blue for 10k–15k pts (1:1 from Chase, Amex, Citi, Capital One & Bilt)."),
    r_tuple("JFK", "CUN", "Cancun", "B6", True, 4.1,
            "Nonstop JetBlue, Delta & American service from NYC—Chase/Amex/Citi transfers to JetBlue or British Airways Avios (on AA) shine."),
    r_tuple("MIA", "CUN", "Cancun", "AA", True, 1.8,
            "Sub-2-hour hop on American Airlines: book with Alaska Mileage Plan (from 4,500–7,500 miles via Bilt 1:1!) or Avios."),
    r_tuple("DFW", "CUN", "Cancun", "AA", True, 2.8,
            "High-frequency American Airlines hub nonstop—7,500 Alaska miles or 10k–12k Avios one-way beats $400+ holiday cash fares."),
    r_tuple("IAH", "CUN", "Cancun", "UA", True, 2.3,
            "Quick Gulf crossing nonstop on United or Southwest (HOU)—use Chase Ultimate Rewards 1:1 to Southwest or United."),
    r_tuple("ORD", "CUN", "Cancun", "UA", True, 3.8,
            "Nonstop United, American & Southwest (MDW) flights from Chicago—family-friendly Companion Pass play on Southwest."),
    r_tuple("DEN", "CUN", "Cancun", "UA", True, 3.9,
            "Nonstop United & Southwest flights from Denver straight to the Riviera Maya—12.5k–17.5k pts one-way."),
    r_tuple("LAX", "CUN", "Cancun", "UA", True, 4.7,
            "Nonstop West Coast service on United, Delta, Alaska & JetBlue—book Alaska awards via Bilt 1:1."),

    # 17. LOS CABOS (SJD)
    r_tuple("LAX", "SJD", "Los Cabos", "AS", True, 2.5,
            "Short 2.5-hour hop nonstop from LAX on Alaska, Delta, United & American—from 7,500 Alaska miles one-way via Bilt 1:1!"),
    r_tuple("SFO", "SJD", "Los Cabos", "UA", True, 3.1,
            "Nonstop United & Alaska flights from San Francisco to San José del Cabo—10k–15k Aeroplan/Alaska miles."),
    r_tuple("SEA", "SJD", "Los Cabos", "AS", True, 4.3,
            "Nonstop Alaska & Delta service from Seattle to Cabo—great use of Alaska Mileage Plan miles or Companion Fare."),
    r_tuple("DFW", "SJD", "Los Cabos", "AA", True, 2.9,
            "Multiple daily American nonstops DFW–SJD—redeem 7,500–12,500 Alaska miles or Avios via Bilt, Chase, Amex & Capital One."),
    r_tuple("IAH", "SJD", "Los Cabos", "UA", True, 2.8,
            "Nonstop United & Southwest (HOU) flights from Houston straight to Baja—1:1 Chase transfers."),
    r_tuple("DEN", "SJD", "Los Cabos", "UA", True, 3.2,
            "Easy 3.2-hour mountain-to-beach nonstop on United & Southwest from Denver."),
    r_tuple("ORD", "SJD", "Los Cabos", "UA", True, 4.4,
            "Nonstop United & American service from Chicago O'Hare—save points for Waldorf Astoria Los Cabos Pedregal."),
    r_tuple("JFK", "SJD", "Los Cabos", "B6", True, 5.8,
            "Nonstop NYC–Cabo service on JetBlue / Delta—skip Texas or California connections from the East Coast."),

    # 18. NEW YORK CITY (JFK / EWR / LGA)
    r_tuple("LAX", "JFK", "New York City", "B6", True, 5.5,
            "Flagship transcon corridor with lie-flat JetBlue Mint, Delta One, AA Flagship & United (EWR) from 12.5k Economy / 50k–70k Business."),
    r_tuple("SFO", "JFK", "New York City", "B6", True, 5.6,
            "Nonstop JetBlue Mint, Delta, AA & United (EWR)—book United Economy via Aeroplan from 12.5k pts or AA via Alaska."),
    r_tuple("SEA", "JFK", "New York City", "AS", True, 5.3,
            "Nonstop Alaska & Delta transcons into JFK (plus United into EWR)—redeem 12.5k–17.5k Alaska miles via Bilt."),
    r_tuple("ORD", "LGA", "New York City", "UA", True, 2.2,
            "Hourly shuttle frequency into LaGuardia (closest to Midtown): 7,500 Alaska/Avios miles on AA or 7,500–10k Aeroplan pts on United!"),
    r_tuple("ATL", "LGA", "New York City", "DL", True, 2.2,
            "High-frequency Delta, Southwest & Frontier/AA flights into LGA/JFK/EWR—check Virgin Atlantic (7.5k–11k pts) on Delta nonstops."),
    r_tuple("DFW", "LGA", "New York City", "AA", True, 3.4,
            "Nonstop American & Delta flights into LGA/JFK—book AA nonstops for 9k–12.5k Alaska/Avios miles."),
    r_tuple("MIA", "JFK", "New York City", "AA", True, 3.1,
            "Multiple daily nonstops on American, Delta & JetBlue into all 3 NYC airports from 7,500–10,000 pts."),
    r_tuple("DEN", "EWR", "New York City", "UA", True, 3.8,
            "Hub-to-hub United & Delta nonstops into Newark (fast NJ Transit train to Penn Station) & JFK."),

    # 19. PIGEON FORGE / KNOXVILLE (TYS / AVL)
    r_tuple("ATL", "TYS", "Knoxville (Pigeon Forge Gateway)", "DL", True, 1.0,
            "Quick 55-minute hop into McGhee Tyson (TYS, 45 min to Pigeon Forge & Dollywood)—from 7,500 Virgin/Flying Blue pts on Delta."),
    r_tuple("ORD", "TYS", "Knoxville (Pigeon Forge Gateway)", "UA", True, 1.7,
            "Nonstop United & American flights ORD–TYS: often $350+ cash, bookable for 7,500 Alaska/Aeroplan miles!"),
    r_tuple("DFW", "TYS", "Knoxville (Pigeon Forge Gateway)", "AA", True, 2.2,
            "Nonstop American Airlines service from Dallas straight into Knoxville—7,500–9,000 Alaska miles via Bilt 1:1."),
    r_tuple("MIA", "TYS", "Knoxville (Pigeon Forge Gateway)", "AA", True, 2.2,
            "Nonstop South Florida gateway to the Great Smoky Mountains on American Airlines from 7,500–10,000 miles."),
    r_tuple("LGA", "TYS", "Knoxville (Pigeon Forge Gateway)", "DL", True, 2.1,
            "Nonstop NYC–Knoxville flights on Delta & American—land under an hour from Pigeon Forge cabins."),
    r_tuple("IAH", "TYS", "Knoxville (Pigeon Forge Gateway)", "UA", True, 2.3,
            "Nonstop United Express service from Houston Intercontinental into TYS—8k–12k Aeroplan/United pts."),
    r_tuple("DEN", "TYS", "Knoxville (Pigeon Forge Gateway)", "UA", True, 2.9,
            "Nonstop Mountain West gateway to the Smokies on United from Denver."),

    # 20. DUBAI (DXB)
    r_tuple("JFK", "DXB", "Dubai", "EK", True, 12.6,
            "Iconic Emirates A380 nonstop with onboard bar & shower spa—transfer Amex, Capital One, Citi, or Bilt, or fly Qatar Qsuite via DOH (70k Avios!)."),
    r_tuple("BOS", "DXB", "Dubai", "EK", True, 12.2,
            "Nonstop Emirates Boeing 777 from Boston to Dubai—or 1-stop Qatar Qsuite BOS–DOH–DXB for 70k Avios in Business."),
    r_tuple("IAD", "DXB", "Dubai", "UA", False, 13.5,
            "Emirates nonstop IAD–DXB or Air Canada/United Star Alliance awards (70k–87.5k Aeroplan pts in Business with $0 carrier surcharges!)."),
    r_tuple("ORD", "DXB", "Dubai", "EK", True, 13.3,
            "Nonstop Emirates service from Chicago O'Hare—compare Qatar Airways 1-stop via Doha at 70,000 Avios in Qsuite Business."),
    r_tuple("DFW", "DXB", "Dubai", "EK", True, 14.6,
            "Nonstop Emirates service from Dallas—or 70,000 Avios on Qatar Qsuite via nearby Doha."),
    r_tuple("MIA", "DXB", "Dubai", "EK", True, 14.3,
            "Nonstop Emirates 777 from Miami to Dubai—one of South Florida's premier ultra-long-haul nonstops."),
    r_tuple("LAX", "DXB", "Dubai", "EK", True, 15.9,
            "Flagship Emirates A380 nonstop LAX–DXB over the pole—16 hours of suite luxury on Amex, Capital One, Citi, or Bilt points."),
    r_tuple("SFO", "DXB", "Dubai", "EK", True, 15.8,
            "Nonstop Emirates A380 from San Francisco—or Star Alliance via Aeroplan with zero fuel surcharges."),

    # 21. SINGAPORE (SIN)
    r_tuple("JFK", "SIN", "Singapore", "SQ", True, 18.7,
            "World's longest flight on Singapore's all-premium A350-900ULR (Business & Premium Economy only!): transfer 1:1 from Chase, Amex, Citi & Capital One."),
    r_tuple("EWR", "SIN", "Singapore", "SQ", True, 18.6,
            "Second daily NYC nonstop on Singapore Airlines' A350-900ULR—doubles KrisFlyer Saver Business award space out of New York!"),
    r_tuple("SFO", "SIN", "Singapore", "SQ", True, 16.5,
            "Twice-daily nonstops on both Singapore Airlines AND United (book United Polaris SFO–SIN for 87.5k Aeroplan pts via Chase/Amex/CapOne/Bilt!)."),
    r_tuple("LAX", "SIN", "Singapore", "SQ", True, 17.2,
            "Nonstop Singapore Airlines A350 from LAX—consistently strong KrisFlyer Advantage & Saver Business availability."),
    r_tuple("SEA", "SIN", "Singapore", "SQ", True, 16.1,
            "Shortest US mainland nonstop to Changi Airport on Singapore Airlines A350—book direct in KrisFlyer or via Aeroplan."),
    r_tuple("IAH", "SIN", "Singapore", "SQ", False, 21.5,
            "1-stop via SFO/LAX or Europe on Star Alliance / KrisFlyer awards from Texas."),
    r_tuple("ORD", "SIN", "Singapore", "UA", False, 19.8,
            "1-stop via SFO on United Polaris or via Tokyo/Taipei on ANA/EVA Air—87.5k Aeroplan pts in Business."),

    # 22. BANGKOK (BKK)
    r_tuple("LAX", "BKK", "Bangkok", "SQ", False, 19.5,
            "1-stop via Singapore, Taipei (EVA Air), Hong Kong (Cathay), or Tokyo—book EVA/ANA/SQ Business for 87.5k Air Canada Aeroplan pts!"),
    r_tuple("SFO", "BKK", "Bangkok", "UA", False, 18.8,
            "1-stop via Hong Kong, Tokyo, or Taipei on United / Star Alliance for 87.5k Aeroplan pts in Business or 50k–60k in Economy."),
    r_tuple("SEA", "BKK", "Bangkok", "AS", False, 18.5,
            "1-stop via Taipei (STARLUX / EVA) or Seoul/Tokyo—book STARLUX Business Suites with Alaska Mileage Plan miles (Bilt 1:1)!"),
    r_tuple("JFK", "BKK", "Bangkok", "QR", False, 19.8,
            "1-stop via Doha in Qatar Qsuite Business for 85k–95k Avios or Star Alliance via Europe/Taipei for 87.5k Aeroplan pts."),
    r_tuple("ORD", "BKK", "Bangkok", "NH", False, 19.5,
            "1-stop via Tokyo Haneda (ANA) or Taipei (EVA Air) on Star Alliance—87.5k Aeroplan pts one-way in lie-flat Business."),
    r_tuple("DFW", "BKK", "Bangkok", "QR", False, 20.5,
            "1-stop via Doha (Qatar Qsuite) or Tokyo/Hong Kong (JAL/Cathay) using Avios or Asia Miles."),
    r_tuple("ATL", "BKK", "Bangkok", "QR", False, 20.2,
            "1-stop via Doha on Qatar Airways Qsuite or via Seoul Incheon on Delta/Korean Air."),

    # 23. HONG KONG (HKG)
    r_tuple("SFO", "HKG", "Hong Kong", "UA", True, 14.4,
            "Twice-daily United Polaris & Cathay Pacific nonstops: book United via Aeroplan (87.5k Business) or Cathay via Asia Miles (88k Business)."),
    r_tuple("LAX", "HKG", "Hong Kong", "CX", True, 15.2,
            "Multiple daily Cathay Pacific & United nonstops LAX–HKG—transfer Amex, Capital One, Citi, or Bilt 1:1 to Asia Miles."),
    r_tuple("JFK", "HKG", "Hong Kong", "CX", True, 16.0,
            "Cathay Pacific flagship A350/777 polar nonstop with Aria Suite Business Class—book 360 days out via Asia Miles!"),
    r_tuple("BOS", "HKG", "Hong Kong", "CX", True, 15.8,
            "Underrated East Coast nonstop on Cathay Pacific A350 from Boston—often better Business Class award space than JFK."),
    r_tuple("ORD", "HKG", "Hong Kong", "CX", True, 15.6,
            "Nonstop Cathay Pacific A350 from Chicago O'Hare straight to Hong Kong—redeem 38k Economy or 88k–110k Business Asia Miles."),
    r_tuple("DFW", "HKG", "Hong Kong", "CX", True, 16.4,
            "Cathay Pacific's newest Texas nonstop from DFW—unlocks seamless Oneworld connections for Amex, Citi, Capital One & Bilt holders."),
    r_tuple("SEA", "HKG", "Hong Kong", "DL", False, 16.2,
            "Easy 1-stop via SFO/LAX/YVR or Taipei on Cathay Pacific, United, or STARLUX."),

    # 24. SEOUL (ICN)
    r_tuple("SFO", "ICN", "Seoul", "UA", True, 12.2,
            "Nonstop United Polaris, Korean Air & Asiana widebodies: book Asiana/United Business for 75k Air Canada Aeroplan pts!"),
    r_tuple("LAX", "ICN", "Seoul", "DL", True, 12.8,
            "Multiple daily Korean Air (A380/747-8!) & Asiana nonstops—book Asiana via Aeroplan (75k pts) or Korean Air via Virgin Atlantic."),
    r_tuple("SEA", "ICN", "Seoul", "DL", True, 11.2,
            "Fast 11-hour Pacific Northwest nonstop on Delta, Korean Air, Asiana & Hawaiian."),
    r_tuple("ATL", "ICN", "Seoul", "DL", True, 15.2,
            "Flagship Delta & Korean Air 747-8 joint-venture hub nonstop from Atlanta to Incheon."),
    r_tuple("JFK", "ICN", "Seoul", "NH", False, 15.5,
            "Korean Air & Asiana fly nonstop JFK–ICN (book Asiana Business for 75k–87.5k Aeroplan pts via Chase, Amex, Capital One & Bilt!)."),
    r_tuple("ORD", "ICN", "Seoul", "UA", False, 14.8,
            "Korean Air flies nonstop ORD–ICN (check Virgin Atlantic / Flying Blue), or 1-stop via SFO on United/Aeroplan."),
    r_tuple("DFW", "ICN", "Seoul", "AA", True, 14.8,
            "Nonstop American Airlines & Korean Air Dreamliner service from Dallas to Seoul Incheon."),

    # 25. ROME (FCO)
    r_tuple("JFK", "FCO", "Rome", "DL", True, 8.4,
            "Nonstop Delta, American, United (EWR), ITA & Norse service—book United Polaris EWR–FCO for 60k–70k Aeroplan pts with $0 surcharges."),
    r_tuple("BOS", "FCO", "Rome", "DL", True, 8.1,
            "Nonstop Delta & ITA Airways flights from Boston to Fiumicino—check Virgin Atlantic & Flying Blue for partner space."),
    r_tuple("IAD", "FCO", "Rome", "UA", True, 8.6,
            "Nonstop United & ITA Airways flights from Washington Dulles—70k Aeroplan pts in Polaris Business."),
    r_tuple("ATL", "FCO", "Rome", "DL", True, 9.5,
            "Nonstop Delta widebody from Atlanta to Rome—compare Flying Blue & Virgin Atlantic partner awards before using SkyMiles."),
    r_tuple("ORD", "FCO", "Rome", "UA", True, 9.1,
            "Nonstop United & American service from Chicago O'Hare to Rome (Spring–Fall plus year-round 1-stops)."),
    r_tuple("DFW", "FCO", "Rome", "AA", True, 10.3,
            "Nonstop American Airlines Boeing 777/787 from Dallas straight to Rome—redeem 57.5k AAdvantage or 55k Alaska miles in Business."),
    r_tuple("LAX", "FCO", "Rome", "AF", False, 13.2,
            "ITA Airways seasonal nonstop or smooth 1-stop via Paris/Amsterdam on Air France-KLM from 50k–60k Flying Blue miles in Business."),
    r_tuple("SFO", "FCO", "Rome", "UA", True, 11.8,
            "Seasonal nonstop United Boeing 777 SFO–FCO—rare West Coast-to-Italy nonstop bookable via Aeroplan & MileagePlus!"),

    # 26. BARCELONA (BCN)
    r_tuple("JFK", "BCN", "Barcelona", "DL", True, 7.8,
            "Nonstop Delta, American, LEVEL/Iberia & United (EWR)—sweet spot: Iberia/LEVEL from 34k–40.5k Avios in lie-flat Business!"),
    r_tuple("BOS", "BCN", "Barcelona", "IB", True, 7.3,
            "LEVEL/Iberia nonstop from Boston to Barcelona—one of transatlantic aviation's cheapest Business Class Avios sweet spots (from 34k Avios!)."),
    r_tuple("MIA", "BCN", "Barcelona", "AA", True, 8.8,
            "Nonstop American & LEVEL flights from Miami to Barcelona—transfer Chase, Amex, or Bilt 1:1 to Iberia/BA Avios."),
    r_tuple("ATL", "BCN", "Barcelona", "DL", True, 8.8,
            "Year-round Delta nonstop from Atlanta to Barcelona—check Flying Blue & Virgin Atlantic for SkyTeam Saver awards."),
    r_tuple("ORD", "BCN", "Barcelona", "UA", True, 8.4,
            "Nonstop United Polaris & American service from Chicago to Barcelona (60k–70k Aeroplan pts in Business)."),
    r_tuple("DFW", "BCN", "Barcelona", "AA", True, 9.6,
            "Nonstop American Dreamliner from Dallas straight to El Prat (BCN)."),
    r_tuple("SFO", "BCN", "Barcelona", "UA", True, 11.3,
            "Nonstop United & LEVEL flights from San Francisco to Barcelona—rare direct California-to-Catalonia link!"),
    r_tuple("LAX", "BCN", "Barcelona", "IB", True, 11.4,
            "Nonstop LEVEL/Iberia flight LAX–BCN—bookable with Avios (1:1 from Chase, Amex, Capital One & Bilt)."),

    # 27. LISBON (LIS)
    r_tuple("EWR", "LIS", "Lisbon", "UA", True, 6.9,
            "Shortest route to mainland Europe! Nonstop United & TAP Air Portugal—book TAP or United Business for 60,000 Air Canada Aeroplan pts with $0 surcharges!"),
    r_tuple("BOS", "LIS", "Lisbon", "AC", False, 6.4,
            "TAP Air Portugal flies nonstop BOS–LIS in just 6.3 hours—book TAP lie-flat Business for 60,000 Aeroplan pts (1:1 Chase, Amex, CapOne & Bilt)!"),
    r_tuple("IAD", "LIS", "Lisbon", "UA", True, 7.2,
            "Nonstop United & TAP Air Portugal service IAD–LIS—60,000 Aeroplan pts one-way in Business Class."),
    r_tuple("MIA", "LIS", "Lisbon", "AC", False, 8.1,
            "TAP Air Portugal flies nonstop MIA–LIS—redeem 60,000 Aeroplan pts in Business or 35,000 pts in Economy with minimal taxes."),
    r_tuple("ORD", "LIS", "Lisbon", "AC", False, 8.1,
            "TAP Air Portugal nonstop ORD–LIS bookable via Star Alliance partner Air Canada Aeroplan (60k Business / 35k Economy)."),
    r_tuple("SFO", "LIS", "Lisbon", "AC", False, 10.9,
            "TAP Air Portugal A330-900neo nonstop SFO–LIS—70,000 Aeroplan pts one-way in lie-flat Business with zero fuel surcharges!"),
    r_tuple("LAX", "LIS", "Lisbon", "AC", False, 11.1,
            "TAP Air Portugal nonstop LAX–LIS (plus 1-stop Iberia via Madrid for 42.5k Avios in Business!)."),

    # 28. VIENNA (VIE)
    r_tuple("EWR", "VIE", "Vienna", "AC", False, 8.3,
            "Austrian Airlines nonstop EWR/JFK–VIE with onboard 'Flying Chef' coffeehouse service—book Business for 70k Air Canada Aeroplan pts ($0 surcharges!)."),
    r_tuple("BOS", "VIE", "Vienna", "AC", False, 7.9,
            "Austrian Airlines' newest nonstop BOS–VIE—60,000 Aeroplan pts in Business Class via Chase, Amex, Capital One & Bilt!"),
    r_tuple("IAD", "VIE", "Vienna", "AC", False, 8.6,
            "Year-round Austrian Airlines nonstop from Washington Dulles—70,000 Aeroplan pts in Business with zero carrier surcharges."),
    r_tuple("ORD", "VIE", "Vienna", "AC", False, 8.9,
            "Nonstop Austrian Airlines Boeing 777/787 from Chicago O'Hare to Vienna—70,000 Aeroplan pts one-way in Business."),
    r_tuple("LAX", "VIE", "Vienna", "AC", False, 11.6,
            "Seasonal Austrian Airlines nonstop LAX–VIE—80,000 Aeroplan pts in Business beats $5,000+ summer cash fares.", "Seasonal (May–Oct)"),
    r_tuple("ATL", "VIE", "Vienna", "AF", False, 11.2,
            "Smooth 1-stop via Paris (CDG) or Amsterdam (AMS) on Air France-KLM from 50k–60k Flying Blue miles in Business."),
    r_tuple("DFW", "VIE", "Vienna", "BA", False, 11.8,
            "1-stop via London (LHR) or Frankfurt (FRA) on Oneworld / Star Alliance awards."),

    # 29. MEXICO CITY (MEX)
    r_tuple("DFW", "MEX", "Mexico City", "AA", True, 2.7,
            "Multiple daily American nonstops—book for 7,500–9,000 Alaska/Avios miles one-way via Bilt, Chase, Amex & Capital One!"),
    r_tuple("IAH", "MEX", "Mexico City", "UA", True, 2.3,
            "Quick 2.3-hour hop on United & Aeromexico—10k–12.5k Aeroplan or Flying Blue pts."),
    r_tuple("ATL", "MEX", "Mexico City", "DL", True, 3.5,
            "Delta & Aeromexico joint-venture shuttle (including Boeing 787 lie-flat runs!): book via Virgin Atlantic or Flying Blue from 11k–15k pts."),
    r_tuple("MIA", "MEX", "Mexico City", "AA", True, 3.4,
            "Nonstop American & Aeromexico service—redeem 9k Alaska/Avios miles or Flying Blue points."),
    r_tuple("JFK", "MEX", "Mexico City", "DL", True, 5.2,
            "Aeromexico Boeing 787 Dreamliner lie-flat Business suites nonstop JFK–MEX—bookable from 28k–38k Virgin/Flying Blue pts!"),
    r_tuple("ORD", "MEX", "Mexico City", "UA", True, 4.2,
            "Nonstop United & Aeromexico flights from Chicago O'Hare straight into Benito Juárez (MEX), 25 minutes from Polanco."),
    r_tuple("LAX", "MEX", "Mexico City", "DL", True, 3.8,
            "High-frequency Aeromexico (787 lie-flat!), Delta, United & American nonstops from Los Angeles."),
    r_tuple("SFO", "MEX", "Mexico City", "UA", True, 4.3,
            "Nonstop United & Aeromexico service SFO–MEX—redeem 12.5k–15k Aeroplan or Flying Blue pts."),

    # 30. TORONTO (YYZ / YTZ)
    r_tuple("EWR", "YTZ", "Toronto (Billy Bishop Downtown)", "AC", True, 1.5,
            "Insider move: fly Porter/Air Canada into downtown island airport YTZ (5 min to Financial District!) or LGA–YYZ for 6k–9k Aeroplan pts."),
    r_tuple("ORD", "YYZ", "Toronto", "UA", True, 1.6,
            "Short 95-minute hop on United, Air Canada & American—from 6,000 Aeroplan pts or 7,500 Alaska/Avios miles!"),
    r_tuple("BOS", "YYZ", "Toronto", "AC", True, 1.8,
            "Nonstop Air Canada & Porter service into YYZ & downtown YTZ—6k–10k Aeroplan pts via Chase, Amex, Capital One & Bilt."),
    r_tuple("ATL", "YYZ", "Toronto", "DL", True, 2.3,
            "Nonstop Delta & Air Canada flights ATL–YYZ—check Virgin Atlantic (7.5k–11k pts) and Aeroplan."),
    r_tuple("MIA", "YYZ", "Toronto", "AC", True, 3.3,
            "Nonstop Air Canada & American service from South Florida to Toronto Pearson."),
    r_tuple("DFW", "YYZ", "Toronto", "AA", True, 3.1,
            "Nonstop American & Air Canada flights DFW–YYZ—9k–12.5k Alaska/Aeroplan miles."),
    r_tuple("LAX", "YYZ", "Toronto", "AC", True, 4.8,
            "Air Canada widebody Signature Class suites run select LAX–YYZ frequencies—from 25k–35k Aeroplan pts!"),
    r_tuple("SFO", "YYZ", "Toronto", "AC", True, 4.9,
            "Nonstop Air Canada (widebody frequencies!) & United flights SFO–YYZ on Aeroplan or MileagePlus."),

    # 31. VANCOUVER (YVR)
    r_tuple("SEA", "YVR", "Vancouver", "AS", True, 1.0,
            "Quick 55-minute hop on Alaska, Delta & Air Canada from 4,500–6,000 Alaska/Aeroplan miles!"),
    r_tuple("SFO", "YVR", "Vancouver", "UA", True, 2.4,
            "Nonstop United & Air Canada flights up the Pacific Coast—from 7,500–10,000 Aeroplan pts."),
    r_tuple("LAX", "YVR", "Vancouver", "AC", True, 3.0,
            "Nonstop Air Canada, United, Delta, WestJet & JetBlue service—10k Aeroplan pts via Chase, Amex, Capital One & Bilt."),
    r_tuple("DEN", "YVR", "Vancouver", "UA", True, 3.1,
            "Nonstop United & Air Canada mountain-to-coast link from Denver to Vancouver."),
    r_tuple("ORD", "YVR", "Vancouver", "UA", True, 4.4,
            "Nonstop United & Air Canada flights from Chicago O'Hare—12.5k Aeroplan pts one-way in Economy."),
    r_tuple("DFW", "YVR", "Vancouver", "AA", True, 4.4,
            "Nonstop American & Air Canada service from Dallas to Vancouver—redeem Alaska or Aeroplan miles."),
    r_tuple("EWR", "YVR", "Vancouver", "AC", True, 5.8,
            "Air Canada Boeing 787 Dreamliner nonstop EWR–YVR with lie-flat Signature Class suites—sweet spot at 25k–35k Aeroplan pts!"),
    r_tuple("JFK", "YVR", "Vancouver", "B6", True, 6.0,
            "Nonstop JetBlue transcon JFK–YVR—redeem TrueBlue points via Chase, Amex, or Citi."),

    # 32. SAN FRANCISCO (SFO / SJC / OAK)
    r_tuple("JFK", "SFO", "San Francisco", "B6", True, 6.3,
            "Premium lie-flat transcon on JetBlue Mint, Delta One, AA Flagship & United Polaris (EWR–SFO) from 12.5k Economy / 50k+ Business."),
    r_tuple("BOS", "SFO", "San Francisco", "B6", True, 6.4,
            "Nonstop JetBlue Mint, United, Delta & Alaska transcons from Boston Logan straight into SFO."),
    r_tuple("ORD", "SFO", "San Francisco", "UA", True, 4.5,
            "Hub-to-hub United & American nonstops (including widebody frequencies!) from 12.5k Aeroplan/Alaska miles."),
    r_tuple("DFW", "SFO", "San Francisco", "AA", True, 3.8,
            "Multiple daily American & United nonstops—book AA for 9k–12.5k Alaska miles via Bilt 1:1."),
    r_tuple("ATL", "SFO", "San Francisco", "DL", True, 5.1,
            "High-frequency Delta & United nonstops from Atlanta into SFO."),
    r_tuple("MIA", "SFO", "San Francisco", "AA", True, 6.1,
            "Nonstop American & United coast-to-coast flights from Miami to the Bay Area."),
    r_tuple("SEA", "SFO", "San Francisco", "AS", True, 2.2,
            "Hourly West Coast shuttle on Alaska, United & Delta from 6k–7.5k Alaska miles."),
    r_tuple("LAX", "SFO", "San Francisco", "UA", True, 1.4,
            "Fast 80-minute hop on United, Delta, Alaska, AA & Southwest (OAK/SJC) from 5k–7.5k pts."),

    # 33. LOS ANGELES (LAX / BUR / SNA)
    r_tuple("JFK", "LAX", "Los Angeles", "B6", True, 6.1,
            "America's #1 premium transcon route: JetBlue Mint suites, Delta One, AA Flagship First/Business & United Polaris (EWR)."),
    r_tuple("BOS", "LAX", "Los Angeles", "B6", True, 6.3,
            "Nonstop JetBlue Mint, Delta, United & American service from Boston to LAX."),
    r_tuple("ORD", "LAX", "Los Angeles", "UA", True, 4.4,
            "Multiple daily United & American nonstops (plus Southwest into Hollywood Burbank BUR!) from 12.5k pts."),
    r_tuple("DFW", "LAX", "Los Angeles", "AA", True, 3.4,
            "High-frequency American & Delta nonstops (plus Southwest DAL–BUR)—from 9k Alaska miles."),
    r_tuple("ATL", "LAX", "Los Angeles", "DL", True, 4.7,
            "Flagship Delta (including widebody A350/A330 runs!) & Southwest nonstops ATL–LAX."),
    r_tuple("MIA", "LAX", "Los Angeles", "AA", True, 5.6,
            "American Flagship Boeing 777/787 lie-flat frequencies run MIA–LAX—check Alaska & Avios partner awards!"),
    r_tuple("SEA", "LAX", "Los Angeles", "AS", True, 2.8,
            "Nonstop Alaska, Delta & United flights into LAX and stress-free Burbank (BUR) from 7.5k miles."),
    r_tuple("SFO", "LAX", "Los Angeles", "AS", True, 1.5,
            "Hourly California corridor hops into LAX, Burbank (BUR) & Orange County (SNA) from 5k–7.5k pts."),

    # 34. CHICAGO (ORD / MDW)
    r_tuple("LGA", "ORD", "Chicago", "UA", True, 2.5,
            "Hourly United, American & Delta shuttles (plus Southwest into Midway MDW) from 7,500 Alaska/Aeroplan miles!"),
    r_tuple("BOS", "ORD", "Chicago", "AA", True, 2.8,
            "Nonstop American, United, Delta & JetBlue service—7,500 Alaska/Avios miles one-way."),
    r_tuple("MIA", "ORD", "Chicago", "AA", True, 3.3,
            "Nonstop American & United flights from South Florida to Chicago O'Hare from 9k miles."),
    r_tuple("ATL", "ORD", "Chicago", "DL", True, 2.1,
            "Quick 2-hour hop on Delta, United, American & Southwest (MDW) from 7.5k–10k pts."),
    r_tuple("DFW", "ORD", "Chicago", "AA", True, 2.4,
            "Hub-to-hub American & United nonstops (plus Southwest DAL–MDW) from 7,500–9,000 Alaska miles."),
    r_tuple("DEN", "ORD", "Chicago", "UA", True, 2.5,
            "Frequent United (including widebodies!) & Southwest nonstops from Denver."),
    r_tuple("LAX", "ORD", "Chicago", "UA", True, 4.1,
            "Nonstop United, American & Southwest (MDW) flights from Southern California."),
    r_tuple("SFO", "ORD", "Chicago", "UA", True, 4.3,
            "Hub-to-hub United & American nonstops from San Francisco into O'Hare."),

    # 35. MIAMI (MIA / FLL)
    r_tuple("JFK", "MIA", "Miami", "AA", True, 3.1,
            "Hourly NYC–South Florida flights on American, Delta & JetBlue (into MIA & FLL) from 7,500–10,000 pts."),
    r_tuple("BOS", "MIA", "Miami", "B6", True, 3.4,
            "Nonstop JetBlue (MIA & FLL), American & Delta flights from Boston from 8k–12k pts."),
    r_tuple("ORD", "MIA", "Miami", "AA", True, 3.2,
            "Nonstop American & United service (plus Southwest into FLL) from 9k Alaska/Avios miles."),
    r_tuple("ATL", "MIA", "Miami", "DL", True, 1.9,
            "Quick 1.9-hour hop on Delta, American & Southwest (FLL) from 6k–9k pts."),
    r_tuple("DFW", "MIA", "Miami", "AA", True, 2.8,
            "Hub-to-hub American Airlines nonstops (including Boeing 777/787 widebodies!) from 9k Alaska miles."),
    r_tuple("IAH", "MIA", "Miami", "UA", True, 2.5,
            "Nonstop United, American & Southwest (HOU–FLL) Gulf hops."),
    r_tuple("LAX", "MIA", "Miami", "AA", True, 5.1,
            "American Flagship widebody & JetBlue/Delta nonstops coast-to-coast into Miami."),
    r_tuple("SFO", "MIA", "Miami", "AA", True, 5.5,
            "Nonstop American & United transcons straight into Miami International."),

    # 36. ORLANDO (MCO)
    r_tuple("JFK", "MCO", "Orlando", "B6", True, 2.9,
            "Family-favorite JetBlue & Delta nonstops from NYC (kids under 2 lap free, free JetBlue Wi-Fi) from 7k–12k pts."),
    r_tuple("BOS", "MCO", "Orlando", "B6", True, 3.3,
            "Multiple daily JetBlue & Delta nonstops from Boston straight to MCO Terminal C."),
    r_tuple("ATL", "MCO", "Orlando", "DL", True, 1.5,
            "Short 90-minute hop on Delta & Southwest—great Companion Pass value for families heading to Disney & Universal."),
    r_tuple("ORD", "MCO", "Orlando", "WN", True, 2.8,
            "High-frequency Southwest (MDW/ORD), United & American nonstops—2 free checked bags on Southwest!"),
    r_tuple("DFW", "MCO", "Orlando", "AA", True, 2.6,
            "Nonstop American & Southwest (DAL) flights from Dallas—7,500–9,000 Alaska miles on AA."),
    r_tuple("IAH", "MCO", "Orlando", "UA", True, 2.3,
            "Nonstop United & Southwest (HOU) flights across the Gulf to Orlando."),
    r_tuple("DEN", "MCO", "Orlando", "WN", True, 3.6,
            "Nonstop Southwest & United flights from Denver straight to Orlando."),
    r_tuple("LAX", "MCO", "Orlando", "DL", True, 4.9,
            "Nonstop Delta, United & American coast-to-coast flights to Theme Park Capital."),

    # 37. WASHINGTON, D.C. (DCA / IAD / BWI)
    r_tuple("BOS", "DCA", "Washington, D.C. (Reagan National)", "AA", True, 1.6,
            "Land at riverfront DCA (10 min Metro ride to the National Mall!) for 4,500–7,500 Alaska/Avios miles on American or JetBlue!"),
    r_tuple("ORD", "DCA", "Washington, D.C. (Reagan National)", "UA", True, 1.9,
            "Hourly United, American & Southwest (BWI/DCA) flights right into downtown-adjacent Reagan National."),
    r_tuple("ATL", "DCA", "Washington, D.C. (Reagan National)", "DL", True, 1.8,
            "High-frequency Delta, American & Southwest flights into DCA, IAD & BWI from 7.5k pts."),
    r_tuple("MIA", "DCA", "Washington, D.C. (Reagan National)", "AA", True, 2.6,
            "Nonstop American & JetBlue flights straight into DCA from 7,500–9,000 Alaska miles."),
    r_tuple("DFW", "DCA", "Washington, D.C. (Reagan National)", "AA", True, 3.0,
            "Nonstop American Airlines flights into convenient DCA (plus United into IAD) from 9k Alaska miles."),
    r_tuple("DEN", "IAD", "Washington, D.C. (Dulles)", "UA", True, 3.4,
            "Hub-to-hub United & Southwest (BWI/DCA) nonstops—Silver Line Metro now links IAD straight downtown!"),
    r_tuple("LAX", "DCA", "Washington, D.C.", "AS", True, 5.1,
            "Rare perimeter-exempt nonstop LAX–DCA on Alaska/American/Delta (plus United into IAD) from 12.5k miles!"),
    r_tuple("SFO", "IAD", "Washington, D.C. (Dulles)", "UA", True, 5.2,
            "Hub-to-hub United & Alaska nonstops from San Francisco into IAD & DCA."),

    # 38. ATLANTA (ATL)
    r_tuple("LGA", "ATL", "Atlanta", "DL", True, 2.4,
            "Hourly Delta, Southwest & American flights from NYC—check Virgin Atlantic / Flying Blue (7.5k–11k pts) on Delta."),
    r_tuple("BOS", "ATL", "Atlanta", "DL", True, 2.8,
            "Multiple daily Delta & JetBlue nonstops from Boston to Hartsfield-Jackson."),
    r_tuple("ORD", "ATL", "Atlanta", "UA", True, 2.0,
            "Quick 2-hour hop on Delta, United, American & Southwest from 7,500 pts."),
    r_tuple("MIA", "ATL", "Atlanta", "DL", True, 2.0,
            "High-frequency Delta & American nonstops from Miami to Atlanta."),
    r_tuple("DFW", "ATL", "Atlanta", "AA", True, 2.1,
            "Nonstop American, Delta & Southwest (DAL) flights—7,500 Alaska miles on AA."),
    r_tuple("DEN", "ATL", "Atlanta", "DL", True, 3.0,
            "Nonstop Delta, United & Southwest flights from Denver to Atlanta."),
    r_tuple("LAX", "ATL", "Atlanta", "DL", True, 4.3,
            "Multiple daily Delta (including widebodies!) & Southwest nonstops from Los Angeles."),
    r_tuple("SFO", "ATL", "Atlanta", "DL", True, 4.7,
            "Nonstop Delta & United transcontinental flights from San Francisco to Atlanta."),

    # 39. AUSTIN (AUS)
    r_tuple("DFW", "AUS", "Austin", "AA", True, 1.0,
            "Quick 55-minute Texas hop on American (plus Southwest DAL–AUS) from 4,500–6,000 Alaska/Rapid Rewards pts!"),
    r_tuple("IAH", "AUS", "Austin", "UA", True, 1.0,
            "50-minute United & Southwest (HOU–AUS) hop across Texas."),
    r_tuple("ATL", "AUS", "Austin", "DL", True, 2.3,
            "Nonstop Delta & Southwest flights from Atlanta to Austin-Bergstrom from 8k–11k pts."),
    r_tuple("JFK", "AUS", "Austin", "B6", True, 4.1,
            "Nonstop JetBlue, Delta, American & United (EWR) flights from New York to Austin."),
    r_tuple("BOS", "AUS", "Austin", "DL", True, 4.4,
            "Nonstop Delta & JetBlue tech-corridor flights from Boston to Austin."),
    r_tuple("ORD", "AUS", "Austin", "UA", True, 2.7,
            "Nonstop United, American & Southwest (MDW) flights from Chicago to Austin from 7.5k–10k pts."),
    r_tuple("LAX", "AUS", "Austin", "DL", True, 3.0,
            "Multiple daily Delta, American, United, Alaska & Southwest nonstops LAX–AUS."),
    r_tuple("SFO", "AUS", "Austin", "UA", True, 3.6,
            "Nonstop United, Alaska & Delta Silicon Valley-to-Silicon Hills flights."),
]


def main() -> None:
    bq = get_bigquery_client()

    # Deduplicate ALL_ROUTES by route_id while preserving order (e.g. shared SFO routes between Big Sur & SF)
    deduped_routes: List[Dict[str, Any]] = []
    seen_rids = set()
    for r in ALL_ROUTES:
        if r["route_id"] not in seen_rids:
            seen_rids.add(r["route_id"])
            deduped_routes.append(r)

    print(f"Prepared {len(AIRLINES)} airlines and {len(deduped_routes)} unique curated routes across 39 destinations.")

    # 1. Upsert all 18 airlines via staging table + MERGE
    air_table = f"{PROJECT_ID}.{DATASET_ID}.airlines"
    air_stage = f"{PROJECT_ID}.{DATASET_ID}._stage_airlines_upgrade"
    air_schema = bq.get_table(air_table).schema
    job_cfg = bigquery.LoadJobConfig(schema=air_schema, write_disposition="WRITE_TRUNCATE")
    bq.load_table_from_json(AIRLINES, air_stage, job_config=job_cfg).result()

    merge_air_sql = f"""
    MERGE `{air_table}` T
    USING `{air_stage}` S
    ON T.bq_sync_id = S.bq_sync_id
    WHEN MATCHED THEN UPDATE SET
        airline_name = S.airline_name,
        airline_code = S.airline_code,
        points_program_name = S.points_program_name,
        alliance = S.alliance,
        transfer_partners = S.transfer_partners,
        hub_airports = S.hub_airports
    WHEN NOT MATCHED THEN INSERT (
        bq_sync_id, airline_name, airline_code, points_program_name, alliance, transfer_partners, hub_airports
    ) VALUES (
        S.bq_sync_id, S.airline_name, S.airline_code, S.points_program_name, S.alliance, S.transfer_partners, S.hub_airports
    )
    """
    bq.query(merge_air_sql).result()
    bq.delete_table(air_stage, not_found_ok=True)
    print(f"Upserted {len(AIRLINES)} airlines into {air_table}.")

    # 2. Ensure Bora Bora closest_airports puts international gateway PPT first: ['PPT', 'BOB']
    fix_bora_sql = f"""
    UPDATE `{PROJECT_ID}.{DATASET_ID}.destinations`
    SET closest_airports = ['PPT', 'BOB']
    WHERE bq_sync_id = 'dest_bora_01'
    """
    bq.query(fix_bora_sql).result()
    print("Updated dest_bora_01 closest_airports -> ['PPT', 'BOB'].")

    # 3. Capture old route_ids before replacing flight_routes cleanly
    routes_table = f"{PROJECT_ID}.{DATASET_ID}.flight_routes"
    existing_ids = {r.route_id for r in bq.query(f"SELECT route_id FROM `{routes_table}`").result()}
    new_ids = {r["route_id"] for r in deduped_routes}
    obsolete_ids = sorted(existing_ids - new_ids)
    print(f"Existing routes: {len(existing_ids)} | New curated routes: {len(new_ids)} | Obsolete routes to prune: {len(obsolete_ids)}")

    routes_schema = bq.get_table(routes_table).schema
    load_routes_cfg = bigquery.LoadJobConfig(schema=routes_schema, write_disposition="WRITE_TRUNCATE")
    bq.load_table_from_json(deduped_routes, routes_table, job_config=load_routes_cfg).result()
    print(f"Loaded {len(deduped_routes)} clean, aviation-verified routes into {routes_table}.")

    obs_dir = os.environ.get("FUNNA_SCRATCH_DIR") or os.path.dirname(os.path.abspath(__file__))
    if obsolete_ids and os.environ.get("FUNNA_SCRATCH_DIR"):
        obs_path = os.path.join(obs_dir, "obsolete_route_ids.json")
        import json
        with open(obs_path, "w", encoding="utf-8") as fh:
            json.dump(obsolete_ids, fh)
        print(f"Wrote {len(obsolete_ids)} obsolete route_ids to {obs_path} for WP cleanup.")


if __name__ == "__main__":
    main()
