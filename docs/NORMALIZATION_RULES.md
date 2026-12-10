
# Data Normalization Rules

## 1. Overview

The normalization layer converts heterogeneous land,
administrative, infrastructure and climate records into
consistent canonical representations.

Original values are retained through provenance records
where applicable.

## 2. Text Normalization

### Rule

Remove unnecessary leading, trailing and repeated
whitespace from text values.

### Example

| Original Value | Normalized Value |
|---|---|
| " Mataur " | Mataur |
| "Uttar  Pradesh" | Uttar Pradesh |

### Purpose

Prevent inconsistent text formatting from creating
unnecessary variations of the same entity.

## 3. Multilingual Name Handling

### Rule

Preserve original script information while maintaining
canonical representations for recognized administrative
names.

### Purpose

Support multilingual land records without losing their
original information.

Unknown names are not automatically translated or
assigned an assumed identity.

## 4. Administrative Code Normalization

### Rule

Administrative codes are stored as identifiers rather
than ordinary numerical measurements.

Leading zeros are preserved.

| Administrative Level | Official Code |
|---|---|
| State | 09 |
| District | 138 |
| Tehsil | 00732 |
| Village | 118661 |

### Purpose

Maintain compatibility with official administrative
identifiers.

## 5. Canonical Entity Identifiers

### Rule

Generate stable identifiers for normalized entities.

| Entity | Canonical Identifier |
|---|---|
| State | S_09 |
| District | D_138 |
| Tehsil | T_00732 |
| Village | V_118661 |
| Parcel | P_118661_798 |

### Purpose

Support consistent entity relationships across the
relational database and knowledge graph.

## 6. Khasra and Khata Normalization

### Rule

Standardize identifier formatting while preserving
original source representations.

Formatting variations must not create duplicate parcels.

Distinct Khasra numbers must remain distinct.

### Example

| Field | Original Value | Normalized Value |
|---|---|---|
| Khasra | " 798 " | 798 |
| Khata | 00155 | 155 |

The original Khata value is retained separately.

## 7. Area Unit Standardization

### Rule

Convert supported parcel area measurements into
square metres.

### Conversion

1 hectare = 10,000 square metres.

### Selected Parcel

Original area: 0.025 hectares.

Normalized area:

0.025 × 10,000 = 250 square metres.

Original values and units are preserved.

Region-dependent units such as bigha are not converted
without a reliable regional conversion factor.

## 8. Ownership Normalization

### Rule

Separate individual owner entities from parcel-owner
relationships.

Preserve available ownership information, including:

- Owner identifier.
- Recorded owner name.
- Original script.
- Ownership share numerator.
- Ownership share denominator.
- Recorded share area.
- Source reference.

### Identity Resolution

Formatting variations are normalized where appropriate.

Identical names alone are not sufficient evidence to
merge different individuals.

Ambiguous ownership records are retained with validation
warnings where applicable.

### Ownership Validation

Ownership shares and recorded share areas are checked
for consistency when sufficient information is available.

Source values are not silently modified to force
ownership totals to match.

## 9. Infrastructure Classification

### Rule

Classify OpenStreetMap features using their available
source attributes and tags.

| Feature | Canonical Category |
|---|---|
| Road | road |
| Railway station | railway_station |
| Railway track | railway_line |
| Canal | canal |
| Water body | water_body |

### Purpose

Enable consistent infrastructure filtering and
distance-based queries.

Original OSM identifiers and available attributes
are preserved.

## 10. Infrastructure Name and Alias Handling

### Rule

Maintain original infrastructure names and references
while resolving supported naming variations and aliases.

Highway aliases are applied only where supported by
the implemented normalization rules.

Unnamed infrastructure features receive descriptive
display labels rather than invented official names.

## 11. Geometry and Distance Normalization

### Rule

Represent infrastructure geometries in a consistent
spatial format.

Distance calculations use appropriate projected
coordinate reference systems.

Distances are stored in metres and may be displayed
in kilometres.

### Conversion

Distance in kilometres = Distance in metres / 1000.

### Reference Geometry

Verified parcel geometry is preferred when available.

For the current dataset, the village reference point
is used because parcel geometry could not be obtained.

The distance calculation method is retained with
each applicable infrastructure record.

## 12. Climate Measurement Normalization

### Rule

Standardize climate observations into consistent
measurement units.

| Parameter | Normalized Unit |
|---|---|
| Temperature | Degrees Celsius |
| Precipitation | Millimetres |
| Solar radiation | kWh/m² |

Solar radiation is converted from MJ/m² where
required by the source unit.

### Conversion

1 kWh = 3.6 MJ.

Therefore:

Solar radiation in kWh/m² =
Solar radiation in MJ/m² / 3.6.

The original measurement and unit are retained
where applicable.

## 13. Missing-Value Handling

### Rule

Recognized missing-value sentinels are converted
into null values.

### Example

| Source Value | Normalized Value |
|---|---|
| -999 | NULL |
| -9999 | NULL |
| Missing observation | NULL |
| Valid zero measurement | 0 |

A valid zero measurement is not treated as missing.

Missing satellite measurements are not replaced
with estimated or fabricated values.

## 14. Duplicate Detection

### Rule

Identify duplicate records using canonical identifiers
and source-specific record characteristics.

Duplicate detection is applied to relevant parcel,
climate and infrastructure records.

Ownership records require additional identity checks
because identical names may represent different people.

## 15. Temporal Normalization

### Rule

Represent climate observation dates using a consistent
ISO date format.

### Example

2026-10-01

This supports chronological ordering, date filtering
and monthly aggregation.

## 16. Field-Level Provenance

### Rule

Record original and normalized values together with
their source and transformation rule where applicable.

### Example

| Attribute | Value |
|---|---|
| Entity Type | Parcel |
| Entity ID | P_118661_798 |
| Field | Parcel area |
| Original Value | 0.025 hectares |
| Normalized Value | 250 square metres |
| Transformation | Hectare-to-square-metre conversion |

This is an illustrative representation of the
transformation. Actual provenance records are
available in the processed dataset and database.

## 17. Validation

Normalization rules are validated using automated
Pytest test suites.

The tests cover identifier consistency, measurement
conversions, duplicate detection, missing-value
handling, ownership parsing and spatial calculations.

The complete project recorded 155 passing tests
in the verified combined test execution.
