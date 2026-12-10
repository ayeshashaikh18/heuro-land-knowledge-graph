import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import text

from scripts.database.db import get_engine
from scripts.queries.graph_queries import (
    load_knowledge_graph,
    generate_graph_answer,
    export_graph_answer,
    print_graph_summary,
)


ROOT_DIR = Path(__file__).resolve().parents[2]

SQL_FILE = ROOT_DIR / "sql" / "queries.sql"

OUTPUT_DIR = ROOT_DIR / "outputs" / "answers"

PARCEL_ID = "P_118661_798"


QUERY_NAMES = [
    "q1_ownership",
    "q2_area",
    "q3_administrative_hierarchy",
    "q4a_all_infrastructure",
    "q4b_nearest_infrastructure",
    "q4c_national_highways",
    "q5a_daily_climate",
    "q5b_monthly_climate",
    "q5c_earth_observation",
    "supporting_provenance",
    "supporting_source_retrieval",
    "supporting_geometry",
]


def serialize_value(value):
    """Convert database values into JSON-compatible values."""

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            key: serialize_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            serialize_value(item)
            for item in value
        ]

    return value


def load_queries():
    """Load SQL statements from the existing queries.sql file."""

    if not SQL_FILE.exists():
        raise FileNotFoundError(
            f"SQL file not found: {SQL_FILE}"
        )

    sql_content = SQL_FILE.read_text(
        encoding="utf-8-sig"
    )

    # Remove single-line SQL comments.
    sql_content = re.sub(
        r"--[^\n]*",
        "",
        sql_content,
    )

    # Remove multiline SQL comments.
    sql_content = re.sub(
        r"/\*.*?\*/",
        "",
        sql_content,
        flags=re.DOTALL,
    )

    statements = [
        statement.strip()
        for statement in sql_content.split(";")
        if statement.strip()
    ]

    if len(statements) != len(QUERY_NAMES):
        raise ValueError(
            f"Expected {len(QUERY_NAMES)} SQL queries, "
            f"but found {len(statements)}."
        )

    return dict(zip(QUERY_NAMES, statements))


def execute_query(connection, query):
    """Execute a SQL query and return structured records."""

    result = connection.execute(text(query))

    records = []

    for row in result.mappings():
        records.append(
            serialize_value(dict(row))
        )

    return records


def generate_answers(engine):
    """Execute all mandatory and supporting SQL queries."""

    queries = load_queries()

    results = {}

    with engine.connect() as connection:

        # Prevent accidental database modifications.
        connection.execute(
            text("SET TRANSACTION READ ONLY")
        )

        for query_name, query in queries.items():

            print(f"Executing {query_name}...")

            records = execute_query(
                connection,
                query,
            )

            results[query_name] = records

            print(
                f"  Retrieved {len(records)} records."
            )

    return results


def validate_results(results):
    """Perform basic consistency checks."""

    if len(results["q2_area"]) != 1:
        raise ValueError(
            "Expected exactly one parcel area record."
        )

    if len(
        results["q3_administrative_hierarchy"]
    ) != 1:
        raise ValueError(
            "Expected one administrative hierarchy."
        )

    if not results["q1_ownership"]:
        raise ValueError(
            "No ownership records were returned."
        )

    if not results["q5a_daily_climate"]:
        raise ValueError(
            "No climate observations were returned."
        )

    parcel = results["q2_area"][0]

    if parcel["parcel_id"] != PARCEL_ID:
        raise ValueError(
            "Unexpected parcel identifier."
        )

    print("\nBasic result validation passed.")


def export_query_results(results):
    """Save the structured SQL query results."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        OUTPUT_DIR / "sql_query_results.json"
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

    return output_path


def print_summary(results):
    """Display a readable summary in the terminal."""

    area = results["q2_area"][0]

    location = results[
        "q3_administrative_hierarchy"
    ][0]

    print("\n" + "=" * 60)
    print("HEURO - MANDATORY QUERY RESULTS")
    print("=" * 60)

    print("\nQ1. OWNERSHIP")

    print(
        f"Recorded ownership entries: "
        f"{len(results['q1_ownership'])}"
    )

    print(
        f"Document status: "
        f"{area.get('document_status')}"
    )

    print("\nQ2. PARCEL AREA")

    print(
        f"Khasra number: "
        f"{area['khasra_no']}"
    )

    print(
        f"Recorded area: "
        f"{area['area_original']} "
        f"{area['area_original_unit']}"
    )

    print(
        f"Normalized area: "
        f"{area['normalized_area']} "
        f"{area['normalized_unit']}"
    )

    print(
        f"Area in square metres: "
        f"{area['area_square_metres']}"
    )

    print("\nQ3. ADMINISTRATIVE HIERARCHY")

    for level in [
        "village",
        "tehsil",
        "district",
        "state",
    ]:

        print(
            f"{level.title()}: "
            f"{location[f'{level}_name']} "
            f"({location[f'{level}_code']})"
        )

    print("\nQ4. NEARBY INFRASTRUCTURE")

    print(
        f"Total mapped features: "
        f"{len(results['q4a_all_infrastructure'])}"
    )

    print("\nNearest mapped feature by type:")

    for record in results[
        "q4b_nearest_infrastructure"
    ]:

        print(
            f"  {record['asset_type']}: "
            f"{record['display_name']} - "
            f"{record['distance_km']} km"
        )

        print(
            f"    Distance method: "
            f"{record['distance_method']}"
        )

    print("\nNational highway records:")

    for record in results[
        "q4c_national_highways"
    ]:

        print(
            f"  {record['display_name']} - "
            f"{record['distance_km']} km"
        )

    print("\nQ5. CLIMATE AND EARTH OBSERVATION")

    print(
        f"Daily observations: "
        f"{len(results['q5a_daily_climate'])}"
    )

    for record in results[
        "q5b_monthly_climate"
    ]:

        print(
            f"\nSource: {record['source']}"
        )

        print(
            f"Month: "
            f"{record['observation_month']}"
        )

        print(
            f"Mean temperature: "
            f"{record['mean_temperature_c']} C"
        )

        print(
            f"Recorded precipitation total: "
            f"{record['recorded_precipitation_total_mm']} mm"
        )

        print(
            f"Mean daily solar radiation: "
            f"{record['mean_daily_solar_kwh_m2']} kWh/m2"
        )

        print(
            f"Coordinate basis: "
            f"{record['coordinate_basis']}"
        )

        print(
            f"Valid temperature days: "
            f"{record['valid_temperature_days']}"
        )

        print(
            f"Valid precipitation days: "
            f"{record['valid_precipitation_days']}"
        )

        print(
            f"Valid solar days: "
            f"{record['valid_solar_days']}"
        )

    for record in results[
        "q5c_earth_observation"
    ]:

        print(
            f"\nNDVI: {record['ndvi_status']}"
        )

        print(
            f"Land cover: "
            f"{record['land_cover_status']}"
        )

        print(
            f"Elevation: "
            f"{record['elevation_status']}"
        )

    print("\nQ6. KNOWLEDGE GRAPH")

    if "q6_relationship_graph" in results:
        graph_answer = results["q6_relationship_graph"]
        print_graph_summary(graph_answer)

    print("\nDATA LIMITATIONS")

    for record in results[
        "supporting_geometry"
    ]:

        print(
            f"  Geometry status: "
            f"{record['geometry_status']}"
        )

        print(
            f"  {record['boundary_status']}"
        )

        print(
            f"  {record['centroid_status']}"
        )

    print(
        "\nInfrastructure and climate results must "
        "be interpreted using their recorded "
        "distance methods and coordinate basis."
    )

    print("=" * 60)


def main():

    engine = get_engine()

    try:

        # Questions 1-5: PostgreSQL
        results = generate_answers(engine)

        validate_results(results)

        # Question 6: Knowledge graph
        graph = load_knowledge_graph()

        graph_answer = generate_graph_answer(
            graph,
            PARCEL_ID,
        )

        results["q6_relationship_graph"] = (
            graph_answer
        )

        # Export all results
        output_path = export_query_results(
            results
        )

        graph_output_path = export_graph_answer(
            graph_answer
        )

        print_summary(results)

        print(
            f"\nCombined results saved to: "
            f"{output_path}"
        )

        print(
            f"Graph answer saved to: "
            f"{graph_output_path}"
        )

        print(
            "\nAll six mandatory questions "
            "answered successfully."
        )

    finally:

        engine.dispose()

if __name__ == "__main__":
    main()