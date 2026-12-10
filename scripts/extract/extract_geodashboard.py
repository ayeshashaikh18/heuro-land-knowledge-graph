import argparse
import re
import sys

from scripts.common import RAW_DIR, already_downloaded, fetch, log_retrieval, save_raw

URL = "https://upbhulekh.gov.in/GeoDashboard/public_report?distCode=138&tehsilCode=00732"
FOLDER = "geodashboard"
FILENAME = "geodashboard_meerut_sardhana.html"
VILLAGE_CODE = "118661"


def find_village_row(html):
    for row in re.findall(r"<tr.*?</tr>", html, re.DOTALL):
        if re.search(r"\b" + VILLAGE_CODE + r"\b", row):
            text = re.sub(r"<[^>]+>", "|", row)
            return [cell.strip() for cell in text.split("|") if cell.strip()]
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if already_downloaded(FOLDER, FILENAME, args.force):
        return

    print("Downloading GeoDashboard report...")
    response = fetch(URL, "UP GeoDashboard")
    if response is None:
        print("FAILED: GeoDashboard could not be downloaded. See data/raw/retrieval_log.csv")
        sys.exit(1)

    path = save_raw(FOLDER, FILENAME, response.content)
    log_retrieval("UP GeoDashboard", URL, "success", http_status=200,
                  saved_file=str(path.relative_to(RAW_DIR.parent.parent)))
    print(f"Saved raw file: {path}")

    row = find_village_row(response.text)
    if row is None:
        print(f"WARNING: village code {VILLAGE_CODE} was not found in the report.")
    else:
        print(f"Row for village code {VILLAGE_CODE}:")
        print(row)


if __name__ == "__main__":
    main()