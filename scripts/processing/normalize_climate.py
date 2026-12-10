import json
import sys
from datetime import datetime

import pandas as pd
import requests

from scripts.common import RAW_DIR
from scripts.extract.extract_nasa import FILENAME, FOLDER, PARAMS, URL
from scripts.processing.files import PROCESSED_DIR, get_access_date, load_selected_parcel, write_csv_text
from scripts.processing.provenance import make_row, replace_provenance
from scripts.processing.rules import NASA_FILL_VALUE, find_duplicates, mj_to_kwh, nasa_value_or_none

OUTPUT = PROCESSED_DIR / "climate_observations.csv"
SOURCE = "NASA POWER"
EXPECTED_UNITS = {"T2M": "C", "PRECTOTCORR": "mm/day", "ALLSKY_SFC_SW_DWN": "MJ/m^2/day"}
VALID_RANGE = {"T2M": (-90.0, 60.0), "PRECTOTCORR": (0.0, 1000.0), "ALLSKY_SFC_SW_DWN": (0.0, 45.0)}
COORDINATE_BASIS = "NASA POWER grid cell for the request point; not measured at the parcel"
COLUMNS = [
    "observation_id", "parcel_id", "source", "observation_date", "temp_c", "precip_mm",
    "solar_kwh_m2", "ndvi", "land_cover", "elevation_m", "solar_mj_m2_original",
    "latitude", "longitude", "coordinate_basis", "quality_note", "source_reference",
]


def read_value(name, raw_value, fill_value):
    try:
        value = nasa_value_or_none(raw_value, fill_value)
    except (TypeError, ValueError):
        return None, "not a number"
    if value is None:
        return None, "NASA fill value"
    low, high = VALID_RANGE[name]
    if not low <= value <= high:
        return None, f"outside the plausible range {low} to {high}"
    return value, ""


def build_climate(data, parcel_id, access_date, source_url):
    try:
        series = data["properties"]["parameter"]
        fill_value = data["header"].get("fill_value", NASA_FILL_VALUE)
    except KeyError as error:
        return [], [], [f"response is missing {error}"]
    units = {name: info.get("units", "") for name, info in data.get("parameters", {}).items()}

    problems = []
    for name, expected in EXPECTED_UNITS.items():
        if name not in series:
            problems.append(f"{name} is not in the response")
        elif units.get(name) != expected:
            problems.append(f"{name} units are {units.get(name)!r}, expected {expected!r}")
    if problems:
        return [], [], problems

    latitude, longitude = PARAMS["latitude"], PARAMS["longitude"]
    rows, provenance, keys = [], [], []
    for day in sorted({day for values in series.values() for day in values}):
        try:
            date = datetime.strptime(day, "%Y%m%d").date().isoformat()
        except ValueError:
            problems.append(f"date key {day!r} is not YYYYMMDD")
            continue

        raw = {name: series[name].get(day) for name in EXPECTED_UNITS}
        clean, notes = {}, []
        for name in EXPECTED_UNITS:
            clean[name], reason = read_value(name, raw[name], fill_value)
            if reason:
                notes.append(f"{name} missing ({reason})")

        observation_id = "OBS_NASA_POWER_" + day
        keys.append((parcel_id, SOURCE, date))
        reference = f"{SOURCE} daily point API; request {source_url}; retrieved {access_date}"
        solar = mj_to_kwh(clean["ALLSKY_SFC_SW_DWN"])
        rows.append({
            "observation_id": observation_id, "parcel_id": parcel_id, "source": SOURCE,
            "observation_date": date, "temp_c": clean["T2M"], "precip_mm": clean["PRECTOTCORR"],
            "solar_kwh_m2": solar, "ndvi": "", "land_cover": "", "elevation_m": "",
            "solar_mj_m2_original": clean["ALLSKY_SFC_SW_DWN"],
            "latitude": latitude, "longitude": longitude, "coordinate_basis": COORDINATE_BASIS,
            "quality_note": "; ".join(notes), "source_reference": reference,
        })

        fields = [
            ("temp_c", "T2M", clean["T2M"], "degrees Celsius kept as given"),
            ("precip_mm", "PRECTOTCORR", clean["PRECTOTCORR"], "mm/day kept as given; a daily value is one day's rainfall"),
            ("solar_kwh_m2", "ALLSKY_SFC_SW_DWN", solar, "MJ/m^2/day divided by 3.6 to get kWh/m^2/day"),
        ]
        for field, name, value, rule in fields:
            if name == "ALLSKY_SFC_SW_DWN":
                original = f"{raw[name]} MJ/m^2/day"
            else:
                original = f"{raw[name]} {EXPECTED_UNITS[name]}"
            normalized = "NULL" if value is None else str(value)
            if value is None:
                rule = "value rejected and stored as NULL (NASA fill value, non-numeric or implausible)"
            provenance.append(make_row(
                "climate_observation", observation_id, field, SOURCE, source_url,
                access_date, original, normalized, rule,
            ))

    if find_duplicates(keys):
        problems.append(f"duplicate observations found: {list(find_duplicates(keys))[:3]}")
    return rows, provenance, problems


def main():
    raw_file = RAW_DIR / FOLDER / FILENAME
    if not raw_file.exists():
        print(f"FAILED: {raw_file} not found. Run: python -m scripts.extract.extract_nasa")
        sys.exit(1)
    try:
        parcel = load_selected_parcel()
    except (FileNotFoundError, ValueError) as error:
        print("FAILED:", error)
        sys.exit(1)

    data = json.loads(raw_file.read_text(encoding="utf-8"))
    source_url = requests.Request("GET", URL, params=PARAMS).prepare().url
    access_date = get_access_date(SOURCE)
    rows, provenance, problems = build_climate(data, parcel["parcel_id"], access_date, source_url)
    if problems:
        for problem in problems:
            print("FAILED:", problem)
        sys.exit(1)

    days_asked = (datetime.strptime(str(PARAMS["end"]), "%Y%m%d") - datetime.strptime(str(PARAMS["start"]), "%Y%m%d")).days + 1
    if len(rows) != days_asked:
        print(f"WARNING: expected {days_asked} days, found {len(rows)}")

    write_csv_text(pd.DataFrame(rows, columns=COLUMNS), OUTPUT)
    total = replace_provenance({"climate_observation"}, provenance)
    print(f"Wrote {len(rows)} daily observations to {OUTPUT}")
    for column in ("temp_c", "precip_mm", "solar_kwh_m2"):
        values = [row[column] for row in rows if row[column] is not None]
        print(f"  {column}: {len(values)} valid, {len(rows) - len(values)} missing"
              + (f", min {min(values)}, max {max(values)}" if values else ""))
    print("  ndvi, land_cover, elevation_m: left empty (no real observations collected)")
    print(f"Provenance file now has {total} rows")


if __name__ == "__main__":
    main()
