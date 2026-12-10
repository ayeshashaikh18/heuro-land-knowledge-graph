import json
from collections import Counter
from pathlib import Path

import networkx as nx


ROOT_DIR = Path(__file__).resolve().parents[2]

GRAPH_PATH = (
    ROOT_DIR / "outputs" / "knowledge_graph.graphml"
)

OUTPUT_DIR = ROOT_DIR / "outputs" / "answers"

PARCEL_ID = "P_118661_798"


def load_knowledge_graph():
    """Load the existing knowledge graph."""

    if not GRAPH_PATH.exists():
        raise FileNotFoundError(
            f"Knowledge graph not found: {GRAPH_PATH}"
        )

    return nx.read_graphml(GRAPH_PATH)


def get_related_entities(graph, node_id, relationship):
    """Retrieve entities connected by a specific relationship."""

    if node_id not in graph:
        raise ValueError(
            f"Node not found: {node_id}"
        )

    results = []

    for target in graph.successors(node_id):

        edge = graph.edges[node_id, target]

        if edge.get("relationship") != relationship:
            continue

        results.append(
            {
                "node_id": target,
                "entity_type": graph.nodes[target].get(
                    "entity_type"
                ),
                "label": graph.nodes[target].get("label"),
                "attributes": dict(graph.nodes[target]),
                "relationship": dict(edge),
            }
        )

    return results


def get_administrative_hierarchy(graph, parcel_id):
    """Traverse the administrative hierarchy."""

    hierarchy = []

    current_node = parcel_id

    visited = {parcel_id}

    while True:

        parents = get_related_entities(
            graph,
            current_node,
            "located_in",
        )

        if not parents:
            break

        if len(parents) != 1:
            raise ValueError(
                f"Multiple location parents for {current_node}"
            )

        parent = parents[0]

        parent_id = parent["node_id"]

        if parent_id in visited:
            raise ValueError(
                "Cycle detected in administrative hierarchy."
            )

        visited.add(parent_id)

        hierarchy.append(parent)

        current_node = parent_id

    return hierarchy


def get_parcel_subgraph(graph, parcel_id):
    """Retrieve all entities reachable from the parcel."""

    if parcel_id not in graph:
        raise ValueError(
            f"Parcel not found: {parcel_id}"
        )

    related_nodes = nx.descendants(
        graph,
        parcel_id,
    )

    related_nodes.add(parcel_id)

    return graph.subgraph(related_nodes).copy()


def generate_graph_answer(graph, parcel_id=PARCEL_ID):
    """Generate the structured answer to Question 6."""

    if parcel_id not in graph:
        raise ValueError(
            f"Selected parcel not found: {parcel_id}"
        )

    if graph.nodes[parcel_id].get(
        "entity_type"
    ) != "Parcel":
        raise ValueError(
            "Selected node is not a parcel."
        )

    parcel = dict(graph.nodes[parcel_id])

    owners = get_related_entities(
        graph,
        parcel_id,
        "owned_by",
    )

    khasra = get_related_entities(
        graph,
        parcel_id,
        "has_khasra",
    )

    hierarchy = get_administrative_hierarchy(
        graph,
        parcel_id,
    )

    infrastructure = get_related_entities(
        graph,
        parcel_id,
        "near",
    )

    climate = get_related_entities(
        graph,
        parcel_id,
        "has_climate_observation",
    )

    satellite = get_related_entities(
        graph,
        parcel_id,
        "observed_in",
    )

    subgraph = get_parcel_subgraph(
        graph,
        parcel_id,
    )

    sources = [
        {
            "node_id": node,
            **dict(attributes),
        }
        for node, attributes in subgraph.nodes(data=True)
        if attributes.get("entity_type") == "DataSource"
    ]

    entity_counts = Counter(
        attributes.get("entity_type")
        for _, attributes in subgraph.nodes(data=True)
    )

    relationship_counts = Counter(
        attributes.get("relationship")
        for _, _, attributes in subgraph.edges(data=True)
    )

    answer = {
        "question": (
            "Show the relationship graph for "
            "the selected parcel."
        ),

        "parcel_id": parcel_id,

        "parcel": parcel,

        "summary": {
            "total_nodes": subgraph.number_of_nodes(),
            "total_edges": subgraph.number_of_edges(),
            "ownership_records": len(owners),
            "khasra_records": len(khasra),
            "administrative_levels": len(hierarchy),
            "infrastructure_records": len(infrastructure),
            "climate_observations": len(climate),
            "satellite_observations": len(satellite),
            "data_sources": len(sources),
        },

        "entity_counts": dict(entity_counts),

        "relationship_counts": dict(relationship_counts),

        "administrative_hierarchy": hierarchy,

        "khasra": khasra,

        "owners": owners,

        "infrastructure": infrastructure,

        "climate_observations": climate,

        "satellite_observations": satellite,

        "data_sources": sources,

        "nodes": [
            {
                "node_id": node,
                **dict(attributes),
            }
            for node, attributes in subgraph.nodes(data=True)
        ],

        "edges": [
            {
                "source": source,
                "target": target,
                **dict(attributes),
            }
            for source, target, attributes
            in subgraph.edges(data=True)
        ],

        "visualizations": {
            "summary": "ontology/knowledge_graph.png",
            "complete": "outputs/knowledge_graph_full.png",
        },
    }

    return answer


def export_graph_answer(answer):
    """Export Question 6 as a JSON file."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        OUTPUT_DIR / "q6_graph_answer.json"
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            answer,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

    return output_path


def print_graph_summary(answer):
    """Print a readable graph query result."""

    print("\n" + "=" * 60)
    print("Q6. PARCEL KNOWLEDGE GRAPH")
    print("=" * 60)

    print(
        f"\nSelected parcel: "
        f"{answer['parcel_id']}"
    )

    print("\nGraph statistics:")

    for key, value in answer["summary"].items():

        label = key.replace("_", " ").title()

        print(f"  {label}: {value}")

    print("\nAdministrative hierarchy:")

    hierarchy = [
        answer["parcel"].get(
            "label",
            answer["parcel_id"],
        )
    ]

    hierarchy.extend(
        record["label"]
        for record in answer[
            "administrative_hierarchy"
        ]
    )

    print("  " + " -> ".join(hierarchy))

    print("\nRelationship types:")

    for relationship, count in sorted(
        answer["relationship_counts"].items()
    ):

        print(f"  {relationship}: {count}")

    print("\nData sources:")

    for source in answer["data_sources"]:

        print(
            f"  {source.get('label', source['node_id'])}"
        )

    if not answer["satellite_observations"]:

        print(
            "\nSatellite observations: "
            "Not available in the current graph."
        )

    print("\nVisualizations:")

    for name, path in answer[
        "visualizations"
    ].items():

        print(f"  {name.title()}: {path}")

    print("=" * 60)


def main():

    graph = load_knowledge_graph()

    answer = generate_graph_answer(graph)

    output_path = export_graph_answer(answer)

    print_graph_summary(answer)

    print(
        f"\nGraph answer saved to: {output_path}"
    )

    print(
        "\nKnowledge graph query completed successfully."
    )


if __name__ == "__main__":
    main()