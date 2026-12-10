import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from scripts.queries.answer_questions import (
    load_queries,
    serialize_value,
    validate_results,
    QUERY_NAMES,
)

from scripts.queries.graph_queries import (
    load_knowledge_graph,
    generate_graph_answer,
    get_parcel_subgraph,
    get_administrative_hierarchy,
)

from scripts.queries.report_generator import (
    load_results,
    format_value,
    markdown_table,
    generate_structured_answers,
    generate_markdown,
)


ROOT_DIR = Path(__file__).resolve().parents[1]

OUTPUT_DIR = ROOT_DIR / "outputs" / "answers"

PARCEL_ID = "P_118661_798"


# =========================================================
# FIXTURES
# =========================================================


@pytest.fixture(scope="module")
def results():
    return load_results()


@pytest.fixture(scope="module")
def graph():
    return load_knowledge_graph()


@pytest.fixture(scope="module")
def graph_answer(graph):
    return generate_graph_answer(graph, PARCEL_ID)


@pytest.fixture(scope="module")
def structured_answers(results):
    return generate_structured_answers(results)


@pytest.fixture(scope="module")
def markdown_report(structured_answers):
    return generate_markdown(structured_answers)


# =========================================================
# SQL QUERY LOADING AND SERIALIZATION
# =========================================================


def test_sql_queries_are_loaded():

    queries = load_queries()

    assert len(queries) == 12


def test_all_expected_query_names_exist():

    queries = load_queries()

    assert set(queries.keys()) == set(QUERY_NAMES)


def test_queries_are_not_empty():

    queries = load_queries()

    assert all(
        query.strip()
        for query in queries.values()
    )


def test_queries_are_read_only():

    queries = load_queries()

    for query in queries.values():

        assert query.strip().upper().startswith(
            ("SELECT", "WITH")
        )


def test_decimal_serialization():

    assert serialize_value(
        Decimal("0.025")
    ) == pytest.approx(0.025)


def test_date_serialization():

    assert serialize_value(
        date(2026, 10, 1)
    ) == "2026-10-01"


def test_missing_value_serialization():

    assert serialize_value(None) is None


def test_nested_value_serialization():

    value = {
        "area": Decimal("250.0"),
        "date": date(2026, 10, 1),
        "missing": None,
    }

    result = serialize_value(value)

    assert result["area"] == 250.0
    assert result["date"] == "2026-10-01"
    assert result["missing"] is None


# =========================================================
# Q1: OWNERSHIP
# =========================================================


def test_ownership_records_exist(results):

    assert results["q1_ownership"]


def test_ownership_record_count(results):

    assert len(
        results["q1_ownership"]
    ) == 16


def test_ownership_belongs_to_selected_parcel(results):

    assert all(
        record["parcel_id"] == PARCEL_ID
        for record in results["q1_ownership"]
    )


def test_ownership_identifiers_exist(results):

    assert all(
        record.get("owner_id")
        for record in results["q1_ownership"]
    )


def test_ownership_source_references_exist(results):

    assert all(
        record.get("source_reference")
        for record in results["q1_ownership"]
    )


# =========================================================
# Q2: PARCEL AREA
# =========================================================


def test_exactly_one_parcel_area_record(results):

    assert len(results["q2_area"]) == 1


def test_correct_parcel_identifier(results):

    assert (
        results["q2_area"][0]["parcel_id"]
        == PARCEL_ID
    )


def test_correct_khasra_number(results):

    assert str(
        results["q2_area"][0]["khasra_no"]
    ) == "798"


def test_original_area_is_preserved(results):

    area = results["q2_area"][0]

    assert float(
        area["area_original"]
    ) == pytest.approx(0.025)


def test_normalized_area_square_metres(results):

    area = results["q2_area"][0]

    assert float(
        area["area_square_metres"]
    ) == pytest.approx(250.0)


# =========================================================
# Q3: ADMINISTRATIVE HIERARCHY
# =========================================================


def test_administrative_hierarchy_exists(results):

    assert len(
        results["q3_administrative_hierarchy"]
    ) == 1


def test_administrative_names(results):

    record = results[
        "q3_administrative_hierarchy"
    ][0]

    assert record["village_name"].lower() == "mataur"
    assert record["tehsil_name"].lower() == "sardhana"
    assert record["district_name"].lower() == "meerut"
    assert record["state_name"].lower() == "uttar pradesh"


def test_official_location_codes(results):

    record = results[
        "q3_administrative_hierarchy"
    ][0]

    assert str(record["village_code"]) == "118661"
    assert str(record["tehsil_code"]) == "00732"
    assert str(record["district_code"]) == "138"
    assert str(record["state_code"]) == "09"


# =========================================================
# Q4: INFRASTRUCTURE
# =========================================================


def test_infrastructure_record_count(results):

    assert len(
        results["q4a_all_infrastructure"]
    ) == 92


def test_infrastructure_distances_are_non_negative(results):

    for record in results["q4a_all_infrastructure"]:

        distance = record["distance_metres"]

        if distance is not None:
            assert distance >= 0


def test_infrastructure_distance_conversion(results):

    for record in results["q4a_all_infrastructure"]:

        metres = record["distance_metres"]
        kilometres = record["distance_km"]

        if metres is not None:

            assert kilometres == pytest.approx(
                metres / 1000,
                abs=0.00051,
            )


def test_infrastructure_distance_method_exists(results):

    for record in results["q4a_all_infrastructure"]:

        if record["distance_metres"] is not None:

            assert record.get("distance_method")


def test_nearest_infrastructure_types_are_unique(results):

    types = [
        record["asset_type"]
        for record in results[
            "q4b_nearest_infrastructure"
        ]
    ]

    assert len(types) == len(set(types))


def test_nearest_infrastructure_is_correct(results):

    all_features = results[
        "q4a_all_infrastructure"
    ]

    nearest_features = results[
        "q4b_nearest_infrastructure"
    ]

    for nearest in nearest_features:

        candidates = [
            record["distance_metres"]
            for record in all_features
            if (
                record["asset_type"]
                == nearest["asset_type"]
                and record["distance_metres"] is not None
            )
        ]

        assert nearest[
            "distance_metres"
        ] == pytest.approx(min(candidates))


# =========================================================
# Q5: CLIMATE AND EARTH OBSERVATION
# =========================================================


def test_daily_climate_record_count(results):

    assert len(
        results["q5a_daily_climate"]
    ) == 31


def test_climate_observation_month(results):

    assert all(
        record["observation_date"].startswith(
            "2026-10"
        )
        for record in results["q5a_daily_climate"]
    )


def test_climate_dates_are_unique(results):

    dates = [
        record["observation_date"]
        for record in results["q5a_daily_climate"]
    ]

    assert len(dates) == len(set(dates))


def test_climate_missing_sentinels_are_removed(results):

    for record in results["q5a_daily_climate"]:

        for field in [
            "temp_c",
            "precip_mm",
            "solar_kwh_m2",
            "ndvi",
        ]:

            assert record.get(field) not in [
                -999,
                -9999,
            ]


def test_climate_coordinate_basis_exists(results):

    assert all(
        record.get("coordinate_basis")
        for record in results["q5a_daily_climate"]
    )


def test_monthly_climate_summary_exists(results):

    assert results["q5b_monthly_climate"]


def test_monthly_observation_count(results):

    total = sum(
        record["total_observations"]
        for record in results["q5b_monthly_climate"]
    )

    assert total == len(
        results["q5a_daily_climate"]
    )


def test_monthly_temperature_calculation(results):

    daily = results["q5a_daily_climate"]

    for summary in results["q5b_monthly_climate"]:

        temperatures = [
            record["temp_c"]
            for record in daily
            if (
                record["source"] == summary["source"]
                and record["latitude"] == summary["latitude"]
                and record["longitude"] == summary["longitude"]
                and record["coordinate_basis"]
                == summary["coordinate_basis"]
                and record["temp_c"] is not None
            )
        ]

        if temperatures:

            expected = sum(
                temperatures
            ) / len(temperatures)

            assert summary[
                "mean_temperature_c"
            ] == pytest.approx(
                expected,
                abs=0.00501,
            )


def test_earth_observation_status_exists(results):

    assert results["q5c_earth_observation"]


# =========================================================
# Q6: KNOWLEDGE GRAPH TRAVERSAL
# =========================================================


def test_graph_answer_parcel_identifier(graph_answer):

    assert graph_answer["parcel_id"] == PARCEL_ID


def test_graph_administrative_hierarchy(graph):

    hierarchy = get_administrative_hierarchy(
        graph,
        PARCEL_ID,
    )

    assert [
        record["entity_type"]
        for record in hierarchy
    ] == [
        "Village",
        "Tehsil",
        "District",
        "State",
    ]


def test_parcel_subgraph_contains_parcel(graph):

    subgraph = get_parcel_subgraph(
        graph,
        PARCEL_ID,
    )

    assert PARCEL_ID in subgraph


def test_graph_summary_node_count(graph_answer):

    assert graph_answer[
        "summary"
    ]["total_nodes"] == len(
        graph_answer["nodes"]
    )


def test_graph_summary_edge_count(graph_answer):

    assert graph_answer[
        "summary"
    ]["total_edges"] == len(
        graph_answer["edges"]
    )


def test_graph_relationship_counts(graph_answer):

    assert sum(
        graph_answer["relationship_counts"].values()
    ) == graph_answer["summary"]["total_edges"]


def test_graph_entity_counts(graph_answer):

    assert sum(
        graph_answer["entity_counts"].values()
    ) == graph_answer["summary"]["total_nodes"]


# =========================================================
# DATABASE AND GRAPH CONSISTENCY
# =========================================================


def test_sql_graph_ownership_consistency(
    results,
    graph_answer,
):

    assert len(
        results["q1_ownership"]
    ) == graph_answer[
        "summary"
    ]["ownership_records"]


def test_sql_graph_owner_identifiers(
    results,
    graph_answer,
):

    sql_owners = {
        record["owner_id"]
        for record in results["q1_ownership"]
    }

    graph_owners = {
        record["node_id"]
        for record in graph_answer["owners"]
    }

    assert sql_owners == graph_owners


def test_sql_graph_infrastructure_consistency(
    results,
    graph_answer,
):

    assert len(
        results["q4a_all_infrastructure"]
    ) == graph_answer[
        "summary"
    ]["infrastructure_records"]


def test_sql_graph_climate_consistency(
    results,
    graph_answer,
):

    assert len(
        results["q5a_daily_climate"]
    ) == graph_answer[
        "summary"
    ]["climate_observations"]


def test_exported_graph_answer_is_current(
    results,
    graph_answer,
):

    exported = results["q6_relationship_graph"]

    assert exported["parcel_id"] == graph_answer["parcel_id"]

    assert exported["summary"] == graph_answer["summary"]

    assert exported["relationship_counts"] == (
        graph_answer["relationship_counts"]
    )


def test_basic_result_validation(results):

    validate_results(results)


# =========================================================
# REPORT GENERATION
# =========================================================


def test_missing_values_are_formatted_correctly():

    assert format_value(None) == "Not available"

    assert format_value("") == "Not available"


def test_zero_is_not_treated_as_missing():

    assert format_value(0) == "0"


def test_markdown_table_generation():

    table = markdown_table(
        ["Name", "Value"],
        [["Area", 250]],
    )

    assert "| Name | Value |" in table

    assert "| Area | 250 |" in table


def test_markdown_table_escapes_pipe():

    table = markdown_table(
        ["Value"],
        [["A|B"]],
    )

    assert "A\\|B" in table


def test_all_six_structured_answers_exist(
    structured_answers,
):

    assert set(
        structured_answers["questions"].keys()
    ) == {
        "q1",
        "q2",
        "q3",
        "q4",
        "q5",
        "q6",
    }


def test_structured_answer_parcel_identifier(
    structured_answers,
):

    assert (
        structured_answers["parcel_id"]
        == PARCEL_ID
    )


def test_structured_answers_are_json_serializable(
    structured_answers,
):

    serialized = json.dumps(
        structured_answers,
        ensure_ascii=False,
        allow_nan=False,
    )

    assert serialized


def test_markdown_contains_all_six_questions(
    markdown_report,
):

    for number in range(1, 7):

        assert f"## Q{number}." in markdown_report


def test_markdown_contains_provenance(
    markdown_report,
):

    assert "Data Provenance and Sources" in markdown_report


def test_markdown_contains_limitations(
    markdown_report,
):

    assert "Data Limitations" in markdown_report


def test_markdown_contains_graph_visualization(
    markdown_report,
):

    assert "knowledge_graph.png" in markdown_report


# =========================================================
# FINAL OUTPUT FILES
# =========================================================


@pytest.mark.parametrize(
    "filename",
    [
        "sql_query_results.json",
        "q6_graph_answer.json",
        "mandatory_answers.json",
        "mandatory_answers.md",
    ],
)
def test_required_output_file_exists(filename):

    path = OUTPUT_DIR / filename

    assert path.exists()

    assert path.stat().st_size > 0


def test_final_json_report_contains_six_answers():

    path = OUTPUT_DIR / "mandatory_answers.json"

    with path.open("r", encoding="utf-8") as file:

        report = json.load(file)

    assert len(report["questions"]) == 6

    assert report["parcel_id"] == PARCEL_ID


def test_graph_visualization_files_exist():

    assert (
        ROOT_DIR
        / "ontology"
        / "knowledge_graph.png"
    ).exists()

    assert (
        ROOT_DIR
        / "outputs"
        / "knowledge_graph_full.png"
    ).exists()