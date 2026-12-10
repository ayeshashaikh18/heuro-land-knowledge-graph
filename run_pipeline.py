import argparse
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent


# =========================================================
# PIPELINE CONFIGURATION
# =========================================================


EXTRACTION_STEPS = [
    (
        "Extract GeoDashboard data",
        "scripts.extract.extract_geodashboard",
    ),
    (
        "Extract NASA POWER climate data",
        "scripts.extract.extract_nasa",
    ),
    (
        "Extract OpenStreetMap infrastructure",
        "scripts.extract.extract_osm",
    ),
]


PIPELINE_STEPS = [
    (
        "Normalize administrative locations",
        "scripts.processing.normalize_locations",
    ),
    (
        "Normalize parcel records",
        "scripts.processing.normalize_parcels",
    ),
    (
        "Normalize ownership records",
        "scripts.processing.normalize_owners",
    ),
    (
        "Normalize climate observations",
        "scripts.processing.normalize_climate",
    ),
    (
        "Normalize infrastructure features",
        "scripts.processing.normalize_infrastructure",
    ),
    (
        "Load PostgreSQL and PostGIS database",
        "scripts.database.load_database",
    ),
    (
        "Build ontology",
        "scripts.graph.build_ontology",
    ),
    (
        "Build knowledge graph",
        "scripts.graph.build_knowledge_graph",
    ),
    (
        "Generate graph visualizations",
        "scripts.graph.visualize_graph",
    ),
    (
        "Execute mandatory queries",
        "scripts.queries.answer_questions",
    ),
    (
        "Generate final answer reports",
        "scripts.queries.report_generator",
    ),
]


TEST_FILES = [
    "tests/test_normalization.py",
    "tests/test_climate_infrastructure.py",
    "tests/test_graph.py",
    "tests/test_queries.py",
]


# =========================================================
# PIPELINE UTILITIES
# =========================================================


def print_header(title):

    print("\n" + "=" * 70, flush=True)
    print(title, flush=True)
    print("=" * 70, flush=True)


def run_step(name, module, current, total):
    """Execute one Python module as a pipeline step."""

    print_header(
        f"STEP {current}/{total}: {name}"
    )

    start_time = time.perf_counter()

    command = [
        sys.executable,
        "-m",
        module,
    ]

    print(
        f"Command: python -m {module}",
        flush=True,
    )

    subprocess.run(
        command,
        cwd=ROOT_DIR,
        check=True,
    )

    elapsed = time.perf_counter() - start_time

    print(
        f"\nSUCCESS: {name} "
        f"({elapsed:.2f} seconds)",
        flush=True,
    )

    return {
        "step": name,
        "status": "success",
        "duration_seconds": elapsed,
    }


def run_tests():
    """Execute the previously verified test suites."""

    print_header("FINAL AUTOMATED TESTING")

    start_time = time.perf_counter()

    command = [
        sys.executable,
        "-m",
        "pytest",
        *TEST_FILES,
        "-v",
    ]

    subprocess.run(
        command,
        cwd=ROOT_DIR,
        check=True,
    )

    elapsed = time.perf_counter() - start_time

    print(
        f"\nTest suites completed in "
        f"{elapsed:.2f} seconds."
    )

    return elapsed


def verify_environment():
    """Check essential project files before execution."""

    required_files = [
        ROOT_DIR / ".env",
        ROOT_DIR / "requirements.txt",
        ROOT_DIR / "sql" / "schema.sql",
        ROOT_DIR / "sql" / "queries.sql",
    ]

    missing = [
        path
        for path in required_files
        if not path.is_file()
    ]

    if missing:

        print("\nMissing required project files:")

        for path in missing:
            print(f"  - {path}")

        raise FileNotFoundError(
            "Pipeline prerequisites are missing."
        )

    print("Environment checks passed.")


def verify_outputs():
    """Check that all essential outputs were generated."""

    required_outputs = [
        "ontology/ontology.graphml",
        "ontology/ontology_diagram.png",
        "ontology/knowledge_graph.png",
        "outputs/knowledge_graph.graphml",
        "outputs/knowledge_graph.json",
        "outputs/graph_nodes.csv",
        "outputs/graph_edges.csv",
        "outputs/knowledge_graph_full.png",
        "outputs/answers/sql_query_results.json",
        "outputs/answers/q6_graph_answer.json",
        "outputs/answers/mandatory_answers.json",
        "outputs/answers/mandatory_answers.md",
    ]

    print_header("OUTPUT VERIFICATION")

    missing = []

    for relative_path in required_outputs:

        path = ROOT_DIR / relative_path

        if path.is_file() and path.stat().st_size > 0:

            size_kb = path.stat().st_size / 1024

            print(
                f"[OK] {relative_path} "
                f"({size_kb:.2f} KB)"
            )

        else:

            print(f"[MISSING] {relative_path}")

            missing.append(relative_path)

    if missing:

        raise RuntimeError(
            "One or more required outputs are missing."
        )

    print("\nAll required output files are present.")


# =========================================================
# COMMAND-LINE ARGUMENTS
# =========================================================


def parse_arguments():

    parser = argparse.ArgumentParser(
        description=(
            "Run the Heuro Data Normalization "
            "and Knowledge Graph pipeline."
        )
    )

    parser.add_argument(
        "--refresh",
        action="store_true",
        help=(
            "Refresh supported online data sources "
            "before normalization."
        ),
    )

    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip the final automated test suites.",
    )

    return parser.parse_args()


# =========================================================
# MAIN PIPELINE
# =========================================================


def main():

    args = parse_arguments()

    pipeline_start = time.perf_counter()

    started_at = datetime.now(
        timezone.utc
    ).isoformat()

    completed_steps = []

    current_step = "Environment verification"

    print_header(
        "HEURO - END-TO-END DATA PIPELINE"
    )

    print(f"Started at: {started_at}")

    print(f"Project directory: {ROOT_DIR}")

    print(f"Python executable: {sys.executable}")

    print(
        "Data mode: "
        + (
            "Refresh supported online sources"
            if args.refresh
            else "Reuse collected raw data"
        )
    )

    try:

        verify_environment()

        steps = []

        if args.refresh:
            steps.extend(EXTRACTION_STEPS)

        steps.extend(PIPELINE_STEPS)

        total_steps = len(steps)

        for index, (name, module) in enumerate(
            steps,
            start=1,
        ):

            current_step = name

            result = run_step(
                name,
                module,
                index,
                total_steps,
            )

            completed_steps.append(result)

        current_step = "Output verification"

        verify_outputs()

        if not args.skip_tests:

            current_step = "Automated testing"

            run_tests()

        else:

            print(
                "\nAutomated tests skipped "
                "by command-line option."
            )

    except subprocess.CalledProcessError as error:

        print_header("PIPELINE FAILED")

        print(f"Failed step: {current_step}")

        print(f"Exit code: {error.returncode}")

        print(
            f"Completed steps: "
            f"{len(completed_steps)}"
        )

        print(
            "\nResolve the reported error "
            "before running the pipeline again."
        )

        return 1

    except (FileNotFoundError, RuntimeError) as error:

        print_header("PIPELINE FAILED")

        print(f"Failed step: {current_step}")

        print(str(error))

        return 1

    except KeyboardInterrupt:

        print("\nPipeline interrupted by user.")

        return 130

    total_elapsed = (
        time.perf_counter() - pipeline_start
    )

    print_header("PIPELINE COMPLETED SUCCESSFULLY")

    print("\nExecution summary:")

    for result in completed_steps:

        print(
            f"  [OK] {result['step']} "
            f"({result['duration_seconds']:.2f}s)"
        )

    print(
        f"\nCompleted pipeline steps: "
        f"{len(completed_steps)}"
    )

    print(
        f"Total execution time: "
        f"{total_elapsed:.2f} seconds"
    )

    print(
        "Automated tests: "
        + (
            "Skipped"
            if args.skip_tests
            else "Passed"
        )
    )

    print("\nFinal deliverables:")

    print(
        "  outputs/answers/mandatory_answers.md"
    )

    print(
        "  outputs/answers/mandatory_answers.json"
    )

    print(
        "  outputs/knowledge_graph.graphml"
    )

    print(
        "  ontology/knowledge_graph.png"
    )

    print(
        "\nData limitations remain documented "
        "in the generated reports."
    )

    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())