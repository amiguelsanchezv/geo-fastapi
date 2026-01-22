import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.infrastructure.database.connection import get_connection
from app.application.services.auth_service import authenticate
from app.infrastructure.database.repositories.db_access import get_chambers_in_failure_db, get_wires_nearby_from_db
import geojson
from ...schemas.api_models import (
    ChambersInFailureResponse,
    WiresQueryResponse,
    WirePathResponse
)
from ...schemas.error_models import responses, create_error_response, ErrorCode

router = APIRouter(tags=["Logic Operations"])

@router.get(
    "/chambers_in_failure",
    response_model=ChambersInFailureResponse,
    summary="Detect chambers potentially in failure",
    description="Analyzes a specific area and detects chambers that could be in failure based on distribution patterns.",
    response_description="Object with two GeoJSON collections: chambers in radius and chambers nearby",
    responses={
        status.HTTP_401_UNAUTHORIZED: responses[status.HTTP_401_UNAUTHORIZED],
        status.HTTP_404_NOT_FOUND: {
            "model": responses[status.HTTP_404_NOT_FOUND]["model"],
            "description": "No chambers found in the specified area",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "code": "not_found",
                        "message": "No chambers found in the specified area for the analysis",
                        "details": {
                            "latitude": 4.6737,
                            "longitude": -74.0617,
                            "internal_radius": 100
                        }
                    }
                }
            }
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: responses[status.HTTP_422_UNPROCESSABLE_ENTITY]
    }
)
def get_chambers_in_failure(
    latitude: float = Query(..., description="Latitude of the central analysis point (in decimal degrees)"),
    longitude: float = Query(..., description="Longitude of the central analysis point (in decimal degrees)"),
    internal_radius: float = Query(..., description="Internal radius in meters"),
    external_radius: float = Query(..., description="External radius in meters"),
    user: str = Depends(authenticate)
):
    """
    Analyzes a specific area to detect potential chambers in failure.
    
    This endpoint uses a spatial analysis algorithm to identify potential chambers with problems,
    based on distribution patterns and proximity.
    
    Parameters:
    - **latitude**: Latitude of the central analysis point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central analysis point in decimal degrees (WGS84)
    - **internal_radius**: Internal radius in meters
    - **external_radius**: External radius in meters
    
    The response includes two collections of chambers:
    - **chambers_in_radius**: Chambers found inside the main search radius
    - **chambers_nearby**: Chambers found outside the main radius but inside the extended radius
    """
    chambers_in_radius_ids = set()
    chambers_in_radius, chambers_nearby = get_chambers_in_failure_db(
        latitude, longitude, internal_radius, external_radius, chambers_in_radius_ids
    )
    return JSONResponse(content={
        "chambers_nearby": geojson.FeatureCollection(chambers_nearby),
        "chambers_in_radius": geojson.FeatureCollection(chambers_in_radius)
    })

@router.get(
    "/wires_nearby",
    response_model=WiresQueryResponse,
    summary="Get wires nearby",
    description="Get wires that are within a specific radius from a given point, with options to filter by type and name.",
    response_description="GeoJSON FeatureCollection with the wires found"
)
def get_wires_nearby(
    latitude: float = Query(..., description="Latitude of the central point (in decimal degrees)"),
    longitude: float = Query(..., description="Longitude of the central point (in decimal degrees)"), 
    internal_radius: float = Query(..., description="Internal radius in meters"),
    external_radius: float = Query(..., description="External radius in meters"),
    limit: int = Query(100, description="Maximum number of results to return"),
    include_troncals: bool = Query(False, description="Include troncal wires in the results"),
    wire_name: str = Query(None, description="Wire name to filter the results (optional)"),
    exact_search: bool = Query(True, description="If True, search for exact name matches; if False, use partial search with LIKE"),
    user: str = Depends(authenticate)
):
    """
    Get wires nearby a point geographically with advanced filtering options.
    
    This endpoint allows searching wires within a specific radius from a given point,
    with multiple filtering options like wire type, name and result limit.
    
    Parameters:
    - **latitude**: Latitude of the central point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central point in decimal degrees (WGS84)
    - **internal_radius**: Internal radius in meters
    - **external_radius**: External radius in meters
    - **limit**: Maximum number of results to return (default: 100)
    - **include_troncals**: If True, include troncal wires in the results (default: False)
    - **wire_name**: Optional. Filter wires by name
    - **exact_search**: If True (default), search for exact name matches; if False, use partial search with LIKE %name%
    """
    result = get_wires_nearby_from_db(
        lon=longitude, 
        lat=latitude, 
        distance=external_radius, 
        limit=limit, 
        include_troncals=include_troncals,
        wire_name=wire_name,
        exact_search=exact_search
    )
    return JSONResponse(content=result)

@router.get(
    "/wire_path",
    response_model=WirePathResponse,
    summary="Calculate wire path",
    description="Calculate a wire path from an entry point to a specific distance.",
    response_description="Object with the GeoJSON of the wire path and the points at the specified distance"
)
def get_wire_path_endpoint(
    longitude: float = Query(..., description="Longitude of the entry point (in decimal degrees)"),
    latitude: float = Query(..., description="Latitude of the entry point (in decimal degrees)"),
    distance: float = Query(..., description="Distance to travel on the wire network in meters"),
    include_line: bool = Query(True, description="If True, returns the line geometry along with the points"),
    user: str = Depends(authenticate)
):
    """
    Calculate and get a wire path on the wire network.
    
    This endpoint uses a specialized PostgreSQL/PostGIS function to:
    1. Find the closest wire to the entry point
    2. Navigate through the wire network to the specified distance
    3. Return both the complete path and the points at intervals of the distance
    
    Parameters:
    - **longitude**: Longitude of the entry point in decimal degrees (WGS84)
    - **latitude**: Latitude of the entry point in decimal degrees (WGS84)
    - **distance**: Distance to travel on the wire network in meters
    - **include_line**: If True (default), includes the line geometry in the response
    
    The response includes:
    - **status**: Operation status ('success' or 'error')
    - **line**: GeoJSON of the line that represents the calculated path (optional)
    - **points**: List of GeoJSON points at intervals of the specified distance
    - **requested_distance**: The distance in meters that was requested to travel
    
    It is useful for planning wire deployment and analyzing network coverage.
    """
    result = get_wire_path_from_db(longitude, latitude, distance, include_line)
    if result["status"] == "error":
        raise HTTPException(status_code=404, detail=result["message"])
    return JSONResponse(content=result)

def get_wire_path_from_db(longitude: float, latitude: float, distance: float, include_line: bool = True):
    """
    Get a wire path on the wire network from an entry point to a specific distance.
    
    This endpoint uses a specialized PostgreSQL/PostGIS function to:
    1. Find the closest wire to the entry point
    2. Navigate through the wire network to the specified distance
    3. Return both the complete path and the points at intervals of the distance
    
    Parameters:
    - **longitude**: Longitude of the entry point in decimal degrees (WGS84)
    - **latitude**: Latitude of the entry point in decimal degrees (WGS84)
    - **distance**: Distance to travel on the wire network in meters
    - **include_line**: If True (default), includes the line geometry in the response
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        ST_AsGeoJSON(line) as line_geojson,
                        ST_AsGeoJSON(point) as point_geojson
                    FROM fn_wire_path(%s, %s, %s, %s)
                """, (longitude, latitude, distance, include_line))
                rows = cur.fetchall()
                if not rows or all(r[0] is None and r[1] is None for r in rows):
                    return {"status": "error", "message": "Could not calculate the wire path on the wire network"}
                line_geojson = json.loads(rows[0][0]) if rows[0][0] else None
                points_geojson = [json.loads(r[1]) for r in rows if r[1]]
                return {
                    "status": "success",
                    "line": {
                        "type": "Feature",
                        "geometry": line_geojson,
                        "properties": {
                            "distance_meters": distance
                        }
                    } if line_geojson else None,
                    "points": [
                        {
                            "type": "Feature",
                            "geometry": point,
                            "properties": {
                                "distance_meters": distance
                            }
                        } for point in points_geojson
                    ]
                }
    except Exception as e:
        return {"status": "error", "message": f"Error getting the wire path on the wire network: {str(e)}"}

@router.get(
    "/reachable_nodes_in_wire_network",
    summary="Reachable nodes in the wire network at a given distance",
    description="Get all reachable nodes from an initial point at a specific distance on the wire network, and indicate which(s) is(are) the closest(s) to the requested distance and the name of the wire.",
    response_description="List of reachable nodes with their geometry, accumulated distance, if it is the closest to the requested distance and the name of the wire."
)
def get_reachable_nodes_in_wire_network(
    longitude: float = Query(..., description="Longitude of the initial point (in decimal degrees)"),
    latitude: float = Query(..., description="Latitude of the initial point (in decimal degrees)"),
    distance: float = Query(..., description="Distance to travel on the wire network in meters"),
    margin_factor: float = Query(0.999, description="Margin of error as a decimal factor (default 0.999)"),
    user: str = Depends(authenticate)
):
    """
    Gest all reachable nodes from an initial point at a specific distance on the wire network,
    and indicate which(s) is(are) the closest(s) to the requested distance and the name of the wire.
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, ST_X(the_geom) as lon, ST_Y(the_geom) as lat
                    FROM network_vertices_pgr
                    ORDER BY the_geom <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326)
                    LIMIT 1
                """, (longitude, latitude))
                nearest_node = cur.fetchone()
                
                if not nearest_node:
                    return JSONResponse(
                        content={
                            "status": "error", 
                            "message": "No network nodes found. Make sure the network table has been created and populated.",
                            "hint": "Run: docker exec -i geoapp_postgres psql -U postgres -d geodb < sql/create_table_network.sql"
                        }, 
                        status_code=404
                    )
                
                cur.execute("""
                    SELECT ST_AsGeoJSON(geom) as geom_geojson, accumulated_distance, is_closest, wire_name
                    FROM fn_reachable_nodes_in_network_route(%s, %s, %s, %s)
                """, (longitude, latitude, distance, margin_factor))
                rows = cur.fetchall()
                if not rows:
                    cur.execute("""
                        SELECT 
                            MIN(ST_Length(geom::geography)) as min_length,
                            MAX(ST_Length(geom::geography)) as max_length,
                            AVG(ST_Length(geom::geography)) as avg_length
                        FROM network
                    """)
                    network_stats = cur.fetchone()
                    
                    return JSONResponse(
                        content={
                            "status": "error", 
                            "message": "No reachable nodes found for the given distance",
                            "hint": f"Try a distance between {int(network_stats[0]) if network_stats[0] else 0} and {int(network_stats[1]) if network_stats[1] else 0} meters. Average wire length: {int(network_stats[2]) if network_stats[2] else 0} meters.",
                            "nearest_node": {
                                "id": nearest_node[0],
                                "longitude": nearest_node[1],
                                "latitude": nearest_node[2]
                            },
                            "suggestion": f"Try using coordinates: longitude={nearest_node[1]}, latitude={nearest_node[2]} with distance={int(network_stats[2] * 0.5) if network_stats[2] else 100} meters"
                        }, 
                        status_code=404
                    )
                features = []
                for row in rows:
                    feature = {
                        "type": "Feature",
                        "geometry": json.loads(row[0]) if row[0] else None,
                        "properties": {
                            "accumulated_distance": row[1],
                            "is_closest": row[2],
                            "wire_name": row[3]
                        }
                    }
                    features.append(feature)
                return JSONResponse(content={
                    "status": "success",
                    "features": features,
                    "requested_distance": distance,
                    "margin_factor": margin_factor
                })
    except Exception as e:
        return JSONResponse(content={"status": "error", "message": f"Error getting reachable nodes in the wire network: {str(e)}"}, status_code=500)