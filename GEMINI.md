\# fun-na.com — Project Context \& Guardrails



\## Overview

`fun-na.com` is a data-driven travel and credit-card points strategy platform running on a stateless Google Cloud Platform (GCP) stack. Structured travel data lives in BigQuery and syncs into WordPress Custom Post Types (CPTs) via a Python Cloud Function and the WordPress REST API.



\## Infrastructure (GCP)

\- \*\*GCP Project ID:\*\* `fun-na`

\- \*\*Region:\*\* `us-central1`

\- \*\*Cloud Run Service:\*\* `funna-wp` (Custom domain: `https://fun-na.com`)

\- \*\*Cloud SQL (MySQL 8.0):\*\* `funna-db` | Database: `wordpress` | Connection: `fun-na:us-central1:funna-db`

\- \*\*Media Storage:\*\* Google Cloud Storage bucket `funna-media-bucket` via \*\*WP-Stateless\*\* (Stateless Mode)

\- \*\*BigQuery Dataset:\*\* `fun-na.travel\_data`

&#x20; - Core Tables: `accommodations`, `dining`, `destinations`, `activities`, `airlines`, `flight\_routes` (planned: `credit\_cards`)

\- \*\*Sync Cloud Function:\*\* `sync\_bq\_to\_wp` (Gen 2, Python 3.10+, HTTP trigger)



\## Local Directory Structure

\- `C:\fun-na\funna-cloud-project\Dockerfile` \& `C:\fun-na\funna-cloud-project\custom.ini` — WordPress container config

\- `C:\fun-na\funna-cloud-project\wp-content\themes\funna-theme\` — Active custom WordPress theme (`functions.php`, `header.php`, `footer.php`, `single-\*.php`, `archive-\*.php`, `images/`)

\- `C:\fun-na\funna-cloud-project\bq-sync-function\` — Python BigQuery-to-WordPress sync script (`main.py`, `requirements.txt`)



\## Design System ("Premium Explorer")

\- \*\*Styling \& Icons:\*\* Tailwind CSS + Lucide icons

\- \*\*Typography:\*\* Playfair Display (headings), Nunito (body)

\- \*\*Brand Palette:\*\*

&#x20; - `funna-navy`: `#0b3252`

&#x20; - `funna-teal`: `#6bb1a6`

&#x20; - `funna-red`: `#d82823`

&#x20; - `funna-cream`: `#f9f8f4`



\## Deployment Commands

\- \*\*Deploy WordPress (from `C:\fun-na\funna-cloud-project\`):\*\*

&#x20; `gcloud run deploy funna-wp --source C:\fun-na\funna-cloud-project\ --region us-central1`

\- \*\*Verify active GCP project before deploying:\*\*

&#x20; `gcloud config get-value project` (must return `fun-na`)



\## Strict Rules

1\. \*\*Stateless Container:\*\* Never rely on local container disk writes or WordPress dashboard theme edits; all code changes go in this repo and deploy via Cloud Run.

2\. \*\*PHP Safety:\*\* Always syntax-check PHP files (`php -l` if available or careful review) before deploying. Never leave `update\_option('siteurl', ...)` or `update\_option('home', ...)` running on every page load in `functions.php`.

3\. \*\*Secrets:\*\* Never hardcode passwords, API keys, or WordPress Application Passwords. Never commit `.json` service account keys.

4\. \*\*Compliance:\*\* Preserve the above-the-fold Advertiser Disclosure bar in `header.php` linked to `#footer-disclosure` in `footer.php`.

5\. \*\*Image Licensing:\*\* Never use Booking.com photos, trademarked hotel logos, or raw `googleusercontent.com` Places Insights URLs. Use Unsplash API (vibe/hero) and Google Places API (New) Photo References.

```\[cite: 1, 2, 4, 8, 11]



\*Verification:\* Run `dir C:\\fun-na\\GEMINI.md` in Command Prompt and confirm the file exists (not `GEMINI.md.txt`).



\---



\### 2. Commit `GEMINI.md` to GitHub

Run these commands in `C:\\fun-na`:

```cmd

git add GEMINI.md

git commit -m "Add GEMINI.md project context"

git push

