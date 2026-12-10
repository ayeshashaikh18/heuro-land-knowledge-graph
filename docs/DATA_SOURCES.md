
# Data Sources and Acquisition

## 1. Study Area

The selected study area is Mataur village, Sardhana tehsil,
Meerut district, Uttar Pradesh.

- Village Code: 118661
- Selected Khasra: 798
- Canonical Parcel ID: P_118661_798
- Reference Latitude: 29.137756
- Reference Longitude: 77.716220

## 2. UP Bhulekh

**Website:** https://upbhulekh.gov.in/

**Acquisition method:** Manual collection.

### Collected Information

- Khasra number.
- Khata number.
- Gata unique code.
- Recorded parcel area.
- Ownership information.
- Ownership shares.
- Land revenue information, where available.

### Processing

The collected land records were transformed into normalized
parcel, owner and parcel-owner relationship records.

Original values and source references were retained for
traceability.

### Limitation

The collected document is not independently authenticated
as a legal title record.

## 3. UP GeoDashboard

**Website:** https://geodashboard.up.gov.in/

**Acquisition method:** Python-based data extraction.

### Collected Information

- Village information.
- Administrative identifiers.
- Administrative hierarchy.
- Village-level land record information.
- Available digitization and georeferencing indicators.

### Processing

Administrative information was standardized into state,
district, tehsil and village entities.

Official administrative codes were preserved.

## 4. NASA POWER

**Website:** https://power.larc.nasa.gov/

**Acquisition method:** API-based extraction using Python.

### Observation Period

1 October 2026 to 31 October 2026.

### Collected Parameters

- Daily temperature.
- Daily precipitation.
- Daily solar radiation.

### Processing

Climate observations were normalized into consistent
measurement units and structured daily records.

Missing-value sentinels were converted into null values.

### Spatial Reference

The observations correspond to the available village
reference coordinates because verified parcel geometry
could not be obtained.

## 5. OpenStreetMap

**Website:** https://www.openstreetmap.org/

**Acquisition method:** Programmatic data extraction.

### Collected Infrastructure

- Roads.
- Railway stations.
- Railway lines.
- Canals.
- Water bodies.

### Processing

Infrastructure features were classified into canonical
categories while retaining their original OSM identifiers,
names, geometries and available attributes.

Distances were calculated using the available village
reference location.

OpenStreetMap data attribution:
© OpenStreetMap contributors.

License information:
https://www.openstreetmap.org/copyright

## 6. UP BhuNaksha

**Website:** https://upbhunaksha.gov.in/

**Acquisition status:** Unsuccessful.

The UP BhuNaksha website was inaccessible during my
data collection process.

Consequently, the verified boundary geometry of the
selected Khasra could not be retrieved.

No artificial or assumed parcel boundary was created.

## 7. NASA AppEEARS and GIBS

**AppEEARS:** https://appeears.earthdatacloud.nasa.gov/

**NASA Earthdata:** https://www.earthdata.nasa.gov/

**Acquisition status:** Parcel-specific observations
not acquired.

The absence of verified parcel boundary geometry
limited reliable parcel-specific satellite analysis.

The following measurements remain unavailable in the
current dataset:

- NDVI.
- Land cover.
- Elevation.

The canonical database and ontology support the future
integration of verified Earth-observation data.

## 8. Raw Data Preservation

Raw source files are maintained separately from normalized
datasets.

This separation allows the original records to be inspected
and compared with their processed representations.

## 9. Data Provenance

Field-level provenance records preserve:

- Entity type and identifier.
- Field name.
- Source name.
- Source URL.
- Access date.
- Original value.
- Normalized value.
- Transformation rule.

Source retrieval metadata is maintained separately to
document available acquisition attempts and their outcomes.

Actual recorded access dates and retrieval statuses should
be obtained from the stored provenance and retrieval logs.

## 10. Data Integrity

No missing parcel boundaries, ownership information or
satellite measurements were fabricated.

Unavailable information remains explicitly represented
as missing data.
