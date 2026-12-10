import json

from scripts.common import RAW_DIR

path = RAW_DIR / "osm" / "osm_overpass_5km.json"
data = json.loads(path.read_text(encoding="utf-8"))

print("Waterways and water bodies:")
for element in data["elements"]:
    tags = element.get("tags", {})
    if "waterway" in tags or tags.get("natural") == "water":
        print(element["type"], element["id"], tags)

print()
print("Railway stations:")
for element in data["elements"]:
    tags = element.get("tags", {})
    if tags.get("railway") in ("station", "halt"):
        print(element["type"], element["id"], tags)