import json
import sys

import numpy as np
import shapely
from pyproj import Transformer
from shapely import wkt
from shapely.geometry import LineString, Point, Polygon, mapping

from scripts import study_area as area
from scripts.common import RAW_DIR
from scripts.extract.extract_osm import FILENAME, FOLDER, QUERY_FILENAME, URL
from scripts.processing.files import PROCESSED_DIR, get_access_date, load_selected_parcel
from scripts.processing.provenance import make_row, replace_provenance
from scripts.processing.rules import clean_text, find_duplicates, normalize_highway

OUTPUT = PROCESSED_DIR / "infrastructure.geojson"
SOURCE = "OpenStreetMap Overpass"
TO_METRIC = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
ROAD_TYPES = ("motorway", "trunk", "primary", "secondary", "tertiary")
ALIAS_NOTE = "alternate name NH-58 comes from the Heuro assignment; OSM only has ref=NH334"


def classify(tags):
    if tags.get("railway") in ("station", "halt"):
        return "railway_station", tags["railway"]
    if tags.get("railway") == "rail":
        return "railway_line", "rail"
    if tags.get("highway") in ROAD_TYPES:
        return "road", tags["highway"]
    if tags.get("waterway") == "canal":
        return "canal", "canal"
    if tags.get("waterway") in ("river", "stream", "drain"):
        return "water_body", "waterway=" + tags["waterway"]
    if tags.get("natural") == "water":
        return "water_body", "natural=water"
    return None, None


def element_geometry(element, tags):
    if element["type"] == "node":
        return Point(element["lon"], element["lat"])
    points = [(p["lon"], p["lat"]) for p in element.get("geometry", [])]
    if len(points) < 2:
        return None
    closed = points[0] == points[-1] and len(points) >= 4
    if closed and ("building" in tags or tags.get("natural") == "water"):
        return Polygon(points)
    return LineString(points)


def to_metric(geometry):
    def convert(coords):
        x, y = TO_METRIC.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])
    return shapely.transform(geometry, convert)


def reference_geometry(parcel):
    if parcel["geometry_wkt"]:
        return wkt.loads(parcel["geometry_wkt"]), "parcel_boundary_to_feature"
    return Point(area.LONGITUDE, area.LATITUDE), "village_point_to_feature"


def display_name(name, ref, subtype, osm_type, osm_id):
    if name and ref:
        return f"{name} ({ref})"
    if name or ref:
        return name or ref
    return f"unnamed {subtype} ({osm_type} {osm_id})"


def build_infrastructure(elements, reference, method, access_date, osm_timestamp):
    features, provenance, warnings = [], [], []
    duplicates = find_duplicates([(e["type"], e["id"]) for e in elements])
    if duplicates:
        warnings.append(f"{len(duplicates)} duplicate OSM element(s) found; first copy kept")
    reference_metric = to_metric(reference)
    seen = set()
    skipped = {"unsupported or empty geometry": 0, "not an infrastructure type": 0}

    for element in elements:
        key = (element["type"], element["id"])
        if key in seen:
            continue
        seen.add(key)
        tags = element.get("tags", {})
        asset_type, subtype = classify(tags)
        if asset_type is None:
            skipped["not an infrastructure type"] += 1
            continue
        geometry = element_geometry(element, tags) if element["type"] != "relation" else None
        if geometry is None or geometry.is_empty or not geometry.is_valid:
            skipped["unsupported or empty geometry"] += 1
            continue

        osm_type, osm_id = element["type"], element["id"]
        asset_id = f"OSM_{osm_type}_{osm_id}"
        name = clean_text(tags.get("name"))
        ref = clean_text(tags.get("ref"))
        alternate = ""
        if asset_type == "road" and ref:
            ref, alt = normalize_highway(ref)
            alternate = alt or ""
        group = ref if (asset_type == "road" and ref) else (name or asset_id)
        distance = round(reference_metric.distance(to_metric(geometry)), 1)
        point = geometry.representative_point()
        reference_text = (
            f"OpenStreetMap via Overpass API ({URL}); query file {QUERY_FILENAME}; "
            f"OSM data timestamp {osm_timestamp}; retrieved {access_date}"
        )
        properties = {
            "asset_id": asset_id, "asset_type": asset_type, "subtype": subtype, "name": name,
            "name_hi": clean_text(tags.get("name:hi")), "ref": ref, "alternate_name": alternate,
            "display_name": display_name(name, ref, subtype, osm_type, osm_id), "feature_group": group,
            "osm_type": osm_type, "osm_id": osm_id, "latitude": round(point.y, 6),
            "longitude": round(point.x, 6), "distance_from_parcel_m": distance,
            "distance_method": method, "osm_tags": tags, "source_reference": reference_text,
        }
        features.append({"type": "Feature", "geometry": mapping(geometry), "properties": properties})

        tag_text = "; ".join(f"{k}={v}" for k, v in tags.items())
        provenance.append(make_row(
            "infrastructure", asset_id, "asset_type", SOURCE, URL, access_date, tag_text,
            f"{asset_type} ({subtype})",
            "OSM tag mapping: highway to road; railway station/halt to railway_station; railway=rail to railway_line; "
            "waterway=canal to canal; other waterway or natural=water to water_body",
        ))
        if asset_type == "road" and tags.get("ref"):
            provenance.append(make_row(
                "infrastructure", asset_id, "ref", f"{SOURCE}; {area.ASSIGNMENT_SOURCE}", URL, access_date,
                f"ref={tags['ref']}", f"{ref}" + (f" (alt {alternate})" if alternate else ""),
                "highway ref written as NH-<number>; " + (ALIAS_NOTE if alternate else "no alias applies"),
            ))
        provenance.append(make_row(
            "infrastructure", asset_id, "geometry", SOURCE, URL, access_date,
            f"OSM {osm_type} {osm_id}", f"{geometry.geom_type} in EPSG:4326",
            "OSM longitude/latitude kept as EPSG:4326; closed building or water ways stored as polygons, others as lines",
        ))
        provenance.append(make_row(
            "infrastructure", asset_id, "distance_from_parcel_m", SOURCE, URL, access_date,
            "", f"{distance} m",
            f"{method}: shortest distance between the reference geometry and the feature, "
            "measured in metres after projecting both to EPSG:32643 (UTM zone 43N)",
        ))

    for reason, count in skipped.items():
        if count:
            warnings.append(f"{count} element(s) skipped: {reason}")
    features.sort(key=lambda feature: feature["properties"]["distance_from_parcel_m"])
    return features, provenance, warnings


def main():
    raw_file = RAW_DIR / FOLDER / FILENAME
    if not raw_file.exists():
        print(f"FAILED: {raw_file} not found. Run: python -m scripts.extract.extract_osm")
        sys.exit(1)
    try:
        parcel = load_selected_parcel()
    except (FileNotFoundError, ValueError) as error:
        print("FAILED:", error)
        sys.exit(1)

    data = json.loads(raw_file.read_text(encoding="utf-8"))
    reference, method = reference_geometry(parcel)
    features, provenance, warnings = build_infrastructure(
        data.get("elements", []), reference, method,
        get_access_date(SOURCE), data.get("osm3s", {}).get("timestamp_osm_base", "not given"),
    )
    if not features:
        print("FAILED: no infrastructure features could be built")
        sys.exit(1)
    for warning in warnings:
        print("WARNING:", warning)

    collection = {"type": "FeatureCollection", "features": features}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(collection, ensure_ascii=False, indent=1), encoding="utf-8")
    total = replace_provenance({"infrastructure"}, provenance)

    print(f"Wrote {len(features)} features to {OUTPUT}")
    print(f"Distance method: {method}")
    nearest = {}
    for feature in features:
        nearest.setdefault(feature["properties"]["asset_type"], feature["properties"])
    for asset_type, props in nearest.items():
        print(f"  nearest {asset_type}: {props['display_name']} at {props['distance_from_parcel_m']} m")
    print(f"Provenance file now has {total} rows")


if __name__ == "__main__":
    main()
