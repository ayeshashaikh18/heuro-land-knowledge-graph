import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
LOG_FILE = RAW_DIR / "retrieval_log.csv"
HEADERS = {"User-Agent": "heuro-land-knowledge-graph/0.1 (student internship assignment)"}
LOG_COLUMNS = ["access_time_utc", "source", "url", "status", "http_status", "saved_file", "note"]
RETRY_STATUS = (429, 500, 502, 503, 504)


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log_retrieval(source, url, status, http_status="", saved_file="", note=""):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    is_new = not LOG_FILE.exists()
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(LOG_COLUMNS)
        writer.writerow([now_utc(), source, url, status, http_status, saved_file, note])


def fetch(url, source, method="GET", params=None, data=None, retries=3, timeout=120):
    error_note = ""
    http_status = ""
    for attempt in range(1, retries + 1):
        try:
            response = requests.request(
                method, url, params=params, data=data, headers=HEADERS, timeout=timeout
            )
        except requests.RequestException as error:
            error_note = str(error)
            http_status = ""
            print(f"  attempt {attempt}/{retries} failed: {error_note}")
        else:
            if response.status_code == 200:
                return response
            http_status = response.status_code
            error_note = f"HTTP {response.status_code}"
            print(f"  attempt {attempt}/{retries} failed: {error_note}")
            if response.status_code not in RETRY_STATUS:
                break
        if attempt < retries:
            time.sleep(10 * attempt)
    log_retrieval(source, url, "failed", http_status=http_status, note=error_note)
    return None


def save_raw(folder, filename, content):
    path = RAW_DIR / folder / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def already_downloaded(folder, filename, force):
    path = RAW_DIR / folder / filename
    if path.exists() and not force:
        print(f"Already downloaded: {path}\nUse --force to download again.")
        return True
    return False