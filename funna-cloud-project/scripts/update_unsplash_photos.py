"""One-time Unsplash hero photo backfill for fun-na.travel_data tables.

Finds rows in destinations, accommodations, dining, and activities whose
hero_image_url is NULL/empty or still points at the fun-na logo placeholder,
selects a licensed landscape photo via the Unsplash API, triggers Unsplash's
download_location endpoint (per API guidelines), and writes the hotlinked
images.unsplash.com URL plus photographer credit back into BigQuery.

Usage (key is read from the environment and never stored in the repo):
    $env:UNSPLASH_ACCESS_KEY = "<your key>"
    python update_unsplash_photos.py [--dry-run]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

PROJECT_ID = "fun-na"
DATASET_ID = "travel_data"
PLACEHOLDER_SUBSTR = "93c74ec1-fun-na-logov1"
TABLES = ("destinations", "accommodations", "dining", "activities")
GENERIC_WORDS = {"tour", "the", "of", "01"}


def get_access_key():
    key = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
    if not key and sys.platform.startswith("win"):
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                key = str(winreg.QueryValueEx(reg, "UNSPLASH_ACCESS_KEY")[0]).strip()
        except OSError:
            key = ""
    return key


def find_bq():
    for name in ("bq.cmd", "bq.exe", "bq"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("bq CLI not found in PATH")


def run_bq(bq_exe, sql, fmt="none"):
    cmd = [bq_exe, "query", f"--project_id={PROJECT_ID}", "--use_legacy_sql=false", "--quiet"]
    if fmt == "json":
        cmd += ["--format=json", "--max_rows=500"]
    res = subprocess.run(cmd, input=sql, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"bq failed ({res.returncode}): {res.stderr}\n{res.stdout}")
    return res.stdout


def place_from_slug(slug):
    words = [w for w in (slug or "").split("-") if w]
    return " ".join(words)


def build_query(table, row):
    place = place_from_slug(row.get("location_slug"))
    if table == "destinations":
        return f"{place} scenic travel landscape"
    if table == "accommodations":
        city = (row.get("city") or place).strip()
        return f"{city} luxury resort hotel"
    if table == "dining":
        cuisines = row.get("cuisine_type") or []
        cuisine = cuisines[0] if cuisines else ""
        return f"{cuisine} restaurant {place}".strip()
    # activities: derive subject from the sync id (e.g. act_shark_snorkel -> "shark snorkel")
    sync_words = [w for w in str(row.get("bq_sync_id", "")).split("_")[1:] if w not in GENERIC_WORDS]
    subject = " ".join(sync_words)
    city_word = place.split(" ")[0] if place else ""
    return f"{subject} {city_word}".strip()


def fallback_query(table, row):
    place = place_from_slug(row.get("location_slug"))
    if table == "dining":
        return f"{place} restaurant food"
    if table == "activities":
        types = row.get("activity_type") or []
        return f"{place} {types[0] if types else 'travel'}".strip()
    return f"{place} travel"


def merge_url_params(base_url, params):
    parsed = urllib.parse.urlparse(base_url)
    query = dict(urllib.parse.parse_qsl(parsed.query))
    query.update(params)
    return urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(query)))


def search_unsplash(access_key, query_text, seen_ids, cache, dry_run):
    headers = {
        "Authorization": f"Client-ID {access_key}",
        "Accept-Version": "v1",
        "User-Agent": "fun-na-travel/1.0",
    }
    if query_text not in cache:
        url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
            {"query": query_text, "orientation": "landscape", "per_page": 10, "content_filter": "high"}
        )
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as resp:
            cache[query_text] = json.loads(resp.read().decode("utf-8")).get("results", [])

    for photo in cache[query_text]:
        if photo["id"] in seen_ids:
            continue
        seen_ids.add(photo["id"])
        dl = photo.get("links", {}).get("download_location")
        if dl and not dry_run:
            try:
                urllib.request.urlopen(urllib.request.Request(dl, headers=headers), timeout=10).read()
            except Exception as exc:  # non-fatal: tracking ping only
                print(f"  (download_location ping failed: {exc})")
        return photo
    return None


def bq_str(val):
    escaped = str(val).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Select photos but do not write to BigQuery.")
    args = parser.parse_args()

    access_key = get_access_key()
    if not access_key:
        print("ERROR: UNSPLASH_ACCESS_KEY is not set in the environment.", file=sys.stderr)
        sys.exit(1)

    bq_exe = find_bq()
    seen_ids, cache = set(), {}

    # Avoid re-using photos already assigned elsewhere on the site
    for table in TABLES:
        out = run_bq(bq_exe, f"SELECT hero_image_url FROM `{PROJECT_ID}.{DATASET_ID}.{table}` WHERE hero_image_url LIKE '%images.unsplash.com%'", fmt="json").strip()
        for r in (json.loads(out) if out else []):
            path = urllib.parse.urlparse(r.get("hero_image_url", "")).path.strip("/")
            if path:
                seen_ids.add(path)

    total_updates = 0
    for table in TABLES:
        select_sql = (
            f"SELECT * FROM `{PROJECT_ID}.{DATASET_ID}.{table}` "
            f"WHERE hero_image_url IS NULL OR hero_image_url = '' "
            f"OR hero_image_url LIKE '%{PLACEHOLDER_SUBSTR}%'"
        )
        raw_out = run_bq(bq_exe, select_sql, fmt="json").strip()
        rows = json.loads(raw_out) if raw_out else []
        print(f"=== {table}: {len(rows)} rows to update ===")
        if not rows:
            continue

        statements = []
        try:
            for row in rows:
                bq_id = row["bq_sync_id"]
                q = build_query(table, row)
                photo = search_unsplash(access_key, q, seen_ids, cache, args.dry_run)
                if not photo:
                    q = fallback_query(table, row)
                    photo = search_unsplash(access_key, q, seen_ids, cache, args.dry_run)
                if not photo:
                    print(f"SKIP {bq_id}: no Unsplash match")
                    continue

                raw_path = urllib.parse.urlparse(photo["urls"]["raw"]).path.strip("/")
                seen_ids.add(raw_path)
                image_url = merge_url_params(photo["urls"]["raw"], {"auto": "format", "fit": "crop", "w": "1600", "q": "80"})
                credit_name = photo["user"]["name"]
                credit_url = merge_url_params(photo["user"]["links"]["html"], {"utm_source": "fun_na", "utm_medium": "referral"})

                statements.append(
                    f"UPDATE `{PROJECT_ID}.{DATASET_ID}.{table}` "
                    f"SET hero_image_url = {bq_str(image_url)}, "
                    f"photo_credit_name = {bq_str(credit_name)}, "
                    f"photo_credit_url = {bq_str(credit_url)} "
                    f"WHERE bq_sync_id = {bq_str(bq_id)};"
                )
                print(f"QUEUED {table}.{bq_id} [{q}] -> {credit_name}")
        finally:
            if statements and not args.dry_run:
                run_bq(bq_exe, "\n".join(statements))
                print(f"COMMITTED {len(statements)} updates to {table}")
                total_updates += len(statements)

    print(f"\nDone. {'(dry run) ' if args.dry_run else ''}{total_updates} rows updated.")


if __name__ == "__main__":
    main()
