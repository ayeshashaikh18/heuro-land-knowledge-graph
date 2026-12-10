-- =========================================================
-- HEURO DATA NORMALIZATION & KNOWLEDGE GRAPH CHALLENGE
-- Mandatory questions and structured database queries
-- Study area: Mataur, Meerut, Uttar Pradesh
-- Selected parcel: P_118661_798
-- =========================================================


-- Q1: Who owns the selected parcel according to source data?

SELECT
    p.parcel_id,
    p.khasra_no,
    p.khata_no,
    po.serial_no,
    o.owner_id,
    o.owner_name,
    o.owner_name_script,
    o.owner_type,
    po.share_numerator,
    po.share_denominator,
    po.share_area_ha,
    po.share_area_sqm,
    po.ownership_note,
    po.source_reference,
    p.document_status
FROM parcel p
JOIN parcel_owner po
    ON p.parcel_id = po.parcel_id
JOIN owner o
    ON po.owner_id = o.owner_id
WHERE p.parcel_id = 'P_118661_798'
ORDER BY po.serial_no;


-- Q2: What is the recorded area and normalized unit?

SELECT
    parcel_id,
    khasra_no,
    khasra_no_original,
    khata_no_original,
    gata_unique_code,
    area_original,
    area_original_unit,
    area_value AS normalized_area,
    area_unit AS normalized_unit,
    area_sqm AS area_square_metres,
    geometry_status,
    document_status,
    source_reference
FROM parcel
WHERE parcel_id = 'P_118661_798';


-- Q3: What is the administrative hierarchy
-- including official location codes?

SELECT
    p.parcel_id,
    p.khasra_no,
    v.village_name,
    v.village_name_script,
    v.village_code,
    t.tehsil_name,
    t.tehsil_code,
    d.district_name,
    d.district_code,
    s.state_name,
    s.state_code,
    v.latitude AS village_latitude,
    v.longitude AS village_longitude
FROM parcel p
JOIN village v
    ON p.village_id = v.village_id
JOIN tehsil t
    ON v.tehsil_id = t.tehsil_id
JOIN district d
    ON t.district_id = d.district_id
JOIN state s
    ON d.state_id = s.state_id
WHERE p.parcel_id = 'P_118661_798';


-- Q4A: All mapped infrastructure and approximate distances.
-- Distances belong to the current single-parcel study area.
-- The recorded distance method must always be preserved.

SELECT
    asset_id,
    asset_type,
    subtype,
    display_name,
    name,
    alternate_name,
    ref,
    feature_group,
    osm_id,
    distance_from_parcel_m AS distance_metres,
    ROUND(
        distance_from_parcel_m / 1000.0, 3
    ) AS distance_km,
    distance_method,
    source_reference
FROM infrastructure
ORDER BY distance_from_parcel_m ASC NULLS LAST;


-- Q4B: Nearest mapped feature of each infrastructure type.

WITH ranked_infrastructure AS (
    SELECT
        asset_id,
        asset_type,
        subtype,
        display_name,
        alternate_name,
        ref,
        distance_from_parcel_m,
        distance_method,
        source_reference,
        ROW_NUMBER() OVER (
            PARTITION BY asset_type
            ORDER BY distance_from_parcel_m, asset_id
        ) AS distance_rank
    FROM infrastructure
    WHERE distance_from_parcel_m IS NOT NULL
)

SELECT
    asset_id,
    asset_type,
    subtype,
    display_name,
    alternate_name,
    ref,
    distance_from_parcel_m AS distance_metres,
    ROUND(
        distance_from_parcel_m / 1000.0, 3
    ) AS distance_km,
    distance_method,
    source_reference
FROM ranked_infrastructure
WHERE distance_rank = 1
ORDER BY distance_metres;


-- Q4C: Mapped national highways and highway aliases.

SELECT
    asset_id,
    display_name,
    name,
    alternate_name,
    ref,
    distance_from_parcel_m AS distance_metres,
    ROUND(
        distance_from_parcel_m / 1000.0, 3
    ) AS distance_km,
    distance_method,
    source_reference
FROM infrastructure
WHERE asset_type = 'road'
AND (
    ref ILIKE '%NH%'
    OR alternate_name ILIKE '%NH%'
    OR display_name ILIKE '%NH%'
)
ORDER BY distance_from_parcel_m ASC NULLS LAST;


-- Q5A: Recorded daily NASA climate observations.

SELECT
    observation_id,
    parcel_id,
    source,
    observation_date,
    temp_c,
    precip_mm,
    solar_kwh_m2,
    solar_mj_m2_original,
    ndvi,
    land_cover,
    elevation_m,
    latitude,
    longitude,
    coordinate_basis,
    quality_note,
    source_reference
FROM climate_observation
WHERE parcel_id = 'P_118661_798'
AND observation_date >= DATE '2026-10-01'
AND observation_date < DATE '2026-11-01'
ORDER BY observation_date, source;


-- Q5B: Monthly climate summary.
-- NULL values are excluded from aggregate calculations.
-- Valid observation counts are retained.

SELECT
    parcel_id,
    source,
    DATE_TRUNC(
        'month', observation_date
    )::date AS observation_month,

    COUNT(*) AS total_observations,

    COUNT(temp_c) AS valid_temperature_days,
    ROUND(AVG(temp_c), 2) AS mean_temperature_c,
    MIN(temp_c) AS minimum_daily_temperature_c,
    MAX(temp_c) AS maximum_daily_temperature_c,

    COUNT(precip_mm) AS valid_precipitation_days,
    ROUND(SUM(precip_mm), 2)
        AS recorded_precipitation_total_mm,

    COUNT(solar_kwh_m2) AS valid_solar_days,
    ROUND(AVG(solar_kwh_m2), 3)
        AS mean_daily_solar_kwh_m2,

    COUNT(ndvi) AS valid_ndvi_observations,
    ROUND(AVG(ndvi), 4) AS mean_ndvi,

    COUNT(land_cover) AS land_cover_observations,
    COUNT(elevation_m) AS elevation_observations,

    latitude,
    longitude,
    coordinate_basis

FROM climate_observation
WHERE parcel_id = 'P_118661_798'
AND observation_date >= DATE '2026-10-01'
AND observation_date < DATE '2026-11-01'

GROUP BY
    parcel_id,
    source,
    DATE_TRUNC('month', observation_date)::date,
    latitude,
    longitude,
    coordinate_basis

ORDER BY observation_month, source;


-- Q5C: Availability of Earth-observation metrics.

SELECT
    parcel_id,
    COUNT(ndvi) AS available_ndvi_records,
    COUNT(land_cover) AS available_land_cover_records,
    COUNT(elevation_m) AS available_elevation_records,

    CASE
        WHEN COUNT(ndvi) = 0
        THEN 'Not available in current dataset'
        ELSE 'Available'
    END AS ndvi_status,

    CASE
        WHEN COUNT(land_cover) = 0
        THEN 'Not available in current dataset'
        ELSE 'Available'
    END AS land_cover_status,

    CASE
        WHEN COUNT(elevation_m) = 0
        THEN 'Not available in current dataset'
        ELSE 'Available'
    END AS elevation_status

FROM climate_observation
WHERE parcel_id = 'P_118661_798'
GROUP BY parcel_id;


-- Q6: Relationship graph.
-- Implemented through NetworkX in the Python query module.
-- Input: outputs/knowledge_graph.graphml


-- SUPPORTING QUERY 1: Parcel-level provenance.

SELECT
    entity_type,
    entity_id,
    field_name,
    source_name,
    source_url,
    access_date,
    original_value,
    normalized_value,
    transformation_rule
FROM data_provenance
WHERE entity_id = 'P_118661_798'
ORDER BY field_name, provenance_id;


-- SUPPORTING QUERY 2: Source retrieval status.

SELECT
    source,
    url,
    access_time_utc,
    status,
    http_status,
    saved_file,
    note
FROM source_retrieval
ORDER BY access_time_utc DESC;


-- SUPPORTING QUERY 3: Parcel geometry availability.

SELECT
    parcel_id,
    khasra_no,
    geometry_status,

    CASE
        WHEN geometry IS NULL
        THEN 'Parcel boundary unavailable'
        ELSE 'Parcel boundary available'
    END AS boundary_status,

    CASE
        WHEN centroid IS NULL
        THEN 'Parcel centroid unavailable'
        ELSE 'Parcel centroid available'
    END AS centroid_status

FROM parcel
WHERE parcel_id = 'P_118661_798';