import os
import base64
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

ARRAY_META_FIELDS = {
    "nearby_dining_ids", "related_activity_ids", "packing_list_product_ids",
    "transfer_partners", "gallery_image_urls", "amenity_highlights",
    "cuisine_type", "dietary_accommodations", "nearby_accommodation_ids",
    "must_order_items", "top_accommodation_ids", "top_dining_ids",
    "top_activity_ids", "location_packing_list_ids", "best_months_to_visit",
    "closest_airports", "activity_type", "included_in_cost",
    "required_gear_product_ids", "hub_airports", "best_points_to_use",
    "associated_destination_slugs",
}

BOOLEAN_META_FIELDS = {
    "kids_club_available", "waives_resort_fees_on_award", "has_club_lounge",
    "has_connecting_rooms", "has_dedicated_spa", "has_zero_entry_pool",
    "reservation_required", "is_family_friendly", "kids_menu_available",
    "visa_required_us_citizens", "is_stroller_friendly",
    "needs_advance_booking", "is_direct_flight", "is_active",
}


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


def sync_row_to_wp(row_data, post_type, headers):
    """Handles the Create or Update logic for a single row."""
    data = dict(row_data)

    # Identify the unique ID (Try bq_sync_id first, then route_id, then airline_code)
    bq_id = data.get("bq_sync_id") or data.get("route_id") or data.get("airline_code")
    if not bq_id:
        print(f"⚠️ Skipping row without unique ID in {post_type}")
        return False
    bq_id = str(bq_id)

    # 1. Prepare the Payload
    post_title = (
        data.get("post_title")
        or data.get("card_name")
        or data.get("airline_name")
        or bq_id.replace('_', ' ').title()
    )
    wp_payload = {
        "title": str(post_title),
        "status": "publish",
        "slug": bq_id,
        "meta": {key: serialize_meta_value(key, value) for key, value in data.items()},
    }

    # 2. UPSERT: Check if this record already exists in WP
    # We search by 'slug' with status=any so drafts/pending posts are matched too
    endpoint = f"{WP_BASE_URL}/wp-json/wp/v2/{post_type}"
    search_url = f"{endpoint}?slug={bq_id}&status=any"

    try:
        search_res = requests.get(search_url, headers=headers, timeout=30)
        if search_res.status_code != 200:
            print(f"❌ ERROR looking up {bq_id} ({search_res.status_code}): {search_res.text}")
            return False

        existing = search_res.json()
        if isinstance(existing, list) and len(existing) > 0:
            # UPDATE
            wp_id = existing[0]['id']
            res = requests.post(f"{endpoint}/{wp_id}", headers=headers, json=wp_payload, timeout=30)
            action = "UPDATED"
        else:
            # CREATE
            res = requests.post(endpoint, headers=headers, json=wp_payload, timeout=30)
            action = "CREATED"

        if res.status_code in [200, 201]:
            print(f"✅ {action}: {bq_id}")
            return True

        print(f"❌ ERROR on {bq_id}: {res.text}")
        return False

    except Exception as e:
        print(f"⚠️ Connection Error on {bq_id}: {str(e)}")
        return False


@functions_framework.http
def sync_bq_to_wp(request):
    """Master Sync function for all travel tables."""
    try:
        headers = build_auth_headers()
    except ValueError as e:
        return {"status": "Error", "message": str(e)}, 500

    client = bigquery.Client(project=PROJECT_ID)

    # Mapping Table Name -> WordPress Post Type Slug
    sync_map = {
        'accommodations': 'accommodations',
        'dining': 'dining',
        'destinations': 'destinations',
        'activities': 'activities',
        'airlines': 'airlines',
        'flight_routes': 'flight_routes',
        'credit_cards': 'credit_cards',
    }

    summary = {}
    has_errors = False

    for table_name, wp_post_type in sync_map.items():
        print(f"--- Starting Sync: {table_name} ---")
        query = f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{table_name}`"

        try:
            rows = client.query(query).result()
            success_count = 0
            error_count = 0
            for row in rows:
                if sync_row_to_wp(row, wp_post_type, headers):
                    success_count += 1
                else:
                    error_count += 1
            if error_count > 0:
                has_errors = True
            summary[table_name] = f"Synced {success_count} records ({error_count} failed)"
        except Exception as e:
            has_errors = True
            summary[table_name] = f"Table Error: {str(e)}"

    status_code = 500 if has_errors else 200
    return {"status": "Complete with errors" if has_errors else "Complete", "details": summary}, status_code