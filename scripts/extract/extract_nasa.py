import argparse
import sys

from scripts.common import RAW_DIR, already_downloaded, fetch, log_retrieval, save_raw

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = {
    "parameters": "T2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN",
    "community": "AG",
    "longitude": 77.7162,
    "latitude": 29.1378,
    "start": 20261001,
    "end": 20261031,
    "format": "JSON",
}
FOLDER = "nasa_power"
FILENAME = "nasa_power_daily_202610.json"


def print_summary(data):
    values = data.get("properties", {}).get("parameter", {})
    units = data.get("parameters", {})
    fill_value = data.get("header", {}).get("fill_value", -999)
    if not values:
        print("WARNING: the response has no parameter data. Check the raw file.")
        return
    print(f"Fill (missing) value declared by NASA: {fill_value}")
    for name, days in values.items():
        unit = units.get(name, {}).get("units", "not found in response")
        valid = [v for v in days.values() if v != fill_value]
        print(f"{name}: {len(days)} days, {len(days) - len(valid)} missing, units = {unit}")
        if valid:
            print(f"    min = {min(valid)}, max = {max(valid)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if already_downloaded(FOLDER, FILENAME, args.force):
        return

    print("Downloading NASA POWER daily data for October 2026...")
    response = fetch(URL, "NASA POWER", params=PARAMS)
    if response is None:
        print("FAILED: NASA POWER could not be downloaded. See data/raw/retrieval_log.csv")
        sys.exit(1)

    path = save_raw(FOLDER, FILENAME, response.content)
    log_retrieval("NASA POWER", response.url, "success", http_status=200,
                  saved_file=str(path.relative_to(RAW_DIR.parent.parent)))
    print(f"Saved raw file: {path}")
    print_summary(response.json())


if __name__ == "__main__":
    main()