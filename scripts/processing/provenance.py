import hashlib

import pandas as pd

from scripts.processing.files import PROCESSED_DIR, read_csv_text, write_csv_text

PROVENANCE_FILE = PROCESSED_DIR / "provenance.csv"
COLUMNS = [
    "provenance_id", "entity_type", "entity_id", "field_name", "source_name",
    "source_url", "access_date", "original_value", "normalized_value", "transformation_rule",
]


def make_row(entity_type, entity_id, field_name, source_name, source_url,
             access_date, original_value, normalized_value, rule):
    key = f"{entity_type}|{entity_id}|{field_name}|{source_name}"
    return {
        "provenance_id": "PV_" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:10],
        "entity_type": entity_type,
        "entity_id": entity_id,
        "field_name": field_name,
        "source_name": source_name,
        "source_url": source_url,
        "access_date": access_date,
        "original_value": original_value,
        "normalized_value": normalized_value,
        "transformation_rule": rule,
    }


def replace_provenance(entity_types, rows):
    kept = []
    if PROVENANCE_FILE.exists():
        old = read_csv_text(PROVENANCE_FILE)
        kept = old[~old["entity_type"].isin(entity_types)].to_dict("records")
    combined = pd.DataFrame(kept + rows, columns=COLUMNS)
    combined = combined.drop_duplicates(subset="provenance_id", keep="last")
    write_csv_text(combined, PROVENANCE_FILE)
    return len(combined)
