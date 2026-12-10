import argparse
import sys
from collections import Counter

from scripts.common import RAW_DIR, already_downloaded, fetch, log_retrieval, save_raw

URL = "https://overpass-api.de/api/interpreter"
FOLDER = "osm"
FILENAME = "osm_overpass_5km.json"
QUERY_FILENAME = "osm_overpass_5km_query.txt"
LAT = 29.137756
LON = 77.716220
RADIUS_M = 5000

QUERY = f"""[out:json][timeout:90];
(
  way(around:{RADIUS_M},{LAT},{LON})["highway"~"motorway|trunk|primary|secondary|tertiary"];
  way(around:{RADIUS_M},{LAT},{LON})["railway"="rail"];
  nwr(around:{RADIUS_M},{LAT},{LON})["railway"~"station|halt"];
  way(around:{RADIUS_M},{LAT},{LON})["waterway"~"canal|drain|river|stream"];
  way(around:{RADIUS_M},{LAT},{LON})["natural"="water"];
);
out geom tags;
"""


def category(tags):
    if "highway" in tags:
        return "road"
    if tags.get("railway") in ("station", "halt"):
        return "railway station"
    if "railway" in tags:
        return "railway line"
    if "waterway" in tags:
        return "waterway (" + tags["waterway"] + ")"
    return "water body"


def print_summary(data):
    elements = data.get("elements", [])
    print(f"OSM data timestamp: {data.get('osm3s', {}).get('timestamp_osm_base', 'not found')}")
    print(f"Total features: {len(elements)}")
    counts = Counter(category(e.get("tags", {})) for e in elements)
    for name, count in counts.items():
        print(f"  {name}: {count}")
    print("Highways with a ref / old_ref tag:")
    for e in elements:
        tags = e.get("tags", {})
        if "highway" in tags and ("ref" in tags or "old_ref" in tags):
            print(f"  way {e['id']}: name={tags.get('name')} ref={tags.get('ref')} old_ref={tags.get('old_ref')}")
    print("Railway stations:")
    for e in elements:
        tags = e.get("tags", {})
        if tags.get("railway") in ("station", "halt"):
            print(f"  {e['type']} {e['id']}: {tags.get('name')} ({tags.get('ref')})")
    print("Named waterways:")
    for e in elements:
        tags = e.get("tags", {})
        if "waterway" in tags and "name" in tags:
            print(f"  way {e['id']}: {tags['name']} [{tags['waterway']}]")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if already_downloaded(FOLDER, FILENAME, args.force):
        return

    print(f"Querying Overpass API ({RADIUS_M} m around {LAT}, {LON})...")
    response = fetch(URL, "OpenStreetMap Overpass", method="POST", data={"data": QUERY})
    if response is None:
        print("FAILED: OSM data could not be downloaded. See data/raw/retrieval_log.csv")
        sys.exit(1)

    path = save_raw(FOLDER, FILENAME, response.content)
    save_raw(FOLDER, QUERY_FILENAME, QUERY.encode("utf-8"))
    log_retrieval("OpenStreetMap Overpass", URL, "success", http_status=200,
                  saved_file=str(path.relative_to(RAW_DIR.parent.parent)),
                  note=f"POST query saved as {QUERY_FILENAME}")
    print(f"Saved raw file: {path}")
    print_summary(response.json())


if __name__ == "__main__":
    main()