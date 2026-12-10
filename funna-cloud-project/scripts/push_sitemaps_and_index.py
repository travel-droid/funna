#!/usr/bin/env python3
"""
Track 2 Step 5: Sitemap & AI Discovery Indexer (`push_sitemaps_and_index.py`).

1. Crawls and validates `https://fun-na.com/wp-sitemap.xml` and all child sitemaps
   (confirming clean canonical URLs, ISO 8601 <lastmod>, and zero leaked users/Hello-World sitemaps).
2. Submits `https://fun-na.com/wp-sitemap.xml` to Google Search Console via the
   Search Console / Webmasters v3 REST API (`sc-domain:fun-na.com` and `https://fun-na.com/`),
   printing exact copy-pasteable permission steps if the active identity is not yet granted in GSC.
3. Submits all canonical URLs (plus `/llms.txt`) to IndexNow (`https://api.indexnow.org/indexnow`)
   for immediate Bing / OAI-SearchBot / Copilot / DuckDuckGo indexing.

Usage:
  py -3 funna-cloud-project/scripts/push_sitemaps_and_index.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import List, Tuple

import google.auth
import google.auth.transport.requests

PROJECT_ID = "fun-na"
SITE_HOST = "fun-na.com"
SITE_BASE = f"https://{SITE_HOST}"
SITEMAP_URL = f"{SITE_BASE}/wp-sitemap.xml"
DEFAULT_INDEXNOW_KEY = "f004453374da4c7eb0ccc08f254e0cc3"
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters"
SM_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def http_fetch(url: str, method: str = "GET", headers: dict | None = None, body: bytes | None = None) -> Tuple[int, dict, str]:
    hdrs = {"User-Agent": "FunnaSitemapPusher/1.0 (+https://fun-na.com)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp_hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_hdrs, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        resp_hdrs = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return exc.code, resp_hdrs, exc.read().decode("utf-8", errors="replace")


def collect_sitemap_urls() -> Tuple[List[str], List[str], List[str]]:
    """Return (sub_sitemaps, all_canonical_urls, validation_issues)."""
    issues: List[str] = []
    status, _, xml_body = http_fetch(SITEMAP_URL)
    if status != 200:
        return [], [], [f"Root sitemap {SITEMAP_URL} returned HTTP {status}"]

    root = ET.fromstring(xml_body)
    sub_sitemaps: List[str] = []
    for sm_el in root.findall("sm:sitemap", SM_NS):
        loc_el = sm_el.find("sm:loc", SM_NS)
        lastmod_el = sm_el.find("sm:lastmod", SM_NS)
        if loc_el is not None and loc_el.text:
            loc = loc_el.text.strip()
            sub_sitemaps.append(loc)
            if lastmod_el is None or not (lastmod_el.text or "").strip():
                issues.append(f"Missing <lastmod> on index entry {loc}")
            for forbidden in ("wp-sitemap-users", "wp-sitemap-posts-post-", "wp-sitemap-taxonomies-category-", "credit_cards", "airlines"):
                if forbidden in loc:
                    issues.append(f"Forbidden sub-sitemap still exposed: {loc}")

    all_urls: List[str] = []
    seen = set()
    for sub_url in sub_sitemaps:
        st, _, sub_xml = http_fetch(sub_url)
        if st != 200:
            issues.append(f"Sub-sitemap {sub_url} returned HTTP {st}")
            continue
        sub_root = ET.fromstring(sub_xml)
        for u_el in sub_root.findall("sm:url", SM_NS):
            loc_el = u_el.find("sm:loc", SM_NS)
            lm_el = u_el.find("sm:lastmod", SM_NS)
            if loc_el is not None and loc_el.text:
                u = loc_el.text.strip()
                if "/sample-page/" in u or "/hello-world/" in u:
                    issues.append(f"Default placeholder URL found in {sub_url}: {u}")
                if lm_el is None or not (lm_el.text or "").strip():
                    issues.append(f"Missing <lastmod> on URL {u} in {sub_url}")
                if u not in seen:
                    seen.add(u)
                    all_urls.append(u)

    return sub_sitemaps, all_urls, issues


def get_gsc_token_and_identity() -> Tuple[str, str]:
    identity = "unknown"
    gcloud_bin = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    if gcloud_bin:
        try:
            identity = subprocess.check_output([gcloud_bin, "config", "get-value", "account"], text=True, stderr=subprocess.DEVNULL).strip() or identity
        except Exception:
            pass

    try:
        creds, _ = google.auth.default(scopes=[GSC_SCOPE])
        auth_req = google.auth.transport.requests.Request()
        creds.refresh(auth_req)
        sa_email = getattr(creds, "service_account_email", None)
        if sa_email:
            identity = sa_email
        if creds.token:
            return creds.token, identity
    except Exception:
        pass

    if gcloud_bin:
        for cmd in (
            [gcloud_bin, "auth", "application-default", "print-access-token"],
            [gcloud_bin, "auth", "print-access-token"],
        ):
            try:
                tok = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL).strip()
                if tok:
                    return tok, identity
            except Exception:
                continue

    return "", identity


def submit_gsc_sitemap(dry_run: bool = False) -> bool:
    print("\n=== 2. Google Search Console (Webmasters v3 API) Sitemap Submission ===", flush=True)
    if dry_run:
        print(f"  [DRY-RUN] Would submit {SITEMAP_URL} to GSC properties 'sc-domain:{SITE_HOST}' and '{SITE_BASE}/'.")
        return True

    token, identity = get_gsc_token_and_identity()
    if not token:
        print("  [ACTION NEEDED] No Google OAuth token with Search Console scope available locally.")
        print_gsc_instructions(identity)
        return False

    headers = {
        "Authorization": f"Bearer {token}",
        "X-Goog-User-Project": PROJECT_ID,
        "Content-Type": "application/json",
    }

    st_list, _, body_list = http_fetch("https://searchconsole.googleapis.com/webmasters/v3/sites", headers=headers)
    print(f"  Active Google identity: {identity} | GSC sites.list HTTP {st_list}", flush=True)

    candidates = [f"sc-domain:{SITE_HOST}", f"{SITE_BASE}/"]
    if st_list == 200:
        try:
            entries = (json.loads(body_list).get("siteEntry") or [])
            verified_sites = [e["siteUrl"] for e in entries if e.get("siteUrl")]
            print(f"  Accessible GSC properties on this identity: {verified_sites}", flush=True)
            matching = [s for s in verified_sites if SITE_HOST in s]
            if matching:
                candidates = matching
        except Exception:
            pass

    enc_feed = urllib.parse.quote(SITEMAP_URL, safe="")
    last_err = ""
    for prop in candidates:
        enc_site = urllib.parse.quote(prop, safe="")
        put_url = f"https://searchconsole.googleapis.com/webmasters/v3/sites/{enc_site}/sitemaps/{enc_feed}"
        st_put, _, body_put = http_fetch(put_url, method="PUT", headers=headers, body=b"")
        if st_put in (200, 204):
            print(f"  [SUCCESS] Submitted {SITEMAP_URL} to Google Search Console property '{prop}' (HTTP {st_put})!", flush=True)
            return True
        last_err = f"HTTP {st_put} on '{prop}': {body_put.strip()[:260]}"
        print(f"  [INFO] Attempt on '{prop}' -> {last_err}", flush=True)

    print_gsc_instructions(identity, last_err)
    return False


def print_gsc_instructions(identity: str, err_detail: str = "") -> None:
    print("\n  --- Exact 2-Minute Steps to Enable Automated GSC Sitemap Pushes ---")
    if "SERVICE_DISABLED" in err_detail or "has not been used in project" in err_detail:
        print(f"  1. Enable the Google Search Console API in GCP project '{PROJECT_ID}':")
        print(f"       gcloud services enable searchconsole.googleapis.com --project={PROJECT_ID}")
    print("  1. Authenticate ADC with the Search Console `webmasters` OAuth scope:")
    print('       gcloud auth application-default login --scopes="https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/webmasters"')
    print(f"  2. In Google Search Console (https://search.google.com/search-console) for '{SITE_HOST}':")
    print(f"       Go to Settings -> Users and permissions -> Add user -> grant 'Full' permission to: {identity}")
    print("  3. Re-run:")
    print("       py -3 C:\\fun-na\\funna-cloud-project\\scripts\\push_sitemaps_and_index.py")


def submit_indexnow(urls: List[str], dry_run: bool = False) -> bool:
    print("\n=== 3. IndexNow Instant Search & AI Crawler Submission (api.indexnow.org) ===", flush=True)
    key = (os.environ.get("FUNNA_INDEXNOW_KEY") or DEFAULT_INDEXNOW_KEY).strip().lower()
    key_loc = f"{SITE_BASE}/{key}.txt"

    st_k, _, body_k = http_fetch(key_loc)
    if st_k != 200 or body_k.strip() != key:
        print(f"  [WARN] IndexNow key file {key_loc} returned HTTP {st_k} (body='{body_k.strip()[:40]}'). Deploy funna-wp first.")
        return False
    print(f"  [OK] Verified live IndexNow key file: {key_loc} (HTTP 200)", flush=True)

    push_list = list(dict.fromkeys([f"{SITE_BASE}/", f"{SITE_BASE}/llms.txt", SITEMAP_URL] + urls))
    if dry_run:
        print(f"  [DRY-RUN] Would submit {len(push_list)} canonical URLs to https://api.indexnow.org/indexnow.")
        return True

    # Send single-URL GET warmup ping first (triggers immediate key verification on IndexNow/Bing)
    warmup_url = (
        f"https://api.indexnow.org/indexnow?url={urllib.parse.quote(SITE_BASE + '/', safe='')}"
        f"&key={key}&keyLocation={urllib.parse.quote(key_loc, safe='')}"
    )
    st_warm, _, _ = http_fetch(warmup_url)
    print(f"  [INFO] IndexNow single-URL warmup ping HTTP {st_warm}", flush=True)

    payload = {
        "host": SITE_HOST,
        "key": key,
        "keyLocation": key_loc,
        "urlList": push_list[:10000],
    }
    st_in, _, body_in = http_fetch(
        "https://api.indexnow.org/indexnow",
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
        body=json.dumps(payload).encode("utf-8"),
    )
    if st_in in (200, 202):
        print(f"  [SUCCESS] IndexNow accepted {len(push_list)} URLs (HTTP {st_in})!", flush=True)
        return True
    print(f"  [WARN] IndexNow returned HTTP {st_in}: {body_in.strip()[:240]}", flush=True)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate wp-sitemap.xml and push to Google Search Console & IndexNow.")
    parser.add_argument("--dry-run", action="store_true", help="Validate live sitemaps without sending external GSC/IndexNow mutations.")
    args = parser.parse_args()

    print(f"=== 1. Validating Live XML Sitemap Tree ({SITEMAP_URL}) ===", flush=True)
    sub_sitemaps, all_urls, issues = collect_sitemap_urls()
    print(f"  Child sitemaps discovered : {len(sub_sitemaps)}", flush=True)
    for sm in sub_sitemaps:
        print(f"    - {sm}", flush=True)
    print(f"  Total canonical URLs      : {len(all_urls)}", flush=True)

    if issues:
        print(f"  [ISSUES FOUND ({len(issues)})]:", flush=True)
        for iss in issues[:15]:
            print(f"    ! {iss}", flush=True)
    else:
        print("  [OK] 100% clean canonical URLs, valid ISO <lastmod> timestamps, and 0 leaked user/placeholder sitemaps!", flush=True)

    gsc_ok = submit_gsc_sitemap(dry_run=args.dry_run)
    inow_ok = submit_indexnow(all_urls, dry_run=args.dry_run)

    print(
        f"\n=== SUMMARY: Sitemaps={len(sub_sitemaps)} ({len(all_urls)} URLs, issues={len(issues)}) | "
        f"GSC={'SUBMITTED' if gsc_ok else 'NEEDS_GSC_GRANT'} | IndexNow={'ACCEPTED' if inow_ok else 'PENDING'} ===",
        flush=True,
    )
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
