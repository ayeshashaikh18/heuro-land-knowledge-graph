# These tests need a local PostgreSQL database with PostGIS, named by TEST_DB_NAME
# (default heuro_land_test). They never touch the main database, and every test is
# rolled back. If the test database cannot be reached, the tests are skipped.
# All rows below are SYNTHETIC test data, not real records.
import copy
import os

import pytest
from sqlalchemy import text
from pyproj import Geod
from sqlalchemy.exc import DataError, IntegrityError, OperationalError

from scripts.database.db import get_engine
from scripts.database.load_database import TABLES, apply_schema, check_schema, load_all

TEST_DB = os.getenv("TEST_DB_NAME", "heuro_land_test")


def synthetic_data():
    return {
        "locations": [
            {"level": "state", "entity_id": "S_T", "name": "Test State", "name_script": "परीक्षण राज्य", "code": "99", "parent_id": "",
             "latitude": "", "longitude": "", "recorded_area_hectares": "", "gram_panchayat": "", "block": "",
             "geodashboard_khatauni_digitized": "", "geodashboard_bhunaksha_linked": "", "geodashboard_georeferenced": ""},
            {"level": "district", "entity_id": "D_T", "name": "Test District", "name_script": "", "code": "990", "parent_id": "S_T",
             "latitude": "", "longitude": "", "recorded_area_hectares": "", "gram_panchayat": "", "block": "",
             "geodashboard_khatauni_digitized": "", "geodashboard_bhunaksha_linked": "", "geodashboard_georeferenced": ""},
            {"level": "tehsil", "entity_id": "T_T", "name": "Test Tehsil", "name_script": "", "code": "99000", "parent_id": "D_T",
             "latitude": "", "longitude": "", "recorded_area_hectares": "", "gram_panchayat": "", "block": "",
             "geodashboard_khatauni_digitized": "", "geodashboard_bhunaksha_linked": "", "geodashboard_georeferenced": ""},
            {"level": "village", "entity_id": "V_T", "name": "Test Village", "name_script": "परीक्षण गाँव", "code": "999999", "parent_id": "T_T",
             "latitude": "29.1", "longitude": "77.7", "recorded_area_hectares": "100.5", "gram_panchayat": "Test", "block": "Test Block",
             "geodashboard_khatauni_digitized": "yes", "geodashboard_bhunaksha_linked": "yes", "geodashboard_georeferenced": "no"},
        ],
        "parcels": [{
            "parcel_id": "P_T_1", "khasra_no": "1", "khata_no": "5", "village_id": "V_T", "area_value": "0.025", "area_unit": "hectare",
            "area_sqm": "250.0", "geometry_wkt": "", "centroid_wkt": "", "geometry_status": "unavailable: test",
            "source_reference": "synthetic", "khasra_no_original": "1", "khata_no_original": "005", "old_khata_no": "",
            "gata_unique_code": "", "area_original": "0.025000", "area_original_unit": "हे०", "land_revenue_rs": "0.64",
            "document_status": "synthetic", "selection_reason": "synthetic",
        }],
        "owners": [
            {"owner_id": "O_1", "owner_name": "परीक्षण एक", "owner_name_script": "Devanagari", "owner_type": "individual",
             "relation_text": "पिता एक", "residence_text": "गाँव", "is_minor": "no", "age_text": "", "source_reference": "synthetic"},
            {"owner_id": "O_2", "owner_name": "परीक्षण दो", "owner_name_script": "Devanagari", "owner_type": "individual",
             "relation_text": "पिता दो", "residence_text": "गाँव", "is_minor": "yes", "age_text": "8", "source_reference": "synthetic"},
        ],
        "parcel_owners": [
            {"parcel_id": "P_T_1", "owner_id": "O_1", "serial_no": "1", "share_numerator": "200", "share_denominator": "250",
             "share_area_ha": "0.02", "share_area_sqm": "200.0", "ownership_note": "", "source_reference": "synthetic"},
            {"parcel_id": "P_T_1", "owner_id": "O_2", "serial_no": "2", "share_numerator": "50", "share_denominator": "250",
             "share_area_ha": "0.005", "share_area_sqm": "50.0", "ownership_note": "", "source_reference": "synthetic"},
        ],
        "infrastructure": [
            {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[77.71, 29.1], [77.72, 29.12]]},
             "properties": {"asset_id": "OSM_way_1", "asset_type": "road", "subtype": "trunk", "name": "", "name_hi": "", "ref": "NH-334",
                            "alternate_name": "NH-58", "display_name": "NH-334", "feature_group": "NH-334", "osm_type": "way", "osm_id": 1,
                            "latitude": 29.11, "longitude": 77.715, "distance_from_parcel_m": 245.1,
                            "distance_method": "village_point_to_feature", "osm_tags": {"ref": "NH334"}, "source_reference": "synthetic"}},
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [77.73, 29.14]},
             "properties": {"asset_id": "OSM_node_2", "asset_type": "railway_station", "subtype": "station", "name": "Test Station",
                            "name_hi": "", "ref": "TST", "alternate_name": "", "display_name": "Test Station", "feature_group": "Test Station",
                            "osm_type": "node", "osm_id": 2, "latitude": 29.14, "longitude": 77.73, "distance_from_parcel_m": 1700.0,
                            "distance_method": "village_point_to_feature", "osm_tags": {"railway": "station"}, "source_reference": "synthetic"}},
        ],
        "climate": [
            {"observation_id": "OBS_1", "parcel_id": "P_T_1", "source": "NASA POWER", "observation_date": "2000-01-01", "temp_c": "21.5",
             "precip_mm": "0.0", "solar_kwh_m2": "5.0", "ndvi": "", "land_cover": "", "elevation_m": "", "solar_mj_m2_original": "18.0",
             "latitude": "29.1", "longitude": "77.7", "coordinate_basis": "synthetic", "quality_note": "", "source_reference": "synthetic"},
            {"observation_id": "OBS_2", "parcel_id": "P_T_1", "source": "NASA POWER", "observation_date": "2000-01-02", "temp_c": "",
             "precip_mm": "1.0", "solar_kwh_m2": "", "ndvi": "", "land_cover": "", "elevation_m": "", "solar_mj_m2_original": "",
             "latitude": "29.1", "longitude": "77.7", "coordinate_basis": "synthetic", "quality_note": "T2M missing (NASA fill value)",
             "source_reference": "synthetic"},
        ],
        "provenance": [
            {"provenance_id": "PV_1", "entity_type": "parcel", "entity_id": "P_T_1", "field_name": "khata_no", "source_name": "synthetic",
             "source_url": "", "access_date": "2000-01-01", "original_value": "005", "normalized_value": "5", "transformation_rule": "test"},
            {"provenance_id": "PV_2", "entity_type": "parcel", "entity_id": "P_T_1", "field_name": "geometry", "source_name": "synthetic",
             "source_url": "", "access_date": "", "original_value": "", "normalized_value": "NULL", "transformation_rule": ""},
        ],
        "retrievals": [
            {"access_time_utc": "2000-01-01T00:00:00Z", "source": "Test Source", "url": "http://example.test", "status": "failed",
             "http_status": "502", "saved_file": "", "note": "synthetic"},
        ],
    }


@pytest.fixture(scope="module")
def engine():
    assert TEST_DB != os.getenv("DB_NAME", "heuro_land"), "TEST_DB_NAME must differ from DB_NAME"
    test_engine = get_engine(TEST_DB)
    try:
        with test_engine.begin() as connection:
            apply_schema(connection)
    except OperationalError:
        pytest.skip(f"test database {TEST_DB!r} is not reachable; create it to run the database tests")
    return test_engine


@pytest.fixture
def conn(engine):
    connection = engine.connect()
    transaction = connection.begin()
    yield connection
    transaction.rollback()
    connection.close()


def count(conn, table):
    return conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()


def test_schema_creates_every_table_and_postgis(conn):
    assert check_schema(conn) == []
    assert conn.execute(text("SELECT count(*) FROM pg_extension WHERE extname = 'postgis'")).scalar() == 1
    assert set(TABLES) <= {row[0] for row in conn.execute(text("SELECT table_name FROM information_schema.tables"))}


def test_schema_can_be_applied_twice(conn):
    apply_schema(conn)
    apply_schema(conn)
    assert check_schema(conn) == []


def test_load_inserts_expected_rows(conn):
    counts = load_all(conn, synthetic_data())
    assert counts["owner"] == 2 and counts["infrastructure"] == 2
    assert count(conn, "state") == 1 and count(conn, "village") == 1
    assert count(conn, "parcel_owner") == 2
    assert count(conn, "climate_observation") == 2
    assert count(conn, "data_provenance") == 2


def test_loading_twice_does_not_duplicate_rows(conn):
    load_all(conn, synthetic_data())
    before = {table: count(conn, table) for table in TABLES}
    load_all(conn, synthetic_data())
    assert {table: count(conn, table) for table in TABLES} == before


def test_reload_updates_changed_values(conn):
    load_all(conn, synthetic_data())
    changed = synthetic_data()
    changed["owners"][0]["owner_name"] = "परीक्षण बदला"
    load_all(conn, changed)
    assert count(conn, "owner") == 2
    assert conn.execute(text("SELECT owner_name FROM owner WHERE owner_id = 'O_1'")).scalar() == "परीक्षण बदला"


def test_missing_values_are_stored_as_null(conn):
    load_all(conn, synthetic_data())
    row = conn.execute(text("SELECT temp_c, solar_kwh_m2, ndvi, land_cover, elevation_m FROM climate_observation WHERE observation_id = 'OBS_2'")).one()
    assert row == (None, None, None, None, None)
    parcel = conn.execute(text("SELECT geometry IS NULL, centroid IS NULL, old_khata_no FROM parcel")).one()
    assert parcel == (True, True, None)
    assert conn.execute(text("SELECT access_date FROM data_provenance WHERE provenance_id = 'PV_2'")).scalar() is None


def test_real_zero_rainfall_is_not_null(conn):
    load_all(conn, synthetic_data())
    assert conn.execute(text("SELECT precip_mm FROM climate_observation WHERE observation_id = 'OBS_1'")).scalar() == 0


def test_geometry_is_stored_with_srid_4326(conn):
    load_all(conn, synthetic_data())
    rows = conn.execute(text("SELECT asset_type, GeometryType(geometry), ST_SRID(geometry) FROM infrastructure ORDER BY osm_id")).all()
    assert rows == [("road", "LINESTRING", 4326), ("railway_station", "POINT", 4326)]
    assert conn.execute(text("SELECT ST_SRID(location) FROM village")).scalar() == 4326


def test_geometry_and_centroid_are_stored_when_parcel_has_geometry(conn):
    data = synthetic_data()
    data["parcels"][0]["geometry_wkt"] = "POLYGON((77.7 29.1, 77.7001 29.1, 77.7001 29.1001, 77.7 29.1001, 77.7 29.1))"
    load_all(conn, data)
    row = conn.execute(text("SELECT GeometryType(geometry), GeometryType(centroid), ST_SRID(centroid) FROM parcel")).one()
    assert row == ("POLYGON", "POINT", 4326)


def test_metre_distance_uses_geography_not_degrees(conn):
    load_all(conn, synthetic_data())
    metres = conn.execute(text(
        "SELECT ST_Distance(v.location::geography, i.geometry::geography) FROM village v, infrastructure i WHERE i.asset_id = 'OSM_node_2'")).scalar()
    _, _, expected = Geod(ellps="WGS84").inv(77.7, 29.1, 77.73, 29.14)
    assert metres == pytest.approx(expected, abs=1)


def test_devanagari_text_round_trips(conn):
    load_all(conn, synthetic_data())
    assert conn.execute(text("SHOW server_encoding")).scalar() == "UTF8"
    assert conn.execute(text("SELECT owner_name FROM owner WHERE owner_id = 'O_1'")).scalar() == "परीक्षण एक"
    assert conn.execute(text("SELECT village_name_script FROM village")).scalar() == "परीक्षण गाँव"


def test_jsonb_tags_can_be_queried(conn):
    load_all(conn, synthetic_data())
    assert conn.execute(text("SELECT osm_tags ->> 'ref' FROM infrastructure WHERE asset_id = 'OSM_way_1'")).scalar() == "NH334"


def insert_fails(conn, sql, error=IntegrityError):
    with pytest.raises(error):
        with conn.begin_nested():
            conn.execute(text(sql))


def test_primary_key_blocks_duplicate_ids(conn):
    load_all(conn, synthetic_data())
    insert_fails(conn, "INSERT INTO state (state_id, state_name, state_code) VALUES ('S_T', 'Other', '98')")


def test_unique_constraint_blocks_duplicate_state_code(conn):
    load_all(conn, synthetic_data())
    insert_fails(conn, "INSERT INTO state (state_id, state_name, state_code) VALUES ('S_X', 'Other', '99')")


def test_foreign_keys_block_orphans(conn):
    load_all(conn, synthetic_data())
    insert_fails(conn, "INSERT INTO parcel (parcel_id, khasra_no, village_id, area_value, area_unit) VALUES ('P_X', '9', 'V_MISSING', 1, 'hectare')")
    insert_fails(conn, "INSERT INTO parcel_owner (parcel_id, owner_id) VALUES ('P_T_1', 'O_MISSING')")
    insert_fails(conn, "INSERT INTO climate_observation (observation_id, parcel_id, source, observation_date) VALUES ('OBS_X', 'P_MISSING', 'NASA POWER', '2000-01-05')")


def test_duplicate_climate_day_is_blocked(conn):
    load_all(conn, synthetic_data())
    insert_fails(conn, "INSERT INTO climate_observation (observation_id, parcel_id, source, observation_date) VALUES ('OBS_DUP', 'P_T_1', 'NASA POWER', '2000-01-01')")


def test_check_constraints_block_bad_values(conn):
    load_all(conn, synthetic_data())
    insert_fails(conn, "INSERT INTO parcel (parcel_id, khasra_no, village_id, area_value, area_unit) VALUES ('P_B1', '8', 'V_T', 1, 'bigha')")
    insert_fails(conn, "INSERT INTO parcel (parcel_id, khasra_no, village_id, area_value, area_unit, area_sqm) VALUES ('P_B2', '7', 'V_T', 1, 'hectare', 5)")
    insert_fails(conn, "INSERT INTO climate_observation (observation_id, parcel_id, source, observation_date, precip_mm) VALUES ('OBS_B', 'P_T_1', 'NASA POWER', '2000-01-09', -1)")
    insert_fails(conn, "INSERT INTO infrastructure (asset_id, asset_type, osm_type, osm_id, geometry) VALUES ('A_B', 'spaceport', 'way', 77, ST_GeomFromText('POINT(1 1)', 4326))")


def test_wrong_srid_is_rejected(conn):
    load_all(conn, synthetic_data())
    insert_fails(conn, "INSERT INTO infrastructure (asset_id, asset_type, osm_type, osm_id, geometry) VALUES ('A_S', 'road', 'way', 78, ST_GeomFromText('POINT(1 1)', 3857))", DataError)


def test_load_is_rolled_back_on_error(engine):
    broken = synthetic_data()
    broken["climate"][0]["parcel_id"] = "P_MISSING"
    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            load_all(connection, copy.deepcopy(broken))
    with engine.connect() as connection:
        assert count(connection, "state") == 0
