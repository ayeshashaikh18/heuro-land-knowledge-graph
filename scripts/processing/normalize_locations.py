import sys

import pandas as pd

from scripts import study_area as area
from scripts.common import RAW_DIR
from scripts.extract.extract_geodashboard import FILENAME, FOLDER, URL, find_village_row
from scripts.processing.files import PROCESSED_DIR, get_access_date, write_csv_text
from scripts.processing.provenance import make_row, replace_provenance
from scripts.processing.rules import normalize_place_name

OUTPUT = PROCESSED_DIR / "locations.csv"
COLUMNS = [
    "level", "entity_id", "name", "name_script", "code", "parent_id",
    "latitude", "longitude", "recorded_area_hectares", "gram_panchayat", "block",
    "geodashboard_khatauni_digitized", "geodashboard_bhunaksha_linked",
    "geodashboard_georeferenced", "source_reference",
]


def check_geodashboard_row(row):
    if row is None:
        return [f"village code {area.VILLAGE_CODE} not found in the GeoDashboard report"]
    expected = {
        1: area.DISTRICT_NAME,
        2: area.TEHSIL_NAME,
        3: area.VILLAGE_NAME_SCRIPT,
        4: area.VILLAGE_CODE,
    }
    problems = []
    for index, value in expected.items():
        if len(row) <= index or row[index] != value:
            problems.append(f"GeoDashboard cell {index} should be {value!r}, found {row[index:index + 1]}")
    if len(row) < 12:
        problems.append("GeoDashboard row has fewer columns than expected")
    return problems


def flag(row, index):
    return "yes" if row[index] == "1" else "no"


def build_locations(row, access_date):
    source = f"{area.GEODASHBOARD_SOURCE}; {area.ASSIGNMENT_SOURCE}"
    levels = [
        ("state", area.STATE_ID, area.STATE_NAME, area.STATE_NAME_SCRIPT, area.STATE_CODE, ""),
        ("district", area.DISTRICT_ID, area.DISTRICT_NAME, area.DISTRICT_NAME_SCRIPT, area.DISTRICT_CODE, area.STATE_ID),
        ("tehsil", area.TEHSIL_ID, area.TEHSIL_NAME, area.TEHSIL_NAME_SCRIPT, area.TEHSIL_CODE, area.DISTRICT_ID),
        ("village", area.VILLAGE_ID, area.VILLAGE_NAME, area.VILLAGE_NAME_SCRIPT, area.VILLAGE_CODE, area.TEHSIL_ID),
    ]
    rows = []
    provenance = []
    for level, entity_id, name, script_name, code, parent_id in levels:
        record = {column: "" for column in COLUMNS}
        record.update({
            "level": level, "entity_id": entity_id, "name": name, "name_script": script_name,
            "code": code, "parent_id": parent_id, "source_reference": source,
        })
        if level == "village":
            record.update({
                "latitude": area.LATITUDE, "longitude": area.LONGITUDE,
                "recorded_area_hectares": area.RECORDED_AREA_HECTARES,
                "gram_panchayat": area.GRAM_PANCHAYAT, "block": area.BLOCK,
                "geodashboard_khatauni_digitized": flag(row, 6),
                "geodashboard_bhunaksha_linked": flag(row, 10),
                "geodashboard_georeferenced": flag(row, 11),
            })
        rows.append(record)

        if normalize_place_name(script_name) != name:
            raise ValueError(f"alias table gives {normalize_place_name(script_name)!r} for {script_name!r}, expected {name!r}")
        provenance.append(make_row(
            level, entity_id, "name", source, URL, access_date, script_name, name,
            "Devanagari name mapped to Latin canonical name through the place-name alias table "
            "(names confirmed by GeoDashboard and the assignment)",
        ))
        provenance.append(make_row(
            level, entity_id, "code", source, URL, access_date, code, code,
            "administrative code taken as given (assignment); village code also checked against the GeoDashboard row",
        ))

    provenance.append(make_row(
        "village", area.VILLAGE_ID, "coordinates", area.ASSIGNMENT_SOURCE, area.ASSIGNMENT_URL, access_date,
        "29.1378° N, 77.7162° E (29.137756, 77.716220)",
        f"latitude={area.LATITUDE}, longitude={area.LONGITUDE} (EPSG:4326)",
        "decimal degrees, latitude and longitude stored separately; village reference point, not a parcel centroid",
    ))
    provenance.append(make_row(
        "village", area.VILLAGE_ID, "recorded_area_hectares", area.ASSIGNMENT_SOURCE, area.ASSIGNMENT_URL,
        access_date, "489.94 hectares (4.90 km²)", f"{area.RECORDED_AREA_HECTARES} hectare",
        "census area already in hectares; the km² figure is not stored",
    ))
    provenance.append(make_row(
        "village", area.VILLAGE_ID, "digitization_status", area.GEODASHBOARD_SOURCE, URL, access_date,
        ", ".join(row[5:19]),
        f"khatauni_digitized={flag(row, 6)}, bhunaksha_linked={flag(row, 10)}, georeferenced={flag(row, 11)}",
        "1 read as yes and 0 as no from the GeoDashboard village row",
    ))
    return rows, provenance


def main():
    raw_file = RAW_DIR / FOLDER / FILENAME
    if not raw_file.exists():
        print(f"FAILED: {raw_file} not found. Run: python -m scripts.extract.extract_geodashboard")
        sys.exit(1)

    row = find_village_row(raw_file.read_text(encoding="utf-8"))
    problems = check_geodashboard_row(row)
    if problems:
        for problem in problems:
            print("FAILED:", problem)
        sys.exit(1)

    access_date = get_access_date(area.GEODASHBOARD_SOURCE)
    rows, provenance = build_locations(row, access_date)
    write_csv_text(pd.DataFrame(rows, columns=COLUMNS), OUTPUT)
    total = replace_provenance({"state", "district", "tehsil", "village"}, provenance)
    print(f"Wrote {len(rows)} location rows to {OUTPUT}")
    print(f"Provenance file now has {total} rows")


if __name__ == "__main__":
    main()
