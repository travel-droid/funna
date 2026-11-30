import os
import base64
import requests
import functions_framework
from google.cloud import bigquery

# --- CONFIGURATION ---
WP_BASE_URL = os.environ.get("WP_BASE_URL", "https://fun-na.com").rstrip('/')
WP_USER = os.environ.get("WP_USER")
WP_APP_PASS = os.environ.get("WP_APP_PASS")
PROJECT_ID = os.environ.get("PROJECT_ID", "fun-na") 
DATASET_ID = "travel_data" # Based on your last snippet

# Set up WordPress Authentication
credentials = f"{WP_USER}:{WP_APP_PASS}"
encoded_credentials = base64.b64encode(credentials.encode()).decode('utf-8')
HEADERS = {
    "Authorization": f"Basic {encoded_credentials}",
    "Content-Type": "application/json"
}

def sync_row_to_wp(row_data, post_type):
    """Handles the Create or Update logic for a single row."""
    data = dict(row_data)
    
    # Identify the unique ID (Try bq_sync_id first, then route_id)
    bq_id = data.get("bq_sync_id") or data.get("route_id") or data.get("airline_code")
    
    # 1. Prepare the Payload
    wp_payload = {
        "title": data.get("post_title") or bq_id.replace('_', ' ').title(),
        "status": "publish",
        "slug": bq_id,
        "meta": {}
    }

    # 2. Automatically map all columns to meta fields
    for key, value in data.items():
        # Ensure numbers are strings if that's how WP expects them, 
        # and ensure booleans are actual booleans
        if value is None:
            wp_payload["meta"][key] = ""
        else:
            wp_payload["meta"][key] = value

    # 3. UPSERT: Check if this record already exists in WP
    # We search by 'slug' because it's faster and built into the base API
    endpoint = f"{WP_BASE_URL}/wp-json/wp/v2/{post_type}"
    search_url = f"{endpoint}?slug={bq_id}"
    
    try:
        search_res = requests.get(search_url, headers=HEADERS)
        existing = search_res.json()

        if search_res.status_code == 200 and len(existing) > 0:
            # UPDATE
            wp_id = existing[0]['id']
            res = requests.post(f"{endpoint}/{wp_id}", headers=HEADERS, json=wp_payload)
            action = "UPDATED"
        else:
            # CREATE
            res = requests.post(endpoint, headers=HEADERS, json=wp_payload)
            action = "CREATED"

        if res.status_code in [200, 201]:
            print(f"✅ {action}: {bq_id}")
            return True
        else:
            print(f"❌ ERROR on {bq_id}: {res.text}")
            return False
            
    except Exception as e:
        print(f"⚠️ Connection Error on {bq_id}: {str(e)}")
        return False

@functions_framework.http
def sync_bq_to_wp(request):
    """Master Sync function for all travel tables."""
    client = bigquery.Client(project=PROJECT_ID)
    
    # Mapping Table Name -> WordPress Post Type Slug
    sync_map = {
        'accommodations': 'accommodations',
        'dining': 'dining',
        'destinations': 'destinations',
        'activities': 'activities',
        'airlines': 'airlines',
        'flight_routes': 'flight_routes'
    }

    summary = {}

    for table_name, wp_post_type in sync_map.items():
        print(f"--- Starting Sync: {table_name} ---")
        query = f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{table_name}`"
        
        try:
            rows = client.query(query).result()
            success_count = 0
            for row in rows:
                if sync_row_to_wp(row, wp_post_type):
                    success_count += 1
            summary[table_name] = f"Synced {success_count} records"
        except Exception as e:
            summary[table_name] = f"Table Error: {str(e)}"

    return {"status": "Complete", "details": summary}, 200