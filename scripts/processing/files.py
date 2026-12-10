import csv

import pandas as pd

from scripts.common import LOG_FILE, PROJECT_ROOT

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def read_csv_text(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def write_csv_text(dataframe, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(path, index=False, encoding="utf-8-sig")


def get_access_date(source):
    if not LOG_FILE.exists():
        return ""
    access_date = ""
    with open(LOG_FILE, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["source"] == source and row["status"] == "success":
                access_date = row["access_time_utc"][:10]
    return access_date


def load_selected_parcel():
    path = PROCESSED_DIR / "parcels.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python -m scripts.processing.normalize_parcels")
    rows = read_csv_text(path).to_dict("records")
    if len(rows) != 1:
        raise ValueError(f"expected exactly one selected parcel in {path}, found {len(rows)}")
    return rows[0]
