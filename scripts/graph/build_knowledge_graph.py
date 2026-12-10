import csv
import json
import hashlib
from datetime import date, datetime
from decimal import Decimal

import networkx as nx
from sqlalchemy import text

from scripts.common import PROJECT_ROOT
from scripts.database.db import get_engine


OUTPUT_DIR = PROJECT_ROOT / "outputs"

INFRASTRUCTURE_TYPES = {
    "road": "Road",
    "railway_station": "RailwayStation",
    "railway_line": "RailwayLine",
    "canal": "Canal",
    "water_body": "WaterBody",
}


def fetch_rows(connection, query):
    result = connection.execute(text(query))
    return [dict(row) for row in result.mappings()]


def clean_attributes(row):
    """Convert database values into graph-compatible values."""
    attributes = {}

    for key, value in row.items():
        if value is None:
            continue

        if isinstance(value, Decimal):
            value = float(value)

        elif isinstance(value, (date, datetime)):
            value = value.isoformat()

        elif isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)

        attributes[key] = value

    return attributes


def add_entity(graph, node_id, entity_type, label, row):
    attributes = clean_attributes(row)

    attributes["entity_type"] = entity_type
    attributes["label"] = str(label)

    graph.add_node(str(node_id), **attributes)


def add_relationship(graph, source, target, relationship, **attributes):
    if source not in graph or target not in graph:
        raise ValueError(
            f"Invalid relationship: {source} -> {target}"
        )

    graph.add_edge(
        source,
        target,
        relationship=relationship,
        **clean_attributes(attributes),
    )


def build_knowledge_graph(engine):
    graph = nx.DiGraph()

    with engine.connect() as connection:

        # 1. Administrative hierarchy

        states = fetch_rows(connection, "SELECT * FROM state")

        for row in states:
            add_entity(
                graph,
                row["state_id"],
                "State",
                row["state_name"],
                row,
            )

        districts = fetch_rows(
            connection, "SELECT * FROM district"
        )

        for row in districts:
            add_entity(
                graph,
                row["district_id"],
                "District",
                row["district_name"],
                row,
            )

            add_relationship(
                graph,
                row["district_id"],
                row["state_id"],
                "located_in",
            )

        tehsils = fetch_rows(
            connection, "SELECT * FROM tehsil"
        )

        for row in tehsils:
            add_entity(
                graph,
                row["tehsil_id"],
                "Tehsil",
                row["tehsil_name"],
                row,
            )

            add_relationship(
                graph,
                row["tehsil_id"],
                row["district_id"],
                "located_in",
            )

        villages = fetch_rows(
            connection,
            """
            SELECT village_id, village_name,
                   village_name_script, village_code,
                   tehsil_id, gram_panchayat, block,
                   latitude, longitude,
                   recorded_area_hectares
            FROM village
            """,
        )

        village_codes = {}

        for row in villages:
            village_codes[row["village_id"]] = row["village_code"]

            add_entity(
                graph,
                row["village_id"],
                "Village",
                row["village_name"],
                row,
            )

            add_relationship(
                graph,
                row["village_id"],
                row["tehsil_id"],
                "located_in",
            )

        # 2. Parcels and Khasra identifiers

        parcels = fetch_rows(
            connection,
            """
            SELECT parcel_id, khasra_no, khata_no,
                   village_id, area_value, area_unit,
                   area_sqm, geometry_status,
                   source_reference, gata_unique_code,
                   area_original, area_original_unit,
                   document_status,
                   ST_AsText(geometry) AS geometry_wkt,
                   ST_AsText(centroid) AS centroid_wkt
            FROM parcel
            """,
        )

        for row in parcels:
            parcel_id = row["parcel_id"]

            add_entity(
                graph,
                parcel_id,
                "Parcel",
                f"Parcel {row['khasra_no']}",
                row,
            )

            add_relationship(
                graph,
                parcel_id,
                row["village_id"],
                "located_in",
                source_reference=row["source_reference"],
            )

            village_code = village_codes[row["village_id"]]

            khasra_id = (
                f"K_{village_code}_{row['khasra_no']}"
            )

            add_entity(
                graph,
                khasra_id,
                "Khasra",
                f"Khasra {row['khasra_no']}",
                {
                    "khasra_no": row["khasra_no"],
                    "village_code": village_code,
                    "source_reference": row["source_reference"],
                },
            )

            add_relationship(
                graph,
                parcel_id,
                khasra_id,
                "has_khasra",
                source_reference=row["source_reference"],
            )

        # 3. Owners and ownership relationships

        owners = fetch_rows(
            connection,
            """
            SELECT owner_id, owner_name,
                   owner_name_script, owner_type,
                   source_reference
            FROM owner
            """,
        )

        for row in owners:
            add_entity(
                graph,
                row["owner_id"],
                "Owner",
                row["owner_name"],
                row,
            )

        ownership_records = fetch_rows(
            connection,
            "SELECT * FROM parcel_owner",
        )

        for row in ownership_records:
            attributes = {
                key: value
                for key, value in row.items()
                if key not in ("parcel_id", "owner_id")
            }

            add_relationship(
                graph,
                row["parcel_id"],
                row["owner_id"],
                "owned_by",
                **attributes,
            )

        # 4. Infrastructure

        infrastructure = fetch_rows(
            connection,
            """
            SELECT asset_id, asset_type, subtype,
                   name, alternate_name, display_name,
                   ref, feature_group, osm_type, osm_id,
                   latitude, longitude,
                   distance_from_parcel_m,
                   distance_method, source_reference,
                   ST_AsText(geometry) AS geometry_wkt
            FROM infrastructure
            """,
        )

        # The current database represents one selected parcel.
        # Infrastructure distances were calculated for this study area.
        if len(parcels) != 1:
            raise ValueError(
                "Expected exactly one primary parcel."
            )

        selected_parcel = parcels[0]["parcel_id"]

        for row in infrastructure:
            entity_type = INFRASTRUCTURE_TYPES.get(
                row["asset_type"], "Infrastructure"
            )

            label = (
                row["display_name"]
                or row["name"]
                or row["asset_id"]
            )

            add_entity(
                graph,
                row["asset_id"],
                entity_type,
                label,
                row,
            )

            add_relationship(
                graph,
                selected_parcel,
                row["asset_id"],
                "near",
                distance_from_parcel_m=row[
                    "distance_from_parcel_m"
                ],
                distance_method=row["distance_method"],
                source_reference=row["source_reference"],
            )

        # 5. Climate observations

        observations = fetch_rows(
            connection,
            "SELECT * FROM climate_observation",
        )

        for row in observations:
            observation_id = row["observation_id"]

            add_entity(
                graph,
                observation_id,
                "ClimateObservation",
                f"{row['source']} {row['observation_date']}",
                row,
            )

            add_relationship(
                graph,
                row["parcel_id"],
                observation_id,
                "has_climate_observation",
                coordinate_basis=row["coordinate_basis"],
                source_reference=row["source_reference"],
            )

        # 6. Data provenance

        provenance = fetch_rows(
            connection,
            """
            SELECT provenance_id, entity_type,
                   entity_id, source_name,
                   source_url, access_date
            FROM data_provenance
            ORDER BY provenance_id
            """,
        )

        for row in provenance:
            entity_id = row["entity_id"]

            # Some provenance records describe supporting
            # records rather than standalone graph entities.
            if entity_id not in graph:
                continue

            source_name = row["source_name"]
            source_url = row["source_url"] or ""

            source_key = f"{source_name}|{source_url}"

            source_hash = hashlib.sha256(
                source_key.encode("utf-8")
            ).hexdigest()[:16]

            source_id = f"SRC_{source_hash}"

            if source_id not in graph:
                add_entity(
                    graph,
                    source_id,
                    "DataSource",
                    source_name,
                    {
                        "source_name": source_name,
                        "source_url": source_url,
                    },
                )

            if graph.has_edge(entity_id, source_id):
                edge = graph.edges[entity_id, source_id]

                existing_ids = json.loads(
                    edge["provenance_ids"]
                )

                existing_ids.append(row["provenance_id"])

                edge["provenance_ids"] = json.dumps(
                    sorted(set(existing_ids))
                )

                access_dates = json.loads(
                    edge["access_dates"]
                )

                if row["access_date"] is not None:
                    access_dates.append(
                        str(row["access_date"])
                    )

                edge["access_dates"] = json.dumps(
                    sorted(set(access_dates))
                )

            else:
                dates = []

                if row["access_date"] is not None:
                    dates.append(str(row["access_date"]))

                add_relationship(
                    graph,
                    entity_id,
                    source_id,
                    "derived_from",
                    source_url=source_url,
                    access_dates=json.dumps(dates),
                    provenance_ids=json.dumps(
                        [row["provenance_id"]]
                    ),
                )

    return graph


def export_graph(graph):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # GraphML: machine-readable graph

    graphml_path = OUTPUT_DIR / "knowledge_graph.graphml"

    nx.write_graphml(graph, graphml_path)

    # JSON: complete graph structure

    json_path = OUTPUT_DIR / "knowledge_graph.json"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(
            nx.node_link_data(graph),
            file,
            indent=2,
            ensure_ascii=False,
        )

    # CSV: graph nodes

    nodes_path = OUTPUT_DIR / "graph_nodes.csv"

    with nodes_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "node_id",
                "entity_type",
                "label",
                "attributes",
            ],
        )

        writer.writeheader()

        for node_id, attributes in graph.nodes(data=True):
            writer.writerow(
                {
                    "node_id": node_id,
                    "entity_type": attributes["entity_type"],
                    "label": attributes["label"],
                    "attributes": json.dumps(
                        attributes,
                        ensure_ascii=False,
                    ),
                }
            )

    # CSV: graph relationships

    edges_path = OUTPUT_DIR / "graph_edges.csv"

    with edges_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source",
                "relationship",
                "target",
                "attributes",
            ],
        )

        writer.writeheader()

        for source, target, attributes in graph.edges(data=True):
            writer.writerow(
                {
                    "source": source,
                    "relationship": attributes["relationship"],
                    "target": target,
                    "attributes": json.dumps(
                        attributes,
                        ensure_ascii=False,
                    ),
                }
            )

    print("\nGraph files exported:")
    print(f"  {graphml_path}")
    print(f"  {json_path}")
    print(f"  {nodes_path}")
    print(f"  {edges_path}")


def print_summary(graph):
    from collections import Counter

    node_counts = Counter(
        attributes["entity_type"]
        for _, attributes in graph.nodes(data=True)
    )

    relationship_counts = Counter(
        attributes["relationship"]
        for _, _, attributes in graph.edges(data=True)
    )

    print("\nKnowledge graph summary")
    print("-" * 45)

    print(f"Total nodes: {graph.number_of_nodes()}")
    print(f"Total edges: {graph.number_of_edges()}")

    print("\nEntity types:")

    for entity_type, count in sorted(node_counts.items()):
        print(f"  {entity_type}: {count}")

    print("\nRelationships:")

    for relationship, count in sorted(
        relationship_counts.items()
    ):
        print(f"  {relationship}: {count}")


def main():
    engine = get_engine()

    try:
        graph = build_knowledge_graph(engine)

        if graph.number_of_nodes() == 0:
            raise RuntimeError("Knowledge graph is empty.")

        print_summary(graph)
        export_graph(graph)

        print("\nKnowledge graph generated successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()