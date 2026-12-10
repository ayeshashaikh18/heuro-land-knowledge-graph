import math

import networkx as nx
import pytest

from scripts.graph.build_ontology import build_ontology
from scripts.graph.build_knowledge_graph import (
    add_entity,
    add_relationship,
    clean_attributes,
)
from scripts.graph.visualize_graph import (
    load_graph,
    get_parcel,
    create_summary_graph,
    INFRASTRUCTURE_TYPES,
)


@pytest.fixture(scope="module")
def ontology():
    return build_ontology()


@pytest.fixture(scope="module")
def graph():
    return load_graph()


@pytest.fixture(scope="module")
def parcel(graph):
    return get_parcel(graph)


# ----------------------------------------
# Ontology tests
# ----------------------------------------

def test_ontology_is_directed(ontology):
    assert ontology.is_directed()


def test_ontology_contains_required_entities(ontology):
    required = {
        "Parcel",
        "Owner",
        "Khasra",
        "Village",
        "Tehsil",
        "District",
        "State",
        "Infrastructure",
        "ClimateObservation",
        "SatelliteObservation",
        "DataSource",
    }

    assert required.issubset(ontology.nodes)


def test_ontology_ownership_relationship(ontology):
    assert (
        ontology.edges["Parcel", "Owner"]["relationship"]
        == "owned_by"
    )


def test_ontology_location_relationship(ontology):
    assert (
        ontology.edges["Parcel", "Village"]["relationship"]
        == "located_in"
    )


def test_ontology_infrastructure_relationship(ontology):
    assert (
        ontology.edges["Parcel", "Infrastructure"][
            "relationship"
        ]
        == "near"
    )


# ----------------------------------------
# Graph utility tests
# ----------------------------------------

def test_add_entity():
    graph = nx.DiGraph()

    add_entity(
        graph,
        "TEST_PARCEL",
        "Parcel",
        "Test Parcel",
        {"area_value": 0.25},
    )

    assert "TEST_PARCEL" in graph
    assert graph.nodes["TEST_PARCEL"]["entity_type"] == "Parcel"
    assert graph.nodes["TEST_PARCEL"]["area_value"] == 0.25


def test_add_relationship():
    graph = nx.DiGraph()

    graph.add_node("TEST_PARCEL")
    graph.add_node("TEST_OWNER")

    add_relationship(
        graph,
        "TEST_PARCEL",
        "TEST_OWNER",
        "owned_by",
    )

    assert graph.has_edge("TEST_PARCEL", "TEST_OWNER")

    assert (
        graph.edges["TEST_PARCEL", "TEST_OWNER"][
            "relationship"
        ]
        == "owned_by"
    )


def test_invalid_relationship_is_rejected():
    graph = nx.DiGraph()
    graph.add_node("TEST_PARCEL")

    with pytest.raises(ValueError):
        add_relationship(
            graph,
            "TEST_PARCEL",
            "NON_EXISTENT_OWNER",
            "owned_by",
        )


def test_missing_attributes_are_removed():
    result = clean_attributes(
        {
            "name": "Test",
            "geometry": None,
            "area": 0.25,
        }
    )

    assert "geometry" not in result
    assert result["name"] == "Test"
    assert result["area"] == 0.25


# ----------------------------------------
# Actual knowledge graph tests
# ----------------------------------------

def test_knowledge_graph_is_not_empty(graph):
    assert graph.number_of_nodes() > 0
    assert graph.number_of_edges() > 0


def test_knowledge_graph_is_directed(graph):
    assert graph.is_directed()


def test_all_nodes_have_entity_type(graph):
    for _, attributes in graph.nodes(data=True):
        assert "entity_type" in attributes


def test_all_nodes_have_labels(graph):
    for _, attributes in graph.nodes(data=True):
        assert "label" in attributes


def test_all_edges_have_relationship(graph):
    for _, _, attributes in graph.edges(data=True):
        assert "relationship" in attributes


def test_exactly_one_primary_parcel(graph):
    parcels = [
        node
        for node, attributes in graph.nodes(data=True)
        if attributes["entity_type"] == "Parcel"
    ]

    assert len(parcels) == 1


def test_selected_parcel_identifier(graph, parcel):
    assert graph.nodes[parcel]["khasra_no"] == "798"


def test_parcel_area_conversion(graph, parcel):
    attributes = graph.nodes[parcel]

    area_hectares = float(attributes["area_value"])
    area_sqm = float(attributes["area_sqm"])

    assert math.isclose(
        area_hectares * 10000,
        area_sqm,
        rel_tol=1e-6,
    )


def test_parcel_has_khasra_relationship(graph, parcel):
    khasras = [
        target
        for target in graph.successors(parcel)
        if graph.edges[parcel, target]["relationship"]
        == "has_khasra"
    ]

    assert len(khasras) == 1

    assert (
        graph.nodes[khasras[0]]["entity_type"]
        == "Khasra"
    )


def test_parcel_has_owners(graph, parcel):
    owners = [
        target
        for target in graph.successors(parcel)
        if graph.edges[parcel, target]["relationship"]
        == "owned_by"
    ]

    assert len(owners) > 0

    for owner in owners:
        assert graph.nodes[owner]["entity_type"] == "Owner"


def test_ownership_record_count(graph, parcel):
    owners = [
        target
        for target in graph.successors(parcel)
        if graph.edges[parcel, target]["relationship"]
        == "owned_by"
    ]

    assert len(owners) == 16


# ----------------------------------------
# Administrative hierarchy tests
# ----------------------------------------

def get_location_parent(graph, node):
    parents = [
        target
        for target in graph.successors(node)
        if graph.edges[node, target]["relationship"]
        == "located_in"
    ]

    assert len(parents) == 1

    return parents[0]


def test_administrative_hierarchy(graph, parcel):
    village = get_location_parent(graph, parcel)
    tehsil = get_location_parent(graph, village)
    district = get_location_parent(graph, tehsil)
    state = get_location_parent(graph, district)

    assert graph.nodes[village]["entity_type"] == "Village"
    assert graph.nodes[tehsil]["entity_type"] == "Tehsil"
    assert graph.nodes[district]["entity_type"] == "District"
    assert graph.nodes[state]["entity_type"] == "State"

    assert graph.nodes[village]["village_name"] == "Mataur"
    assert graph.nodes[tehsil]["tehsil_name"] == "Sardhana"
    assert graph.nodes[district]["district_name"] == "Meerut"
    assert graph.nodes[state]["state_name"] == "Uttar Pradesh"


def test_official_administrative_codes(graph, parcel):
    village = get_location_parent(graph, parcel)
    tehsil = get_location_parent(graph, village)
    district = get_location_parent(graph, tehsil)
    state = get_location_parent(graph, district)

    assert str(graph.nodes[village]["village_code"]) == "118661"
    assert str(graph.nodes[tehsil]["tehsil_code"]) == "00732"
    assert str(graph.nodes[district]["district_code"]) == "138"
    assert str(graph.nodes[state]["state_code"]) == "09"


# ----------------------------------------
# Infrastructure tests
# ----------------------------------------

def test_parcel_has_infrastructure(graph, parcel):
    infrastructure = [
        target
        for target in graph.successors(parcel)
        if graph.edges[parcel, target]["relationship"]
        == "near"
    ]

    assert len(infrastructure) > 0

    for node in infrastructure:
        assert (
            graph.nodes[node]["entity_type"]
            in INFRASTRUCTURE_TYPES
        )


def test_infrastructure_record_count(graph, parcel):
    infrastructure = [
        target
        for target in graph.successors(parcel)
        if graph.edges[parcel, target]["relationship"]
        == "near"
    ]

    assert len(infrastructure) == 92


def test_infrastructure_distances_are_valid(graph):
    for _, _, attributes in graph.edges(data=True):
        if attributes["relationship"] != "near":
            continue

        distance = attributes.get(
            "distance_from_parcel_m"
        )

        if distance is not None:
            assert math.isfinite(float(distance))
            assert float(distance) >= 0


def test_infrastructure_distance_method_is_preserved(graph):
    for _, _, attributes in graph.edges(data=True):
        if attributes["relationship"] == "near":
            assert attributes.get("distance_method")


# ----------------------------------------
# Climate observation tests
# ----------------------------------------

def test_climate_observation_count(graph, parcel):
    observations = [
        target
        for target in graph.successors(parcel)
        if graph.edges[parcel, target]["relationship"]
        == "has_climate_observation"
    ]

    assert len(observations) == 31


def test_climate_observations_have_dates(graph):
    for _, attributes in graph.nodes(data=True):
        if attributes["entity_type"] == "ClimateObservation":
            assert attributes.get("observation_date")


def test_climate_observation_dates_are_unique(graph):
    dates = [
        attributes["observation_date"]
        for _, attributes in graph.nodes(data=True)
        if attributes["entity_type"] == "ClimateObservation"
    ]

    assert len(dates) == len(set(dates))


def test_climate_missing_values_are_not_sentinels(graph):
    fields = [
        "temp_c",
        "precip_mm",
        "solar_kwh_m2",
    ]

    for _, attributes in graph.nodes(data=True):
        if attributes["entity_type"] != "ClimateObservation":
            continue

        for field in fields:
            value = attributes.get(field)

            if value is not None:
                assert float(value) != -999.0


def test_climate_coordinate_basis_is_preserved(graph):
    for _, _, attributes in graph.edges(data=True):
        if (
            attributes["relationship"]
            == "has_climate_observation"
        ):
            assert attributes.get("coordinate_basis")


# ----------------------------------------
# Provenance tests
# ----------------------------------------

def test_data_source_nodes_exist(graph):
    sources = [
        node
        for node, attributes in graph.nodes(data=True)
        if attributes["entity_type"] == "DataSource"
    ]

    assert len(sources) > 0


def test_provenance_relationships_target_sources(graph):
    for _, target, attributes in graph.edges(data=True):
        if attributes["relationship"] == "derived_from":
            assert (
                graph.nodes[target]["entity_type"]
                == "DataSource"
            )


def test_provenance_identifiers_are_preserved(graph):
    for _, _, attributes in graph.edges(data=True):
        if attributes["relationship"] == "derived_from":
            assert attributes.get("provenance_ids")


# ----------------------------------------
# Summary graph tests
# ----------------------------------------

def test_summary_graph_contains_parcel(graph, parcel):
    summary = create_summary_graph(graph)

    assert parcel in summary


def test_summary_graph_is_smaller_than_complete_graph(graph):
    summary = create_summary_graph(graph)

    assert (
        summary.number_of_nodes()
        < graph.number_of_nodes()
    )


def test_summary_graph_contains_only_existing_nodes(graph):
    summary = create_summary_graph(graph)

    assert set(summary.nodes).issubset(graph.nodes)


def test_summary_graph_contains_only_existing_edges(graph):
    summary = create_summary_graph(graph)

    assert set(summary.edges).issubset(graph.edges)