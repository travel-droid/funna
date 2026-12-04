-- ============================================================================
-- Fun-na.com BigQuery Data Lake Hygiene & Prioritization Views
-- Project: fun-na | Dataset: travel_data
-- ============================================================================

-- 1. Clean & Deduplicated Dining Candidates (Michelin + Eater + Infatuation + Wikivoyage)
-- Includes metro-area / borough rollup (e.g. Ciudad de México boroughs -> Mexico City,
-- Brooklyn/Queens -> New York, Beverly Hills/Santa Monica -> Los Angeles, Miami Beach -> Miami, etc.)
-- while preserving the original borough/suburb in `neighborhood`.
CREATE OR REPLACE VIEW `fun-na.travel_data.v_clean_dining_candidates` AS
WITH michelin_norm AS (
  SELECT
    'michelin' AS source_name,
    TRIM(name) AS venue_name,
    LOWER(REGEXP_REPLACE(TRIM(name), r'[^a-zA-Z0-9]', '')) AS name_key,
    CASE
      WHEN LOWER(COALESCE(url, '')) LIKE '%/ciudad-de-mexico/%' THEN 'Mexico City'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/city-of-edinburgh/%' THEN 'Edinburgh'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/greater-london/%' THEN 'London'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/tokyo-region/%' THEN 'Tokyo'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/kyoto-region/%' THEN 'Kyoto'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/osaka-region/%' THEN 'Osaka'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/hong-kong-region/%' THEN 'Hong Kong'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/bangkok-region/%' THEN 'Bangkok'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/singapore-region/%' THEN 'Singapore'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/seoul-capital-area/%' THEN 'Seoul'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/taipei-region/%' THEN 'Taipei'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/shanghai-municipality/%' THEN 'Shanghai'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/beijing-municipality/%' THEN 'Beijing'
      WHEN LOWER(COALESCE(url, '')) LIKE '%/district-of-columbia/%' THEN 'Washington'
      ELSE TRIM(city)
    END AS raw_city,
    TRIM(country) AS country,
    NULLIF(TRIM(street_address), '') AS street_address,
    CASE
      WHEN LOWER(COALESCE(url, '')) LIKE '%/ciudad-de-mexico/%' THEN
        REPLACE(TRIM(city), 'Hildalgo', 'Hidalgo')
      WHEN LOWER(COALESCE(url, '')) LIKE '%/city-of-edinburgh/%' AND LOWER(TRIM(city)) != 'edinburgh' THEN
        TRIM(city)
      ELSE CAST(NULL AS STRING)
    END AS neighborhood,
    latitude,
    longitude,
    NULLIF(TRIM(website), '') AS website,
    ARRAY_TO_STRING(cuisine_type, ', ') AS cuisine_str,
    CASE
      WHEN LOWER(COALESCE(price_tier, '')) IN ('spare no expense', '$$$$') THEN '$$$$'
      WHEN LOWER(COALESCE(price_tier, '')) IN ('special occasion', '$$$') THEN '$$$'
      WHEN LOWER(COALESCE(price_tier, '')) IN ('moderate spend', '$$') THEN '$$'
      WHEN LOWER(COALESCE(price_tier, '')) IN ('on a budget', '$') THEN '$'
      ELSE NULLIF(TRIM(price_tier), '')
    END AS price_tier,
    CASE
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%3%' OR UPPER(COALESCE(distinction, '')) = 'THREE_STARS' THEN 'Michelin 3-Star'
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%2%' OR UPPER(COALESCE(distinction, '')) = 'TWO_STARS' THEN 'Michelin 2-Star'
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%1%' OR UPPER(COALESCE(distinction, '')) = 'ONE_STAR' THEN 'Michelin 1-Star'
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%bib%' OR UPPER(COALESCE(distinction, '')) LIKE '%BIB%' THEN 'Bib Gourmand'
      ELSE 'Michelin Selected'
    END AS raw_accolade,
    CASE
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%3%' OR UPPER(COALESCE(distinction, '')) = 'THREE_STARS' THEN 100
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%2%' OR UPPER(COALESCE(distinction, '')) = 'TWO_STARS' THEN 90
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%1%' OR UPPER(COALESCE(distinction, '')) = 'ONE_STAR' THEN 80
      WHEN LOWER(COALESCE(star_tier, '')) LIKE '%bib%' OR UPPER(COALESCE(distinction, '')) LIKE '%BIB%' THEN 70
      ELSE 50
    END AS accolade_rank,
    NULLIF(TRIM(description), '') AS editorial_note,
    CAST(NULL AS STRING) AS must_try_hint,
    CAST(NULL AS STRING) AS know_before_hint
  FROM `fun-na.travel_data.michelin_raw`
  WHERE name IS NOT NULL AND TRIM(name) != ''
    AND city IS NOT NULL AND TRIM(city) != ''
),

eater_parsed AS (
  SELECT
    'eater' AS source_name,
    TRIM(name) AS venue_name,
    LOWER(REGEXP_REPLACE(TRIM(name), r'[^a-zA-Z0-9]', '')) AS name_key,
    COALESCE(
      NULLIF(TRIM(REGEXP_EXTRACT(COALESCE(map_title, ''), r'(?i)\bin\s+([A-Za-z][A-Za-z\s\.\'-]{1,30}?)(?:,|’s|\'s|\s+Right Now|\s+According|\s+for|\s+That|\s+to\s+Try|$)')), ''),
      CASE LOWER(REGEXP_EXTRACT(COALESCE(source_domain, ''), r'^([a-z]+)\.eater\.com$'))
        WHEN 'ny' THEN 'New York'
        WHEN 'la' THEN 'Los Angeles'
        WHEN 'sf' THEN 'San Francisco'
        WHEN 'dc' THEN 'Washington'
        WHEN 'nola' THEN 'New Orleans'
        WHEN 'pdx' THEN 'Portland'
        WHEN 'philly' THEN 'Philadelphia'
        WHEN 'vegas' THEN 'Las Vegas'
        WHEN 'sandiego' THEN 'San Diego'
        WHEN 'twincities' THEN 'Minneapolis'
        WHEN 'chicago' THEN 'Chicago'
        WHEN 'boston' THEN 'Boston'
        WHEN 'austin' THEN 'Austin'
        WHEN 'atlanta' THEN 'Atlanta'
        WHEN 'miami' THEN 'Miami'
        WHEN 'seattle' THEN 'Seattle'
        WHEN 'london' THEN 'London'
        WHEN 'denver' THEN 'Denver'
        WHEN 'dallas' THEN 'Dallas'
        WHEN 'houston' THEN 'Houston'
        WHEN 'nashville' THEN 'Nashville'
        WHEN 'detroit' THEN 'Detroit'
        WHEN 'montreal' THEN 'Montreal'
        ELSE NULL
      END
    ) AS raw_city,
    NULLIF(TRIM(address), '') AS street_address,
    SAFE_CAST(latitude AS FLOAT64) AS latitude,
    SAFE_CAST(longitude AS FLOAT64) AS longitude,
    NULLIF(TRIM(website), '') AS website,
    map_title,
    -- Extract plaintext snippets from Eater's list-of-dicts description
    REGEXP_EXTRACT(COALESCE(description, ''), r"(?i)Price:\s*([^'\"\}]+)") AS raw_price,
    REGEXP_EXTRACT(COALESCE(description, ''), r"(?i)Must-try dish(?:es)?:\s*([^'\"\}]+)") AS must_try_hint,
    REGEXP_EXTRACT(COALESCE(description, ''), r"(?i)Know before you go:\s*([^'\"\}]+)") AS know_before_hint,
    REGEXP_EXTRACT(COALESCE(description, ''), r"(?i)Open for:\s*([^'\"\}]+)") AS open_for_hint,
    SUBSTR(
      REGEXP_REPLACE(COALESCE(description, ''), r"[\[\]\{\}]|'html':\s*'[^']*'|'plaintext':\s*'", ' '),
      1, 500
    ) AS cleaned_desc
  FROM `fun-na.travel_data.eater_places`
  WHERE name IS NOT NULL AND TRIM(name) != ''
),

eater_norm AS (
  SELECT
    source_name,
    venue_name,
    name_key,
    raw_city,
    LOWER(TRIM(REGEXP_REPLACE(COALESCE(raw_city, ''), r'[-_]+', ' '))) AS city_norm,
    CAST(NULL AS STRING) AS country,
    street_address,
    CAST(NULL AS STRING) AS neighborhood,
    latitude,
    longitude,
    website,
    CAST(NULL AS STRING) AS cuisine_str,
    CASE
      WHEN REGEXP_CONTAINS(COALESCE(raw_price, ''), r'\$\$\$\$') THEN '$$$$'
      WHEN REGEXP_CONTAINS(COALESCE(raw_price, ''), r'\$\$\$') THEN '$$$'
      WHEN REGEXP_CONTAINS(COALESCE(raw_price, ''), r'\$\$') THEN '$$'
      WHEN REGEXP_CONTAINS(COALESCE(raw_price, ''), r'\$') THEN '$'
      ELSE NULL
    END AS price_tier,
    CASE
      WHEN REGEXP_CONTAINS(LOWER(COALESCE(map_title, '')), r'38 best|essential') THEN "Critic's Pick"
      ELSE 'Local Classic'
    END AS raw_accolade,
    CASE
      WHEN REGEXP_CONTAINS(LOWER(COALESCE(map_title, '')), r'38 best|essential') THEN 60
      ELSE 25
    END AS accolade_rank,
    TRIM(CONCAT(
      COALESCE(CONCAT('Eater (', map_title, '): '), ''),
      COALESCE(CONCAT('Open for: ', open_for_hint, '. '), ''),
      COALESCE(cleaned_desc, '')
    )) AS editorial_note,
    NULLIF(TRIM(must_try_hint), '') AS must_try_hint,
    NULLIF(TRIM(know_before_hint), '') AS know_before_hint
  FROM eater_parsed
  WHERE raw_city IS NOT NULL AND TRIM(raw_city) != ''
),

infatuation_norm AS (
  SELECT
    'infatuation' AS source_name,
    TRIM(name) AS venue_name,
    LOWER(REGEXP_REPLACE(TRIM(name), r'[^a-zA-Z0-9]', '')) AS name_key,
    INITCAP(REPLACE(TRIM(city), '-', ' ')) AS raw_city,
    LOWER(TRIM(REGEXP_REPLACE(COALESCE(city, ''), r'[-_]+', ' '))) AS city_norm,
    CAST(NULL AS STRING) AS country,
    NULLIF(TRIM(street_address), '') AS street_address,
    NULLIF(TRIM(neighborhood), '') AS neighborhood,
    SAFE_CAST(latitude AS FLOAT64) AS latitude,
    SAFE_CAST(longitude AS FLOAT64) AS longitude,
    NULLIF(TRIM(website), '') AS website,
    ARRAY_TO_STRING(cuisine_type, ', ') AS cuisine_str,
    NULLIF(TRIM(price_tier), '') AS price_tier,
    CASE
      WHEN COALESCE(
        SAFE_CAST(rating AS FLOAT64),
        SAFE_CAST(REGEXP_EXTRACT(COALESCE(review_excerpt, ''), r'^(\d+\.\d)\s') AS FLOAT64)
      ) >= 8.0 THEN "Critic's Pick"
      ELSE 'Local Classic'
    END AS raw_accolade,
    CASE
      WHEN COALESCE(
        SAFE_CAST(rating AS FLOAT64),
        SAFE_CAST(REGEXP_EXTRACT(COALESCE(review_excerpt, ''), r'^(\d+\.\d)\s') AS FLOAT64)
      ) >= 8.0 THEN 60
      ELSE 30
    END AS accolade_rank,
    SUBSTR(TRIM(review_excerpt), 1, 500) AS editorial_note,
    CAST(NULL AS STRING) AS must_try_hint,
    CAST(NULL AS STRING) AS know_before_hint
  FROM `fun-na.travel_data.infatuation_places`
  WHERE name IS NOT NULL AND TRIM(name) != ''
    AND city IS NOT NULL AND TRIM(city) != ''
    AND LENGTH(COALESCE(review_excerpt, '')) > 150
    AND NOT REGEXP_CONTAINS(LOWER(COALESCE(review_excerpt, '')), r'permanently closed|temporarily closed|haven.t been here yet')
),

wikivoyage_eat AS (
  SELECT
    'wikivoyage' AS source_name,
    TRIM(name) AS venue_name,
    LOWER(REGEXP_REPLACE(TRIM(name), r'[^a-zA-Z0-9]', '')) AS name_key,
    CASE LOWER(TRIM(SPLIT(destination_title, '/')[OFFSET(0)]))
      WHEN 'new york city' THEN 'New York'
      WHEN 'washington, d.c.' THEN 'Washington'
      ELSE TRIM(SPLIT(destination_title, '/')[OFFSET(0)])
    END AS raw_city,
    CASE LOWER(TRIM(REGEXP_REPLACE(SPLIT(destination_title, '/')[OFFSET(0)], r'[-_]+', ' ')))
      WHEN 'new york city' THEN 'new york'
      WHEN 'washington, d.c.' THEN 'washington'
      ELSE LOWER(TRIM(REGEXP_REPLACE(SPLIT(destination_title, '/')[OFFSET(0)], r'[-_]+', ' ')))
    END AS city_norm,
    CAST(NULL AS STRING) AS country,
    NULLIF(TRIM(address), '') AS street_address,
    NULLIF(TRIM(SPLIT(destination_title, '/')[SAFE_OFFSET(1)]), '') AS neighborhood,
    latitude,
    longitude,
    NULLIF(TRIM(url), '') AS website,
    CAST(NULL AS STRING) AS cuisine_str,
    NULLIF(TRIM(price), '') AS price_tier,
    'Local Classic' AS raw_accolade,
    10 AS accolade_rank,
    SUBSTR(TRIM(COALESCE(content, '')), 1, 400) AS editorial_note,
    CAST(NULL AS STRING) AS must_try_hint,
    CAST(NULL AS STRING) AS know_before_hint
  FROM `fun-na.travel_data.wikivoyage_listings`
  WHERE LOWER(listing_type) = 'eat'
    AND name IS NOT NULL AND TRIM(name) != ''
    AND destination_title IS NOT NULL AND TRIM(destination_title) != ''
),

unioned AS (
  SELECT
    source_name, venue_name, name_key, raw_city, country, street_address, neighborhood,
    latitude, longitude, website, cuisine_str, price_tier, raw_accolade, accolade_rank,
    editorial_note, must_try_hint, know_before_hint
  FROM michelin_norm
  UNION ALL
  SELECT
    source_name, venue_name, name_key, raw_city, country, street_address, neighborhood,
    latitude, longitude, website, cuisine_str, price_tier, raw_accolade, accolade_rank,
    editorial_note, must_try_hint, know_before_hint
  FROM eater_norm
  UNION ALL
  SELECT
    source_name, venue_name, name_key, raw_city, country, street_address, neighborhood,
    latitude, longitude, website, cuisine_str, price_tier, raw_accolade, accolade_rank,
    editorial_note, must_try_hint, know_before_hint
  FROM infatuation_norm
  UNION ALL
  SELECT
    source_name, venue_name, name_key, raw_city, country, street_address, neighborhood,
    latitude, longitude, website, cuisine_str, price_tier, raw_accolade, accolade_rank,
    editorial_note, must_try_hint, know_before_hint
  FROM wikivoyage_eat
),

metro_expanded AS (
  SELECT
    source_name,
    venue_name,
    name_key,
    CASE LOWER(TRIM(REGEXP_REPLACE(COALESCE(raw_city, ''), r'[-_]+', ' ')))
      -- Mexico City boroughs (including Michelin's 'Miguel Hildalgo' typo)
      WHEN 'miguel hidalgo' THEN 'Mexico City'
      WHEN 'miguel hildalgo' THEN 'Mexico City'
      WHEN 'cuauhtémoc' THEN 'Mexico City'
      WHEN 'cuauhtemoc' THEN 'Mexico City'
      WHEN 'álvaro obregón' THEN 'Mexico City'
      WHEN 'alvaro obregon' THEN 'Mexico City'
      WHEN 'benito juárez' THEN 'Mexico City'
      WHEN 'benito juarez' THEN 'Mexico City'
      WHEN 'coyoacán' THEN 'Mexico City'
      WHEN 'coyoacan' THEN 'Mexico City'
      WHEN 'ciudad de méxico' THEN 'Mexico City'
      WHEN 'ciudad de mexico' THEN 'Mexico City'
      WHEN 'cdmx' THEN 'Mexico City'
      -- New York 5 boroughs
      WHEN 'new york city' THEN 'New York'
      WHEN 'nyc' THEN 'New York'
      WHEN 'manhattan' THEN 'New York'
      WHEN 'brooklyn' THEN 'New York'
      WHEN 'queens' THEN 'New York'
      WHEN 'bronx' THEN 'New York'
      WHEN 'the bronx' THEN 'New York'
      WHEN 'staten island' THEN 'New York'
      WHEN 'long island city' THEN 'New York'
      -- Greater Los Angeles
      WHEN 'beverly hills' THEN 'Los Angeles'
      WHEN 'west hollywood' THEN 'Los Angeles'
      WHEN 'santa monica' THEN 'Los Angeles'
      WHEN 'culver city' THEN 'Los Angeles'
      WHEN 'pasadena' THEN 'Los Angeles'
      WHEN 'venice' THEN 'Los Angeles'
      WHEN 'burbank' THEN 'Los Angeles'
      WHEN 'glendale' THEN 'Los Angeles'
      WHEN 'malibu' THEN 'Los Angeles'
      WHEN 'manhattan beach' THEN 'Los Angeles'
      -- Greater Miami
      WHEN 'miami beach' THEN 'Miami'
      WHEN 'coral gables' THEN 'Miami'
      WHEN 'surfside' THEN 'Miami'
      WHEN 'coconut grove' THEN 'Miami'
      WHEN 'key biscayne' THEN 'Miami'
      WHEN 'bal harbour' THEN 'Miami'
      WHEN 'bay harbor islands' THEN 'Miami'
      WHEN 'aventura' THEN 'Miami'
      -- Greater Orlando
      WHEN 'winter park' THEN 'Orlando'
      WHEN 'lake buena vista' THEN 'Orlando'
      WHEN 'kissimmee' THEN 'Orlando'
      -- Greater Washington, D.C.
      WHEN 'washington, d.c.' THEN 'Washington'
      WHEN 'washington dc' THEN 'Washington'
      WHEN 'washington d.c.' THEN 'Washington'
      WHEN 'arlington' THEN 'Washington'
      WHEN 'alexandria' THEN 'Washington'
      WHEN 'bethesda' THEN 'Washington'
      -- Greater Boston (guard against Cambridge, UK)
      WHEN 'cambridge' THEN IF(UPPER(COALESCE(country, '')) IN ('GBR', 'UK', 'UNITED KINGDOM'), 'Cambridge', 'Boston')
      WHEN 'somerville' THEN 'Boston'
      WHEN 'brookline' THEN 'Boston'
      -- Greater Paris inner ring
      WHEN 'neuilly sur seine' THEN 'Paris'
      WHEN 'boulogne billancourt' THEN 'Paris'
      WHEN 'issy les moulineaux' THEN 'Paris'
      WHEN 'levallois perret' THEN 'Paris'
      WHEN 'montreuil' THEN 'Paris'
      WHEN 'saint ouen' THEN 'Paris'
      WHEN 'vincennes' THEN 'Paris'
      WHEN 'meudon' THEN 'Paris'
      -- Greater Edinburgh, Atlanta, Las Vegas, Honolulu, Los Cabos
      WHEN 'leith' THEN 'Edinburgh'
      WHEN 'decatur' THEN 'Atlanta'
      WHEN 'sandy springs' THEN 'Atlanta'
      WHEN 'paradise' THEN 'Las Vegas'
      WHEN 'henderson' THEN 'Las Vegas'
      WHEN 'waikiki' THEN 'Honolulu'
      WHEN 'cabo san lucas' THEN 'Los Cabos'
      WHEN 'san josé del cabo' THEN 'Los Cabos'
      WHEN 'san jose del cabo' THEN 'Los Cabos'
      ELSE TRIM(raw_city)
    END AS metro_city,
    COALESCE(
      neighborhood,
      CASE
        WHEN LOWER(TRIM(REGEXP_REPLACE(COALESCE(raw_city, ''), r'[-_]+', ' '))) IN (
          'miguel hidalgo', 'miguel hildalgo', 'cuauhtémoc', 'cuauhtemoc', 'álvaro obregón', 'alvaro obregon',
          'benito juárez', 'benito juarez', 'coyoacán', 'coyoacan',
          'brooklyn', 'queens', 'bronx', 'staten island', 'long island city',
          'beverly hills', 'west hollywood', 'santa monica', 'culver city', 'pasadena', 'malibu', 'manhattan beach',
          'miami beach', 'coral gables', 'surfside', 'coconut grove', 'key biscayne',
          'winter park', 'lake buena vista', 'cambridge', 'somerville', 'brookline',
          'leith', 'decatur', 'waikiki'
        ) THEN REPLACE(TRIM(raw_city), 'Hildalgo', 'Hidalgo')
        ELSE NULL
      END
    ) AS resolved_neighborhood,
    country, street_address, latitude, longitude, website, cuisine_str,
    price_tier, raw_accolade, accolade_rank, editorial_note, must_try_hint, know_before_hint
  FROM unioned
)

SELECT
  LOWER(TRIM(REGEXP_REPLACE(COALESCE(metro_city, ''), r'[-_]+', ' '))) AS city_norm,
  ANY_VALUE(metro_city) AS city,
  name_key,
  ARRAY_AGG(venue_name ORDER BY accolade_rank DESC LIMIT 1)[OFFSET(0)] AS venue_name,
  COUNT(DISTINCT source_name) AS source_consensus_count,
  ARRAY_AGG(DISTINCT source_name ORDER BY source_name) AS sources,
  ARRAY_AGG(raw_accolade ORDER BY accolade_rank DESC LIMIT 1)[OFFSET(0)] AS accolade_badge,
  MAX(accolade_rank) AS max_accolade_rank,
  ARRAY_AGG(country IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS country,
  ARRAY_AGG(latitude IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS latitude,
  ARRAY_AGG(longitude IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS longitude,
  ARRAY_AGG(street_address IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS street_address,
  ARRAY_AGG(resolved_neighborhood IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS neighborhood,
  ARRAY_AGG(website IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS website,
  ARRAY_AGG(NULLIF(cuisine_str, '') IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS cuisine_type,
  ARRAY_AGG(price_tier IGNORE NULLS ORDER BY accolade_rank DESC LIMIT 1)[SAFE_OFFSET(0)] AS price_tier,
  ARRAY_AGG(must_try_hint IGNORE NULLS LIMIT 1)[SAFE_OFFSET(0)] AS must_try_hint,
  ARRAY_AGG(know_before_hint IGNORE NULLS LIMIT 1)[SAFE_OFFSET(0)] AS know_before_hint,
  SUBSTR(STRING_AGG(DISTINCT editorial_note, ' | ' ORDER BY editorial_note LIMIT 3), 1, 900) AS editorial_notes
FROM metro_expanded
WHERE name_key != '' AND metro_city IS NOT NULL AND TRIM(metro_city) != ''
GROUP BY city_norm, name_key;


-- 2. Clean Activity Candidates (Wikivoyage GPS-anchored see/do + non-news Timeout context)
CREATE OR REPLACE VIEW `fun-na.travel_data.v_clean_activity_candidates` AS
WITH timeout_ctx AS (
  SELECT
    LOWER(TRIM(REGEXP_REPLACE(COALESCE(city, ''), r'[-_]+', ' '))) AS city_norm,
    SUBSTR(STRING_AGG(DISTINCT title, ' | ' LIMIT 5), 1, 400) AS timeout_guides
  FROM `fun-na.travel_data.timeout_pages`
  WHERE url LIKE '%/things-to-do/%'
    AND url NOT LIKE '%/news/%'
    AND city IS NOT NULL AND TRIM(city) != ''
  GROUP BY city_norm
),
wv_activities AS (
  SELECT
    CASE LOWER(TRIM(REGEXP_REPLACE(SPLIT(destination_title, '/')[OFFSET(0)], r'[-_]+', ' ')))
      WHEN 'new york city' THEN 'new york'
      WHEN 'manhattan' THEN 'new york'
      WHEN 'brooklyn' THEN 'new york'
      WHEN 'queens' THEN 'new york'
      WHEN 'bronx' THEN 'new york'
      WHEN 'the bronx' THEN 'new york'
      WHEN 'staten island' THEN 'new york'
      WHEN 'washington, d.c.' THEN 'washington'
      ELSE LOWER(TRIM(REGEXP_REPLACE(SPLIT(destination_title, '/')[OFFSET(0)], r'[-_]+', ' ')))
    END AS city_norm,
    CASE LOWER(TRIM(SPLIT(destination_title, '/')[OFFSET(0)]))
      WHEN 'new york city' THEN 'New York'
      WHEN 'manhattan' THEN 'New York'
      WHEN 'brooklyn' THEN 'New York'
      WHEN 'queens' THEN 'New York'
      WHEN 'bronx' THEN 'New York'
      WHEN 'the bronx' THEN 'New York'
      WHEN 'staten island' THEN 'New York'
      WHEN 'washington, d.c.' THEN 'Washington'
      ELSE TRIM(SPLIT(destination_title, '/')[OFFSET(0)])
    END AS city,
    TRIM(name) AS activity_name,
    LOWER(listing_type) AS listing_type,
    latitude,
    longitude,
    NULLIF(TRIM(address), '') AS street_address,
    NULLIF(TRIM(price), '') AS price_text,
    NULLIF(TRIM(hours), '') AS hours,
    NULLIF(TRIM(url), '') AS website,
    NULLIF(TRIM(content), '') AS description,
    CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL AND (latitude != 0 OR longitude != 0) THEN TRUE ELSE FALSE END AS has_gps
  FROM `fun-na.travel_data.wikivoyage_listings`
  WHERE LOWER(listing_type) IN ('see', 'do')
    AND name IS NOT NULL AND TRIM(name) != ''
    AND destination_title IS NOT NULL AND TRIM(destination_title) != ''
    AND NOT REGEXP_CONTAINS(LOWER(TRIM(name)), r'^\d+\s+(best|amazing|top|things|escapes)')
)
SELECT
  a.city_norm,
  a.city,
  a.activity_name,
  a.listing_type,
  a.latitude,
  a.longitude,
  a.street_address,
  a.price_text,
  a.hours,
  a.website,
  a.description,
  a.has_gps,
  t.timeout_guides AS secondary_city_context
FROM wv_activities a
LEFT JOIN timeout_ctx t ON a.city_norm = t.city_norm;


-- 3. Clean Evergreen Points Content (TPG + UpgradedPoints)
CREATE OR REPLACE VIEW `fun-na.travel_data.v_clean_points_content` AS
SELECT
  'tpg' AS source,
  url,
  COALESCE(NULLIF(TRIM(h1), ''), TRIM(title)) AS title,
  meta_description,
  content_text,
  COALESCE(SAFE_CAST(modified_at AS TIMESTAMP), SAFE_CAST(published_at AS TIMESTAMP)) AS content_timestamp
FROM `fun-na.travel_data.tpg_raw`
WHERE url IS NOT NULL
  AND NOT (
    LOWER(url) LIKE '%/news/%'
    AND COALESCE(SAFE_CAST(modified_at AS TIMESTAMP), SAFE_CAST(published_at AS TIMESTAMP), TIMESTAMP('2020-01-01')) < TIMESTAMP('2025-01-01')
  )
UNION ALL
SELECT
  'upgradedpoints' AS source,
  url,
  COALESCE(NULLIF(TRIM(h1), ''), TRIM(title)) AS title,
  meta_description,
  content_text,
  COALESCE(SAFE_CAST(modified_at AS TIMESTAMP), SAFE_CAST(published_at AS TIMESTAMP)) AS content_timestamp
FROM `fun-na.travel_data.upgradedpoints_raw`
WHERE url IS NOT NULL
  AND LOWER(url) NOT LIKE '%/author/%';


-- 4. Destination Priority Scoring (0-100 scale, Tier 1 Flagship / Tier 2 Core / Tier 3 Long-Tail)
CREATE OR REPLACE VIEW `fun-na.travel_data.v_destination_priority` AS
WITH wv_city_stats AS (
  SELECT
    CASE LOWER(TRIM(REGEXP_REPLACE(SPLIT(destination_title, '/')[OFFSET(0)], r'[-_]+', ' ')))
      WHEN 'new york city' THEN 'new york'
      WHEN 'manhattan' THEN 'new york'
      WHEN 'brooklyn' THEN 'new york'
      WHEN 'queens' THEN 'new york'
      WHEN 'bronx' THEN 'new york'
      WHEN 'the bronx' THEN 'new york'
      WHEN 'staten island' THEN 'new york'
      WHEN 'washington, d.c.' THEN 'washington'
      ELSE LOWER(TRIM(REGEXP_REPLACE(SPLIT(destination_title, '/')[OFFSET(0)], r'[-_]+', ' ')))
    END AS city_norm,
    ANY_VALUE(
      CASE LOWER(TRIM(SPLIT(destination_title, '/')[OFFSET(0)]))
        WHEN 'new york city' THEN 'New York'
        WHEN 'manhattan' THEN 'New York'
        WHEN 'brooklyn' THEN 'New York'
        WHEN 'queens' THEN 'New York'
        WHEN 'bronx' THEN 'New York'
        WHEN 'the bronx' THEN 'New York'
        WHEN 'staten island' THEN 'New York'
        WHEN 'washington, d.c.' THEN 'Washington'
        ELSE TRIM(SPLIT(destination_title, '/')[OFFSET(0)])
      END
    ) AS city,
    COUNTIF(LOWER(listing_type) = 'sleep') AS sleep_count,
    COUNTIF(
      LOWER(listing_type) = 'sleep'
      AND REGEXP_CONTAINS(
        LOWER(COALESCE(name, '') || ' ' || COALESCE(content, '')),
        r'hyatt|marriott|hilton|ihg|ritz-carlton|st\.?\s*regis|conrad|waldorf|park hyatt|andaz|kimpton|intercontinental|westin|sheraton|w hotel|doubletree|curio|edition|jw marriott'
      )
    ) AS points_hotels_count,
    COUNTIF(LOWER(listing_type) = 'eat') AS wv_eat_count,
    COUNTIF(LOWER(listing_type) IN ('see', 'do')) AS wv_activity_count,
    COUNTIF(LOWER(listing_type) IN ('see', 'do') AND latitude IS NOT NULL AND longitude IS NOT NULL) AS gps_activity_count
  FROM `fun-na.travel_data.wikivoyage_listings`
  WHERE destination_title IS NOT NULL
    AND TRIM(destination_title) != ''
  GROUP BY city_norm
  HAVING sleep_count >= 3 AND wv_eat_count >= 3 AND wv_activity_count >= 3
),
wv_pages AS (
  SELECT
    CASE LOWER(TRIM(REGEXP_REPLACE(title, r'[-_]+', ' ')))
      WHEN 'new york city' THEN 'new york'
      WHEN 'washington, d.c.' THEN 'washington'
      ELSE LOWER(TRIM(REGEXP_REPLACE(title, r'[-_]+', ' ')))
    END AS city_norm,
    MAX(LENGTH(COALESCE(plain_text, ''))) AS page_text_len
  FROM `fun-na.travel_data.wikivoyage_pages`
  WHERE title IS NOT NULL AND NOT REGEXP_CONTAINS(title, r'/')
  GROUP BY city_norm
),
dining_stats AS (
  SELECT
    city_norm,
    COUNT(*) AS dining_count,
    COUNTIF(accolade_badge LIKE 'Michelin%' OR accolade_badge = 'Bib Gourmand') AS michelin_count,
    COUNTIF(source_consensus_count >= 2) AS consensus_dining_count,
    COUNTIF(accolade_badge = "Critic's Pick") AS critics_pick_count
  FROM `fun-na.travel_data.v_clean_dining_candidates`
  GROUP BY city_norm
),
points_mentions AS (
  SELECT
    c.city_norm,
    COUNT(DISTINCT p.url) AS points_guide_mentions
  FROM wv_city_stats c
  JOIN `fun-na.travel_data.v_clean_points_content` p
    ON LENGTH(c.city_norm) >= 4
    AND STRPOS(LOWER(COALESCE(p.title, '')), c.city_norm) > 0
  GROUP BY c.city_norm
),
live_dests AS (
  SELECT DISTINCT
    CASE LOWER(TRIM(destination_name))
      WHEN 'new york city' THEN 'new york'
      ELSE LOWER(TRIM(destination_name))
    END AS city_norm
  FROM `fun-na.travel_data.destinations`
  WHERE destination_name IS NOT NULL AND TRIM(destination_name) != ''
  UNION DISTINCT
  SELECT DISTINCT
    REPLACE(LOWER(TRIM(REGEXP_REPLACE(location_slug, r'-(usa|california|hawaii|florida|dc|mexico|japan|france|uk|uae|spain|thailand|south-korea)$', ''))), '-', ' ') AS city_norm
  FROM `fun-na.travel_data.destinations`
  WHERE location_slug IS NOT NULL
),
scored AS (
  SELECT
    w.city,
    w.city_norm,
    (ld.city_norm IS NOT NULL) AS is_already_live,
    COALESCE(d.michelin_count, 0) AS michelin_count,
    COALESCE(d.dining_count, w.wv_eat_count) AS dining_count,
    COALESCE(d.consensus_dining_count, 0) AS consensus_dining_count,
    COALESCE(d.critics_pick_count, 0) AS critics_pick_count,
    w.points_hotels_count,
    w.sleep_count,
    w.gps_activity_count AS activity_count,
    COALESCE(pm.points_guide_mentions, 0) AS points_guide_mentions,
    -- 1. Points & Affiliate Potential (40 pts)
    ROUND(
      LEAST(22.0, COALESCE(pm.points_guide_mentions, 0) * 1.1)
      + LEAST(18.0, w.points_hotels_count * 2.25),
      1
    ) AS points_score,
    -- 2. Dining Prestige & Depth (30 pts)
    ROUND(
      LEAST(18.0, COALESCE(d.michelin_count, 0) * 0.9)
      + LEAST(12.0, COALESCE(d.consensus_dining_count, 0) * 1.2 + COALESCE(d.critics_pick_count, 0) * 0.3),
      1
    ) AS dining_score,
    -- 3. Logistics & Activity Coverage (20 pts)
    ROUND(
      LEAST(14.0, w.gps_activity_count * 0.35)
      + IF(COALESCE(wp.page_text_len, 0) >= 8000, 6.0, IF(COALESCE(wp.page_text_len, 0) >= 2000, 3.0, 0.0)),
      1
    ) AS logistics_score,
    -- 4. Hub Demand Bonus (10 pts)
    CASE
      WHEN w.city_norm IN (
        'new york', 'london', 'tokyo', 'paris', 'rome', 'barcelona', 'los angeles', 'chicago',
        'san francisco', 'miami', 'honolulu', 'lisbon', 'madrid', 'amsterdam', 'seoul',
        'bangkok', 'hong kong', 'singapore', 'dubai', 'sydney', 'mexico city', 'las vegas',
        'boston', 'washington', 'seattle', 'new orleans', 'nashville', 'austin', 'atlanta',
        'san diego', 'vancouver', 'toronto', 'montreal', 'florence', 'venice', 'milan',
        'athens', 'istanbul', 'dublin', 'edinburgh', 'zurich', 'vienna', 'prague', 'osaka',
        'kyoto', 'taipei', 'bali', 'puerto vallarta', 'cancun', 'orlando', 'maui'
      ) THEN 10.0
      ELSE 0.0
    END AS hub_bonus
  FROM wv_city_stats w
  INNER JOIN wv_pages wp ON w.city_norm = wp.city_norm
  LEFT JOIN dining_stats d ON w.city_norm = d.city_norm
  LEFT JOIN points_mentions pm ON w.city_norm = pm.city_norm
  LEFT JOIN live_dests ld ON w.city_norm = ld.city_norm
),
ranked AS (
  SELECT
    *,
    ROUND(LEAST(100.0, points_score + dining_score + logistics_score + hub_bonus), 1) AS priority_score,
    ROW_NUMBER() OVER (
      ORDER BY (points_score + dining_score + logistics_score + hub_bonus) DESC,
               michelin_count DESC,
               points_hotels_count DESC,
               city ASC
    ) AS priority_rank
  FROM scored
)
SELECT
  priority_rank,
  city,
  city_norm,
  priority_score,
  CASE
    WHEN priority_rank <= 25 THEN 'Tier 1 - Flagship'
    WHEN priority_rank <= 50 THEN 'Tier 2 - Core'
    ELSE 'Tier 3 - Long-Tail'
  END AS priority_tier,
  is_already_live,
  michelin_count,
  dining_count,
  consensus_dining_count,
  points_hotels_count,
  activity_count,
  points_guide_mentions,
  points_score,
  dining_score,
  logistics_score,
  hub_bonus
FROM ranked;
