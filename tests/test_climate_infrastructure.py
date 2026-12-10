# All coordinates, values and OSM elements below are SYNTHETIC test data written for these tests.
# They are not real NASA or OpenStreetMap records.
import pytest
from shapely.geometry import Point, Polygon

from scripts import study_area as area
from scripts.processing.normalize_climate import build_climate
from scripts.processing.normalize_infrastructure import (
    build_infrastructure, classify, display_name, reference_geometry,
)

LAT, LON = area.LATITUDE, area.LONGITUDE


def nasa_data(t2m, rain, solar, units=None):
    days = ["20000101", "20000102", "20000103"]
    return {
        "header": {"fill_value": -999.0},
        "parameters": units or {
            "T2M": {"units": "C"}, "PRECTOTCORR": {"units": "mm/day"},
            "ALLSKY_SFC_SW_DWN": {"units": "MJ/m^2/day"},
        },
        "properties": {"parameter": {
            "T2M": dict(zip(days, t2m)),
            "PRECTOTCORR": dict(zip(days, rain)),
            "ALLSKY_SFC_SW_DWN": dict(zip(days, solar)),
        }},
    }


def run_climate(data):
    return build_climate(data, "P_TEST", "2000-01-02", "http://example.test/api")


def test_climate_rows_are_built_from_valid_data():
    rows, provenance, problems = run_climate(nasa_data([20.0, 21.0, 22.0], [0.0, 5.5, 1.0], [3.6, 7.2, 10.8]))
    assert problems == []
    assert len(rows) == 3
    assert rows[0]["observation_date"] == "2000-01-01"
    assert rows[0]["solar_kwh_m2"] == 1.0
    assert rows[1]["solar_kwh_m2"] == 2.0
    assert rows[0]["precip_mm"] == 0.0
    assert rows[0]["ndvi"] == "" and rows[0]["land_cover"] == "" and rows[0]["elevation_m"] == ""
    assert len(provenance) == 9


def test_climate_sentinel_becomes_missing_not_a_measurement():
    rows, provenance, _ = run_climate(nasa_data([-999.0, 21.0, 22.0], [0.0, -999.0, 1.0], [3.6, 7.2, -999.0]))
    assert rows[0]["temp_c"] is None
    assert rows[1]["precip_mm"] is None
    assert rows[2]["solar_kwh_m2"] is None
    assert "T2M missing" in rows[0]["quality_note"]
    missing = [row for row in provenance if row["normalized_value"] == "NULL"]
    assert len(missing) == 3
    assert missing[0]["original_value"].startswith("-999")


def test_climate_implausible_value_is_rejected():
    rows, _, _ = run_climate(nasa_data([20.0, 500.0, 22.0], [0.0, 1.0, -3.0], [3.6, 7.2, 10.8]))
    assert rows[1]["temp_c"] is None
    assert rows[2]["precip_mm"] is None
    assert "plausible range" in rows[1]["quality_note"]


def test_climate_wrong_solar_unit_is_refused():
    units = {
        "T2M": {"units": "C"}, "PRECTOTCORR": {"units": "mm/day"},
        "ALLSKY_SFC_SW_DWN": {"units": "kW-hr/m^2/day"},
    }
    rows, _, problems = run_climate(nasa_data([20.0] * 3, [0.0] * 3, [3.0] * 3, units))
    assert rows == []
    assert "ALLSKY_SFC_SW_DWN" in problems[0]


def test_climate_missing_parameter_is_reported():
    data = nasa_data([20.0] * 3, [0.0] * 3, [3.0] * 3)
    del data["properties"]["parameter"]["T2M"]
    assert run_climate(data)[2]


def test_climate_original_value_kept_in_provenance():
    _, provenance, _ = run_climate(nasa_data([20.5, 21.0, 22.0], [0.0, 1.0, 2.0], [3.6, 7.2, 10.8]))
    originals = {row["original_value"] for row in provenance if row["field_name"] == "solar_kwh_m2"}
    assert "3.6 MJ/m^2/day" in originals


def test_classify_osm_tags():
    assert classify({"highway": "trunk"}) == ("road", "trunk")
    assert classify({"highway": "residential"}) == (None, None)
    assert classify({"railway": "station"}) == ("railway_station", "station")
    assert classify({"railway": "rail"}) == ("railway_line", "rail")
    assert classify({"waterway": "canal"}) == ("canal", "canal")
    assert classify({"waterway": "drain"}) == ("water_body", "waterway=drain")
    assert classify({"natural": "water"}) == ("water_body", "natural=water")


def test_display_name_for_unnamed_features():
    assert display_name("", "", "canal", "way", 5) == "unnamed canal (way 5)"
    assert display_name("Test Road", "NH-334", "trunk", "way", 5) == "Test Road (NH-334)"
    assert display_name("", "NH-334", "trunk", "way", 5) == "NH-334"


def way(osm_id, tags, points):
    return {"type": "way", "id": osm_id, "tags": tags, "geometry": [{"lat": a, "lon": b} for a, b in points]}


def run_infrastructure(elements, reference=None, method="village_point_to_feature"):
    reference = reference or Point(LON, LAT)
    return build_infrastructure(elements, reference, method, "2000-01-02", "2000-01-01T00:00:00Z")


def test_distance_is_in_metres_and_uses_nearest_point_on_line():
    line = way(1, {"highway": "trunk", "ref": "NH334"}, [(LAT - 0.05, LON + 0.01), (LAT + 0.05, LON + 0.01)])
    features, _, _ = run_infrastructure([line])
    assert features[0]["properties"]["distance_from_parcel_m"] == pytest.approx(973.5, abs=3)


def test_highway_alias_and_group_for_national_highway():
    line = way(1, {"highway": "trunk", "ref": "NH334"}, [(LAT, LON + 0.01), (LAT + 0.01, LON + 0.01)])
    props = run_infrastructure([line])[0][0]["properties"]
    assert props["ref"] == "NH-334"
    assert props["alternate_name"] == "NH-58"
    assert props["feature_group"] == "NH-334"
    assert props["osm_tags"]["ref"] == "NH334"


def test_district_road_gets_no_national_highway_alias():
    line = way(2, {"highway": "secondary", "ref": "MDR101W"}, [(LAT, LON + 0.02), (LAT + 0.01, LON + 0.02)])
    props = run_infrastructure([line])[0][0]["properties"]
    assert props["ref"] == "MDR101W"
    assert props["alternate_name"] == ""


def test_station_node_and_canal_without_name():
    station = {"type": "node", "id": 3, "lat": LAT, "lon": LON + 0.01, "tags": {"railway": "station", "name": "Test Station", "ref": "TST"}}
    canal = way(4, {"waterway": "canal", "usage": "irrigation"}, [(LAT + 0.02, LON), (LAT + 0.02, LON + 0.01)])
    features, _, _ = run_infrastructure([canal, station])
    by_type = {f["properties"]["asset_type"]: f["properties"] for f in features}
    assert by_type["railway_station"]["name"] == "Test Station"
    assert by_type["canal"]["name"] == ""
    assert by_type["canal"]["display_name"].startswith("unnamed canal")
    assert features[0]["properties"]["asset_type"] == "railway_station"


def test_closed_building_way_becomes_polygon_and_closed_road_stays_a_line():
    ring = [(LAT, LON), (LAT, LON + 0.001), (LAT + 0.001, LON + 0.001), (LAT, LON)]
    building = way(5, {"railway": "station", "building": "yes"}, ring)
    roundabout = way(6, {"highway": "primary"}, ring)
    features, _, _ = run_infrastructure([building, roundabout])
    shapes = {f["properties"]["osm_id"]: f["geometry"]["type"] for f in features}
    assert shapes == {5: "Polygon", 6: "LineString"}


def test_duplicates_relations_and_unknown_features():
    good = way(7, {"railway": "rail"}, [(LAT, LON + 0.01), (LAT + 0.01, LON + 0.01)])
    relation = {"type": "relation", "id": 8, "tags": {"waterway": "river"}}
    unknown = way(9, {"landuse": "farmland"}, [(LAT, LON), (LAT + 0.01, LON)])
    features, _, warnings = run_infrastructure([good, dict(good), relation, unknown])
    assert len(features) == 1
    assert any("duplicate" in w for w in warnings)
    assert any("unsupported" in w for w in warnings)
    assert any("not an infrastructure" in w for w in warnings)


def test_infrastructure_provenance_records_method_and_alias_source():
    line = way(1, {"highway": "trunk", "ref": "NH334"}, [(LAT, LON + 0.01), (LAT + 0.01, LON + 0.01)])
    _, provenance, _ = run_infrastructure([line])
    fields = {row["field_name"] for row in provenance}
    assert fields == {"asset_type", "ref", "geometry", "distance_from_parcel_m"}
    ref_row = next(row for row in provenance if row["field_name"] == "ref")
    assert "assignment" in ref_row["transformation_rule"]
    assert ref_row["original_value"] == "ref=NH334"
    distance_row = next(row for row in provenance if row["field_name"] == "distance_from_parcel_m")
    assert "village_point_to_feature" in distance_row["transformation_rule"]


def test_reference_uses_village_point_when_parcel_has_no_geometry():
    reference, method = reference_geometry({"geometry_wkt": ""})
    assert method == "village_point_to_feature"
    assert reference.geom_type == "Point"


def test_reference_uses_parcel_boundary_when_geometry_exists():
    square = Polygon([(LON, LAT), (LON + 0.0001, LAT), (LON + 0.0001, LAT + 0.0001), (LON, LAT + 0.0001)])
    reference, method = reference_geometry({"geometry_wkt": square.wkt})
    assert method == "parcel_boundary_to_feature"
    line = way(1, {"highway": "trunk"}, [(LAT - 0.05, LON + 0.0101), (LAT + 0.05, LON + 0.0101)])
    features, _, _ = run_infrastructure([line], reference, method)
    assert features[0]["properties"]["distance_method"] == "parcel_boundary_to_feature"
    from_boundary = features[0]["properties"]["distance_from_parcel_m"]
    from_point = run_infrastructure([line])[0][0]["properties"]["distance_from_parcel_m"]
    assert from_boundary == pytest.approx(973.5, abs=3)
    assert from_point - from_boundary == pytest.approx(9.7, abs=2)
