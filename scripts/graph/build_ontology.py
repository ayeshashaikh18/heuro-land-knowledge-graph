from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Patch


ROOT_DIR = Path(__file__).resolve().parents[2]
ONTOLOGY_DIR = ROOT_DIR / "ontology"


def build_ontology():
    graph = nx.DiGraph()

    entities = {
        "Parcel": "land",
        "Khasra": "land",
        "Owner": "ownership",
        "Village": "administrative",
        "Tehsil": "administrative",
        "District": "administrative",
        "State": "administrative",
        "Infrastructure": "infrastructure",
        "Road": "infrastructure",
        "RailwayStation": "infrastructure",
        "RailwayLine": "infrastructure",
        "Canal": "infrastructure",
        "WaterBody": "infrastructure",
        "ClimateObservation": "observation",
        "SatelliteObservation": "observation",
        "DataSource": "provenance",
    }

    for entity, category in entities.items():
        graph.add_node(entity, category=category)

    relationships = [
        ("Parcel", "Owner", "owned_by"),
        ("Parcel", "Khasra", "has_khasra"),
        ("Parcel", "Village", "located_in"),
        ("Village", "Tehsil", "located_in"),
        ("Tehsil", "District", "located_in"),
        ("District", "State", "located_in"),
        ("Parcel", "Infrastructure", "near"),
        ("Road", "Infrastructure", "is_a"),
        ("RailwayStation", "Infrastructure", "is_a"),
        ("RailwayLine", "Infrastructure", "is_a"),
        ("Canal", "Infrastructure", "is_a"),
        ("WaterBody", "Infrastructure", "is_a"),
        (
            "Parcel",
            "ClimateObservation",
            "has_climate_observation",
        ),
        (
            "Parcel",
            "SatelliteObservation",
            "observed_in",
        ),
        ("Parcel", "DataSource", "derived_from"),
    ]

    for source, target, relationship in relationships:
        graph.add_edge(
            source,
            target,
            relationship=relationship,
        )

    return graph


def visualize_ontology(graph):
    ONTOLOGY_DIR.mkdir(parents=True, exist_ok=True)

    colors = {
        "land": "#4477AA",
        "ownership": "#228833",
        "administrative": "#AA3377",
        "infrastructure": "#EE7733",
        "observation": "#66CCEE",
        "provenance": "#BBBBBB",
    }

    positions = {
        "Parcel": (0, 0),
        "Owner": (-3, 2),
        "Khasra": (0, 2),
        "DataSource": (3, 2),
        "Village": (-3, 0),
        "Tehsil": (-5, 0),
        "District": (-5, -2),
        "State": (-5, -4),
        "Infrastructure": (3, 0),
        "Road": (6, 4),
        "RailwayStation": (6, 2),
        "RailwayLine": (6, 0),
        "Canal": (6, -2),
        "WaterBody": (6, -4),
        "ClimateObservation": (-1.5, -3),
        "SatelliteObservation": (2, -3),
    }

    node_colors = [
        colors[graph.nodes[node]["category"]]
        for node in graph.nodes
    ]

    labels = {
        "Parcel": "Parcel",
        "Khasra": "Khasra",
        "Owner": "Owner",
        "Village": "Village",
        "Tehsil": "Tehsil",
        "District": "District",
        "State": "State",
        "Infrastructure": "Infrastructure",
        "Road": "Road",
        "RailwayStation": "Railway\nStation",
        "RailwayLine": "Railway\nLine",
        "Canal": "Canal",
        "WaterBody": "Water\nBody",
        "ClimateObservation": "Climate\nObservation",
        "SatelliteObservation": "Satellite\nObservation",
        "DataSource": "Data\nSource",
    }

    fig, ax = plt.subplots(figsize=(20, 12))

    nx.draw_networkx_nodes(
        graph,
        positions,
        node_color=node_colors,
        node_size=5500,
        edgecolors="#333333",
        linewidths=1.2,
        ax=ax,
    )

    nx.draw_networkx_labels(
        graph,
        positions,
        labels=labels,
        font_size=10,
        font_weight="bold",
        ax=ax,
    )

    nx.draw_networkx_edges(
        graph,
        positions,
        edge_color="#666666",
        arrows=True,
        arrowsize=22,
        node_size=5500,
        width=1.5,
        ax=ax,
    )

    edge_labels = nx.get_edge_attributes(
        graph, "relationship"
    )

    nx.draw_networkx_edge_labels(
        graph,
        positions,
        edge_labels=edge_labels,
        font_size=8,
        rotate=False,
        ax=ax,
    )

    legend = [
        Patch(
            facecolor=color,
            edgecolor="#333333",
            label=category.title(),
        )
        for category, color in colors.items()
    ]

    ax.legend(
        handles=legend,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.03),
        ncol=6,
        frameon=False,
    )

    ax.set_title(
        "Land Parcel Ontology",
        fontsize=22,
        fontweight="bold",
        pad=25,
    )

    ax.margins(0.15)
    ax.axis("off")

    plt.tight_layout()

    output_path = ONTOLOGY_DIR / "ontology_diagram.png"

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    return output_path


def main():
    graph = build_ontology()

    image_path = visualize_ontology(graph)

    graph_path = ONTOLOGY_DIR / "ontology.graphml"
    nx.write_graphml(graph, graph_path)

    print("Ontology generated successfully.")
    print(f"Entity types: {graph.number_of_nodes()}")
    print(f"Relationships: {graph.number_of_edges()}")
    print(f"Diagram: {image_path}")
    print(f"GraphML: {graph_path}")


if __name__ == "__main__":
    main()