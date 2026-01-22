# GeoAPIs - Documentation

GeoAPIs is a POC (Proof of Concept) of a FastAPI RESTful API for geospatial infrastructure management using PostgreSQL, PostGIS, and pgRouting. It provides endpoints to query, create, and analyze geographic data (chambers, wires, centrals, splices, loops) with spatial operations like network routing and proximity searches, returning GeoJSON.

## Requirements

- **PostgreSQL with PostGIS** (recommended: use Docker)
- **Python 3.8+**
- **Docker Desktop with WSL 2** (for local development)
- **GDAL/OGR** (required for loading GeoJSON data)
  - **WSL/Linux**: Install with `sudo apt install -y gdal-bin`
  - **Windows**: Install via OSGeo4W (see installation guide)

## Features

- **RESTful APIs** for geospatial data management
- **HTTP Basic Authentication** for secure access
- **Multiple geometry formats**: Support for WKT geometries, direct coordinates, and GeoJSON
- **Advanced spatial operations** with PostGIS and pgRouting
  - Network routing and path analysis
  - Proximity searches with inner/outer radius filtering
  - Failure detection algorithms
  - Reachable nodes analysis
- **Multiple entity types**: Support for chambers, wires, central offices, splices, and loops
- **Flexible data model**: Properties stored as JSONB for extensibility
- **Status management**: Workflow states (initial, pending, approved, rejected)
- **GeoJSON responses**: All endpoints return standard GeoJSON format compatible with map libraries
- **Interactive documentation** with Swagger UI and ReDoc
- **Caching system** to improve performance of frequent queries
- **CORS support** for cross-origin requests
- **Global error handling** with detailed error responses
- **Request validation** with automatic error messages
- **Clean Architecture** with clear separation of concerns
- **Docker-ready** with pre-configured defaults for WSL

## API Documentation

Complete API documentation is available in various formats:

### Interactive Documentation

#### Swagger UI

The Swagger interactive interface allows you to:
- View all available routes
- Test endpoints directly from the browser
- Explore data models and parameters
- Authenticate and perform tests with real data

**URL:** [http://localhost:8000/docs](http://localhost:8000/docs) (when the application is running)

#### ReDoc

A cleaner and more organized alternative for reading documentation:

**URL:** [http://localhost:8000/redoc](http://localhost:8000/redoc) (when the application is running)

### Postman Integration

The API can be easily imported into Postman for testing and development:

1. **Direct import**: Import the schema from `http://localhost:8000/openapi.json`

## Installation and Startup

### Quick Setup Summary

For a complete setup with Docker and WSL, follow these steps in order:

1. **Docker Setup**: Build and start PostgreSQL container with PostGIS and pgRouting, then enable extensions
2. **Python Environment**: Create virtual environment, install dependencies, and install GDAL tools
3. **Database Setup**: Initialize database, load GeoJSON data, and reset sequences
4. **SQL Scripts**: Execute routing functions for network operations
5. **Start Server**: Launch FastAPI application

**Note:** The application is pre-configured with default values for Docker WSL (`localhost:5432`, `postgres/postgres`), so you don't need to create a `.env` file unless you want to override these defaults.

**See the [Complete Installation Guide](#complete-installation-guide) below for detailed step-by-step instructions.**

---

## Complete Installation Guide

**Note:** Make sure you have all the [Requirements](#requirements) installed before proceeding.

---

### Step 1: Docker Setup (PostgreSQL with PostGIS and pgRouting)

The project includes a custom Dockerfile that extends the PostGIS image to include pgRouting.

**In WSL terminal:**

```bash
# Navigate to project directory
cd /mnt/e/portfolio/geoappfastapi

# Build and start the PostgreSQL container (this installs pgRouting automatically)
docker compose up -d --build

# Verify container is running
docker ps

# Check container logs
docker compose logs postgres
```

**Enable PostgreSQL extensions:**

```bash
# Enable PostGIS and pgRouting extensions
docker exec -it geoapp_postgres psql -U postgres -d geodb -c "CREATE EXTENSION IF NOT EXISTS postgis;"
docker exec -it geoapp_postgres psql -U postgres -d geodb -c "CREATE EXTENSION IF NOT EXISTS pgrouting;"
```

The container will be accessible from Windows via `localhost:5432` thanks to Docker Desktop's port forwarding.

---

### Step 2: Python Environment Setup (WSL)

**In WSL terminal:**

```bash
# Navigate to project directory
cd /mnt/e/portfolio/geoappfastapi

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

**Install GDAL (required for GeoJSON import):**

```bash
# Install GDAL tools (includes ogr2ogr)
sudo apt update
sudo apt install -y gdal-bin
```

---

### Step 3: Database Initialization (WSL)

**In WSL terminal (with venv activated):**

```bash
# Initialize database, create tables, and load GeoJSON data
python -m app.infrastructure.database.migrations.db_init
```

This will:
- Create necessary database tables (chambers, wires, centrals, splices, loops)
- Load GeoJSON data from the `data/` directory (if files exist)
- Set up spatial indexes for efficient geospatial queries
- Create PostGIS extension if not already present

**Note:** Place your GeoJSON files in the `data/` directory with the following names:
- `chambers.geojson` or `chambers_example.geojson` - Chamber locations
- `wires.geojson` or `wires_example.geojson` - Wire/cable lines
- `centrals.geojson` or `centrals_example.geojson` - Central offices
- `splices.geojson` or `splices_example.geojson` - Splices
- `loops.geojson` or `loops_example.geojson` - Loops/reserves

Example files are available in the `data/` directory with `_example` suffix.

**Reset sequences (after loading data):**

```bash
python -m app.infrastructure.database.migrations.reset_sequences
```

---

### Step 4: Execute SQL Scripts (WSL)

Execute the SQL scripts in the following order to create necessary tables and functions for routing operations:

**In WSL terminal:**

```bash
# Execute each script in order:
# 1. Create network table (required for routing operations)
docker exec -i geoapp_postgres psql -U postgres -d geodb < sql/create_table_network.sql

# 2. Create function for point in route
docker exec -i geoapp_postgres psql -U postgres -d geodb < sql/create_fn_point_in_network_route.sql

# 3. Create function to get nearest wire
docker exec -i geoapp_postgres psql -U postgres -d geodb < sql/create_get_nearest_cable.sql

# 4. Create function to get nearby wires
docker exec -i geoapp_postgres psql -U postgres -d geodb < sql/get_wires_nearby.sql

# 5. (Optional) Create function for reachable nodes in network route
docker exec -i geoapp_postgres psql -U postgres -d geodb < sql/fn_reachable_nodes_in_network_route.sql
```

**SQL Scripts Overview:**
- `create_table_network.sql` - Creates the `network` table for network routing operations
- `create_fn_point_in_network_route.sql` - Function to check if a point is on a network route
- `create_get_nearest_cable.sql` - Function to find the nearest wire to a point
- `get_wires_nearby.sql` - Functions to find wires near a point with filtering options
- `fn_reachable_nodes_in_network_route.sql` - Function to find all reachable nodes in a network route

---

### Step 5: Start FastAPI Server (WSL)

**In WSL terminal (with venv activated):**

```bash
# Start with auto-reload (recommended for development)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or without auto-reload (for production)
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Once the server is running, you can access:
- **API Documentation (Swagger)**: http://localhost:8000/docs
- **API Documentation (ReDoc)**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

---

## Environment Configuration (Optional)

The application is pre-configured with default values that match the Docker setup:
- `DB_HOST=localhost`
- `DB_PORT=5432`
- `DB_NAME=geodb`
- `DB_USER=postgres`
- `DB_PASSWORD=postgres`

**You don't need to create a `.env` file** if you're using the default Docker configuration. The application will automatically use these values.

If you need to customize the configuration, create a `.env` file in the project root:

```env
# Database configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=geodb
DB_USER=postgres
DB_PASSWORD=postgres

# API authentication (optional)
API_USERNAME=your_username
API_PASSWORD=your_password
```

**Note:** The default API credentials are configured in `app/infrastructure/config/settings.py`. For production, always override these values using environment variables.

---

## Endpoint Groups

The API is organized into the following groups:

### Write Operations

Endpoints for creating new geospatial elements:
- `/api/chambers/` - Create new chambers
- `/api/wires/` - Create new wires/cables
- `/api/centrals/` - Create new central offices
- `/api/splices/` - Create new splices
- `/api/loops/` - Create new loops/reserves

### Cached Queries

Read endpoints that use a caching system to improve performance:
- `/api/chambers` - Query chambers by location
- `/api/all_chambers` - Get all chambers
- `/api/wires` - Query wires by location
- `/api/all_wires` - Get all wires
- Similar endpoints for central offices, splices, and reserves

### Logic Queries

Endpoints that perform advanced spatial or logical operations:
- `/api/chambers_en_falla` - Detect possible chambers in failure based on spatial analysis
- `/api/wires_cercanos` - Find wires near a point (deprecated, use `/api/wires_nearby`)
- `/api/wires_nearby` - Find wires/wires near a point with advanced filtering
- `/api/linea_en_ruta_red` - Check if a point is on a network route
- `/api/nodos_alcanzables_en_ruta_red` - Find all reachable nodes in a network route

## Authentication

All endpoints require authentication via HTTP Basic Authentication. The default credentials are configured in `app/infrastructure/config/settings.py`:

- **Username**: `u7Qw9z!2pL4vXr6s` (default)
- **Password**: `A3$k8z!mQ2@vXr7pL4w9Zb6sT1#nJ5eR` (default)

You can override these values by setting `API_USERNAME` and `API_PASSWORD` in your `.env` file.

### Using HTTP Basic Authentication

When making requests, include the credentials in the `Authorization` header:

```bash
# Using curl
curl -u "u7Qw9z!2pL4vXr6s:A3$k8z!mQ2@vXr7pL4w9Zb6sT1#nJ5eR" \
  http://localhost:8000/api/chambers

# Or using base64 encoding
curl -H "Authorization: Basic dTdRdzl6ITJwTDR2WHI2czpBMzQkazh6IW1RMkB2WHI3cEw0dzk1WmI2c1QxI25KNTVlUg==" \
  http://localhost:8000/api/chambers
```

### In Swagger UI

When using the interactive Swagger documentation at `http://localhost:8000/docs`, click the "Authorize" button and enter:
- **Username**: `u7Qw9z!2pL4vXr6s`
- **Password**: `A3$k8z!mQ2@vXr7pL4w9Zb6sT1#nJ5eR`

## Database Maintenance

### PostgreSQL Sequence Management

This section provides a detailed guide for solving and preventing problems related to ID sequences in the PostgreSQL database.

#### Common Problem: "duplicate key value violates unique constraint"

This error occurs when:
- Attempting to insert data with IDs that already exist in the table
- PostgreSQL sequences are not synchronized with existing maximum ID values

#### Solution: Reset PostgreSQL Sequences

GeoAPIs includes a solution to automatically update sequences:

```bash
# On Windows PowerShell
python -m app.infrastructure.database.migrations.reset_sequences

# On Linux/macOS
python -m app.infrastructure.database.migrations.reset_sequences
```

This script:
1. Queries the maximum existing ID in each table
2. Sets each table's sequence to start from (maximum ID + 1)
3. Ensures that new insertions do not cause primary key conflicts

#### When to Reset Sequences?

You should run the `reset_sequences` script after:

1. Loading initial data with explicit IDs
2. Making manual database insertions
3. Migrating data from another database
4. Receiving "duplicate key value violates unique constraint" errors

#### Prevention in ETL Operations and Data Loading

If you have ETL processes that load data with explicit IDs, consider:

1. Adding sequence reset as the last step of the ETL process
2. Using non-conflicting ID ranges (e.g., negative IDs for test data)
3. Implementing periodic sequence verification as part of maintenance

#### Manual SQL Scripts for Verification

If you need to manually verify sequences from SQL:

```sql
-- Query the current value of a sequence
SELECT last_value, is_called FROM nombre_tabla_id_seq;

-- Query the maximum ID of a table
SELECT MAX(id) FROM nombre_tabla;

-- Manually update a sequence
ALTER SEQUENCE nombre_tabla_id_seq RESTART WITH valor_deseado;
```

#### Example: Restoring Sequences Table by Table

If you need to restore sequences manually:

```sql
-- For chambers table
SELECT setval('chambers_id_seq', (SELECT COALESCE(MAX(id), 0) + 1 FROM chambers), true);

-- For wires table
SELECT setval('wires_id_seq', (SELECT COALESCE(MAX(id), 0) + 1 FROM wires), true);

-- For centrals table
SELECT setval('centrals_id_seq', (SELECT COALESCE(MAX(id), 0) + 1 FROM centrals), true);

-- For splices table
SELECT setval('splices_id_seq', (SELECT COALESCE(MAX(id), 0) + 1 FROM splices), true);

-- For loops table
SELECT setval('loops_id_seq', (SELECT COALESCE(MAX(id), 0) + 1 FROM loops), true);
```

#### Note on Initial Setup

After loading initial data, sequences should be reset to ensure there are no ID conflicts when adding new elements. Always run `python -m app.infrastructure.database.migrations.reset_sequences` after:
- Loading GeoJSON data
- Importing data from external sources
- Making bulk insertions with explicit IDs

## Using Coordinates vs. WKT

All creation APIs accept both direct coordinates (`latitude`/`longitude`) and WKT geometries. When both are provided, the `geometry` field takes precedence.

### Chambers

#### Example with direct coordinates:
```json
{
  "id_text": "CAM-001",
  "name": "Main Chamber",
  "location": "100 Main St #15-20",
  "type": "Subway",
  "opening_type": "Standard",
  "owner": "Company Name",
  "constructor": "Builder Inc",
  "state": "Operative",
  "code": "CH-001",
  "longitude": -74.0617,
  "latitude": 4.6737
}
```

#### Example with WKT geometry:
```json
{
  "id_text": "CAM-001",
  "name": "Main Chamber",
  "location": "100 Main St #15-20",
  "type": "Subway",
  "geometry": "POINT(-74.0617 4.6737)"
}
```

### Wires

For wires (LineString geometries), you can use either a list of points or a WKT LINESTRING:

#### Example with list of points:
```json
{
  "id_text": "WIRE-001",
  "name": "Wire Trunk North",
  "special_name": "Optical Fiber 48h",
  "placement": "Trunk",
  "construction": "Builder Inc",
  "loss_db": 2.5,
  "segment": "Segment A",
  "points": [
    {"longitude": -74.0617, "latitude": 4.6737},
    {"longitude": -74.0618, "latitude": 4.6738},
    {"longitude": -74.0619, "latitude": 4.6739}
  ]
}
```

#### Example with WKT geometry:
```json
{
  "id_text": "WIRE-001",
  "name": "Wire Trunk North",
  "geometry": "LINESTRING(-74.0617 4.6737, -74.0618 4.6738, -74.0619 4.6739)"
}
```

### Centrals

```json
{
  "id_text": "CTL-001",
  "name": "Central North",
  "code": "CN-001",
  "address": "165 Calle #25-30",
  "type": "Switching",
  "longitude": -74.0616,
  "latitude": 4.7437
}
```

### Splices

```json
{
  "id_text": "EMP-001",
  "name": "Splice Principal",
  "type": "Optical Fiber Splice",
  "latitude": 4.6647,
  "longitude": -74.0917
}
```

### Loops

```json
{
  "id_text": "LOOP-001",
  "name": "Reservation Principal",
  "type": "Optical Fiber Reservation",
  "capacity": "48 wires",
  "location": "26 Calle con Avenida Caracas",
  "longitude": -74.0816,
  "latitude": 4.6147
}
```

## GeoJSON Format

GeoJSON is an open standard format designed to represent simple geographic features, along with their non-spatial attributes. It is based on JSON (JavaScript Object Notation).

### Basic Structure

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [-74.0617, 4.6737]
      },
      "properties": {
        "id": 123,
        "nombre": "Main Chamber",
        "tipo": "Underground"
      }
    }
  ]
}
```

### Geometry Types in GeoAPIs

GeoJSON responses can contain different geometry types depending on the geospatial object type:

#### Point

Used for chambers, central offices, splices, and loops.

```json
{
  "type": "Point",
  "coordinates": [longitude, latitude]
}
```

#### LineString

Used for wires.

```json
{
  "type": "LineString",
  "coordinates": [
    [longitude1, latitude1],
    [longitude2, latitude2],
    [longitude3, latitude3]
  ]
}
```

### Properties by Object Type

Each geospatial object type has specific properties included in the `properties` field of each Feature. These properties are stored as JSONB in the database, allowing for flexible schema extensions.

#### Chambers

Properties stored in the `properties` JSONB field:
- `id_text`: Textual identifier of the chamber
- `type`: Type of chamber (e.g., 'Subway', 'Aerial')
- `location`: Physical location or address
- `name`: Special name of the chamber
- `opening_type`: Opening type of the chamber
- `owner`: Owner of the chamber
- `construction`: Constructor of the chamber
- `state`: State of the chamber (e.g., 'Operative', 'Maintenance')
- `code`: Code of the chamber

Additional metadata (not in properties):
- `id`: Unique database identifier
- `status`: Registration status (initial, pending, approved, rejected)
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp
- `created_by`: Username who created the record
- `updated_by`: Username who last updated the record

#### Wires

Properties stored in the `properties` JSONB field:
- `id_text`: Textual identifier of the wire
- `name`: Wire name
- `previous_name`: Previous name of the wire
- `special_name`: Special name of the wire
- `placement`: Placement type (e.g., 'Trunk', 'Access')
- `construction`: Constructor of the wire
- `loss_db`: Loss in decibels
- `contractor`: Contractor
- `segment`: Segment to which the wire belongs
- `owner`: Owner of the wire
- `calculated`: Calculation of the capacity of the wire
- `id_specification`: Identifier of the specification of the wire
- `measured_length`: Measured length of the wire

Additional metadata:
- `id`: Unique database identifier
- `distance_meters`: Calculated length of the wire in meters
- `status`: Registration status
- `created_at`, `updated_at`, `created_by`, `updated_by`

#### Centrals

Properties stored in the `properties` JSONB field:
- `id_text`: Textual identifier of the central
- `name`: Name of the central
- `code`: Unique code of the central
- `address`: Physical address of the central
- `type`: Type of the central

Additional metadata:
- `id`: Unique database identifier
- `status`: Registration status
- `created_at`, `updated_at`, `created_by`, `updated_by`

#### Splices

Properties stored in the `properties` JSONB field:
- `id_text`: Textual identifier of the splice
- `name`: Name of the splice
- `type`: Type of the splice
- `splice_type`: Type of the splice (e.g., 'Optical Fiber Splice')
- `bleed`: Bleed of the splice
- `segment`: Segment to which the splice belongs
- `owner`: Owner of the splice
- `count_mayorista`: Number of majorist wires in the splice
- `mayorista_gather`: Majorist to which the splice belongs
- `construction_status`: Construction status (e.g., 'Under Construction', 'Operative')
- And many other location-specific fields (location_x, location_y, etc.)

Additional metadata:
- `id`: Unique database identifier
- `status`: Registration status
- `created_at`, `updated_at`, `created_by`, `updated_by`

#### Loops

Properties stored in the `properties` JSONB field:
- `id_text`: Textual identifier of the loop
- `name`: Name of the loop
- `type`: Type of loop
- `capacity`: Capacity of the loop (e.g., '48 wires')
- `location`: Description of the location of the loop

Additional metadata:
- `id`: Unique database identifier
- `status`: Registration status
- `created_at`, `updated_at`, `created_by`, `updated_by`

### Usage with Map Libraries

The returned GeoJSON format is compatible with common map libraries such as:

- Leaflet
- Mapbox GL
- OpenLayers
- Google Maps (with conversion)

#### Example with Leaflet

```javascript
// Assuming data contains the GeoJSON response from the API
L.geoJSON(data, {
  pointToLayer: function (feature, latlng) {
    return L.circleMarker(latlng, {
      radius: 8,
      fillColor: "#ff7800",
      color: "#000",
      weight: 1,
      opacity: 1,
      fillOpacity: 0.8
    });
  },
  style: function (feature) {
    // Style wires differently (LineString)
    if (feature.geometry.type === 'LineString') {
      return {
        color: "#3388ff",
        weight: 3,
        opacity: 0.8
      };
    }
    return {};
  },
  onEachFeature: function (feature, layer) {
    // Build popup content from properties
    const props = feature.properties;
    let popupContent = `<h3>${props.name || props.id_text || "ID: " + props.id}</h3>`;
    
    // Add all properties to popup (excluding internal fields)
    const excludeFields = ['id', 'status', 'created_at', 'updated_at', 'created_by', 'updated_by'];
    for (let key in props) {
      if (!excludeFields.includes(key) && props[key] !== null && props[key] !== undefined) {
        popupContent += `<b>${key}:</b> ${props[key]}<br>`;
      }
    }
    
    layer.bindPopup(popupContent);
  }
}).addTo(map);
```

### Filtering and Querying

Query endpoints support location-based filtering using the following parameters:

#### Basic Query Parameters

- `latitude` (or `lat`): Latitude of the center point in decimal degrees (WGS84)
- `longitude` (or `lon`): Longitude of the center point in decimal degrees (WGS84)
- `internal_radius`: Inner radius in meters (excludes elements closer than this distance)
- `external_radius`: Outer radius in meters (maximum search distance)

#### Examples

**Get chambers within a radius:**
```
GET /api/chambers?latitude=4.6737&longitude=-74.0617&internal_radius=50&external_radius=500
```

**Get all chambers (first 100 if no filters):**
```
GET /api/chambers
```

**Get all chambers (cached, returns all):**
```
GET /api/all_chambers
```

**Get wires nearby with advanced filtering:**
```
GET /api/wires_nearby?latitude=4.6737&longitude=-74.0617&internal_radius=0&external_radius=1000&include_troncals=true&wire_name=TRUNK&limit=50
```

**Get reachable nodes in wire network:**
```
GET /api/reachable_nodes_in_wire_network?latitude=4.6737&longitude=-74.0617&distance=500&margin_factor=0.999
```

**Detect chambers in failure:**
```
GET /api/chambers_in_failure?latitude=4.6737&longitude=-74.0617&internal_radius=100&external_radius=500
```

#### Response Format

All query endpoints return GeoJSON FeatureCollection format:

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [-74.0617, 4.6737]
      },
      "properties": {
        "id": 1,
        "id_text": "CAM-001",
        "name": "Main Chamber",
        ...
      }
    }
  ]
}
```

## Project Structure

### Directory Overview

```
geoappfastapi/
├── app/                    # Main application package
│   ├── domain/             # Domain layer (business logic)
│   ├── application/        # Application layer (use cases)
│   ├── infrastructure/     # Infrastructure layer (database, config)
│   ├── presentation/      # Presentation layer (API routes, schemas)
│   └── main.py            # FastAPI application entry point
├── data/                   # Example GeoJSON files (not tracked in git)
├── front/                  # Frontend files (HTML, SVG)
├── sql/                    # PostgreSQL scripts and functions
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Application Architecture

This application follows **Clean Architecture** principles, organizing code into distinct layers with clear dependencies and separation of concerns.

### Directory Structure

```
app/
├── domain/                    # Domain Layer - Business entities and rules
│   ├── entities/             # Core domain models (SQLAlchemy)
│   │   └── models.py         # Database models: CableCorporativo, Chambers, etc.
│   └── value_objects/        # Immutable value objects
│
├── application/              # Application Layer - Use cases and services
│   ├── use_cases/            # Business logic use cases
│   └── services/             # Application services
│       └── auth_service.py   # Authentication service
│
├── infrastructure/           # Infrastructure Layer - Technical implementations
│   ├── config/               # Configuration
│   │   └── settings.py       # Environment variables and settings
│   └── database/             # Database access
│       ├── connection.py     # Database connection utilities
│       ├── export_geojson.py # GeoJSON export utilities
│       ├── migrations/       # Database migrations
│       │   ├── db_init.py    # Database initialization
│       │   └── reset_sequences.py
│       └── repositories/     # Data access repositories
│           └── db_access.py  # Repository implementations
│
├── presentation/             # Presentation Layer - API and schemas
│   ├── api/                  # FastAPI routes
│   │   └── routes/          # Route handlers
│   │       ├── cache_routes.py
│   │       ├── logic_routes.py
│   │       └── write_routes.py
│   └── schemas/             # Pydantic models for API
│       ├── api_models.py    # Request/Response models
│       └── error_models.py # Error response models
│
└── main.py                  # FastAPI application entry point
```

### Layer Dependencies

The architecture follows the **Dependency Rule**: dependencies point inward.

- **Presentation** → **Application** → **Domain**
- **Infrastructure** → **Application** → **Domain**
- **Domain** has no dependencies (pure business logic)

### Key Principles

1. **Domain Layer**: Contains pure business logic, no framework dependencies
2. **Application Layer**: Orchestrates domain entities, implements use cases
3. **Infrastructure Layer**: Implements technical details (database, external services)
4. **Presentation Layer**: Handles HTTP requests/responses, input validation

### Import Guidelines

- Use relative imports within the same layer
- Cross-layer imports should follow dependency direction
- Domain entities should be imported from `domain.entities`
- Configuration from `infrastructure.config.settings`
- Database access from `infrastructure.database.repositories`

### Development Guidelines

- **Domain Layer**: Should contain pure business logic, no framework dependencies
- **Application Layer**: Orchestrates domain entities, implements use cases
- **Infrastructure Layer**: Implements technical details (database, external services)
- **Presentation Layer**: Handles HTTP requests/responses, input validation

When adding new features:
1. Define domain entities in `domain/entities/`
2. Create use cases in `application/use_cases/`
3. Implement repositories in `infrastructure/database/repositories/`
4. Add API routes in `presentation/api/routes/`
5. Define schemas in `presentation/schemas/`

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
