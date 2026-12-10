import json
from datetime import datetime, timezone
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]

OUTPUT_DIR = ROOT_DIR / "outputs" / "answers"

INPUT_FILE = OUTPUT_DIR / "sql_query_results.json"

JSON_FILE = OUTPUT_DIR / "mandatory_answers.json"

MARKDOWN_FILE = OUTPUT_DIR / "mandatory_answers.md"


def load_results():
    """Load the previously generated query results."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Query results not found. Run "
            "scripts.queries.answer_questions first."
        )

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def format_value(value):
    """Format missing values without inventing data."""

    if value is None or value == "":
        return "Not available"

    return str(value)


def markdown_table(headers, rows):
    """Generate a Markdown table."""

    def clean(value):
        return (
            format_value(value)
            .replace("|", "\\|")
            .replace("\n", " ")
            .replace("\r", " ")
        )

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(
            ["---"] * len(headers)
        ) + " |",
    ]

    for row in rows:
        lines.append(
            "| " + " | ".join(
                clean(value) for value in row
            ) + " |"
        )

    return "\n".join(lines)


def generate_structured_answers(results):
    """Organize query results into six mandatory answers."""

    return {
        "project": (
            "Heuro Data Normalization & "
            "Knowledge Graph Challenge"
        ),

        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "parcel_id": results["q2_area"][0]["parcel_id"],

        "questions": {

            "q1": {
                "question": (
                    "Who owns the selected parcel?"
                ),
                "ownership_count": len(
                    results["q1_ownership"]
                ),
                "records": results["q1_ownership"],
            },

            "q2": {
                "question": (
                    "What is the recorded and "
                    "normalized parcel area?"
                ),
                "records": results["q2_area"],
            },

            "q3": {
                "question": (
                    "What is the administrative "
                    "hierarchy with official codes?"
                ),
                "records": results[
                    "q3_administrative_hierarchy"
                ],
            },

            "q4": {
                "question": (
                    "What mapped infrastructure "
                    "is nearby?"
                ),
                "total_features": len(
                    results["q4a_all_infrastructure"]
                ),
                "all_features": results[
                    "q4a_all_infrastructure"
                ],
                "nearest_by_type": results[
                    "q4b_nearest_infrastructure"
                ],
                "national_highways": results[
                    "q4c_national_highways"
                ],
            },

            "q5": {
                "question": (
                    "What climate and Earth-observation "
                    "metrics are available?"
                ),
                "daily_observations": results[
                    "q5a_daily_climate"
                ],
                "monthly_summary": results[
                    "q5b_monthly_climate"
                ],
                "earth_observation_status": results[
                    "q5c_earth_observation"
                ],
            },

            "q6": results["q6_relationship_graph"],
        },

        "supporting_information": {
            "provenance": results[
                "supporting_provenance"
            ],
            "source_retrieval": results[
                "supporting_source_retrieval"
            ],
            "geometry_status": results[
                "supporting_geometry"
            ],
        },
    }


def generate_markdown(answers):
    """Generate the human-readable answer report."""

    questions = answers["questions"]

    q1 = questions["q1"]
    q2 = questions["q2"]["records"][0]
    q3 = questions["q3"]["records"][0]
    q4 = questions["q4"]
    q5 = questions["q5"]
    q6 = questions["q6"]

    lines = [
        "# Heuro Data Normalization & Knowledge Graph Challenge",
        "",
        "## Mandatory Question Answers",
        "",
        f"**Selected parcel:** {answers['parcel_id']}",
        "",
        f"**Generated at:** {answers['generated_at_utc']}",
        "",
        "This report is generated programmatically from "
        "PostgreSQL query results and NetworkX graph traversal.",
        "",
        "---",
        "",
        "## Q1. Ownership Information",
        "",
        f"Total recorded ownership entries: "
        f"**{q1['ownership_count']}**",
        "",
        f"Document status: "
        f"{format_value(q2.get('document_status'))}",
        "",
        markdown_table(
            [
                "Owner ID",
                "Recorded Name",
                "Share Numerator",
                "Share Denominator",
                "Share Area (m²)",
            ],
            [
                [
                    record.get("owner_id"),
                    record.get("owner_name"),
                    record.get("share_numerator"),
                    record.get("share_denominator"),
                    record.get("share_area_sqm"),
                ]
                for record in q1["records"]
            ],
        ),
        "",
        "Ownership information reflects the collected "
        "source document and is not an independent "
        "verification of legal title.",
        "",
        "---",
        "",
        "## Q2. Recorded and Normalized Area",
        "",
        markdown_table(
            ["Attribute", "Value"],
            [
                ["Parcel ID", q2.get("parcel_id")],
                ["Khasra Number", q2.get("khasra_no")],
                ["Original Khata", q2.get("khata_no_original")],
                ["Gata Unique Code", q2.get("gata_unique_code")],
                ["Original Area", q2.get("area_original")],
                ["Original Unit", q2.get("area_original_unit")],
                ["Normalized Area", q2.get("normalized_area")],
                ["Normalized Unit", q2.get("normalized_unit")],
                ["Area (m²)", q2.get("area_square_metres")],
                ["Geometry Status", q2.get("geometry_status")],
                ["Source", q2.get("source_reference")],
            ],
        ),
        "",
        "---",
        "",
        "## Q3. Administrative Hierarchy",
        "",
        markdown_table(
            ["Administrative Level", "Name", "Official Code"],
            [
                [
                    level.title(),
                    q3.get(f"{level}_name"),
                    q3.get(f"{level}_code"),
                ]
                for level in [
                    "village",
                    "tehsil",
                    "district",
                    "state",
                ]
            ],
        ),
        "",
        f"Village latitude: {q3.get('village_latitude')}",
        "",
        f"Village longitude: {q3.get('village_longitude')}",
        "",
        "---",
        "",
        "## Q4. Nearby Infrastructure",
        "",
        f"Total mapped infrastructure features: "
        f"**{q4['total_features']}**",
        "",
        "### Nearest Mapped Feature by Type",
        "",
        markdown_table(
            [
                "Type",
                "Feature",
                "Distance (km)",
                "Distance Method",
            ],
            [
                [
                    record.get("asset_type"),
                    record.get("display_name"),
                    record.get("distance_km"),
                    record.get("distance_method"),
                ]
                for record in q4["nearest_by_type"]
            ],
        ),
        "",
        "### National Highway Records",
        "",
        markdown_table(
            [
                "Feature",
                "Reference",
                "Alternate Name",
                "Distance (km)",
                "Distance Method",
            ],
            [
                [
                    record.get("display_name"),
                    record.get("ref"),
                    record.get("alternate_name"),
                    record.get("distance_km"),
                    record.get("distance_method"),
                ]
                for record in q4["national_highways"]
            ],
        ),
        "",
        "Distances are approximate and must be interpreted "
        "using the recorded distance method. A village "
        "reference point is not a verified parcel boundary.",
        "",
        "Complete infrastructure records are available "
        "in the accompanying JSON report.",
        "",
        "---",
        "",
        "## Q5. Climate and Earth Observation",
        "",
        f"Daily observation records: "
        f"**{len(q5['daily_observations'])}**",
        "",
        "### Monthly Climate Summary",
        "",
    ]

    for record in q5["monthly_summary"]:

        lines.extend([
            markdown_table(
                ["Metric", "Recorded Value"],
                [
                    ["Source", record.get("source")],
                    ["Month", record.get("observation_month")],
                    [
                        "Mean Temperature (°C)",
                        record.get("mean_temperature_c"),
                    ],
                    [
                        "Minimum Daily Temperature Value (°C)",
                        record.get("minimum_daily_temperature_c"),
                    ],
                    [
                        "Maximum Daily Temperature Value (°C)",
                        record.get("maximum_daily_temperature_c"),
                    ],
                    [
                        "Recorded Precipitation Total (mm)",
                        record.get(
                            "recorded_precipitation_total_mm"
                        ),
                    ],
                    [
                        "Mean Daily Solar Radiation (kWh/m²)",
                        record.get("mean_daily_solar_kwh_m2"),
                    ],
                    [
                        "Valid Temperature Days",
                        record.get("valid_temperature_days"),
                    ],
                    [
                        "Valid Precipitation Days",
                        record.get("valid_precipitation_days"),
                    ],
                    [
                        "Valid Solar Days",
                        record.get("valid_solar_days"),
                    ],
                    [
                        "Coordinate Basis",
                        record.get("coordinate_basis"),
                    ],
                ],
            ),
            "",
        ])

    lines.extend([
        "### Earth-Observation Data Availability",
        "",
        markdown_table(
            ["Metric", "Availability"],
            [
                [metric, record.get(key)]
                for record in q5["earth_observation_status"]
                for metric, key in [
                    ("NDVI", "ndvi_status"),
                    ("Land Cover", "land_cover_status"),
                    ("Elevation", "elevation_status"),
                ]
            ],
        ),
        "",
        "Unavailable observations are retained as missing "
        "values. Climate observations are associated with "
        "their recorded coordinate basis.",
        "",
        "---",
        "",
        "## Q6. Parcel Knowledge Graph",
        "",
        "### Graph Statistics",
        "",
        markdown_table(
            ["Metric", "Count"],
            [
                [
                    key.replace("_", " ").title(),
                    value,
                ]
                for key, value in q6["summary"].items()
            ],
        ),
        "",
        "### Relationship Types",
        "",
        markdown_table(
            ["Relationship", "Count"],
            sorted(q6["relationship_counts"].items()),
        ),
        "",
        "### Entity Types",
        "",
        markdown_table(
            ["Entity Type", "Count"],
            sorted(q6["entity_counts"].items()),
        ),
        "",
        "### Knowledge Graph Visualization",
        "",
        "![Parcel Knowledge Graph]"
        "(../../ontology/knowledge_graph.png)",
        "",
        "[View complete knowledge graph]"
        "(../knowledge_graph_full.png)",
        "",
        "---",
        "",
        "## Data Provenance and Sources",
        "",
        markdown_table(
            ["Source", "URL"],
            [
                [
                    source.get("label"),
                    source.get("source_url"),
                ]
                for source in q6["data_sources"]
            ],
        ),
        "",
        "### Source Retrieval Status",
        "",
        markdown_table(
            ["Source", "Status", "HTTP Status", "Note"],
            [
                [
                    record.get("source"),
                    record.get("status"),
                    record.get("http_status"),
                    record.get("note"),
                ]
                for record in answers[
                    "supporting_information"
                ]["source_retrieval"]
            ],
        ),
        "",
        "---",
        "",
        "## Data Limitations",
        "",
    ])

    for record in answers[
        "supporting_information"
    ]["geometry_status"]:

        lines.extend([
            f"- {record.get('boundary_status')}",
            f"- {record.get('centroid_status')}",
        ])

    lines.extend([
        "- Infrastructure distances depend on the recorded "
        "reference geometry and available OSM features.",

        "- Climate observations must be interpreted using "
        "their recorded coordinate basis.",

        "- Missing satellite measurements must not be "
        "interpreted as zero values.",

        "- Ownership records reflect the collected source "
        "document and are not independently verified.",

        "- Detailed ownership records should be reviewed "
        "before public publication.",

        "",
        "---",
        "",
        "*Automatically generated using Python, PostgreSQL, "
        "PostGIS and NetworkX.*",
        "",
    ])

    return "\n".join(lines)


def export_reports(answers, markdown):
    """Save JSON and Markdown reports."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with JSON_FILE.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            answers,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

    MARKDOWN_FILE.write_text(
        markdown,
        encoding="utf-8",
    )

    return JSON_FILE, MARKDOWN_FILE


def main():

    print("=" * 60)
    print("HEURO - ANSWER REPORT GENERATOR")
    print("=" * 60)

    print("\nLoading query results...")

    results = load_results()

    print("Organizing mandatory answers...")

    answers = generate_structured_answers(
        results
    )

    print("Generating Markdown report...")

    markdown = generate_markdown(answers)

    json_path, markdown_path = export_reports(
        answers,
        markdown,
    )

    print("\nReports generated successfully.")

    print(f"\nJSON report: {json_path}")

    print(f"Markdown report: {markdown_path}")

    print(
        f"\nTotal questions answered: "
        f"{len(answers['questions'])}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()