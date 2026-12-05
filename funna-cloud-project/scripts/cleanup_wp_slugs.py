"""Safely migrate raw-ID / underscored WordPress CPT slugs to clean human-readable URLs.

Scans all published `destinations`, `accommodations`, `dining`, `activities`, and `credit_cards`
via WordPress REST API. Any post whose slug contains `_` or starts with `dest_`, `acc_`, `din_`,
`act_`, or `cc_` is assigned a clean, collision-free human-readable slug.

Modes:
  python cleanup_wp_slugs.py --dry-run   (default: prints old_url -> new_url mapping)
  python cleanup_wp_slugs.py --execute   (updates slugs via WP REST API; WP records _wp_old_slug automatically)
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from typing import Dict, List, Set, Tuple

import requests

WP_BASE_URL = os.environ.get("WP_BASE_URL", "https://fun-na.com").rstrip("/")
CPTS = ("destinations", "accommodations", "dining", "activities", "credit_cards")


def slugify_clean(text: str, max_len: int = 65) -> str:
    raw = html.unescape(str(text or ""))
    primary = re.split(r"\s*[:|–—]\s*|\s+-\s+", raw)[0].strip()
    norm = unicodedata.normalize("NFKD", primary).encode("ascii", "ignore").decode("ascii")
    cleaned = norm.strip().lower().replace("&", " and ")
    cleaned = re.sub(r"['’ʻ`]", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    if len(cleaned) > max_len:
        trimmed = cleaned[:max_len].rsplit("-", 1)[0].strip("-")
        cleaned = trimmed or cleaned[:max_len].strip("-")
    return cleaned


def resolve_wp_credentials() -> Tuple[str, str]:
    user = os.environ.get("WP_USER", "").strip()
    app_pass = os.environ.get("WP_APP_PASS", "").strip()
    if (not user or not app_pass) and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                if not user:
                    try:
                        user = str(winreg.QueryValueEx(reg, "WP_USER")[0]).strip()
                    except OSError:
                        pass
                if not app_pass:
                    try:
                        app_pass = str(winreg.QueryValueEx(reg, "WP_APP_PASS")[0]).strip()
                    except OSError:
                        pass
        except OSError:
            pass
    if not user or not app_pass:
        g = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        if g:
            raw = subprocess.check_output(
                [g, "functions", "describe", "sync_bq_to_wp", "--region=us-central1", "--gen2", "--format=json"],
                text=True,
            )
            cfg = json.loads(raw)
            env_vars = ((cfg.get("serviceConfig") or {}).get("environmentVariables") or {})
            user = user or str(env_vars.get("WP_USER") or "").strip()
            app_pass = app_pass or str(env_vars.get("WP_APP_PASS") or "").strip()
    if not user or not app_pass:
        raise RuntimeError("Could not resolve WP_USER / WP_APP_PASS.")
    return user, app_pass


def needs_cleanup(slug: str) -> bool:
    s = (slug or "").lower()
    return ("_" in s) or bool(re.match(r"^(?:dest|acc|din|act|cc)_", s))


def compute_clean_slug(post: dict, cpt: str, used_slugs: Set[str]) -> str:
    meta = post.get("meta") or {}
    title = (post.get("title") or {}).get("rendered") or ""

    if cpt == "destinations":
        base = meta.get("destination_name") or title or meta.get("location_slug") or post.get("slug")
        cand = slugify_clean(base)
    elif cpt == "credit_cards":
        base = meta.get("card_name") or title or post.get("slug")
        cand = slugify_clean(base)
    else:
        name_slug = slugify_clean(title)
        city_slug = slugify_clean(meta.get("destination_name") or meta.get("city") or "")
        if city_slug and city_slug not in name_slug:
            name_slug = f"{name_slug}-{city_slug}"
        if len(name_slug) > 65:
            name_slug = name_slug[:65].rsplit("-", 1)[0].strip("-")
        cand = name_slug

    if not cand:
        cand = re.sub(r"_+", "-", str(post.get("slug") or "")).strip("-")

    final = cand
    n = 2
    while final in used_slugs:
        suffix = f"-{n}"
        final = f"{cand[:65 - len(suffix)].strip('-')}{suffix}"
        n += 1
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate raw-ID / underscored WordPress slugs to clean SEO URLs")
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--dry-run", action="store_true", help="Preview old_url -> new_url mapping (default)")
    grp.add_argument("--execute", action="store_true", help="Apply slug updates via WordPress REST API")
    args = parser.parse_args()
    execute_mode = bool(args.execute)

    wp_user, wp_pass = resolve_wp_credentials()
    tok = base64.b64encode(f"{wp_user}:{wp_pass}".encode("utf-8")).decode("utf-8")
    headers = {"Authorization": f"Basic {tok}", "Content-Type": "application/json", "User-Agent": "FunnaSlugCleanup/1.0"}
    session = requests.Session()

    total_flagged = 0
    total_updated = 0

    for cpt in CPTS:
        posts: List[dict] = []
        page = 1
        while True:
            res = session.get(
                f"{WP_BASE_URL}/wp-json/wp/v2/{cpt}?per_page=100&page={page}&status=publish&_fields=id,slug,link,title,meta",
                headers=headers,
                timeout=30,
            )
            if res.status_code != 200:
                break
            batch = res.json()
            if not isinstance(batch, list) or not batch:
                break
            posts.extend(batch)
            if page >= int(res.headers.get("X-WP-TotalPages", "1") or "1"):
                break
            page += 1

        used_slugs: Set[str] = {str(p.get("slug") or "").lower() for p in posts}
        flagged = [p for p in posts if needs_cleanup(str(p.get("slug") or ""))]
        print(f"\n[{cpt}] {len(posts)} published posts | {len(flagged)} raw/underscored slugs found", flush=True)
        total_flagged += len(flagged)

        for p in flagged:
            pid = int(p["id"])
            old_slug = str(p["slug"])
            old_url = str(p.get("link") or f"{WP_BASE_URL}/{cpt}/{old_slug}/")
            new_slug = compute_clean_slug(p, cpt, used_slugs)
            used_slugs.add(new_slug)
            url_base = "credit-cards" if cpt == "credit_cards" else cpt
            new_url = f"{WP_BASE_URL}/{url_base}/{new_slug}/"
            print(f"  #{pid}: {old_url}  ->  {new_url}", flush=True)

            if execute_mode:
                for attempt in range(3):
                    upd = session.post(
                        f"{WP_BASE_URL}/wp-json/wp/v2/{cpt}/{pid}",
                        headers=headers,
                        json={"slug": new_slug},
                        timeout=30,
                    )
                    if upd.status_code in (200, 201):
                        total_updated += 1
                        break
                    time.sleep(1.5 * (attempt + 1))
                else:
                    print(f"    ERROR updating #{pid}: {upd.status_code} {upd.text[:200]}", flush=True)

    mode_str = "EXECUTE" if execute_mode else "DRY-RUN"
    print(f"\n=== {mode_str} SUMMARY: {total_flagged} raw/underscored slugs found, {total_updated} updated ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
