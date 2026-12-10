
# Data Limitations and Acquisition Challenges

## 1. Overview

The project was developed using the data that could be
collected from the specified external sources during
the assignment.

Certain information could not be acquired because of
source accessibility and spatial reference limitations.

These limitations are documented to maintain transparency
and prevent unsupported assumptions.

## 2. UP BhuNaksha Website Accessibility

During the data collection process, I attempted to
access the UP BhuNaksha website to retrieve the
boundary geometry of Khasra 798.

However, the website was not accessible during my
data collection attempts.

As a result, I could not obtain the verified parcel
boundary geometry.

This is a limitation of the current dataset rather
than an assertion that the website is permanently
unavailable.

### Impact

- Verified parcel boundary geometry is unavailable.
- Verified parcel centroid coordinates are unavailable.
- Parcel-boundary-based distance calculations could
  not be completed.
- Reliable parcel-specific satellite analysis could
  not be completed.

### Handling

The available village reference coordinates were
used for applicable spatial calculations.

No assumed parcel polygon or artificial parcel
centroid was introduced.

## 3. Satellite Data Availability

The absence of verified parcel geometry limited my
ability to extract and validate satellite observations
specifically for the selected parcel.

The following observations were not acquired:

| Parameter | Status |
|---|---|
| NDVI | Not available |
| Land cover | Not available |
| Elevation | Not available |

### Handling

Unavailable measurements remain null in the current
dataset.

The database schema and ontology support the future
integration of these measurements.

No fabricated satellite observations were introduced.

## 4. Infrastructure Distance Limitations

Infrastructure distances were calculated using the
available village reference location.

These distances represent approximate spatial distances
from that reference location to mapped infrastructure.

They do not represent:

- Verified distances from the parcel boundary.
- Verified distances from the parcel centroid.
- Road travel distances.
- Travel times.

The distance calculation method is retained with the
corresponding infrastructure records.

## 5. Climate Observation Limitations

NASA POWER observations were acquired using the
available village reference coordinates.

These observations represent conditions associated
with the selected reference location and the spatial
resolution of the source dataset.

They should not be interpreted as independently
measured conditions within the exact parcel boundary.

## 6. Ownership Record Limitations

Ownership information originates from the collected
UP Bhulekh document.

The document has not been independently authenticated
as a legal title record.

The project preserves the recorded ownership information
and available shares without making legal conclusions
about land ownership.

## 7. OpenStreetMap Coverage

OpenStreetMap infrastructure information depends on
the completeness and accuracy of contributed map data.

An infrastructure feature missing from the collected
dataset does not necessarily indicate that the feature
does not exist in the real world.

## 8. Automated Testing Limitations

The combined test execution recorded 155 passing tests.

These tests validate:

- Data normalization.
- Identifier consistency.
- Measurement conversion.
- Spatial processing.
- Knowledge graph integrity.
- SQL and graph consistency.
- Report generation.

Passing automated tests does not independently establish
the accuracy of external source records or compensate
for unavailable datasets.

## 9. Requirement Completion Summary

| Component | Implementation Status |
|---|---|
| Bhulekh land records | Implemented |
| Administrative hierarchy | Implemented |
| GeoDashboard integration | Implemented |
| NASA POWER climate data | Implemented |
| OpenStreetMap infrastructure | Implemented |
| Data normalization | Implemented |
| Data provenance | Implemented |
| PostgreSQL/PostGIS database | Implemented |
| Ontology | Implemented |
| Knowledge graph | Implemented |
| Mandatory query execution | Implemented |
| Automated reports | Implemented |
| Verified parcel boundary | Not acquired |
| Parcel-specific satellite observations | Not acquired |
| Parcel-boundary-based distances | Limited by missing geometry |

The six mandatory query outputs are generated, with
unavailable measurements explicitly identified in the
relevant answers.

## 10. Future Resolution

When verified parcel geometry becomes available:

1. Retrieve and preserve the original parcel boundary.
2. Validate the geometry and coordinate reference system.
3. Update the canonical parcel geometry.
4. Calculate the verified parcel centroid.
5. Recalculate infrastructure distances.
6. Acquire and validate parcel-specific satellite data.
7. Update the database and provenance records.
8. Rebuild the knowledge graph.
9. Regenerate mandatory query answers.
10. Execute the complete automated test suite.

## 11. Development References

Claude and ChatGPT were used as technical references
and development assistance during the project.

The project was integrated, executed, tested and
validated by me as an individual submission.

External data sources, rather than AI-generated
measurements, form the basis of the collected dataset.

## 12. Data Integrity Statement

The project prioritizes traceability and accurate
representation of available information.

Missing data has been documented rather than replaced
with unsupported assumptions or fabricated measurements.
