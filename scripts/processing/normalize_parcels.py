import sys

import pandas as pd

from scripts import study_area as area
from scripts.common import RAW_DIR
from scripts.processing.files import PROCESSED_DIR, read_csv_text, write_csv_text
from scripts.processing.provenance import make_row, replace_provenance
from scripts.processing.rules import (
    clean_text, find_duplicates, make_parcel_id, normalize_area, normalize_khasra, normalize_khata,
)

INPUT = RAW_DIR / "bhulekh" / "bhulekh_manual_parcel.csv"
OUTPUT = PROCESSED_DIR / "parcels.csv"
SOURCE_NAME = "UP Bhulekh khatauni extract (unauthenticated copy)"
GEOMETRY_STATUS = "unavailable: no BhuNaksha geometry collected"
SELECTION_REASON = (
    "Khasra 798 was the first candidate. Its khatauni extract was retrieved and shows village code "
    "118661, so candidates 800 and 1361 were not needed."
)
COLUMNS = [
    "parcel_id", "khasra_no", "khata_no", "village_id", "area_value", "area_unit", "area_sqm",
    "geometry_wkt", "centroid_wkt", "geometry_status", "source_reference",
    "khasra_no_original", "khata_no_original", "old_khata_no", "gata_unique_code",
    "area_original", "area_original_unit", "land_revenue_rs", "document_status", "selection_reason",
]


def build_parcels(raw_rows):
    parcels = []
    provenance = []
    problems = []
    keys = []

    for raw in raw_rows:
        if raw["village_code"] != area.VILLAGE_CODE:
            problems.append(f"village_code {raw['village_code']!r} is not {area.VILLAGE_CODE}")
            continue
        khasra = normalize_khasra(raw["khasra_no_as_shown"])
        khata = normalize_khata(raw["khata_no_as_shown"])
        try:
            size = normalize_area(raw["gata_total_area_as_shown"], raw["area_unit_as_shown"])
        except ValueError as error:
            problems.append(f"Khasra {khasra}: area could not be read ({error})")
            continue
        if size["status"] != "ok":
            problems.append(f"Khasra {khasra}: area status is {size['status']}")
            continue

        parcel_id = make_parcel_id(raw["village_code"], khasra)
        keys.append((raw["village_code"], khasra))
        reference = (
            f"{SOURCE_NAME}; village {raw['village_code']}; Khasra {raw['khasra_no_as_shown']}; "
            f"retrieved {raw['retrieval_date']}; file {raw['evidence_file']}"
        )
        parcels.append({
            "parcel_id": parcel_id, "khasra_no": khasra, "khata_no": khata,
            "village_id": area.VILLAGE_ID, "area_value": size["area_ha"], "area_unit": "hectare",
            "area_sqm": size["area_sqm"], "geometry_wkt": "", "centroid_wkt": "",
            "geometry_status": GEOMETRY_STATUS, "source_reference": reference,
            "khasra_no_original": raw["khasra_no_as_shown"], "khata_no_original": raw["khata_no_as_shown"],
            "old_khata_no": clean_text(raw["old_khata_no"]), "gata_unique_code": clean_text(raw["gata_unique_code"]),
            "area_original": size["original_value"], "area_original_unit": size["original_unit"],
            "land_revenue_rs": clean_text(raw["land_revenue_rs"]), "document_status": raw["document_status"],
            "selection_reason": SELECTION_REASON,
        })

        date = raw["retrieval_date"]
        provenance.append(make_row(
            "parcel", parcel_id, "khasra_no", SOURCE_NAME, area.BHULEKH_URL, date,
            raw["khasra_no_as_shown"], khasra,
            "Devanagari digits converted to ASCII; whitespace around '/' removed; leading zeros kept",
        ))
        provenance.append(make_row(
            "parcel", parcel_id, "khata_no", SOURCE_NAME, area.BHULEKH_URL, date,
            raw["khata_no_as_shown"], khata,
            "Devanagari digits converted to ASCII; zero padding on an all-digit khata number removed",
        ))
        provenance.append(make_row(
            "parcel", parcel_id, "area", SOURCE_NAME, area.BHULEKH_URL, date,
            f"{size['original_value']} {size['original_unit']}",
            f"{size['area_ha']} hectare = {size['area_sqm']} sqm",
            "value parsed as a number; unit recognised as hectare; 1 hectare = 10,000 sqm; no bigha conversion applied",
        ))
        provenance.append(make_row(
            "parcel", parcel_id, "geometry", "UP BhuNaksha", "https://upbhunaksha.gov.in/", date,
            "", "NULL", "no parcel geometry was collected, so geometry and centroid are left empty",
        ))

    if find_duplicates(keys):
        problems.append(f"duplicate parcels found: {list(find_duplicates(keys))}")
    return parcels, provenance, problems


def main():
    if not INPUT.exists():
        print(f"FAILED: {INPUT} not found.")
        sys.exit(1)
    raw_rows = read_csv_text(INPUT).to_dict("records")
    parcels, provenance, problems = build_parcels(raw_rows)
    if problems:
        for problem in problems:
            print("FAILED:", problem)
        sys.exit(1)
    write_csv_text(pd.DataFrame(parcels, columns=COLUMNS), OUTPUT)
    total = replace_provenance({"parcel"}, provenance)
    print(f"Wrote {len(parcels)} parcel(s) to {OUTPUT}")
    for parcel in parcels:
        print(f"  {parcel['parcel_id']}: {parcel['area_value']} {parcel['area_unit']} = {parcel['area_sqm']} sqm; geometry {parcel['geometry_status']}")
    print(f"Provenance file now has {total} rows")


if __name__ == "__main__":
    main()
