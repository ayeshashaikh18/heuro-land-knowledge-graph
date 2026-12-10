# Heuro Data Normalization & Knowledge Graph Challenge

## Mandatory Question Answers

**Selected parcel:** P_118661_798

**Generated at:** 2026-12-10T14:04:36.504707+00:00

This report is generated programmatically from PostgreSQL query results and NetworkX graph traversal.

---

## Q1. Ownership Information

Total recorded ownership entries: **16**

Document status: अप्रमाणित प्रति (unauthenticated copy)

| Owner ID | Recorded Name | Share Numerator | Share Denominator | Share Area (m²) |
| --- | --- | --- | --- | --- |
| O_858f00ba | अंकित चौहान | 4 | 250 | 4.0 |
| O_bcce07b0 | अजीत सिंह | 21 | 250 | 21.0 |
| O_95b1c909 | अवंतिका | 2 | 250 | 2.0 |
| O_31122aa4 | चौहल सिंह | 42 | 250 | 42.0 |
| O_1df2f5b1 | जबर सिहं | 21 | 250 | 21.0 |
| O_4da56ff3 | दीपाक्षी चौहान | 3 | 250 | 3.0 |
| O_41d560fc | पुष्पेन्दर | 20 | 250 | 20.0 |
| O_08c3a122 | भूप सिहं | 10 | 250 | 10.0 |
| O_3ffffd55 | रण सिहं | 10 | 250 | 10.0 |
| O_80587af1 | राजीव कुमार | 21 | 250 | 21.0 |
| O_0d7ad4c2 | विरेन्द्र कुमार चौहान | 62 | 250 | 62.0 |
| O_9dbdb1bc | वेदांत | 2 | 250 | 2.0 |
| O_1240697c | श्रीमति अनुराधा चौहान | 2 | 250 | 2.0 |
| O_9aa8aa2a | श्रीमति ब्रजबाला | 4 | 250 | 4.0 |
| O_b5636f8b | श्रीमति शान्ति देवी | 21 | 250 | 21.0 |
| O_c796ca21 | संजीव चौहान | 5 | 250 | 5.0 |

Ownership information reflects the collected source document and is not an independent verification of legal title.

---

## Q2. Recorded and Normalized Area

| Attribute | Value |
| --- | --- |
| Parcel ID | P_118661_798 |
| Khasra Number | 798 |
| Original Khata | 00155 |
| Gata Unique Code | 1186610798000012 |
| Original Area | 0.025000 |
| Original Unit | हे० |
| Normalized Area | 0.025 |
| Normalized Unit | hectare |
| Area (m²) | 250.0 |
| Geometry Status | unavailable: no BhuNaksha geometry collected |
| Source | UP Bhulekh khatauni extract (unauthenticated copy); village 118661; Khasra 798; retrieved 2026-12-07; file khasra_798_khatauni_2026-12-07.pdf |

---

## Q3. Administrative Hierarchy

| Administrative Level | Name | Official Code |
| --- | --- | --- |
| Village | Mataur | 118661 |
| Tehsil | Sardhana | 00732 |
| District | Meerut | 138 |
| State | Uttar Pradesh | 09 |

Village latitude: 29.137756

Village longitude: 77.71622

---

## Q4. Nearby Infrastructure

Total mapped infrastructure features: **92**

### Nearest Mapped Feature by Type

| Type | Feature | Distance (km) | Distance Method |
| --- | --- | --- | --- |
| road | NH-334 | 0.245 | village_point_to_feature |
| railway_line | unnamed rail (way 659285628) | 0.613 | village_point_to_feature |
| water_body | unnamed waterway=drain (way 1470016090) | 1.237 | village_point_to_feature |
| railway_station | Daurala (DRLA) | 1.745 | village_point_to_feature |
| canal | unnamed canal (way 1470027812) | 3.993 | village_point_to_feature |

### National Highway Records

| Feature | Reference | Alternate Name | Distance (km) | Distance Method |
| --- | --- | --- | --- | --- |
| NH-334 | NH-334 | NH-58 | 0.245 | village_point_to_feature |
| NH-334 | NH-334 | NH-58 | 0.259 | village_point_to_feature |
| NH-334 | NH-334 | NH-58 | 1.876 | village_point_to_feature |
| NH-334 | NH-334 | NH-58 | 1.877 | village_point_to_feature |
| NH-334 | NH-334 | NH-58 | 1.895 | village_point_to_feature |
| NH-334 | NH-334 | NH-58 | 1.897 | village_point_to_feature |
| Meerut Bypass (NH-334) | NH-334 | NH-58 | 2.44 | village_point_to_feature |

Distances are approximate and must be interpreted using the recorded distance method. A village reference point is not a verified parcel boundary.

Complete infrastructure records are available in the accompanying JSON report.

---

## Q5. Climate and Earth Observation

Daily observation records: **31**

### Monthly Climate Summary

| Metric | Recorded Value |
| --- | --- |
| Source | NASA POWER |
| Month | 2026-10-01 |
| Mean Temperature (°C) | 23.58 |
| Minimum Daily Temperature Value (°C) | 20.91 |
| Maximum Daily Temperature Value (°C) | 25.79 |
| Recorded Precipitation Total (mm) | 58.76 |
| Mean Daily Solar Radiation (kWh/m²) | 4.388 |
| Valid Temperature Days | 31 |
| Valid Precipitation Days | 31 |
| Valid Solar Days | 31 |
| Coordinate Basis | NASA POWER grid cell for the request point; not measured at the parcel |

### Earth-Observation Data Availability

| Metric | Availability |
| --- | --- |
| NDVI | Not available in current dataset |
| Land Cover | Not available in current dataset |
| Elevation | Not available in current dataset |

Unavailable observations are retained as missing values. Climate observations are associated with their recorded coordinate basis.

---

## Q6. Parcel Knowledge Graph

### Graph Statistics

| Metric | Count |
| --- | --- |
| Total Nodes | 153 |
| Total Edges | 303 |
| Ownership Records | 16 |
| Khasra Records | 1 |
| Administrative Levels | 4 |
| Infrastructure Records | 92 |
| Climate Observations | 31 |
| Satellite Observations | 0 |
| Data Sources | 8 |

### Relationship Types

| Relationship | Count |
| --- | --- |
| derived_from | 159 |
| has_climate_observation | 31 |
| has_khasra | 1 |
| located_in | 4 |
| near | 92 |
| owned_by | 16 |

### Entity Types

| Entity Type | Count |
| --- | --- |
| Canal | 1 |
| ClimateObservation | 31 |
| DataSource | 8 |
| District | 1 |
| Khasra | 1 |
| Owner | 16 |
| Parcel | 1 |
| RailwayLine | 28 |
| RailwayStation | 2 |
| Road | 43 |
| State | 1 |
| Tehsil | 1 |
| Village | 1 |
| WaterBody | 18 |

### Knowledge Graph Visualization

![Parcel Knowledge Graph](../../ontology/knowledge_graph.png)

[View complete knowledge graph](../knowledge_graph_full.png)

---

## Data Provenance and Sources

| Source | URL |
| --- | --- |
| NASA POWER | https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M%2CPRECTOTCORR%2CALLSKY_SFC_SW_DWN&community=AG&longitude=77.7162&latitude=29.1378&start=20261001&end=20261031&format=JSON |
| OpenStreetMap Overpass | https://overpass-api.de/api/interpreter |
| OpenStreetMap Overpass; Heuro assignment PDF (Data Normalization & Knowledge Graph Challenge v2) | https://overpass-api.de/api/interpreter |
| UP Bhulekh khatauni extract (unauthenticated copy) | https://upbhulekh.gov.in/ |
| UP GeoDashboard; Heuro assignment PDF (Data Normalization & Knowledge Graph Challenge v2) | https://upbhulekh.gov.in/GeoDashboard/public_report?distCode=138&tehsilCode=00732 |
| Heuro assignment PDF (Data Normalization & Knowledge Graph Challenge v2) | provided assignment document |
| UP GeoDashboard | https://upbhulekh.gov.in/GeoDashboard/public_report?distCode=138&tehsilCode=00732 |
| UP BhuNaksha | https://upbhunaksha.gov.in/ |

### Source Retrieval Status

| Source | Status | HTTP Status | Note |
| --- | --- | --- | --- |
| OpenStreetMap Overpass | success | 200 | POST query saved as osm_overpass_5km_query.txt |
| NASA POWER | success | 200 | Not available |
| UP GeoDashboard | success | 200 | Not available |

---

## Data Limitations

- Parcel boundary unavailable
- Parcel centroid unavailable
- Infrastructure distances depend on the recorded reference geometry and available OSM features.
- Climate observations must be interpreted using their recorded coordinate basis.
- Missing satellite measurements must not be interpreted as zero values.
- Ownership records reflect the collected source document and are not independently verified.
- Detailed ownership records should be reviewed before public publication.

---

*Automatically generated using Python, PostgreSQL, PostGIS and NetworkX.*
