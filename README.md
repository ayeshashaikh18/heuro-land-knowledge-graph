
# Heuro — Data Normalization & Knowledge Graph Challenge

A land data normalization and knowledge graph project developed by me as part of the Heuro AI Agent Development Internship assignment.

The project integrates land records, administrative information, infrastructure data and climate observations into a standardized PostgreSQL/PostGIS database and a queryable knowledge graph.

## 1. Project Overview

Land-related information is distributed across multiple platforms that use different data formats, naming conventions, identifiers and measurement units.

The objective of this project is to collect, normalize and integrate these heterogeneous datasets into a unified data model that supports structured queries and semantic relationships.

The project focuses on:

- Data collection and extraction.
- Data cleaning and normalization.
- Canonical identifier generation.
- Measurement unit standardization.
- Duplicate detection and missing-value handling.
- Field-level data provenance.
- Spatial database integration.
- Ontology design and knowledge graph construction.
- Automated query execution and report generation.

The implementation focuses on backend data engineering and knowledge representation rather than frontend development.

## 2. Study Area

| Attribute | Value |
|---|---|
| State | Uttar Pradesh |
| State Code | 09 |
| District | Meerut |
| District Code | 138 |
| Tehsil | Sardhana |
| Tehsil Code | 00732 |
| Village | Mataur |
| Village Code | 118661 |
| Selected Khasra Number | 798 |
| Canonical Parcel ID | P_118661_798 |
| Village Latitude | 29.137756 |
| Village Longitude | 77.716220 |
| Recorded Parcel Area | 0.025 hectares |
| Normalized Parcel Area | 250 m² |
| Climate Observation Period | October 2026 |

The village coordinates are used as the reference location because verified parcel boundary geometry could not be obtained during data collection.

## 3. System Architecture

```mermaid
flowchart TD
    A[UP Bhulekh] --> E[Raw Data Storage]
    B[UP GeoDashboard] --> E
    C[NASA POWER] --> E
    D[OpenStreetMap] --> E

    E --> F[Data Normalization]
    F --> G[Processed CSV and GeoJSON]
    F --> H[Data Provenance]

    G --> I[PostgreSQL and PostGIS]
    H --> I

    I --> J[Ontology and Knowledge Graph]
    I --> K[SQL Queries]
    J --> L[Graph Traversal]

    K --> M[Answer Generator]
    L --> M

    M --> N[JSON Report]
    M --> O[Markdown Report]

    N --> P[Automated Testing]
    O --> P
```

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and pipeline orchestration |
| PostgreSQL | Canonical relational database |
| PostGIS | Spatial data storage and operations |
| Pandas | Tabular data processing |
| GeoPandas | Geospatial data processing |
| Shapely | Geometry manipulation |
| PyProj | Coordinate reference system transformations |
| SQLAlchemy | Database connectivity and query execution |
| Psycopg | PostgreSQL database driver |
| NetworkX | Ontology and knowledge graph construction |
| Matplotlib | Graph visualization |
| Requests | API requests and data extraction |
| Python-dotenv | Environment variable management |
| Pytest | Automated testing |

## 5. Data Sources

| Source | Data | Collection Status |
|---|---|---|
| UP Bhulekh | Parcel and ownership records | Collected |
| UP GeoDashboard | Administrative and village information | Collected |
| NASA POWER | Temperature, precipitation and solar radiation | Collected |
| OpenStreetMap | Roads, railways, canals and water bodies | Collected |
| UP BhuNaksha | Parcel boundary geometry | Website inaccessible during collection |
| NASA AppEEARS / GIBS | Satellite-derived observations | Parcel-specific data not acquired |

### Source References

- UP Bhulekh: https://upbhulekh.gov.in/
- UP GeoDashboard: https://geodashboard.up.gov.in/
- UP BhuNaksha: https://upbhunaksha.gov.in/
- NASA POWER: https://power.larc.nasa.gov/
- OpenStreetMap: https://www.openstreetmap.org/
- NASA AppEEARS: https://appeears.earthdatacloud.nasa.gov/
- NASA Earthdata: https://www.earthdata.nasa.gov/

### BhuNaksha Data Acquisition Limitation

During the data collection process, the UP BhuNaksha website was not accessible. As a result, I was unable to retrieve the verified boundary geometry of the selected Khasra.

The absence of verified parcel geometry also limited my ability to perform reliable parcel-specific satellite data extraction and analysis.

Instead of creating an assumed parcel boundary or introducing unverified satellite measurements, I used the available village reference coordinates for infrastructure distance calculations and climate observations.

The missing parcel geometry and satellite-derived measurements are explicitly documented in the database, knowledge graph and generated reports.

## 6. Project Structure

```text
heuro-land-knowledge-graph/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── scripts/
│   ├── extract/
│   ├── processing/
│   ├── database/
│   ├── graph/
│   ├── queries/
│   ├── common.py
│   └── study_area.py
│
├── sql/
│   ├── schema.sql
│   └── queries.sql
│
├── ontology/
│   ├── ontology.md
│   ├── ontology.graphml
│   ├── ontology_diagram.png
│   └── knowledge_graph.png
│
├── outputs/
│   ├── knowledge_graph.graphml
│   ├── knowledge_graph.json
│   ├── graph_nodes.csv
│   ├── graph_edges.csv
│   ├── knowledge_graph_full.png
│   └── answers/
│       ├── sql_query_results.json
│       ├── q6_graph_answer.json
│       ├── mandatory_answers.json
│       └── mandatory_answers.md
│
├── tests/
│   ├── test_normalization.py
│   ├── test_climate_infrastructure.py
│   ├── test_graph.py
│   └── test_queries.py
│
├── .env.example
├── .gitignore
├── requirements.txt
├── run_pipeline.py
└── README.md
```

Raw source files and normalized datasets are maintained separately to preserve traceability and reproducibility.

## 7. Data Normalization Methodology

The normalization layer transforms heterogeneous source records into consistent and structured representations while preserving original values and source references.

### 7.1 Administrative Name Standardization

Administrative names are standardized into canonical representations.

The normalization process handles:

- Inconsistent whitespace.
- Naming variations.
- Multilingual text.
- Original script preservation.
- Administrative code consistency.

Unknown multilingual names are not translated or inferred without sufficient evidence.

### 7.2 Canonical Identifier Generation

Canonical identifiers are assigned to administrative entities and land parcels.

| Entity | Canonical Identifier |
|---|---|
| State | S_09 |
| District | D_138 |
| Tehsil | T_00732 |
| Village | V_118661 |
| Parcel | P_118661_798 |

Official administrative codes retain their original leading zeros.

### 7.3 Measurement Unit Standardization

Parcel areas are normalized into square metres.

For the selected parcel:

```text
Original area = 0.025 hectares

1 hectare = 10,000 square metres

Normalized area = 0.025 × 10,000

Normalized area = 250 square metres
```

The original area value and measurement unit are preserved alongside the normalized value.

Region-dependent measurement units are not converted without a reliable conversion factor.

### 7.4 Ownership Normalization

Ownership information is separated into individual owner entities and parcel-owner relationships.

The normalization process preserves:

- Recorded owner names.
- Original script information.
- Canonical owner identifiers.
- Ownership shares.
- Share area values.
- Source references.

Ownership records are validated for consistency where sufficient information is available.

The collected ownership information is not an independent verification of legal title.

### 7.5 Infrastructure Normalization

OpenStreetMap features are classified into the following categories:

- Roads.
- Railway stations.
- Railway lines.
- Canals.
- Water bodies.

Infrastructure records preserve:

- OpenStreetMap identifiers.
- Feature names.
- Alternate names and aliases.
- Feature categories.
- Spatial geometries.
- Calculated distances.
- Distance calculation methods.
- Source references.

Because verified parcel geometry was unavailable, infrastructure distances were calculated using the documented village reference location.

### 7.6 Climate Data Normalization

NASA POWER observations are transformed into structured daily climate records.

| Measurement | Normalized Unit |
|---|---|
| Temperature | Degrees Celsius |
| Precipitation | Millimetres |
| Solar radiation | kWh/m² |

Missing-value sentinels are converted into null values instead of being interpreted as actual measurements.

Original measurement values and transformation rules are retained through provenance records.

### 7.7 Duplicate Detection and Missing Values

Duplicate detection is performed using canonical identifiers and source-specific record characteristics.

Missing values are explicitly represented in the normalized dataset.

Unavailable parcel boundaries, satellite measurements and other missing information are not fabricated.

## 8. Canonical Database Model

The normalized data is stored in PostgreSQL with the PostGIS extension.

### Database Tables

| Table | Description |
|---|---|
| state | State-level administrative information |
| district | District-level administrative information |
| tehsil | Tehsil-level administrative information |
| village | Village information and reference geometry |
| parcel | Canonical land parcel records |
| owner | Normalized ownership entities |
| parcel_owner | Parcel-owner relationships and ownership shares |
| infrastructure | Spatial infrastructure features |
| climate_observation | Climate and Earth-observation records |
| data_provenance | Field-level transformation history |
| source_retrieval | Data acquisition metadata |

### Database Relationships

```mermaid
erDiagram
    STATE ||--o{ DISTRICT : contains
    DISTRICT ||--o{ TEHSIL : contains
    TEHSIL ||--o{ VILLAGE : contains
    VILLAGE ||--o{ PARCEL : contains

    PARCEL ||--o{ PARCEL_OWNER : has
    OWNER ||--o{ PARCEL_OWNER : participates

    PARCEL ||--o{ CLIMATE_OBSERVATION : associated_with
```

Infrastructure features are stored with their spatial geometries and calculated reference distances.

The complete database schema is available in:

[sql/schema.sql](sql/schema.sql)

## 9. Ontology Design

The ontology defines the entities and semantic relationships required to represent land-related information.

### Entity Types

- Parcel
- Khasra
- Owner
- Village
- Tehsil
- District
- State
- Infrastructure
- Road
- RailwayStation
- RailwayLine
- Canal
- WaterBody
- ClimateObservation
- SatelliteObservation
- DataSource

### Semantic Relationships

| Relationship | Source Entity | Target Entity |
|---|---|---|
| owned_by | Parcel | Owner |
| has_khasra | Parcel | Khasra |
| located_in | Parcel | Village |
| located_in | Village | Tehsil |
| located_in | Tehsil | District |
| located_in | District | State |
| near | Parcel | Infrastructure |
| has_climate_observation | Parcel | ClimateObservation |
| observed_in | Parcel | SatelliteObservation |
| derived_from | Entity | DataSource |

Relationship attributes preserve contextual information such as ownership shares, infrastructure distances, measurement methods and source references.

The ontology includes support for satellite observations so that verified satellite data can be integrated when parcel geometry becomes available.

### Ontology Visualization

![Ontology Diagram](ontology/ontology_diagram.png)

Detailed ontology documentation:

[ontology/ontology.md](ontology/ontology.md)

## 10. Knowledge Graph

The knowledge graph is constructed programmatically from the normalized PostgreSQL database using NetworkX.

Database entities are represented as graph nodes, while semantic relationships are represented as directed edges.

The graph connects the selected parcel to:

- Recorded owners.
- Khasra information.
- Administrative hierarchy.
- Nearby infrastructure.
- Climate observations.
- Data sources.

### Knowledge Graph Visualization

![Knowledge Graph](ontology/knowledge_graph.png)


### Why NetworkX?

I selected NetworkX because the project involves a relatively
small knowledge graph focused on a single land parcel.

NetworkX provides directed graph construction, relationship
traversal, graph analysis and GraphML export without requiring
a separate graph database server.

PostgreSQL/PostGIS serves as the canonical data store, while
NetworkX provides the semantic graph representation.

This keeps the implementation lightweight, reproducible and
appropriate for the scope of the assignment.


### Export Formats

| Format | Purpose |
|---|---|
| GraphML | Graph analysis and interoperability |
| JSON | Structured graph representation |
| Nodes CSV | Tabular entity inspection |
| Edges CSV | Tabular relationship inspection |
| PNG | Graph visualization |

All graph exports are generated programmatically inside the `outputs/` directory.

## 11. Mandatory Query Answers

The system generates answers to the six mandatory questions specified in the assignment.

| Question | Description | Execution Method |
|---|---|---|
| Q1 | Recorded ownership of the selected parcel | SQL |
| Q2 | Original and normalized parcel area | SQL |
| Q3 | Administrative hierarchy and official codes | SQL |
| Q4 | Nearby infrastructure and distances | SQL |
| Q5 | Climate and Earth-observation metrics | SQL |
| Q6 | Parcel relationships and knowledge graph | Graph traversal |

The answers are generated directly from database queries and graph traversal rather than manually hardcoded into the final reports.

### Generated Reports

- [Mandatory Answers — Markdown](outputs/answers/mandatory_answers.md)
- [Mandatory Answers — JSON](outputs/answers/mandatory_answers.json)
- [Detailed Graph Query Results](outputs/answers/q6_graph_answer.json)

The SQL queries are available in:

[sql/queries.sql](sql/queries.sql)

## 12. Installation and Setup

### Prerequisites

- Python 3.12
- PostgreSQL
- PostGIS
- Git

The project was developed and tested on Windows using PowerShell and Visual Studio Code.

### Step 1: Open the Project

Open a terminal in the project root directory.

```powershell
cd heuro-land-knowledge-graph
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 5: Create the PostgreSQL Database

Create a dedicated database using PostgreSQL or pgAdmin.

```sql
CREATE DATABASE heuro_land;
```

Connect to the newly created database and enable PostGIS.

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
```

PostGIS must already be installed on the PostgreSQL server.

### Step 6: Configure Environment Variables

Create a `.env` file in the project root directory using `.env.example` as a reference.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=heuro_land
DB_USER=postgres
DB_PASSWORD=your_database_password
```

Replace the placeholder password with your local PostgreSQL password.

Actual database credentials must not be committed to version control.

## 13. Running the Project

### Automated End-to-End Pipeline

Ensure PostgreSQL is running and the required raw data files are available.

Execute:

```powershell
python run_pipeline.py
```

The pipeline automatically performs:

1. Administrative location normalization.
2. Parcel normalization.
3. Ownership normalization.
4. Climate normalization.
5. Infrastructure normalization.
6. PostgreSQL/PostGIS database loading.
7. Ontology generation.
8. Knowledge graph construction.
9. Graph visualization.
10. Mandatory query execution.
11. JSON and Markdown report generation.
12. Output verification.
13. Automated testing.

The default execution mode reuses the collected raw data to maintain reproducibility.

### Optional Execution Modes

Run without automated tests:

```powershell
python run_pipeline.py --skip-tests
```

Refresh supported online data sources:

```powershell
python run_pipeline.py --refresh
```

Refreshing source data may change record counts and require updates to dataset-specific tests.

The refresh option does not automate manual Bhulekh acquisition or unavailable BhuNaksha and satellite data acquisition.

Display available command-line options:

```powershell
python run_pipeline.py --help
```

## 14. Running Individual Modules

Each major component can also be executed independently.

### Data Normalization

```powershell
python -m scripts.processing.normalize_locations
python -m scripts.processing.normalize_parcels
python -m scripts.processing.normalize_owners
python -m scripts.processing.normalize_climate
python -m scripts.processing.normalize_infrastructure
```

### Database Loading

```powershell
python -m scripts.database.load_database
```

### Ontology and Knowledge Graph

```powershell
python -m scripts.graph.build_ontology
python -m scripts.graph.build_knowledge_graph
python -m scripts.graph.visualize_graph
```

### Mandatory Queries and Reports

```powershell
python -m scripts.queries.answer_questions
python -m scripts.queries.report_generator
```

## 15. Automated Testing

Automated tests were implemented to validate data normalization, spatial processing, knowledge graph integrity, query results and report generation.

Run the verified test suites:

```powershell
python -m pytest tests/test_normalization.py tests/test_climate_infrastructure.py tests/test_graph.py tests/test_queries.py -v
```

### Test Results

| Test Suite | Passed |
|---|---:|
| Data normalization | 34 |
| Climate and infrastructure | 17 |
| Ontology and knowledge graph | 38 |
| Queries and reports | 66 |
| **Total** | **155** |

Recorded combined test execution:

```text
155 passed in 6.03s
```

### Validation Coverage

- Administrative identifier consistency.
- Measurement unit conversion.
- Duplicate detection.
- Missing-value handling.
- Ownership record consistency.
- Infrastructure distance calculations.
- Knowledge graph integrity.
- SQL and knowledge graph consistency.
- JSON serialization.
- Markdown report generation.
- Required output file verification.

The tests validate the internal consistency of the implemented dataset and processing pipeline.

## 16. Dataset Summary

The previously verified database load contained the following records:

| Entity | Record Count |
|---|---:|
| State | 1 |
| District | 1 |
| Tehsil | 1 |
| Village | 1 |
| Parcel | 1 |
| Owner | 16 |
| Parcel-owner relationship | 16 |
| Infrastructure | 92 |
| Climate observation | 31 |
| Data provenance | 428 |
| Source retrieval | 3 |

Record counts may change if the source datasets are refreshed.

## 17. Data Provenance

Field-level provenance is maintained throughout the normalization process to ensure that normalized values remain traceable to their original sources.

Provenance attributes include:

- Entity type.
- Entity identifier.
- Field name.
- Source name.
- Source URL.
- Access date.
- Original value.
- Normalized value.
- Transformation rule.

Provenance information is stored in processed data files and the canonical PostgreSQL database.

Source associations are also represented in the knowledge graph through `derived_from` relationships.

## 18. Challenges and Data Limitations

### BhuNaksha Website Accessibility

The primary challenge during data collection was the inaccessibility of the UP BhuNaksha website.

Despite attempting to access the platform during the assignment, I was unable to retrieve the verified boundary geometry of the selected Khasra.

### Parcel Geometry and Satellite Data

Since verified parcel geometry could not be obtained, reliable parcel-specific satellite analysis could not be completed.

Satellite-derived NDVI, land cover and elevation measurements remain unavailable in the current dataset.

The database schema and ontology support these observations for future integration.

### Infrastructure Distance Calculations

Infrastructure distances were calculated using the available village reference coordinates.

These distances should be interpreted as approximate reference-location distances rather than verified parcel-boundary distances.

### Climate Observations

NASA POWER observations correspond to the selected village reference coordinates and should not be interpreted as independently measured parcel-level conditions.

### Ownership Information

Ownership information is based on the collected Bhulekh document and has not been independently authenticated as legal title information.

### External Data Accuracy

Infrastructure coverage depends on the completeness and accuracy of OpenStreetMap contributions.

Automated tests validate internal data consistency but do not independently establish the accuracy of external source records.

No assumed parcel boundaries or fabricated satellite measurements have been introduced to compensate for unavailable data.

## 19. Data Privacy and Security

Database credentials are managed using environment variables and are separated from the application source code.

The following files and information should not be publicly distributed:

- Actual `.env` files.
- Database passwords.
- Local virtual environments.
- Python cache files.
- Unreviewed personal ownership information.
- Sensitive information contained in raw land records.

Raw and processed datasets containing personal information should be shared only after reviewing applicable privacy and source requirements.

## 20. Project Development and References

I developed this project as an individual submission for the Heuro AI Agent Development Internship challenge.

I worked on the implementation, integration, local execution, debugging, testing and validation of the data processing pipeline, database, knowledge graph and query system.

Claude and ChatGPT were used as technical references and development assistance for understanding concepts, exploring implementation approaches, generating code suggestions and troubleshooting issues encountered during development.

The project was integrated, executed and tested by me in my local development environment.

All land records, administrative information, infrastructure features and climate observations originate from their respective data sources rather than AI-generated datasets.

## 21. Future Improvements

- Retrieve verified parcel boundaries when the UP BhuNaksha website becomes accessible.
- Calculate infrastructure distances using actual parcel geometry.
- Integrate verified satellite-derived NDVI, land cover and elevation observations.
- Expand the dataset to multiple parcels and villages.
- Improve automated source retrieval.
- Introduce temporal versioning of land records.
- Extend semantic interoperability using RDF or OWL.


## Supporting Documentation

Additional documentation covering data acquisition,
normalization methodology and implementation limitations:

- [Data Sources and Acquisition](docs/DATA_SOURCES.md)
- [Data Normalization Rules](docs/NORMALIZATION_RULES.md)
- [Data Limitations and Challenges](docs/DATA_LIMITATIONS.md)
- [Ontology Documentation](ontology/ontology.md)
- [Database Schema](sql/schema.sql)
- [Mandatory SQL Queries](sql/queries.sql)


## 22. Conclusion

This project demonstrates the integration of heterogeneous land-related datasets into a normalized spatial database and a structured knowledge graph.

Through this assignment, I gained practical experience in data extraction, normalization, geospatial processing, database design, data provenance, ontology development, graph traversal and automated testing.

The implemented pipeline generates reproducible and traceable answers from the available datasets while explicitly documenting unavailable information and source limitations.

---

Developed as an individual submission for the Heuro AI Agent Development Internship — Data Normalization & Knowledge Graph Challenge.
