# Land Parcel Ontology

## 1. Overview

This ontology defines the entities and relationships used to represent land records, administrative locations, nearby infrastructure, climate observations and data sources for the selected parcel in Mataur village, Uttar Pradesh.

The ontology provides a common structure for connecting information collected from different public sources.

## 2. Entity Types

| Entity | Description | Identifier |
|---|---|---|
| Parcel | An individual recorded land parcel | parcel_id |
| Khasra | Cadastral identification number within a village | village code + khasra number |
| Owner | A person or entity associated with a parcel ownership record | owner_id |
| Village | Administrative village containing the parcel | village_id |
| Tehsil | Administrative subdivision containing the village | tehsil_id |
| District | Administrative district containing the tehsil | district_id |
| State | State containing the district | state_id |
| Infrastructure | Mapped physical feature near the study area | asset_id |
| Road | Road or highway infrastructure | asset_id |
| RailwayStation | Mapped railway station | asset_id |
| RailwayLine | Mapped railway track | asset_id |
| Canal | Mapped artificial water channel | asset_id |
| WaterBody | Mapped water feature | asset_id |
| ClimateObservation | Date-specific climate measurements | observation_id |
| SatelliteObservation | Earth-observation measurement or imagery reference | observation_id |
| DataSource | Source from which information was acquired | source identifier |

## 3. Relationships

| Source Entity | Relationship | Target Entity | Description |
|---|---|---|---|
| Parcel | owned_by | Owner | Connects a parcel to its recorded owners |
| Parcel | has_khasra | Khasra | Associates a parcel with its cadastral identifier |
| Parcel | located_in | Village | Identifies the village containing the parcel |
| Village | located_in | Tehsil | Connects a village to its tehsil |
| Tehsil | located_in | District | Connects a tehsil to its district |
| District | located_in | State | Connects a district to its state |
| Parcel | near | Infrastructure | Represents proximity to mapped infrastructure |
| Parcel | has_climate_observation | ClimateObservation | Associates the parcel with relevant climate records |
| Parcel | observed_in | SatelliteObservation | Associates the parcel with available satellite observations |
| Entity | derived_from | DataSource | Identifies the source supporting an entity |

## 4. Infrastructure Classification

Infrastructure is a general entity type with the following subtypes:

- Road
- RailwayStation
- RailwayLine
- Canal
- WaterBody

Each infrastructure record retains its OpenStreetMap identifier and available geometry.

## 5. Relationship Attributes

### owned_by

- share_numerator
- share_denominator
- share_area_ha
- share_area_sqm
- source_reference

### near

- distance_from_parcel_m
- distance_method
- source_reference

### has_climate_observation

- coordinate_basis
- source_reference

### derived_from

- source_url
- access_date

## 6. Constraints

- A parcel must belong to one village.
- A village must belong to one tehsil.
- A tehsil must belong to one district.
- A district must belong to one state.
- A parcel may have multiple recorded owners.
- A parcel may be associated with multiple infrastructure features.
- A parcel may have multiple climate observations.
- Khasra identifiers must be interpreted within their village.
- Infrastructure distances must be non-negative.
- Every instantiated relationship must be supported by available source data or a documented transformation.
- Missing observations must not be represented as fabricated measurements.

## 7. Spatial and Temporal Considerations

Geographical coordinates are represented using WGS 84 (EPSG:4326).

Distances are expressed in metres and calculated using an appropriate spatial method.

When parcel geometry is unavailable, the village reference coordinates may be used as an approximate spatial reference. Such distances must not be interpreted as verified parcel-boundary distances.

Climate observations retain their observation dates, measurement units, source and coordinate basis.

## 8. Implementation

The canonical data model is stored in PostgreSQL with the PostGIS extension.

The knowledge graph is implemented using a directed NetworkX graph populated from database records.

Entity identifiers are used as graph node identifiers. Relationships are represented as directed edges with descriptive labels and supporting attributes.

The ontology defines possible entity types and relationships, while the knowledge graph contains their actual instances.

SatelliteObservation is included in the ontology even when no verified satellite observations are currently available. No corresponding graph instances are created until supporting data is collected.

## 9. Provenance

Data provenance is maintained through the data_provenance and source_retrieval tables.

The provenance records preserve original values, normalized values, transformation rules, source references and access dates.

The graph uses these records to associate entities with their supporting data sources.

## 10. Limitations

The ontology represents information available from the selected public data sources.

Recorded ownership information reflects the retrieved land record and does not independently establish legal title.

Infrastructure proximity and climate observations may be based on village-level reference coordinates when verified parcel geometry is unavailable.