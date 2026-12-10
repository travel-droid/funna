"""Automated Gemini Vision hero image auditor and targeted refresher for fun-na.com.

Modes:
  1. Visual Audit (--audit-only):
       Inspects all hero_image_url values across destinations, accommodations,
       dining, and activities using Gemini Vision + duplicate URL detection.
       Outputs:
         - funna-cloud-project/scripts/image_audit_report.json
         - funna-cloud-project/scripts/image_audit_report.html
         - Terminal summary table of all non-MATCH / duplicate rows

  2. Targeted Refresh (--fix [--limit N]):
       Refreshes ONLY rows flagged in image_audit_report.json:
         - Priority 1 (accommodations, activities, destinations):
             Wikimedia Commons landscape search (width >= 1200, CC0 / PD / CC BY / CC BY-SA)
             verified by Gemini Vision (up to 3 candidates per call).
         - Priority 2 / Fallback (and Primary for dining):
             Unsplash API landscape search using brand-safe suggested_unsplash_vibe_query,
             verified by Gemini Vision + download_location ping, respecting 50 req/hr limit.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Set, Tuple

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
TABLES = ("destinations", "accommodations", "dining", "activities")

SCRIPT_DIR = Path(__file__).resolve().parent
REPORT_JSON_PATH = SCRIPT_DIR / "image_audit_report.json"
REPORT_HTML_PATH = SCRIPT_DIR / "image_audit_report.html"

WIKIMEDIA_UA = "FunnaTravelImageAuditor/1.0 (https://fun-na.com; travel@fun-na.com)"
DEFAULT_UA = "FunnaTravelImageAuditor/1.0"

BAD_WIKIMEDIA_TOKENS = (
    "logo", "map", "diagram", "plan", "coat_of_arms", "flag", "icon",
    "signature", "plaque", "signage", "menu", "stamp", "locator",
    "toilet", "bathroom", "restroom", "construction", "bus_stop", "ticket",
)
ALLOWED_LICENSE_PATTERNS = (
    "cc0", "public domain", "pd-", "cc-by", "cc by", "cc-by-sa", "cc by-sa",
)


# ---------------------------------------------------------------------------
# Pydantic Schemas for Gemini Vision
# ---------------------------------------------------------------------------

class AuditResult(BaseModel):
    item_index: int = Field(description="Exact 0-based item_index matching the input Item #index")
    verdict: Literal["MATCH", "WRONG_HOTEL_OR_VENUE", "WRONG_PLACE", "OFF_TOPIC_OR_LOW_QUALITY"] = Field(
        description="MATCH if photo accurately fits the entity without competing brand signage or wrong-city landmarks; otherwise specific mismatch code"
    )
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    detected_subject: str = Field(description="Concise description of what is visibly in the photo (max 15 words)")
    reason: str = Field(description="1-sentence explanation of why the photo matches or fails")
    suggested_wikimedia_query: str = Field(
        description="Exact property, landmark, or destination name to search on Wikimedia Commons, e.g. 'Park Hyatt Paris-Vendôme' or 'St Paul\\'s Cathedral London'"
    )
    suggested_unsplash_vibe_query: str = Field(
        description="Safe, brand-free landscape search query for Unsplash that avoids competing hotel names or wrong landmarks, e.g. 'Paris luxury boutique hotel suite interior' or 'Tokyo sushi omakase counter'"
    )


class BatchAuditResponse(BaseModel):
    items: List[AuditResult] = Field(description="One AuditResult entry for every input Item #index in the batch")


class CandidateSelection(BaseModel):
    selected_index: int = Field(
        description="0-based index of the best candidate image that meets all accuracy and editorial quality rules, or -1 if ALL candidates should be rejected"
    )
    reason: str = Field(description="1-sentence explanation of why this candidate was chosen or why all were rejected")


# ---------------------------------------------------------------------------
# Environment, Auth & Gemini Model Helpers
# ---------------------------------------------------------------------------

def get_env_or_winreg(var_name: str) -> str:
    val = os.environ.get(var_name, "").strip()
    if not val and sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                val = str(winreg.QueryValueEx(reg, var_name)[0]).strip()
        except OSError:
            val = ""
    return val


def get_bigquery_client() -> bigquery.Client:
    try:
        creds, _ = google.auth.default()
        return bigquery.Client(project=PROJECT_ID, credentials=creds)
    except DefaultCredentialsError:
        gcloud_bin = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        if not gcloud_bin:
            raise
        token = subprocess.check_output([gcloud_bin, "auth", "print-access-token"], text=True).strip()
        return bigquery.Client(project=PROJECT_ID, credentials=Credentials(token=token))


def list_flash_candidates(client: genai.Client) -> List[str]:
    excluded = ("tts", "image", "audio", "embedding", "vision", "live", "robotics", "computer-use", "aqa", "banana")
    flash_candidates = []
    overflow_candidates = []
    for m in client.models.list():
        raw_name = getattr(m, "name", "") or ""
        model_id = raw_name.replace("models/", "")
        lower = model_id.lower()
        if not lower.startswith("gemini-"):
            continue
        if any(bad in lower for bad in excluded):
            continue
        actions = getattr(m, "supported_actions", None)
        if actions and "generateContent" not in actions:
            continue

        ver_match = re.match(r"gemini-(\d+)(?:\.(\d+))?", lower)
        major = int(ver_match.group(1)) if ver_match else 3
        minor = int(ver_match.group(2) or 0) if ver_match else 0
        if major < 2:
            continue

        if "flash" in lower or "fast" in lower:
            is_full_flash = 0 if "lite" in lower else 1
            is_clean_alias = 1 if not re.search(r"-\d{2}-\d{2}|-00\d$|preview", lower) else 0
            flash_candidates.append(((is_full_flash, major, minor, is_clean_alias), model_id))
        else:
            overflow_candidates.append(((major, minor), model_id))

    flash_candidates.sort(reverse=True)
    overflow_candidates.sort(reverse=True)
    ordered: List[str] = []
    for _, mid in flash_candidates:
        if mid not in ordered:
            ordered.append(mid)
    for _, mid in overflow_candidates:
        if mid not in ordered:
            ordered.append(mid)
    if not ordered:
        return ["gemini-2.5-flash"]
    print(f"Discovered multimodal Gemini models (Flash priority): {ordered[:8]} -> primary '{ordered[0]}'", flush=True)
    return ordered


class ModelPool:
    """Thread-safe model caller that drops daily-exhausted models and promotes responsive ones."""

    def __init__(self, client: genai.Client, candidates: List[str], force_model: bool = False):
        self.client = client
        self.candidates = list(candidates)
        self.force_model = force_model
        self.lock = threading.Lock()

    def generate_structured(self, contents: List[Any], schema: Any, temperature: float = 0.1) -> Tuple[Any, str]:
        with self.lock:
            order = list(self.candidates)

        import time

        last_err: Optional[Exception] = None
        for attempt in range(3):
            for model_id in order:
                try:
                    resp = self.client.models.generate_content(
                        model=model_id,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=schema,
                            temperature=temperature,
                        ),
                    )
                    parsed = resp.parsed
                    if parsed is None:
                        parsed = schema.model_validate_json(resp.text)
                    if not self.force_model:
                        with self.lock:
                            if self.candidates and self.candidates[0] != model_id and model_id in self.candidates:
                                self.candidates = [model_id] + [m for m in self.candidates if m != model_id]
                    return parsed, model_id
                except Exception as err:
                    last_err = err
                    err_str = str(err)
                    code = getattr(err, "code", None)
                    if "PerDay" in err_str and len(order) > 1:
                        with self.lock:
                            self.candidates = [m for m in self.candidates if m != model_id]
                        order = [m for m in order if m != model_id]
                        print(f"  [Quota] '{model_id}' daily free-tier limit reached; switching to next model...", flush=True)
                        continue
                    is_transient = isinstance(err, genai_errors.APIError) and code in (404, 408, 429, 500, 503, 504)
                    is_timeout = "timeout" in err_str.lower() or "timed out" in err_str.lower()
                    if not (is_transient or is_timeout):
                        raise
            if attempt < 2:
                time.sleep(2.5 * (attempt + 1))
        if last_err is not None:
            raise last_err
        raise RuntimeError("No Gemini model candidates available.")


# ---------------------------------------------------------------------------
# URL & Image Download Helpers
# ---------------------------------------------------------------------------

def normalize_image_key(url: str) -> str:
    if not url:
        return ""
    u = urllib.parse.unquote(url.strip())
    parsed = urllib.parse.urlparse(u)
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/")
    if "wikimedia.org" in host:
        fname = path.split("/")[-1]
        fname = re.sub(r"^\d+px-", "", fname)
        return f"wiki:{fname.lower()}"
    if "unsplash.com" in host:
        return f"unsplash:{path.lstrip('/').lower()}"
    return f"{host}{path.lower()}"


def merge_url_params(base_url: str, params: Dict[str, str]) -> str:
    parsed = urllib.parse.urlparse(base_url)
    query = dict(urllib.parse.parse_qsl(parsed.query))
    query.update(params)
    return urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(query)))


def to_audit_thumb_url(url: str) -> str:
    if not url:
        return ""
    if "images.unsplash.com" in url:
        return merge_url_params(url, {"auto": "format", "fit": "crop", "w": "640", "q": "70"})
    if "upload.wikimedia.org" in url and "/1600px-" in url:
        return url.replace("/1600px-", "/640px-")
    return url


def download_image_bytes(url: str, timeout: int = 20) -> Optional[Tuple[bytes, str]]:
    if not url:
        return None
    ua = WIKIMEDIA_UA if "wikimedia.org" in url else DEFAULT_UA
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip().lower()
            if not ctype.startswith("image/"):
                ctype = "image/jpeg"
            data = resp.read()
            if len(data) < 512:
                return None
            return data, ctype
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Step A: BigQuery Fetch & Gemini Vision Visual Audit
# ---------------------------------------------------------------------------

def fetch_all_catalog_images(bq: bigquery.Client) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    queries = {
        "destinations": f"""
            SELECT bq_sync_id, post_title, location_slug, hero_image_url, photo_credit_name, photo_credit_url,
                   weather_vibe AS extra_hint
            FROM `{PROJECT_ID}.{DATASET_ID}.destinations`
            ORDER BY bq_sync_id
        """,
        "accommodations": f"""
            SELECT bq_sync_id, post_title, location_slug, hero_image_url, photo_credit_name, photo_credit_url,
                   CONCAT(IFNULL(city, ''), ' | ', IFNULL(loyalty_program_slug, ''), ' | ', IFNULL(neighborhood_vibe, '')) AS extra_hint
            FROM `{PROJECT_ID}.{DATASET_ID}.accommodations`
            ORDER BY bq_sync_id
        """,
        "dining": f"""
            SELECT bq_sync_id, post_title, location_slug, hero_image_url, photo_credit_name, photo_credit_url,
                   CONCAT(ARRAY_TO_STRING(cuisine_type, ', '), ' | ', IFNULL(vibe, '')) AS extra_hint
            FROM `{PROJECT_ID}.{DATASET_ID}.dining`
            ORDER BY bq_sync_id
        """,
        "activities": f"""
            SELECT bq_sync_id, post_title, location_slug, hero_image_url, photo_credit_name, photo_credit_url,
                   ARRAY_TO_STRING(activity_type, ', ') AS extra_hint
            FROM `{PROJECT_ID}.{DATASET_ID}.activities`
            ORDER BY bq_sync_id
        """,
    }
    for table, sql in queries.items():
        for r in bq.query(sql).result():
            item = dict(r)
            item["table"] = table
            rows.append(item)
    return rows


def audit_batch_rows(
    pool: ModelPool,
    batch: List[Tuple[Dict[str, Any], Optional[Tuple[bytes, str]]]],
) -> List[Dict[str, Any]]:
    contents: List[Any] = []
    valid_indices: List[int] = []
    fallback_results: Dict[int, Dict[str, Any]] = {}

    for local_i, (row, thumb) in enumerate(batch):
        title = row.get("post_title") or row["bq_sync_id"]
        loc = row.get("location_slug") or ""
        hint = row.get("extra_hint") or ""
        core_name = re.split(r"[:–\-]", title)[0].strip()

        if thumb is None:
            fallback_results[local_i] = {
                **row,
                "verdict": "OFF_TOPIC_OR_LOW_QUALITY",
                "confidence": 1.0,
                "detected_subject": "Unreachable or missing image URL",
                "reason": "Thumbnail could not be downloaded or hero_image_url is empty.",
                "suggested_wikimedia_query": f"{core_name} {loc.replace('-', ' ')}".strip(),
                "suggested_unsplash_vibe_query": f"{loc.replace('-', ' ')} luxury travel landscape".strip(),
            }
            continue

        valid_indices.append(local_i)
        contents.append(
            f"=== Item #{local_i} | table={row['table']} | id={row['bq_sync_id']} | "
            f"title={json.dumps(title)} | location_slug={json.dumps(loc)} | hint={json.dumps(hint)} ==="
        )
        contents.append(types.Part.from_bytes(data=thumb[0], mime_type=thumb[1]))

    if not valid_indices:
        return [fallback_results[i] for i in range(len(batch))]

    prompt = """You are a strict visual photo editor auditing hero images for fun-na.com, a luxury travel & points platform.

Evaluate EVERY Item #index above against these category rules:
- `destinations`: Must authentically represent the destination's geography, skyline, coastline, or culture. Flag `WRONG_PLACE` if it shows landmarks/terrain of a DIFFERENT city/country/climate. Flag `OFF_TOPIC_OR_LOW_QUALITY` if close-up object, portrait, or low quality.
- `accommodations`: Flag `WRONG_HOTEL_OR_VENUE` if it displays another hotel's name/signage/logo OR an unmistakable iconic exterior of a DIFFERENT competing hotel/landmark (e.g., Burj Al Arab on a Hilton page, Eiffel Tower close-up instead of a hotel, Marina Bay Sands presented as another hotel). Flag `WRONG_PLACE` if the setting/climate clashes with `location_slug` (e.g., beach resort for London/Paris/Kyoto, urban high-rise for Bora Bora/Maldives/Big Sur, snow for Miami/Orlando). Flag `OFF_TOPIC_OR_LOW_QUALITY` if it is not hotel/resort architecture, pool, suite, lobby, or resort grounds (e.g., random street crowd, traffic, person close-up, pure city skyline with no hotel). Return `MATCH` if it depicts either the actual hotel OR an authentic, brand-clean luxury hotel/resort scene matching the exact destination climate & style.
- `dining`: Flag `WRONG_HOTEL_OR_VENUE` if it shows another restaurant's signage/storefront OR food contradicting the venue's cuisine (e.g., sushi for a steakhouse, burger for Kyoto sushi). Flag `WRONG_PLACE` if scenery clashes with `location_slug`. Flag `OFF_TOPIC_OR_LOW_QUALITY` if not appetizing food, cocktails, or inviting restaurant ambiance. Return `MATCH` otherwise.
- `activities`: CRITICAL — if the title names a specific landmark, museum, garden, wildlife encounter, or activity (e.g., St. Paul's Cathedral, British Library, National Theatre, Wellington Arch, Louvre, Night Safari, River Wonders, Botanic Gardens, Ski Dubai indoor snow, Whale Watching, Shark Snorkel, Molokini Snorkel, Cenote, Redwood Hike, Na Pali Coast, SeaWorld, Leu Gardens, Vizcaya, Temple Tour), the photo MUST actually depict that specific landmark or activity—NOT a generic skyline or a DIFFERENT monument in the same city (e.g., Tower Bridge on a British Library page is `WRONG_HOTEL_OR_VENUE`).

For EVERY Item #index, return an `AuditResult` with:
- `item_index` matching `#index`
- `verdict`, `confidence`, `detected_subject`, `reason`
- `suggested_wikimedia_query`: exact real-world hotel, landmark, or place name for Wikimedia Commons search
- `suggested_unsplash_vibe_query`: clean 4-7 word landscape query with ZERO hotel brand names that captures the exact visual subject & setting
"""
    contents.append(prompt)
    parsed, used_model = pool.generate_structured(contents, BatchAuditResponse, temperature=0.05)
    by_idx = {it.item_index: it.model_dump() for it in parsed.items}

    out: List[Dict[str, Any]] = []
    for local_i, (row, _) in enumerate(batch):
        if local_i in fallback_results:
            out.append(fallback_results[local_i])
        elif local_i in by_idx:
            d = by_idx[local_i]
            d.pop("item_index", None)
            out.append({**row, **d})
        else:
            core_name = re.split(r"[:–\-]", row.get("post_title") or "")[0].strip()
            loc = (row.get("location_slug") or "").replace("-", " ")
            out.append({
                **row,
                "verdict": "MATCH",
                "confidence": 0.5,
                "detected_subject": "Unparsed batch item",
                "reason": "Fallback match",
                "suggested_wikimedia_query": f"{core_name} {loc}".strip(),
                "suggested_unsplash_vibe_query": f"{loc} travel landscape".strip(),
            })
    print(f"  Audited batch of {len(batch)} images via '{used_model}'.", flush=True)
    return out


def run_visual_audit(
    bq: bigquery.Client,
    pool: ModelPool,
    only_slugs: Optional[Set[str]] = None,
) -> List[Dict[str, Any]]:
    all_rows = fetch_all_catalog_images(bq)
    global_key_owner: Dict[str, str] = {}
    if only_slugs:
        for r in all_rows:
            if (r.get("location_slug") or "").strip().lower() not in only_slugs:
                k = normalize_image_key(r.get("hero_image_url") or "")
                if k and k not in global_key_owner:
                    global_key_owner[k] = r["bq_sync_id"]
        rows = [r for r in all_rows if (r.get("location_slug") or "").strip().lower() in only_slugs]
        print(
            f"Fetched {len(all_rows)} catalog rows; filtering visual audit to {len(rows)} rows in slugs={sorted(only_slugs)} "
            f"(checking duplicates against {len(global_key_owner)} existing global image URLs)...",
            flush=True,
        )
    else:
        rows = all_rows
        print(f"Fetched {len(rows)} rows across {TABLES}. Downloading 640px thumbnails...", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        thumbs = list(ex.map(lambda r: download_image_bytes(to_audit_thumb_url(r.get("hero_image_url") or "")), rows))

    print(f"Downloaded {sum(1 for t in thumbs if t is not None)}/{len(rows)} thumbnails. Running batched Gemini Vision audit...", flush=True)

    paired = list(zip(rows, thumbs))
    batch_size = 15
    final_rows: List[Dict[str, Any]] = []
    for start in range(0, len(paired), batch_size):
        chunk = paired[start : start + batch_size]
        final_rows.extend(audit_batch_rows(pool, chunk))

    # Check duplicate hero_image_url base paths across audited rows AND existing global catalog
    key_counts: Dict[str, List[int]] = {}
    for idx, r in enumerate(final_rows):
        k = normalize_image_key(r.get("hero_image_url") or "")
        if k:
            key_counts.setdefault(k, []).append(idx)

    for k, indices in key_counts.items():
        if k in global_key_owner:
            owner_sid = global_key_owner[k]
            for dup_idx in indices:
                final_rows[dup_idx]["is_duplicate"] = True
                if final_rows[dup_idx]["verdict"] == "MATCH":
                    final_rows[dup_idx]["reason"] = (
                        f"Duplicate hero_image_url already used by existing catalog row {owner_sid}; needs unique image."
                    )
            continue
        if len(indices) <= 1:
            for i in indices:
                final_rows[i]["is_duplicate"] = False
            continue
        # Sort so a MATCH row keeps the photo and subsequent rows get flagged as duplicates to refresh
        sorted_indices = sorted(indices, key=lambda idx: (0 if final_rows[idx]["verdict"] == "MATCH" else 1, idx))
        final_rows[sorted_indices[0]]["is_duplicate"] = False
        for dup_idx in sorted_indices[1:]:
            final_rows[dup_idx]["is_duplicate"] = True
            if final_rows[dup_idx]["verdict"] == "MATCH":
                final_rows[dup_idx]["reason"] = (
                    f"Duplicate hero_image_url shared with {final_rows[sorted_indices[0]]['bq_sync_id']}; needs unique image."
                )

    for r in final_rows:
        r.setdefault("is_duplicate", False)
        r["needs_refresh"] = (r["verdict"] != "MATCH") or bool(r["is_duplicate"])
        r["already_refreshed"] = False

    REPORT_JSON_PATH.write_text(json.dumps(final_rows, indent=2, ensure_ascii=False), encoding="utf-8")
    write_html_report(final_rows)
    return final_rows


def write_html_report(rows: List[Dict[str, Any]]) -> None:
    flagged = [r for r in rows if r.get("needs_refresh")]
    matched = [r for r in rows if not r.get("needs_refresh")]

    def render_card(r: Dict[str, Any]) -> str:
        thumb = html_lib.escape(to_audit_thumb_url(r.get("hero_image_url") or ""))
        verdict = html_lib.escape(str(r.get("verdict") or ""))
        is_dup = bool(r.get("is_duplicate"))
        badge_color = "#166534;background:#dcfce7" if verdict == "MATCH" and not is_dup else "#991b1b;background:#fee2e2"
        dup_html = '<span style="background:#fef3c7;color:#92400e;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;margin-left:6px;">DUPLICATE</span>' if is_dup else ""
        refreshed_html = '<span style="background:#dbeafe;color:#1e40af;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;margin-left:6px;">REFRESHED</span>' if r.get("already_refreshed") else ""
        return f"""
        <div style="display:flex;gap:16px;background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:14px;align-items:flex-start;">
          <img src="{thumb}" alt="" style="width:240px;height:150px;object-fit:cover;border-radius:10px;flex-shrink:0;background:#0b3252;">
          <div style="flex:1;min-width:0;">
            <div style="margin-bottom:6px;">
              <span style="font-size:11px;font-weight:800;text-transform:uppercase;color:#6bb1a6;letter-spacing:0.08em;">{html_lib.escape(r['table'])} &bull; {html_lib.escape(r['bq_sync_id'])}</span>
              <span style="padding:2px 8px;border-radius:999px;font-size:11px;font-weight:800;color:{badge_color};margin-left:8px;">{verdict} ({r.get('confidence', 0):.2f})</span>
              {dup_html}{refreshed_html}
            </div>
            <h3 style="margin:0 0 4px;font-size:16px;color:#0b3252;">{html_lib.escape(r.get('post_title') or '')} <small style="color:#6b7280;font-weight:500;">({html_lib.escape(r.get('location_slug') or '')})</small></h3>
            <p style="margin:4px 0;font-size:13px;color:#111827;"><strong>Detected:</strong> {html_lib.escape(r.get('detected_subject') or '')}</p>
            <p style="margin:4px 0;font-size:13px;color:#4b5563;"><strong>Reason:</strong> {html_lib.escape(r.get('reason') or '')}</p>
            <p style="margin:6px 0 0;font-size:11px;color:#6b7280;">Wikimedia query: <code>{html_lib.escape(r.get('suggested_wikimedia_query') or '')}</code> | Unsplash query: <code>{html_lib.escape(r.get('suggested_unsplash_vibe_query') or '')}</code></p>
          </div>
        </div>
        """

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Fun-na Hero Image Audit Report</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #f9f8f4; color: #0b3252; margin: 0; padding: 28px; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    .grid {{ display: flex; flex-direction: column; gap: 12px; margin-bottom: 32px; }}
    code {{ background: #f3f4f6; padding: 1px 5px; border-radius: 4px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1 style="margin:0 0 6px;">Fun-na Visual Hero Image Audit</h1>
    <p style="margin:0 0 24px;color:#4b5563;">Total audited: <strong>{len(rows)}</strong> &bull; Flagged for refresh: <strong style="color:#d82823;">{len(flagged)}</strong> &bull; Verified MATCH: <strong style="color:#166534;">{len(matched)}</strong></p>
    <h2>Flagged Rows ({len(flagged)})</h2>
    <div class="grid">{''.join(render_card(r) for r in flagged) or '<p>Zero flagged images!</p>'}</div>
    <h2>Verified Matches ({len(matched)})</h2>
    <div class="grid">{''.join(render_card(r) for r in matched)}</div>
  </div>
</body>
</html>"""
    REPORT_HTML_PATH.write_text(html_doc, encoding="utf-8")


def print_audit_summary(rows: List[Dict[str, Any]]) -> None:
    flagged = [r for r in rows if r.get("needs_refresh")]
    print(f"\n=== IMAGE AUDIT SUMMARY: {len(flagged)} flagged / {len(rows)} total ===", flush=True)
    if not flagged:
        print("All hero images passed visual audit with zero duplicates!", flush=True)
        return
    print(f"{'Table':<15} {'bq_sync_id':<38} {'Verdict':<25} {'Dup':<5} {'Detected Subject / Reason'}", flush=True)
    print("-" * 135, flush=True)
    for r in flagged:
        dup_tag = "YES" if r.get("is_duplicate") else "no"
        note = f"[{r.get('detected_subject', '')}] {r.get('reason', '')}"
        print(f"{r['table']:<15} {r['bq_sync_id'][:37]:<38} {r['verdict']:<25} {dup_tag:<5} {note[:85]}", flush=True)


# ---------------------------------------------------------------------------
# Step B: Targeted Refresh (Wikimedia Commons + Vision-Verified Unsplash)
# ---------------------------------------------------------------------------

def clean_html_text(raw: str) -> str:
    # Remove hidden display:none spans MediaWiki embeds in Artist metadata before stripping tags
    cleaned = re.sub(r'<[^>]+display\s*:\s*none[^>]*>.*?</[a-z0-9]+>', ' ', raw or '', flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", cleaned)
    txt = html_lib.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    # Collapse exact duplicated halves like "CMASSIE CMASSIE" or "Unknown author Unknown author"
    words = txt.split(" ")
    if len(words) >= 2 and len(words) % 2 == 0:
        half = len(words) // 2
        if words[:half] == words[half:]:
            txt = " ".join(words[:half])
    if len(txt) >= 6 and len(txt) % 2 == 0 and txt[: len(txt) // 2] == txt[len(txt) // 2 :]:
        txt = txt[: len(txt) // 2]
    return txt


def sanitize_photo_attribution(
    raw_credit: str,
    credit_url: str = "",
    hero_url: str = "",
    license_hint: str = "",
) -> str:
    """Shared sanitizer formatting Wikimedia credits as '{Author} ({License}) via Wikimedia Commons'
    and Unsplash credits as '{Clean Author}' (rendered as 'Photo by {Author} on Unsplash' in PHP).
    Strips 'Original uploader was X at en.wikipedia', 'User:', HTML tags, GPS/EXIF strings,
    timestamps, 'Own work', and duplicate '(Wikimedia Commons)' suffixes.
    """
    txt = clean_html_text(raw_credit or "")
    if not txt and not license_hint:
        return ""

    is_wiki = (
        "wikimedia.org" in (credit_url or "").lower()
        or "wikimedia.org" in (hero_url or "").lower()
        or "wikimedia" in txt.lower()
        or "wikipedia" in txt.lower()
        or "wikivoyage" in txt.lower()
    )

    lic = clean_html_text(license_hint or "")
    lic_match = re.search(
        r"\(((?:CC\s*BY(?:-SA)?(?:\s*[0-9.]+)?(?:\s+[a-z]{2,3})?|CC0(?:\s*1\.0)?|Public\s+domain|PD-[A-Za-z0-9-]+|CC))\)",
        txt,
        flags=re.I,
    )
    if lic_match:
        if not lic:
            lic = re.sub(r"\s+", " ", lic_match.group(1)).strip()
        txt = txt.replace(lic_match.group(0), " ")
    if lic and (lic.lower() == "public domain" or lic.lower().startswith("pd-")):
        lic = "Public Domain"

    txt = re.sub(r"^(?:Photo|Photograph)\s+by\s+", "", txt, flags=re.I)
    txt = re.sub(r"^No\s+machine-readable\s+author\s+provided\.?\s*", "", txt, flags=re.I)
    txt = re.sub(r"~?\s*commonswiki\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\s*assumed\s*\(based\s+on\s+copyright\s+claims\)\.?\s*", "", txt, flags=re.I)
    m_up = re.search(r"Original\s+uploader\s+was\s+(.+?)\s+at\s+[a-z0-9._-]+", txt, flags=re.I)
    if m_up:
        txt = m_up.group(1)

    txt = re.sub(r"^\(?WT-[a-z-]+\)\s*", "", txt, flags=re.I)
    txt = re.sub(r"\s+at\s+(?:[a-z]{2,3}\s+|[a-z]{2,3}\.)?(?:wikipedia|wikivoyage|wikimedia)(?:\.org)?\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\s+at\s+English\s+(?:Wikipedia|Wikivoyage)\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\b(?:Camera|Object)\s+location.*$", "", txt, flags=re.I)
    txt = re.sub(r"\bTransferred\s+from\b.*$", "", txt, flags=re.I)
    txt = re.sub(r"\(\s*user:[^)]+\)", "", txt, flags=re.I)
    txt = re.sub(r",?\s*\bUser:\s*[A-Za-z0-9._-]+", "", txt, flags=re.I)
    txt = re.sub(r"\(\s*(?:talk|contribs|unsigned|Flickr|Own\s+work)\s*\)", "", txt, flags=re.I)
    txt = re.sub(r"\b(?:Own\s+work(?:\s+by)?|Self-photographed)\b", "", txt, flags=re.I)
    txt = re.sub(r"\b\d{4}-\d{2}-\d{2}(?:\s+\d{2}:\d{2}(?::\d{2})?)?\b", "", txt)
    txt = re.sub(r"\b\d{1,2}:\d{2}(?:,\s*\d{1,2}\s+[A-Za-z]+\s+\d{4})?\b", "", txt)
    txt = re.sub(r"(?:\s*(?:/|\||-|–|—)?\s*(?:via\s+)?\(?\s*Wikimedia\s+Commons\s*\)?)+", "", txt, flags=re.I)
    txt = re.sub(r"\s+on\s+Unsplash\s*$", "", txt, flags=re.I)
    txt = re.sub(r"^User:\s*", "", txt.strip(), flags=re.I)
    txt = re.sub(r"^User\s+(?=[A-Z0-9_])", "", txt.strip())
    txt = re.sub(r"\s+from\s+[A-Z][A-Za-z .,-]{3,35}$", "", txt.strip())
    if "(" in txt and ")" not in txt:
        txt = re.sub(r"\s*\([^)]*$", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip(" \t\n\r,;:/|-–—()")

    if is_wiki:
        if not txt or txt.lower() in ("wikimedia", "commons", "wikimedia commons", "unknown", "unknown author"):
            txt = "Wikimedia Contributor"
        if len(txt) > 42:
            txt = txt[:40].rstrip() + "…"
        clean_lic = lic or "CC BY-SA"
        return f"{txt} ({clean_lic}) via Wikimedia Commons"

    return txt or "Unsplash Photographer"


_WM_SEARCH_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def search_wikimedia_candidates(query: str, used_keys: Set[str], max_candidates: int = 5) -> List[Dict[str, Any]]:
    q_norm = query.strip()
    if not q_norm:
        return []
    if q_norm not in _WM_SEARCH_CACHE:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": f"filetype:bitmap {q_norm}",
            "gsrlimit": "40",
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime",
            "iiurlwidth": "1600",
        }
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": WIKIMEDIA_UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            data = {}

        pages = (data.get("query") or {}).get("pages") or {}
        ordered_pages = sorted(pages.values(), key=lambda p: p.get("index", 999))
        pool_list: List[Dict[str, Any]] = []

        for page in ordered_pages:
            title = str(page.get("title") or "")
            title_low = title.lower()
            if any(bad in title_low for bad in BAD_WIKIMEDIA_TOKENS):
                continue
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            ii = infos[0]
            mime = str(ii.get("mime") or "").lower()
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            width = int(ii.get("width") or 0)
            height = int(ii.get("height") or 0)
            if width < 1200 or height <= 0 or width < height * 1.15:
                continue

            ext = ii.get("extmetadata") or {}
            lic_short = clean_html_text((ext.get("LicenseShortName") or {}).get("value") or "")
            usage_terms = clean_html_text((ext.get("UsageTerms") or {}).get("value") or "")
            lic_check = f"{lic_short} {usage_terms}".lower()
            if "nc" in lic_check or "nd" in lic_check or "non-commercial" in lic_check:
                continue
            if not any(pat in lic_check for pat in ALLOWED_LICENSE_PATTERNS):
                continue

            full_url = str(ii.get("thumburl") if width > 2200 and ii.get("thumburl") else ii.get("url") or "")
            if not full_url:
                continue

            thumb_640 = full_url.replace("/1600px-", "/640px-") if "/1600px-" in full_url else full_url
            raw_artist = clean_html_text((ext.get("Artist") or {}).get("value") or "")
            desc_snip = clean_html_text((ext.get("ImageDescription") or {}).get("value") or "")[:180]
            desc_url = str(ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}")
            clean_credit = sanitize_photo_attribution(
                raw_artist,
                credit_url=desc_url,
                hero_url=full_url,
                license_hint=lic_short or "CC BY-SA",
            )

            pool_list.append({
                "title": title,
                "hero_url": full_url,
                "thumb_url": thumb_640,
                "credit_name": clean_credit,
                "credit_url": desc_url,
                "description": desc_snip,
            })
        _WM_SEARCH_CACHE[q_norm] = pool_list

    candidates: List[Dict[str, Any]] = []
    for item in _WM_SEARCH_CACHE[q_norm]:
        if normalize_image_key(item["hero_url"]) in used_keys:
            continue
        candidates.append(item)
        if len(candidates) >= max_candidates:
            break

    return candidates


def verify_candidates_with_vision(
    pool: ModelPool,
    row: Dict[str, Any],
    candidates: List[Dict[str, Any]],
    source_label: str,
    require_exact_venue: bool,
) -> Optional[Dict[str, Any]]:
    if not candidates:
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        dls = list(ex.map(lambda c: download_image_bytes(c["thumb_url"]), candidates))

    downloaded: List[Tuple[Dict[str, Any], bytes, str]] = [
        (c, dl[0], dl[1]) for c, dl in zip(candidates, dls) if dl is not None
    ]
    if not downloaded:
        return None

    contents: List[Any] = []
    meta_lines = []
    for idx, (cand, img_bytes, mime) in enumerate(downloaded):
        contents.append(f"Candidate #{idx}:")
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime))
        if require_exact_venue:
            meta_lines.append(f"Candidate #{idx}: file/desc = {cand.get('title', '')} | {cand.get('description', '')}")

    meta_block = f"\nCandidate Metadata:\n{chr(10).join(meta_lines)}\n" if require_exact_venue else ""
    exact_rule = (
        "CRITICAL: Only approve a candidate if it is a sharp, attractive editorial photo of the EXACT named property, landmark, or destination "
        "(reject blurry tourist snapshots, close-up faces, plaques/signs/menus, construction, or a DIFFERENT building/hotel)."
        if require_exact_venue
        else "CRITICAL: Judge strictly by what is VISUALLY visible inside the image pixels. Pick the most attractive, sharp, editorial-grade landscape photo (e.g., an inviting brand-free hotel room/suite/lobby/terrace for `accommodations`, appetizing plated food/drinks or warm restaurant interior for `dining`, or authentic landmark/park/activity scene for `activities`) with ZERO visible competing hotel/restaurant brand logos/signage in the image, ZERO wrong-city landmarks, and no close-up faces."
    )

    prompt = f"""You are selecting a replacement hero image from {source_label} for fun-na.com.

Target Table : {row['table']}
Post Title   : {row.get('post_title')}
Location Slug: {row.get('location_slug')}
Context Hint : {row.get('extra_hint', '')}
{meta_block}
{exact_rule}
Return `selected_index` (0 to {len(downloaded) - 1}) for the single best candidate, or `-1` if NONE of the candidates meet these standards.
"""
    contents.append(prompt)
    parsed, _ = pool.generate_structured(contents, CandidateSelection, temperature=0.05)
    sel = int(parsed.selected_index)
    if 0 <= sel < len(downloaded):
        chosen = dict(downloaded[sel][0])
        chosen["vision_reason"] = parsed.reason
        return chosen
    return None


def search_unsplash_verified(
    pool: ModelPool,
    access_key: str,
    row: Dict[str, Any],
    used_keys: Set[str],
    unsplash_state: Dict[str, Any],
    max_unsplash_calls: Optional[int],
) -> Tuple[Optional[Dict[str, Any]], bool]:
    """Return (chosen_photo_dict, hit_rate_limit)."""
    if not access_key:
        return None, True
    query_text = (row.get("suggested_unsplash_vibe_query") or "").strip()
    if not query_text:
        query_text = f"{(row.get('location_slug') or '').replace('-', ' ')} luxury travel"

    cache: Dict[str, List[Dict[str, Any]]] = unsplash_state.setdefault("cache", {})
    headers = {
        "Authorization": f"Client-ID {access_key}",
        "Accept-Version": "v1",
        "User-Agent": DEFAULT_UA,
    }

    if query_text not in cache:
        if max_unsplash_calls is not None and unsplash_state["calls_made"] >= max_unsplash_calls:
            return None, True
        if unsplash_state["remaining"] <= 0:
            return None, True

        url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
            {"query": query_text, "orientation": "landscape", "per_page": 8, "content_filter": "high"}
        )
        try:
            unsplash_state["calls_made"] += 1
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as resp:
                rem = resp.headers.get("X-Ratelimit-Remaining")
                if rem is not None and str(rem).isdigit():
                    unsplash_state["remaining"] = int(rem)
                cache[query_text] = json.loads(resp.read().decode("utf-8")).get("results", [])
        except urllib.error.HTTPError as err:
            if err.code in (403, 429):
                unsplash_state["remaining"] = 0
                return None, True
            return None, False
        except Exception:
            return None, False

    results = cache.get(query_text) or []
    candidates: List[Dict[str, Any]] = []
    for p in results:
        raw_url = (p.get("urls") or {}).get("raw") or ""
        hero_url = merge_url_params(raw_url, {"auto": "format", "fit": "crop", "w": "1600", "q": "80"})
        if not raw_url or normalize_image_key(hero_url) in used_keys:
            continue
        thumb_url = merge_url_params(raw_url, {"auto": "format", "fit": "crop", "w": "640", "q": "70"})
        user = p.get("user") or {}
        credit_name = str(user.get("name") or "Unsplash Photographer")
        credit_url = merge_url_params(
            str((user.get("links") or {}).get("html") or "https://unsplash.com"),
            {"utm_source": "fun_na", "utm_medium": "referral"},
        )
        candidates.append({
            "title": str(p.get("alt_description") or p.get("description") or ""),
            "hero_url": hero_url,
            "thumb_url": thumb_url,
            "credit_name": credit_name,
            "credit_url": credit_url,
            "description": str(p.get("description") or p.get("alt_description") or ""),
            "download_location": (p.get("links") or {}).get("download_location"),
        })

    chosen = verify_candidates_with_vision(
        pool=pool,
        row=row,
        candidates=candidates[:5],
        source_label="Unsplash",
        require_exact_venue=False,
    )
    if chosen and chosen.get("download_location"):
        unsplash_state.setdefault("pending_downloads", []).append(chosen["download_location"])

    return chosen, False


def update_row_in_bigquery(bq: bigquery.Client, table: str, bq_sync_id: str, hero_url: str, credit_name: str, credit_url: str) -> None:
    sql = f"""
    UPDATE `{PROJECT_ID}.{DATASET_ID}.{table}`
    SET hero_image_url = @hero_url,
        photo_credit_name = @credit_name,
        photo_credit_url = @credit_url
    WHERE bq_sync_id = @bq_sync_id
    """
    bq.query(
        sql,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("hero_url", "STRING", hero_url),
                bigquery.ScalarQueryParameter("credit_name", "STRING", credit_name),
                bigquery.ScalarQueryParameter("credit_url", "STRING", credit_url),
                bigquery.ScalarQueryParameter("bq_sync_id", "STRING", bq_sync_id),
            ]
        ),
    ).result()


def run_targeted_fix(
    bq: bigquery.Client,
    pool: ModelPool,
    unsplash_key: str,
    max_limit: Optional[int] = None,
) -> None:
    if not REPORT_JSON_PATH.exists():
        print(f"ERROR: Audit report not found at {REPORT_JSON_PATH}. Run --audit-only first.", file=sys.stderr)
        sys.exit(1)

    report_rows: List[Dict[str, Any]] = json.loads(REPORT_JSON_PATH.read_text(encoding="utf-8"))
    to_fix = [r for r in report_rows if r.get("needs_refresh") and not r.get("already_refreshed")]
    if max_limit is not None and max_limit > 0:
        to_fix = to_fix[:max_limit]

    print(f"\n=== TARGETED REFRESH: {len(to_fix)} flagged rows to process ===", flush=True)
    if not to_fix:
        print("Nothing left to refresh!", flush=True)
        return

    # Build set of all image keys currently used across the ENTIRE BigQuery catalog (excluding unrefreshed flagged rows)
    flagged_sids = {r["bq_sync_id"] for r in report_rows if r.get("needs_refresh") and not r.get("already_refreshed")}
    used_keys: Set[str] = set()
    for r in fetch_all_catalog_images(bq):
        if r["bq_sync_id"] not in flagged_sids:
            k = normalize_image_key(r.get("hero_image_url") or "")
            if k:
                used_keys.add(k)
    for r in report_rows:
        if not r.get("needs_refresh") or r.get("already_refreshed"):
            k = normalize_image_key(r.get("hero_image_url") or "")
            if k:
                used_keys.add(k)

    unsplash_state: Dict[str, Any] = {"remaining": 50, "calls_made": 0, "cache": {}, "pending_downloads": []}
    refreshed_count = 0
    wikimedia_count = 0
    unsplash_count = 0
    skipped_rate_limit: List[str] = []
    unmatched_rows: List[str] = []

    for idx, row in enumerate(to_fix, start=1):
        table = row["table"]
        sync_id = row["bq_sync_id"]
        title = row.get("post_title") or sync_id
        loc_words = (row.get("location_slug") or "").replace("-", " ")
        core_name = re.split(r"[:–\-]", title)[0].strip()
        print(f"\n[{idx}/{len(to_fix)}] Refreshing {table}.{sync_id} ({title})...", flush=True)

        chosen: Optional[Dict[str, Any]] = None
        source_used = ""

        # Priority 1: Wikimedia Commons for accommodations, activities, and destinations
        if table in ("accommodations", "activities", "destinations"):
            wm_queries = []
            if row.get("suggested_wikimedia_query"):
                wm_queries.append(str(row["suggested_wikimedia_query"]).strip())
            alt_wm = f"{core_name} {loc_words}".strip()
            if alt_wm not in wm_queries:
                wm_queries.append(alt_wm)

            for wq in wm_queries:
                wm_cands = search_wikimedia_candidates(wq, used_keys)
                if wm_cands:
                    print(f"  Wikimedia query '{wq}' returned {len(wm_cands)} licensed landscape candidates; verifying with Vision...", flush=True)
                    chosen = verify_candidates_with_vision(
                        pool=pool,
                        row=row,
                        candidates=wm_cands,
                        source_label="Wikimedia Commons",
                        require_exact_venue=True,
                    )
                    if chosen:
                        source_used = "Wikimedia Commons"
                        break

        # Priority 2 (and Primary for dining): Vision-verified Unsplash (with broader culinary/suite fallback if needed)
        hit_limit = False
        if chosen is None:
            chosen, hit_limit = search_unsplash_verified(
                pool=pool,
                access_key=unsplash_key,
                row=row,
                used_keys=used_keys,
                unsplash_state=unsplash_state,
                max_unsplash_calls=None,
            )
            if chosen is None and not hit_limit:
                hint_first = (row.get("extra_hint") or "").split("|")[0].split(",")[0].strip()
                broad_q = (
                    "luxury five star hotel suite bedroom interior"
                    if table == "accommodations"
                    else f"{hint_first or 'fine dining'} gourmet plated dish table"
                )
                alt_row = {**row, "suggested_unsplash_vibe_query": broad_q}
                chosen, hit_limit = search_unsplash_verified(
                    pool=pool,
                    access_key=unsplash_key,
                    row=alt_row,
                    used_keys=used_keys,
                    unsplash_state=unsplash_state,
                    max_unsplash_calls=None,
                )
            if chosen:
                source_used = "Unsplash"

        # Secondary Wikimedia vibe fallback if Unsplash rate limit hit or key omitted (e.g. for dining or boutique hotel vibe)
        if chosen is None and (hit_limit or not unsplash_key):
            hint_first = (row.get("extra_hint") or "").split("|")[0].split(",")[0].strip()
            fb_queries = []
            for cand_q in (
                row.get("suggested_wikimedia_query"),
                row.get("suggested_unsplash_vibe_query"),
                f"{hint_first} food dish" if table == "dining" and hint_first else "",
                f"{loc_words.split(' ')[0]} cuisine dish" if table == "dining" else "",
                "gourmet food dish restaurant" if table == "dining" else "",
                "plated restaurant meal" if table == "dining" else "",
                "specialty coffee cafe pastry" if table == "dining" and ("coffee" in title.lower() or "cafe" in title.lower() or "bakery" in title.lower()) else "",
                f"{loc_words.split(' ')[0]} hotel interior" if table == "accommodations" else "",
                "luxury hotel room interior" if table == "accommodations" else "",
                "boutique hotel bedroom" if table == "accommodations" else "",
                "modern hotel suite" if table == "accommodations" else "",
                f"{core_name} {loc_words}",
                f"{loc_words.split(' ')[0]} landmark architecture" if table == "activities" else "",
            ):
                cq = str(cand_q or "").strip()
                if cq and cq not in fb_queries:
                    fb_queries.append(cq)
            for fallback_wm_q in fb_queries:
                wm_cands = search_wikimedia_candidates(fallback_wm_q, used_keys, max_candidates=5)
                if wm_cands:
                    print(f"  Checking {len(wm_cands)} Wikimedia Commons fallback candidates for '{fallback_wm_q}'...", flush=True)
                    chosen = verify_candidates_with_vision(
                        pool=pool,
                        row=row,
                        candidates=wm_cands,
                        source_label="Wikimedia Commons",
                        require_exact_venue=False,
                    )
                    if chosen:
                        source_used = "Wikimedia Commons"
                        break
                    for rej_c in wm_cands:
                        rk = normalize_image_key(rej_c["hero_url"])
                        if rk:
                            used_keys.add(rk)

        if chosen is None:
            if hit_limit:
                print(f"  ⏸️ SKIPPED {sync_id}: Unsplash rate limit reached (re-run --fix after reset).", flush=True)
                skipped_rate_limit.append(f"{table}.{sync_id}")
            else:
                print(f"  ⚠️ UNMATCHED {sync_id}: No candidate passed strict Gemini Vision check.", flush=True)
                unmatched_rows.append(f"{table}.{sync_id}")
            continue

        update_row_in_bigquery(
            bq=bq,
            table=table,
            bq_sync_id=sync_id,
            hero_url=chosen["hero_url"],
            credit_name=chosen["credit_name"],
            credit_url=chosen["credit_url"],
        )
        used_keys.add(normalize_image_key(chosen["hero_url"]))

        # Persist progress into image_audit_report.json immediately so --fix is resumable
        row["hero_image_url"] = chosen["hero_url"]
        row["photo_credit_name"] = chosen["credit_name"]
        row["photo_credit_url"] = chosen["credit_url"]
        row["already_refreshed"] = True
        row["verdict"] = "MATCH"
        row["is_duplicate"] = False
        row["needs_refresh"] = False
        row["reason"] = f"Refreshed via {source_used}: {chosen.get('vision_reason', '')}"
        REPORT_JSON_PATH.write_text(json.dumps(report_rows, indent=2, ensure_ascii=False), encoding="utf-8")

        refreshed_count += 1
        if source_used == "Wikimedia Commons":
            wikimedia_count += 1
        else:
            unsplash_count += 1
        print(f"  ✅ UPDATED {table}.{sync_id} via {source_used} -> {chosen['credit_name']}", flush=True)

    # Ping deferred Unsplash download_location endpoints with remaining quota
    pending_dls = unsplash_state.get("pending_downloads") or []
    if pending_dls and unsplash_key and unsplash_state["remaining"] > 1:
        dl_headers = {
            "Authorization": f"Client-ID {unsplash_key}",
            "Accept-Version": "v1",
            "User-Agent": DEFAULT_UA,
        }
        pinged = 0
        for dl in pending_dls:
            if unsplash_state["remaining"] <= 1:
                break
            try:
                with urllib.request.urlopen(urllib.request.Request(dl, headers=dl_headers), timeout=10) as resp:
                    rem = resp.headers.get("X-Ratelimit-Remaining")
                    if rem is not None and str(rem).isdigit():
                        unsplash_state["remaining"] = int(rem)
                pinged += 1
            except Exception:
                break
        print(f"\nTriggered {pinged}/{len(pending_dls)} Unsplash download_location pings (remaining={unsplash_state['remaining']}).", flush=True)

    write_html_report(report_rows)
    print(
        f"\n=== FIX SUMMARY: {refreshed_count} refreshed "
        f"(Wikimedia={wikimedia_count}, Unsplash={unsplash_count}) | "
        f"Rate-limit skipped={len(skipped_rate_limit)} | Unmatched={len(unmatched_rows)} ===",
        flush=True,
    )
    if skipped_rate_limit:
        print(f"  Skipped due to Unsplash rate limit (resume with --fix): {skipped_rate_limit}", flush=True)
    if unmatched_rows:
        print(f"  Unmatched rows: {unmatched_rows}", flush=True)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Audit and refresh hero images in BigQuery using Gemini Vision.")
    parser.add_argument("--audit-only", action="store_true", help="Run Gemini Vision audit across all 4 tables and write JSON/HTML reports.")
    parser.add_argument("--fix", action="store_true", help="Refresh rows flagged in image_audit_report.json via Wikimedia Commons and Unsplash.")
    parser.add_argument("--limit", type=int, default=None, help="Max flagged rows to process during --fix.")
    parser.add_argument("--model", type=str, default=None, help="Override Gemini model ID (defaults to newest multimodal Flash model).")
    parser.add_argument(
        "--location-slugs",
        type=str,
        default=None,
        help="Optional comma-separated location_slug filter for --audit-only (still enforces global duplicate check across all rows).",
    )
    args = parser.parse_args()

    if not args.audit_only and not args.fix:
        parser.print_help()
        return

    gemini_key = get_env_or_winreg("GEMINI_API_KEY")
    if not gemini_key:
        print("ERROR: GEMINI_API_KEY is missing from environment and Windows User registry.", file=sys.stderr)
        sys.exit(1)

    unsplash_key = get_env_or_winreg("UNSPLASH_ACCESS_KEY")
    bq = get_bigquery_client()

    genai_client = genai.Client(
        api_key=gemini_key,
        http_options=types.HttpOptions(
            timeout=60_000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    candidates = [m.strip() for m in args.model.split(",") if m.strip()] if args.model else list_flash_candidates(genai_client)
    pool = ModelPool(genai_client, candidates, force_model=False)

    if args.audit_only:
        only_slugs = (
            {s.strip().lower() for s in args.location_slugs.split(",") if s.strip()}
            if args.location_slugs
            else None
        )
        rows = run_visual_audit(bq, pool, only_slugs=only_slugs)
        print_audit_summary(rows)
        print(f"\nSaved JSON report : {REPORT_JSON_PATH}", flush=True)
        print(f"Saved HTML report : {REPORT_HTML_PATH}", flush=True)

    if args.fix:
        run_targeted_fix(bq, pool, unsplash_key=unsplash_key, max_limit=args.limit)


if __name__ == "__main__":
    main()
