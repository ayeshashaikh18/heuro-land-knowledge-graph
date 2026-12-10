import sys

import pandas as pd

from scripts.common import RAW_DIR
from scripts.processing.files import PROCESSED_DIR, read_csv_text, write_csv_text
from scripts.processing.provenance import make_row, replace_provenance
from scripts.processing.rules import (
    clean_text, detect_script, find_duplicates, make_owner_id, make_parcel_id, normalize_area,
    normalize_khasra, owner_identity_key, parse_owner_text, parse_share,
)

PARCEL_INPUT = RAW_DIR / "bhulekh" / "bhulekh_manual_parcel.csv"
OWNER_INPUT = RAW_DIR / "bhulekh" / "bhulekh_manual_owners.csv"
OWNERS_OUTPUT = PROCESSED_DIR / "owners.csv"
LINKS_OUTPUT = PROCESSED_DIR / "parcel_owners.csv"
SOURCE_NAME = "UP Bhulekh khatauni extract (unauthenticated copy)"
SOURCE_URL = "https://upbhulekh.gov.in/"
TOLERANCE = 1e-6
OWNER_COLUMNS = [
    "owner_id", "owner_name", "owner_name_script", "owner_type", "relation_text",
    "residence_text", "is_minor", "age_text", "source_reference",
]
LINK_COLUMNS = [
    "parcel_id", "owner_id", "serial_no", "share_numerator", "share_denominator",
    "share_area_ha", "share_area_sqm", "ownership_note", "source_reference",
]


def read_shares(owner_rows, unit):
    entries = []
    problems = []
    for raw in owner_rows:
        serial = raw["serial_no"]
        if not clean_text(raw["owner_text_as_shown"]):
            problems.append(f"serial {serial}: owner_text_as_shown is empty")
            continue
        try:
            numerator, denominator = parse_share(raw["share_text"])
            size = normalize_area(raw["share_area_ha_as_shown"], unit)
        except ValueError as error:
            problems.append(f"serial {serial}: {error}")
            continue
        if size["status"] != "ok":
            problems.append(f"serial {serial}: area status is {size['status']}")
            continue
        entries.append((raw, numerator, denominator, size))
    return entries, problems


def check_shares(entries, total_ha):
    if not entries:
        return ["no owner rows found"]
    problems = []
    serials = [entry[0]["serial_no"] for entry in entries]
    if find_duplicates(serials):
        problems.append(f"repeated serial numbers: {list(find_duplicates(serials))}")
    denominators = {entry[2] for entry in entries}
    if len(denominators) != 1:
        return problems + [f"shares use different denominators: {sorted(denominators)}"]
    denominator = denominators.pop()
    if sum(entry[1] for entry in entries) != denominator:
        problems.append(f"share numerators add up to {sum(entry[1] for entry in entries)}, expected {denominator}")
    if abs(sum(entry[3]["area_ha"] for entry in entries) - total_ha) > TOLERANCE:
        problems.append("owner areas do not add up to the recorded parcel area")
    for raw, numerator, _, size in entries:
        if abs(size["area_ha"] - numerator / denominator * total_ha) > TOLERANCE:
            problems.append(f"serial {raw['serial_no']}: area does not match its share of the parcel")
    return problems


def build_owners(owner_rows, parcel_row):
    khasra = normalize_khasra(parcel_row["khasra_no_as_shown"])
    parcel_id = make_parcel_id(parcel_row["village_code"], khasra)
    unit = parcel_row["area_unit_as_shown"]
    total = normalize_area(parcel_row["gata_total_area_as_shown"], unit)
    if total["status"] != "ok":
        return [], [], [], [f"parcel area status is {total['status']}"]

    entries, problems = read_shares(owner_rows, unit)
    if problems:
        return [], [], [], problems
    problems = check_shares(entries, total["area_ha"])
    if problems:
        return [], [], [], problems

    parsed = [parse_owner_text(entry[0]["owner_text_as_shown"]) for entry in entries]
    keys = [owner_identity_key(p["name"], p["relation_text"], p["residence_text"]) for p in parsed]
    duplicates = find_duplicates(keys)
    owners, links, provenance, warnings = [], [], [], []

    for index, (entry, person) in enumerate(zip(entries, parsed)):
        raw, numerator, denominator, size = entry
        serial = raw["serial_no"]
        key = keys[index]
        if key in duplicates:
            warnings.append(f"serial {serial}: same name, relation and residence as another owner; kept separate")
            key = f"{key}|serial{serial}"
        owner_id = make_owner_id(key)
        reference = f"{SOURCE_NAME}; Khasra {khasra}; serial {serial}; retrieved {raw['retrieval_date']}"
        owner_type = "individual" if person["relation_text"] else ""
        owners.append({
            "owner_id": owner_id, "owner_name": person["name"],
            "owner_name_script": detect_script(person["name"]), "owner_type": owner_type,
            "relation_text": person["relation_text"], "residence_text": person["residence_text"],
            "is_minor": "yes" if person["is_minor"] else "no", "age_text": person["age_text"],
            "source_reference": reference,
        })
        links.append({
            "parcel_id": parcel_id, "owner_id": owner_id, "serial_no": serial,
            "share_numerator": numerator, "share_denominator": denominator,
            "share_area_ha": size["area_ha"], "share_area_sqm": size["area_sqm"],
            "ownership_note": "khatedar share as recorded in the khatauni", "source_reference": reference,
        })
        date = raw["retrieval_date"]
        provenance.append(make_row(
            "owner", owner_id, "owner_name", SOURCE_NAME, SOURCE_URL, date,
            raw["owner_text_as_shown"], person["name"],
            "text split on '/' into name, father/husband and residence; whitespace collapsed; "
            "honorifics kept; minor marker removed from the name and stored as is_minor",
        ))
        provenance.append(make_row(
            "parcel_owner", f"{parcel_id}|{owner_id}", "share", SOURCE_NAME, SOURCE_URL, date,
            f"{raw['share_text']} ; {raw['share_area_ha_as_shown']} {unit}",
            f"{numerator}/{denominator} ; {size['area_ha']} hectare = {size['area_sqm']} sqm",
            "share parsed as numerator/denominator; area unit recognised as hectare and converted at 10,000 sqm per hectare",
        ))
    return owners, links, provenance, warnings


def main():
    for path in (PARCEL_INPUT, OWNER_INPUT):
        if not path.exists():
            print(f"FAILED: {path} not found.")
            sys.exit(1)
    parcel_rows = read_csv_text(PARCEL_INPUT).to_dict("records")
    if len(parcel_rows) != 1:
        print(f"FAILED: expected exactly one parcel row, found {len(parcel_rows)}")
        sys.exit(1)
    owner_rows = read_csv_text(OWNER_INPUT).to_dict("records")

    owners, links, provenance, messages = build_owners(owner_rows, parcel_rows[0])
    if not owners:
        for message in messages:
            print("FAILED:", message)
        sys.exit(1)
    for message in messages:
        print("WARNING:", message)

    write_csv_text(pd.DataFrame(owners, columns=OWNER_COLUMNS), OWNERS_OUTPUT)
    write_csv_text(pd.DataFrame(links, columns=LINK_COLUMNS), LINKS_OUTPUT)
    total = replace_provenance({"owner", "parcel_owner"}, provenance)
    minors = sum(1 for owner in owners if owner["is_minor"] == "yes")
    print(f"Wrote {len(owners)} owners ({minors} marked as minors) to {OWNERS_OUTPUT}")
    print(f"Wrote {len(links)} parcel-owner links to {LINKS_OUTPUT}")
    print(f"Checks passed: shares add up to {links[0]['share_denominator']}/{links[0]['share_denominator']} and owner areas add up to the parcel area")
    print(f"Provenance file now has {total} rows")


if __name__ == "__main__":
    main()
