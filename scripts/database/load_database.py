import argparse
import json
import sys

from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from scripts.common import LOG_FILE, PROJECT_ROOT
from scripts.database.db import get_engine
from scripts.processing.files import PROCESSED_DIR, read_csv_text

SCHEMA_FILE = PROJECT_ROOT / "sql" / "schema.sql"
TABLES = [
    "state", "district", "tehsil", "village", "parcel", "owner", "parcel_owner",
    "infrastructure", "climate_observation", "data_provenance", "source_retrieval",
]


def blank_to_none(value):
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    return value


def to_number(value):
    value = blank_to_none(value)
    return None if value is None else float(value)


def to_int(value):
    value = blank_to_none(value)
    return None if value is None else int(value)


def to_bool(value):
    value = blank_to_none(value)
    if value is None:
        return None
    return str(value).strip().lower() in ("yes", "true", "1")


def upsert_sql(table, key, columns, expressions=None):
    expressions = expressions or {}
    values = [expressions.get(column, ":" + column) for column in columns]
    updates = [f"{column} = EXCLUDED.{column}" for column in columns if column not in key]
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(values)}) "
    if updates:
        return sql + f"ON CONFLICT ({', '.join(key)}) DO UPDATE SET {', '.join(updates)}"
    return sql + f"ON CONFLICT ({', '.join(key)}) DO NOTHING"


def run(connection, sql, rows):
    if rows:
        connection.execute(text(sql), rows)
    return len(rows)


def apply_schema(connection):
    connection.exec_driver_sql(SCHEMA_FILE.read_text(encoding="utf-8"))


def check_schema(connection):
    problems = []
    existing = {row[0] for row in connection.execute(text(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"))}
    for table in TABLES:
        if table not in existing:
            problems.append(f"table {table} is missing")
    encoding = connection.execute(text("SHOW server_encoding")).scalar()
    if encoding != "UTF8":
        problems.append(f"database encoding is {encoding}, but UTF8 is needed for Devanagari text")
    return problems


def drop_tables(connection):
    for table in reversed(TABLES):
        connection.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))


def load_locations(connection, rows):
    levels = {level: [row for row in rows if row["level"] == level] for level in ("state", "district", "tehsil", "village")}
    counts = {}
    columns = ["state_id", "state_name", "state_name_script", "state_code"]
    params = [{"state_id": r["entity_id"], "state_name": r["name"], "state_name_script": blank_to_none(r["name_script"]),
               "state_code": r["code"]} for r in levels["state"]]
    counts["state"] = run(connection, upsert_sql("state", ["state_id"], columns), params)

    columns = ["district_id", "district_name", "district_name_script", "district_code", "state_id"]
    params = [{"district_id": r["entity_id"], "district_name": r["name"], "district_name_script": blank_to_none(r["name_script"]),
               "district_code": r["code"], "state_id": r["parent_id"]} for r in levels["district"]]
    counts["district"] = run(connection, upsert_sql("district", ["district_id"], columns), params)

    columns = ["tehsil_id", "tehsil_name", "tehsil_name_script", "tehsil_code", "district_id"]
    params = [{"tehsil_id": r["entity_id"], "tehsil_name": r["name"], "tehsil_name_script": blank_to_none(r["name_script"]),
               "tehsil_code": r["code"], "district_id": r["parent_id"]} for r in levels["tehsil"]]
    counts["tehsil"] = run(connection, upsert_sql("tehsil", ["tehsil_id"], columns), params)

    columns = [
        "village_id", "village_name", "village_name_script", "village_code", "tehsil_id", "gram_panchayat", "block",
        "latitude", "longitude", "location", "recorded_area_hectares",
        "geodashboard_khatauni_digitized", "geodashboard_bhunaksha_linked", "geodashboard_georeferenced",
    ]
    expressions = {"location": "ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)"}
    params = []
    for r in levels["village"]:
        params.append({
            "village_id": r["entity_id"], "village_name": r["name"], "village_name_script": blank_to_none(r["name_script"]),
            "village_code": r["code"], "tehsil_id": r["parent_id"], "gram_panchayat": blank_to_none(r["gram_panchayat"]),
            "block": blank_to_none(r["block"]), "latitude": to_number(r["latitude"]), "longitude": to_number(r["longitude"]),
            "recorded_area_hectares": to_number(r["recorded_area_hectares"]),
            "geodashboard_khatauni_digitized": to_bool(r["geodashboard_khatauni_digitized"]),
            "geodashboard_bhunaksha_linked": to_bool(r["geodashboard_bhunaksha_linked"]),
            "geodashboard_georeferenced": to_bool(r["geodashboard_georeferenced"]),
        })
    counts["village"] = run(connection, upsert_sql("village", ["village_id"], columns, expressions), params)
    return counts


def load_parcels(connection, rows):
    columns = [
        "parcel_id", "khasra_no", "khata_no", "village_id", "area_value", "area_unit", "area_sqm", "geometry",
        "centroid", "geometry_status", "source_reference", "khasra_no_original", "khata_no_original", "old_khata_no",
        "gata_unique_code", "area_original", "area_original_unit", "land_revenue_rs", "document_status", "selection_reason",
    ]
    geometry = "ST_GeomFromText(NULLIF(:geometry_wkt, ''), 4326)"
    expressions = {"geometry": geometry, "centroid": f"ST_Centroid({geometry})"}
    params = []
    for r in rows:
        params.append({
            "parcel_id": r["parcel_id"], "khasra_no": r["khasra_no"], "khata_no": blank_to_none(r["khata_no"]),
            "village_id": r["village_id"], "area_value": to_number(r["area_value"]), "area_unit": r["area_unit"],
            "area_sqm": to_number(r["area_sqm"]), "geometry_wkt": r["geometry_wkt"],
            "geometry_status": blank_to_none(r["geometry_status"]), "source_reference": blank_to_none(r["source_reference"]),
            "khasra_no_original": blank_to_none(r["khasra_no_original"]), "khata_no_original": blank_to_none(r["khata_no_original"]),
            "old_khata_no": blank_to_none(r["old_khata_no"]), "gata_unique_code": blank_to_none(r["gata_unique_code"]),
            "area_original": blank_to_none(r["area_original"]), "area_original_unit": blank_to_none(r["area_original_unit"]),
            "land_revenue_rs": to_number(r["land_revenue_rs"]), "document_status": blank_to_none(r["document_status"]),
            "selection_reason": blank_to_none(r["selection_reason"]),
        })
    return {"parcel": run(connection, upsert_sql("parcel", ["parcel_id"], columns, expressions), params)}


def load_owners(connection, owner_rows, link_rows):
    columns = ["owner_id", "owner_name", "owner_name_script", "owner_type", "relation_text",
               "residence_text", "is_minor", "age_text", "source_reference"]
    params = [{
        "owner_id": r["owner_id"], "owner_name": r["owner_name"], "owner_name_script": blank_to_none(r["owner_name_script"]),
        "owner_type": blank_to_none(r["owner_type"]), "relation_text": blank_to_none(r["relation_text"]),
        "residence_text": blank_to_none(r["residence_text"]), "is_minor": to_bool(r["is_minor"]),
        "age_text": blank_to_none(r["age_text"]), "source_reference": blank_to_none(r["source_reference"]),
    } for r in owner_rows]
    counts = {"owner": run(connection, upsert_sql("owner", ["owner_id"], columns), params)}

    columns = ["parcel_id", "owner_id", "serial_no", "share_numerator", "share_denominator", "share_area_ha",
               "share_area_sqm", "ownership_note", "source_reference"]
    params = [{
        "parcel_id": r["parcel_id"], "owner_id": r["owner_id"], "serial_no": to_int(r["serial_no"]),
        "share_numerator": to_int(r["share_numerator"]), "share_denominator": to_int(r["share_denominator"]),
        "share_area_ha": to_number(r["share_area_ha"]), "share_area_sqm": to_number(r["share_area_sqm"]),
        "ownership_note": blank_to_none(r["ownership_note"]), "source_reference": blank_to_none(r["source_reference"]),
    } for r in link_rows]
    counts["parcel_owner"] = run(connection, upsert_sql("parcel_owner", ["parcel_id", "owner_id"], columns), params)
    return counts


def load_infrastructure(connection, features):
    columns = [
        "asset_id", "asset_type", "subtype", "name", "name_hi", "ref", "alternate_name", "display_name", "feature_group",
        "osm_type", "osm_id", "geometry", "latitude", "longitude", "distance_from_parcel_m", "distance_method",
        "osm_tags", "source_reference",
    ]
    expressions = {
        "geometry": "ST_SetSRID(ST_GeomFromGeoJSON(:geometry_json), 4326)",
        "osm_tags": "CAST(:osm_tags AS jsonb)",
    }
    params = []
    for feature in features:
        p = feature["properties"]
        params.append({
            "asset_id": p["asset_id"], "asset_type": p["asset_type"], "subtype": blank_to_none(p["subtype"]),
            "name": blank_to_none(p["name"]), "name_hi": blank_to_none(p["name_hi"]), "ref": blank_to_none(p["ref"]),
            "alternate_name": blank_to_none(p["alternate_name"]), "display_name": p["display_name"],
            "feature_group": p["feature_group"], "osm_type": p["osm_type"], "osm_id": int(p["osm_id"]),
            "geometry_json": json.dumps(feature["geometry"]), "latitude": to_number(p["latitude"]),
            "longitude": to_number(p["longitude"]), "distance_from_parcel_m": to_number(p["distance_from_parcel_m"]),
            "distance_method": blank_to_none(p["distance_method"]), "osm_tags": json.dumps(p["osm_tags"], ensure_ascii=False),
            "source_reference": blank_to_none(p["source_reference"]),
        })
    return {"infrastructure": run(connection, upsert_sql("infrastructure", ["asset_id"], columns, expressions), params)}


def load_climate(connection, rows):
    columns = [
        "observation_id", "parcel_id", "source", "observation_date", "temp_c", "precip_mm", "solar_kwh_m2", "ndvi",
        "land_cover", "elevation_m", "solar_mj_m2_original", "latitude", "longitude", "coordinate_basis",
        "quality_note", "source_reference",
    ]
    expressions = {"observation_date": "CAST(:observation_date AS date)"}
    params = [{
        "observation_id": r["observation_id"], "parcel_id": r["parcel_id"], "source": r["source"],
        "observation_date": r["observation_date"], "temp_c": to_number(r["temp_c"]), "precip_mm": to_number(r["precip_mm"]),
        "solar_kwh_m2": to_number(r["solar_kwh_m2"]), "ndvi": to_number(r["ndvi"]), "land_cover": blank_to_none(r["land_cover"]),
        "elevation_m": to_number(r["elevation_m"]), "solar_mj_m2_original": to_number(r["solar_mj_m2_original"]),
        "latitude": to_number(r["latitude"]), "longitude": to_number(r["longitude"]),
        "coordinate_basis": blank_to_none(r["coordinate_basis"]), "quality_note": blank_to_none(r["quality_note"]),
        "source_reference": blank_to_none(r["source_reference"]),
    } for r in rows]
    return {"climate_observation": run(connection, upsert_sql("climate_observation", ["observation_id"], columns, expressions), params)}


def load_provenance(connection, rows):
    columns = ["provenance_id", "entity_type", "entity_id", "field_name", "source_name", "source_url",
               "access_date", "original_value", "normalized_value", "transformation_rule"]
    expressions = {"access_date": "CAST(:access_date AS date)"}
    params = [{
        "provenance_id": r["provenance_id"], "entity_type": r["entity_type"], "entity_id": r["entity_id"],
        "field_name": blank_to_none(r["field_name"]), "source_name": r["source_name"], "source_url": blank_to_none(r["source_url"]),
        "access_date": blank_to_none(r["access_date"]), "original_value": r["original_value"],
        "normalized_value": r["normalized_value"], "transformation_rule": blank_to_none(r["transformation_rule"]),
    } for r in rows]
    return {"data_provenance": run(connection, upsert_sql("data_provenance", ["provenance_id"], columns, expressions), params)}


def load_retrievals(connection, rows):
    columns = ["access_time_utc", "source", "url", "status", "http_status", "saved_file", "note"]
    expressions = {"access_time_utc": "CAST(:access_time_utc AS timestamptz)"}
    params = [{
        "access_time_utc": r["access_time_utc"], "source": r["source"], "url": r["url"], "status": r["status"],
        "http_status": to_int(r["http_status"]), "saved_file": blank_to_none(r["saved_file"]), "note": blank_to_none(r["note"]),
    } for r in rows]
    return {"source_retrieval": run(connection, upsert_sql("source_retrieval", ["access_time_utc", "source", "url"], columns, expressions), params)}


def load_all(connection, data):
    counts = {}
    counts.update(load_locations(connection, data["locations"]))
    counts.update(load_parcels(connection, data["parcels"]))
    counts.update(load_owners(connection, data["owners"], data["parcel_owners"]))
    counts.update(load_infrastructure(connection, data["infrastructure"]))
    counts.update(load_climate(connection, data["climate"]))
    counts.update(load_provenance(connection, data["provenance"]))
    counts.update(load_retrievals(connection, data["retrievals"]))
    return counts


def read_processed_data():
    required = ["locations.csv", "parcels.csv", "owners.csv", "parcel_owners.csv",
                "climate_observations.csv", "provenance.csv", "infrastructure.geojson"]
    missing = [name for name in required if not (PROCESSED_DIR / name).exists()]
    if missing:
        raise FileNotFoundError(f"missing processed files: {missing}. Run the normalize scripts first.")
    geojson = json.loads((PROCESSED_DIR / "infrastructure.geojson").read_text(encoding="utf-8"))
    retrievals = read_csv_text(LOG_FILE).to_dict("records") if LOG_FILE.exists() else []
    return {
        "locations": read_csv_text(PROCESSED_DIR / "locations.csv").to_dict("records"),
        "parcels": read_csv_text(PROCESSED_DIR / "parcels.csv").to_dict("records"),
        "owners": read_csv_text(PROCESSED_DIR / "owners.csv").to_dict("records"),
        "parcel_owners": read_csv_text(PROCESSED_DIR / "parcel_owners.csv").to_dict("records"),
        "infrastructure": geojson["features"],
        "climate": read_csv_text(PROCESSED_DIR / "climate_observations.csv").to_dict("records"),
        "provenance": read_csv_text(PROCESSED_DIR / "provenance.csv").to_dict("records"),
        "retrievals": retrievals,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="drop this project's tables first")
    args = parser.parse_args()

    try:
        data = read_processed_data()
    except FileNotFoundError as error:
        print("FAILED:", error)
        sys.exit(1)

    engine = get_engine()
    try:
        with engine.begin() as connection:
            if args.reset:
                drop_tables(connection)
                print("Dropped existing project tables")
            apply_schema(connection)
            problems = check_schema(connection)
            if problems:
                raise RuntimeError("; ".join(problems))
            counts = load_all(connection, data)
            postgis = connection.execute(text("SELECT postgis_version()")).scalar()
            totals = {table: connection.execute(text(f"SELECT count(*) FROM {table}")).scalar() for table in TABLES}
    except OperationalError as error:
        print("FAILED: could not connect to the database.")
        print("Check that PostgreSQL is running, that the database in .env exists, and that the password is right.")
        print(str(error).splitlines()[0])
        sys.exit(1)
    except (SQLAlchemyError, RuntimeError) as error:
        print("FAILED: nothing was saved (the load is all-or-nothing).")
        print(str(error).splitlines()[0])
        sys.exit(1)

    print(f"Connected. PostGIS {postgis}")
    for table in TABLES:
        print(f"  {table}: {totals[table]} rows in the database (this run processed {counts.get(table, 0)})")


if __name__ == "__main__":
    main()
