-- Heuro Land Intelligence: canonical schema (PostgreSQL + PostGIS).
-- Safe to run more than once: every statement uses IF NOT EXISTS.
-- SRID 4326 means longitude/latitude in degrees (WGS 84). Distances in metres
-- are not computed from these columns directly; they are projected first.

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS state (
    state_id          text PRIMARY KEY,
    state_name        text NOT NULL,
    state_name_script text,
    state_code        text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS district (
    district_id          text PRIMARY KEY,
    district_name        text NOT NULL,
    district_name_script text,
    district_code        text NOT NULL UNIQUE,
    state_id             text NOT NULL REFERENCES state (state_id)
);

CREATE TABLE IF NOT EXISTS tehsil (
    tehsil_id          text PRIMARY KEY,
    tehsil_name        text NOT NULL,
    tehsil_name_script text,
    tehsil_code        text NOT NULL UNIQUE,
    district_id        text NOT NULL REFERENCES district (district_id)
);

CREATE TABLE IF NOT EXISTS village (
    village_id                      text PRIMARY KEY,
    village_name                    text NOT NULL,
    village_name_script             text,
    village_code                    text NOT NULL UNIQUE,
    tehsil_id                       text NOT NULL REFERENCES tehsil (tehsil_id),
    gram_panchayat                  text,
    block                           text,
    latitude                        numeric(9, 6) CHECK (latitude BETWEEN -90 AND 90),
    longitude                       numeric(9, 6) CHECK (longitude BETWEEN -180 AND 180),
    location                        geometry(Point, 4326),
    recorded_area_hectares          numeric(12, 2) CHECK (recorded_area_hectares > 0),
    geodashboard_khatauni_digitized boolean,
    geodashboard_bhunaksha_linked   boolean,
    geodashboard_georeferenced      boolean
);

CREATE TABLE IF NOT EXISTS parcel (
    parcel_id          text PRIMARY KEY,
    khasra_no          text NOT NULL,
    khata_no           text,
    village_id         text NOT NULL REFERENCES village (village_id),
    area_value         numeric(14, 6) NOT NULL CHECK (area_value > 0),
    area_unit          text NOT NULL CHECK (area_unit = 'hectare'),
    area_sqm           numeric(14, 4) CHECK (area_sqm > 0),
    geometry           geometry(Geometry, 4326),
    centroid           geometry(Point, 4326),
    geometry_status    text,
    source_reference   text,
    khasra_no_original text,
    khata_no_original  text,
    old_khata_no       text,
    gata_unique_code   text,
    area_original      text,
    area_original_unit text,
    land_revenue_rs    numeric(12, 2),
    document_status    text,
    selection_reason   text,
    UNIQUE (village_id, khasra_no),
    CHECK (area_sqm IS NULL OR abs(area_sqm - area_value * 10000) < 0.01)
);

CREATE TABLE IF NOT EXISTS owner (
    owner_id          text PRIMARY KEY,
    owner_name        text NOT NULL,
    owner_name_script text,
    owner_type        text,
    relation_text     text,
    residence_text    text,
    is_minor          boolean,
    age_text          text,
    source_reference  text
);

CREATE TABLE IF NOT EXISTS parcel_owner (
    parcel_id         text NOT NULL REFERENCES parcel (parcel_id),
    owner_id          text NOT NULL REFERENCES owner (owner_id),
    serial_no         integer,
    share_numerator   integer CHECK (share_numerator > 0),
    share_denominator integer CHECK (share_denominator > 0),
    share_area_ha     numeric(14, 6),
    share_area_sqm    numeric(14, 4),
    ownership_note    text,
    source_reference  text,
    PRIMARY KEY (parcel_id, owner_id),
    UNIQUE (parcel_id, serial_no),
    CHECK (share_numerator <= share_denominator)
);

CREATE TABLE IF NOT EXISTS infrastructure (
    asset_id               text PRIMARY KEY,
    asset_type             text NOT NULL
                           CHECK (asset_type IN ('road', 'railway_station', 'railway_line', 'canal', 'water_body')),
    subtype                text,
    name                   text,
    name_hi                text,
    ref                    text,
    alternate_name         text,
    display_name           text,
    feature_group          text,
    osm_type               text NOT NULL CHECK (osm_type IN ('node', 'way', 'relation')),
    osm_id                 bigint NOT NULL,
    geometry               geometry(Geometry, 4326) NOT NULL,
    latitude               numeric(9, 6),
    longitude              numeric(9, 6),
    distance_from_parcel_m numeric(10, 1) CHECK (distance_from_parcel_m >= 0),
    distance_method        text,
    osm_tags               jsonb,
    source_reference       text,
    UNIQUE (osm_type, osm_id)
);

CREATE TABLE IF NOT EXISTS climate_observation (
    observation_id       text PRIMARY KEY,
    parcel_id            text NOT NULL REFERENCES parcel (parcel_id),
    source               text NOT NULL,
    observation_date     date NOT NULL,
    temp_c               numeric(6, 2) CHECK (temp_c BETWEEN -90 AND 60),
    precip_mm            numeric(8, 2) CHECK (precip_mm >= 0),
    solar_kwh_m2         numeric(8, 4) CHECK (solar_kwh_m2 >= 0),
    ndvi                 numeric(5, 4) CHECK (ndvi BETWEEN -1 AND 1),
    land_cover           text,
    elevation_m          numeric(8, 2),
    solar_mj_m2_original numeric(8, 4),
    latitude             numeric(9, 6),
    longitude            numeric(9, 6),
    coordinate_basis     text,
    quality_note         text,
    source_reference     text,
    UNIQUE (parcel_id, source, observation_date)
);

-- entity_id points at rows in several different tables, so it has no foreign key.
CREATE TABLE IF NOT EXISTS data_provenance (
    provenance_id       text PRIMARY KEY,
    entity_type         text NOT NULL,
    entity_id           text NOT NULL,
    field_name          text,
    source_name         text NOT NULL,
    source_url          text,
    access_date         date,
    original_value      text,
    normalized_value    text,
    transformation_rule text
);

CREATE TABLE IF NOT EXISTS source_retrieval (
    retrieval_id    bigserial PRIMARY KEY,
    access_time_utc timestamptz NOT NULL,
    source          text NOT NULL,
    url             text NOT NULL,
    status          text NOT NULL,
    http_status     integer,
    saved_file      text,
    note            text,
    UNIQUE (access_time_utc, source, url)
);

-- GIST indexes make spatial searches (distance, intersects) fast.
CREATE INDEX IF NOT EXISTS idx_village_location ON village USING gist (location);
CREATE INDEX IF NOT EXISTS idx_parcel_geometry ON parcel USING gist (geometry);
CREATE INDEX IF NOT EXISTS idx_infrastructure_geometry ON infrastructure USING gist (geometry);
CREATE INDEX IF NOT EXISTS idx_infrastructure_type_distance ON infrastructure (asset_type, distance_from_parcel_m);
CREATE INDEX IF NOT EXISTS idx_infrastructure_group ON infrastructure (feature_group);
CREATE INDEX IF NOT EXISTS idx_parcel_owner_owner ON parcel_owner (owner_id);
CREATE INDEX IF NOT EXISTS idx_climate_parcel_date ON climate_observation (parcel_id, observation_date);
CREATE INDEX IF NOT EXISTS idx_provenance_entity ON data_provenance (entity_type, entity_id);
