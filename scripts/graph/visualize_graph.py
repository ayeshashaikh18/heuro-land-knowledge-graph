from pathlib import Path
from collections import Counter
import math

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Patch


ROOT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT_DIR / "outputs"
ONTOLOGY_DIR = ROOT_DIR / "ontology"

GRAPH_PATH = OUTPUT_DIR / "knowledge_graph.graphml"

COLORS = {
    "Parcel": "#4477AA",
    "Khasra": "#88AADD",
    "Owner": "#228833",
    "Village": "#AA3377",
    "Tehsil": "#AA3377",
    "District": "#AA3377",
    "State": "#AA3377",
    "Road": "#EE7733",
    "RailwayStation": "#EE7733",
    "RailwayLine": "#EE7733",
    "Canal": "#EE7733",
    "WaterBody": "#EE7733",
    "Infrastructure": "#EE7733",
    "ClimateObservation": "#66CCEE",
    "SatelliteObservation": "#44AAAA",
    "DataSource": "#BBBBBB",
}

ADMIN_TYPES = {
    "Village",
    "Tehsil",
    "District",
    "State",
}

INFRASTRUCTURE_TYPES = {
    "Road",
    "RailwayStation",
    "RailwayLine",
    "Canal",
    "WaterBody",
    "Infrastructure",
}


def load_graph():
    if not GRAPH_PATH.exists():
        raise FileNotFoundError(
            "Knowledge graph not found. Run "
            "scripts.graph.build_knowledge_graph first."
        )

    return nx.read_graphml(GRAPH_PATH)


def get_parcel(graph):
    parcels = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("entity_type") == "Parcel"
    ]

    if len(parcels) != 1:
        raise ValueError(
            "Expected exactly one selected parcel."
        )

    return parcels[0]


def get_distance(graph, node):
    value = graph.nodes[node].get(
        "distance_from_parcel_m"
    )

    try:
        return float(value)
    except (TypeError, ValueError):
        return float("inf")


def create_summary_graph(graph):
    parcel = get_parcel(graph)
    selected = {parcel}

    # Keep the complete administrative hierarchy.
    for node, data in graph.nodes(data=True):
        entity_type = data.get("entity_type")

        if entity_type in ADMIN_TYPES:
            selected.add(node)

        elif entity_type == "Khasra":
            selected.add(node)

    # Select three representative ownership records.
    owners = sorted(
        node
        for node in graph.successors(parcel)
        if graph.edges[parcel, node].get(
            "relationship"
        ) == "owned_by"
    )

    selected.update(owners[:3])

    # Select the nearest mapped feature of each type.
    for entity_type in sorted(INFRASTRUCTURE_TYPES):
        candidates = [
            node
            for node in graph.successors(parcel)
            if graph.nodes[node].get(
                "entity_type"
            ) == entity_type
            and graph.edges[parcel, node].get(
                "relationship"
            ) == "near"
        ]

        if candidates:
            nearest = min(
                candidates,
                key=lambda node: get_distance(
                    graph, node
                ),
            )

            selected.add(nearest)

    # Include the first and last climate observations.
    observations = sorted(
        [
            node
            for node in graph.successors(parcel)
            if graph.nodes[node].get(
                "entity_type"
            ) == "ClimateObservation"
        ],
        key=lambda node: graph.nodes[node].get(
            "observation_date", ""
        ),
    )

    if observations:
        selected.add(observations[0])
        selected.add(observations[-1])

    # Include available satellite observations.
    for node in graph.successors(parcel):
        if graph.nodes[node].get(
            "entity_type"
        ) == "SatelliteObservation":
            selected.add(node)

    # Include sources supporting the selected entities.
    for node in list(selected):
        for target in graph.successors(node):
            relationship = graph.edges[
                node, target
            ].get("relationship")

            if relationship == "derived_from":
                selected.add(target)

    return graph.subgraph(selected).copy()


def get_label(graph, node):
    data = graph.nodes[node]
    entity_type = data.get("entity_type")

    label = str(data.get("label", node))

    # Use owner identifiers in the visualization.
    # Actual ownership records remain in the database.
    if entity_type == "Owner":
        return f"Owner\n{node}"

    if entity_type == "ClimateObservation":
        observation_date = data.get(
            "observation_date", ""
        )

        return f"NASA POWER\n{observation_date}"

    if entity_type in INFRASTRUCTURE_TYPES:
        distance = get_distance(graph, node)

        if math.isfinite(distance):
            return (
                f"{label}\n"
                f"~{distance / 1000:.2f} km"
            )

    if entity_type == "DataSource":
        return f"Source\n{label}"

    return label


def create_legend():
    categories = {
        "Land parcel / Khasra": "#4477AA",
        "Ownership": "#228833",
        "Administrative location": "#AA3377",
        "Infrastructure": "#EE7733",
        "Climate observation": "#66CCEE",
        "Data source": "#BBBBBB",
    }

    return [
        Patch(
            facecolor=color,
            edgecolor="#444444",
            label=category,
        )
        for category, color in categories.items()
    ]


def visualize_summary(graph, full_graph):
    parcel = get_parcel(graph)

    positions = nx.spring_layout(
        graph,
        seed=42,
        k=2.5 / math.sqrt(
            max(graph.number_of_nodes(), 1)
        ),
        iterations=300,
    )

    node_colors = [
        COLORS.get(
            graph.nodes[node].get("entity_type"),
            "#BBBBBB",
        )
        for node in graph.nodes
    ]

    node_sizes = [
        7000 if node == parcel else 4000
        for node in graph.nodes
    ]

    labels = {
        node: get_label(graph, node)
        for node in graph.nodes
    }

    fig, ax = plt.subplots(figsize=(24, 18))

    nx.draw_networkx_nodes(
        graph,
        positions,
        node_color=node_colors,
        node_size=node_sizes,
        edgecolors="#333333",
        linewidths=1.2,
        ax=ax,
    )

    nx.draw_networkx_edges(
        graph,
        positions,
        node_size=node_sizes,
        edge_color="#888888",
        arrows=True,
        arrowsize=18,
        width=1.3,
        alpha=0.75,
        ax=ax,
    )

    nx.draw_networkx_labels(
        graph,
        positions,
        labels=labels,
        font_size=8,
        font_weight="medium",
        ax=ax,
    )

    # Hide provenance edge labels to reduce clutter.
    # These edges remain present in the graph.
    edge_labels = {
        (source, target): data["relationship"]
        for source, target, data
        in graph.edges(data=True)
        if data.get("relationship") != "derived_from"
    }

    nx.draw_networkx_edge_labels(
        graph,
        positions,
        edge_labels=edge_labels,
        font_size=7,
        rotate=False,
        ax=ax,
    )

    owner_count = sum(
        data.get("entity_type") == "Owner"
        for _, data in full_graph.nodes(data=True)
    )

    infrastructure_count = sum(
        data.get("entity_type")
        in INFRASTRUCTURE_TYPES
        for _, data in full_graph.nodes(data=True)
    )

    climate_count = sum(
        data.get("entity_type")
        == "ClimateObservation"
        for _, data in full_graph.nodes(data=True)
    )

    ax.set_title(
        "Mataur Land Parcel Knowledge Graph",
        fontsize=24,
        fontweight="bold",
        pad=30,
    )

    ax.text(
        0.5,
        1.01,
        (
            f"Summary view | "
            f"{owner_count} ownership entities | "
            f"{infrastructure_count} infrastructure "
            f"features | "
            f"{climate_count} climate observations"
        ),
        transform=ax.transAxes,
        ha="center",
        fontsize=12,
        color="#555555",
    )

    ax.legend(
        handles=create_legend(),
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=3,
        frameon=False,
        fontsize=11,
    )

    fig.text(
        0.5,
        0.025,
        (
            "Representative subset of the complete graph. "
            "Distances use the reference method recorded "
            "in the database. "
            "Climate observations use their recorded "
            "coordinate basis."
        ),
        ha="center",
        fontsize=10,
        color="#555555",
        wrap=True,
    )

    ax.margins(0.15)
    ax.axis("off")

    fig.tight_layout(rect=(0, 0.05, 1, 0.95))

    output_path = (
        ONTOLOGY_DIR / "knowledge_graph.png"
    )

    fig.savefig(
        output_path,
        dpi=250,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    return output_path


def visualize_complete(graph):
    positions = nx.spring_layout(
        graph,
        seed=42,
        iterations=200,
    )

    node_colors = [
        COLORS.get(
            data.get("entity_type"),
            "#BBBBBB",
        )
        for _, data in graph.nodes(data=True)
    ]

    node_sizes = [
        2500
        if data.get("entity_type") == "Parcel"
        else 250
        for _, data in graph.nodes(data=True)
    ]

    # Only label major entities in the full graph.
    labels = {
        node: get_label(graph, node)
        for node, data in graph.nodes(data=True)
        if data.get("entity_type") in {
            "Parcel",
            "Village",
            "Tehsil",
            "District",
            "State",
            "DataSource",
        }
    }

    fig, ax = plt.subplots(figsize=(22, 22))

    nx.draw_networkx_nodes(
        graph,
        positions,
        node_color=node_colors,
        node_size=node_sizes,
        edgecolors="#444444",
        linewidths=0.5,
        ax=ax,
    )

    nx.draw_networkx_edges(
        graph,
        positions,
        node_size=node_sizes,
        edge_color="#999999",
        alpha=0.25,
        arrows=True,
        arrowsize=8,
        width=0.6,
        ax=ax,
    )

    nx.draw_networkx_labels(
        graph,
        positions,
        labels=labels,
        font_size=8,
        ax=ax,
    )

    ax.set_title(
        "Complete Land Parcel Knowledge Graph\n"
        f"{graph.number_of_nodes()} nodes | "
        f"{graph.number_of_edges()} relationships",
        fontsize=22,
        fontweight="bold",
        pad=25,
    )

    ax.legend(
        handles=create_legend(),
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=3,
        frameon=False,
    )

    ax.margins(0.15)
    ax.axis("off")

    fig.tight_layout()

    output_path = (
        OUTPUT_DIR / "knowledge_graph_full.png"
    )

    fig.savefig(
        output_path,
        dpi=250,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    return output_path


def main():
    OUTPUT_DIR.mkdir(
        parents=True, exist_ok=True
    )

    ONTOLOGY_DIR.mkdir(
        parents=True, exist_ok=True
    )

    graph = load_graph()
    summary_graph = create_summary_graph(graph)

    summary_path = visualize_summary(
        summary_graph, graph
    )

    full_path = visualize_complete(graph)

    counts = Counter(
        data.get("entity_type")
        for _, data in graph.nodes(data=True)
    )

    print("\nKnowledge graph visualization completed.")
    print("-" * 45)

    print(
        f"Complete graph: "
        f"{graph.number_of_nodes()} nodes, "
        f"{graph.number_of_edges()} edges"
    )

    print(
        f"Summary graph: "
        f"{summary_graph.number_of_nodes()} nodes, "
        f"{summary_graph.number_of_edges()} edges"
    )

    print("\nEntity counts:")

    for entity_type, count in sorted(counts.items()):
        print(f"  {entity_type}: {count}")

    print("\nGenerated files:")
    print(f"  Summary: {summary_path}")
    print(f"  Complete: {full_path}")


if __name__ == "__main__":
    main()