# All names, numbers and rows below are SYNTHETIC test data written for these tests.
# They are not records from any land register.
import pytest

from scripts.processing.normalize_locations import check_geodashboard_row
from scripts.processing.normalize_owners import build_owners
from scripts.processing.normalize_parcels import build_parcels
from scripts.processing.rules import (
    clean_text, detect_script, find_duplicates, make_owner_id, mj_to_kwh, nasa_value_or_none,
    normalize_area, normalize_highway, normalize_khasra, normalize_khata, normalize_place_name,
    owner_identity_key, parse_area_text, parse_owner_text, parse_share,
)

PARCEL_ROW = {
    "village_code": "118661", "khasra_no_as_shown": "798", "khata_no_as_shown": "00155",
    "old_khata_no": "158", "gata_unique_code": "TEST-CODE", "gata_total_area_as_shown": "0.025000",
    "area_unit_as_shown": "हे०", "land_revenue_rs": "0.64", "fasli_year": "1433-1434",
    "document_status": "synthetic test row", "retrieval_date": "2000-01-01",
    "method": "synthetic", "evidence_file": "synthetic.pdf",
}


def owner_row(serial, text, share, area):
    return {
        "serial_no": str(serial), "owner_text_as_shown": text, "share_text": share,
        "share_area_ha_as_shown": area, "retrieval_date": "2000-01-01",
    }


def good_owner_rows():
    return [
        owner_row(1, "परीक्षण एक / पिता एक / गाँव", "100/250", "0.010000"),
        owner_row(2, "परीक्षण दो / पिता दो / गाँव", "100/250", "0.010000"),
        owner_row(3, "परीक्षण बालक नाबा0 आयु 8 वर्ष / अभिभावक तीन सं0 माता स्वंय / गाँव", "50/250", "0.005000"),
    ]


def test_clean_text_removes_extra_whitespace():
    assert clean_text("  Mataur \n  Village ") == "Mataur Village"
    assert clean_text(None) == ""


def test_village_name_standardization():
    assert normalize_place_name("मटौर") == "Mataur"
    assert normalize_place_name("MATAUR") == "Mataur"
    assert normalize_place_name("  mataur  ") == "Mataur"
    assert normalize_place_name("उत्तर प्रदेश") == "Uttar Pradesh"
    assert normalize_place_name("सरधना") == "Sardhana"


def test_unknown_devanagari_name_is_not_guessed():
    assert normalize_place_name("अज्ञात") == "अज्ञात"


def test_detect_script():
    assert detect_script("परीक्षण") == "Devanagari"
    assert detect_script("Test Name") == "Latin"


def test_khasra_whitespace_and_digits():
    assert normalize_khasra("798 / 1") == "798/1"
    assert normalize_khasra(" 798 /1 ") == "798/1"
    assert normalize_khasra("७९८ / १") == "798/1"
    assert normalize_khasra("798") == "798"


def test_different_khasra_numbers_stay_different():
    assert normalize_khasra("798/1") != normalize_khasra("798/2")
    assert normalize_khasra("798") != normalize_khasra("798/1")


def test_khata_zero_padding_removed():
    assert normalize_khata("00155") == "155"
    assert normalize_khata("155") == "155"
    assert normalize_khata("12A") == "12A"


def test_hectare_area_conversion():
    result = normalize_area("0.025000", "हे०")
    assert result["area_ha"] == 0.025
    assert result["area_sqm"] == 250.0
    assert result["status"] == "ok"


def test_area_text_from_assignment_example():
    result = parse_area_text("0.4500 हेटेयर")
    assert result["area_ha"] == 0.45
    assert result["area_sqm"] == 4500.0


def test_square_metre_area_conversion():
    result = normalize_area("2500", "sq. m")
    assert result["area_sqm"] == 2500.0
    assert result["area_ha"] == 0.25


def test_bigha_is_not_converted():
    result = normalize_area("2", "बीघा")
    assert result["status"] == "bigha_not_converted"
    assert result["area_ha"] is None


def test_unknown_unit_is_flagged():
    assert normalize_area("2", "acre")["status"] == "unknown_unit"


def test_original_area_value_and_unit_preserved():
    result = normalize_area(" 0.4500 ", " हेटेयर ")
    assert result["original_value"] == "0.4500"
    assert result["original_unit"] == "हेटेयर"


def test_share_parsing():
    assert parse_share("4/250") == (4, 250)
    assert parse_share("४ / २५०") == (4, 250)
    with pytest.raises(ValueError):
        parse_share("four of 250")


def test_nasa_sentinel_becomes_none():
    assert nasa_value_or_none(-999.0) is None
    assert nasa_value_or_none(-999) is None


def test_real_zero_is_not_treated_as_missing():
    assert nasa_value_or_none(0.0) == 0.0
    assert nasa_value_or_none(21.5) == 21.5


def test_solar_unit_conversion():
    assert mj_to_kwh(3.6) == 1.0
    assert mj_to_kwh(None) is None


def test_highway_alias_resolution():
    assert normalize_highway("NH-58 / NH 334") == ("NH-334", "NH-58")
    assert normalize_highway("NH334") == ("NH-334", "NH-58")
    assert normalize_highway("NH-58") == ("NH-334", "NH-58")


def test_other_roads_get_no_alias():
    assert normalize_highway("MDR101W") == ("MDR101W", None)
    assert normalize_highway("NH-44") == ("NH-44", None)


def test_owner_text_parsing():
    person = parse_owner_text("परीक्षण एक /  पिता एक / गाँव")
    assert person["name"] == "परीक्षण एक"
    assert person["relation_text"] == "पिता एक"
    assert person["residence_text"] == "गाँव"
    assert person["is_minor"] is False


def test_minor_owner_text_parsing():
    person = parse_owner_text("परीक्षण बालक नाबा0 आयु ८ वर्ष / अभिभावक सं0 माता स्वंय / गाँव")
    assert person["name"] == "परीक्षण बालक"
    assert person["is_minor"] is True
    assert person["age_text"] == "8"


def test_owner_spacing_variants_give_same_identity():
    first = owner_identity_key("परीक्षण", "पिता", "नि.ग्राम")
    second = owner_identity_key("परीक्षण", "पिता", "नि. ग्राम")
    assert first == second


def test_same_name_different_father_is_not_a_duplicate():
    keys = [
        owner_identity_key("परीक्षण एक", "पिता एक", "गाँव"),
        owner_identity_key("परीक्षण एक", "पिता दो", "गाँव"),
    ]
    assert find_duplicates(keys) == {}
    assert make_owner_id(keys[0]) != make_owner_id(keys[1])


def test_duplicate_detection_for_parcels_climate_and_infrastructure():
    assert find_duplicates([("118661", "798"), ("118661", "800"), ("118661", "798")]) == {("118661", "798"): [0, 2]}
    assert find_duplicates([("P1", "NASA POWER", "2000-01-01"), ("P1", "NASA POWER", "2000-01-02")]) == {}
    assert list(find_duplicates([("node", 1), ("node", 1)])) == [("node", 1)]


def test_build_parcels_from_synthetic_row():
    parcels, provenance, problems = build_parcels([PARCEL_ROW])
    assert problems == []
    parcel = parcels[0]
    assert parcel["parcel_id"] == "P_118661_798"
    assert parcel["khata_no"] == "155"
    assert parcel["khata_no_original"] == "00155"
    assert parcel["area_value"] == 0.025
    assert parcel["area_sqm"] == 250.0
    assert parcel["geometry_wkt"] == ""
    assert parcel["geometry_status"].startswith("unavailable")
    fields = {row["field_name"] for row in provenance}
    assert {"khasra_no", "khata_no", "area", "geometry"} <= fields


def test_build_parcels_rejects_wrong_village_and_duplicates():
    wrong = dict(PARCEL_ROW, village_code="999999")
    assert build_parcels([wrong])[2]
    assert build_parcels([PARCEL_ROW, PARCEL_ROW])[2]


def test_build_parcels_flags_bigha_instead_of_converting():
    bigha = dict(PARCEL_ROW, area_unit_as_shown="बीघा")
    parcels, _, problems = build_parcels([bigha])
    assert parcels == []
    assert "bigha_not_converted" in problems[0]


def test_build_owners_from_synthetic_rows():
    owners, links, provenance, messages = build_owners(good_owner_rows(), PARCEL_ROW)
    assert messages == []
    assert len(owners) == 3
    assert len({owner["owner_id"] for owner in owners}) == 3
    assert owners[2]["is_minor"] == "yes"
    assert owners[2]["age_text"] == "8"
    assert owners[0]["owner_name_script"] == "Devanagari"
    assert sum(link["share_numerator"] for link in links) == 250
    assert all(link["parcel_id"] == "P_118661_798" for link in links)


def test_owner_original_text_kept_in_provenance():
    rows = good_owner_rows()
    _, _, provenance, _ = build_owners(rows, PARCEL_ROW)
    originals = {row["original_value"] for row in provenance if row["field_name"] == "owner_name"}
    assert rows[0]["owner_text_as_shown"] in originals


def test_build_owners_catches_shares_that_do_not_add_up():
    rows = good_owner_rows()
    rows[0]["share_text"] = "90/250"
    owners, _, _, problems = build_owners(rows, PARCEL_ROW)
    assert owners == []
    assert problems


def test_build_owners_catches_area_that_does_not_match_total():
    rows = good_owner_rows()
    rows[0]["share_area_ha_as_shown"] = "0.020000"
    assert build_owners(rows, PARCEL_ROW)[3]


def test_build_owners_catches_empty_owner_text():
    rows = good_owner_rows()
    rows[1]["owner_text_as_shown"] = ""
    problems = build_owners(rows, PARCEL_ROW)[3]
    assert "serial 2" in problems[0]


def test_identical_owner_lines_are_kept_separate_with_warning():
    rows = [
        owner_row(1, "परीक्षण एक / पिता एक / गाँव", "125/250", "0.012500"),
        owner_row(2, "परीक्षण एक / पिता एक / गाँव", "125/250", "0.012500"),
    ]
    owners, _, _, messages = build_owners(rows, PARCEL_ROW)
    assert len(owners) == 2
    assert owners[0]["owner_id"] != owners[1]["owner_id"]
    assert len(messages) == 2


def test_geodashboard_row_check():
    row = ["96", "Meerut", "Sardhana", "मटौर", "118661"] + ["1"] * 14
    assert check_geodashboard_row(row) == []
    assert check_geodashboard_row(None)
    bad = ["96", "Meerut", "Sardhana", "मटौर", "999999"] + ["1"] * 14
    assert check_geodashboard_row(bad)
