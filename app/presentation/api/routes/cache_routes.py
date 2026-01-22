from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from app.application.services.auth_service import authenticate
from app.infrastructure.database.repositories.db_access import (
    get_chambers_from_db,
    get_all_chambers_from_db,
    get_wires_from_db,
    get_all_wires_from_db,
    get_centrals_from_db,
    get_all_centrals_from_db,
    get_splices_from_db,
    get_all_splices_from_db,
    get_loops_from_db,
    get_all_loops_from_db
)
import cachetools
from cachetools import cached
from ...schemas.api_models import (
    ChambersQueryResponse,
    WiresQueryResponse,
    CentralsQueryResponse,
    SplicesQueryResponse,
    LoopsQueryResponse
)
from ...schemas.error_models import responses, create_error_response, ErrorCode

router = APIRouter(tags=["Read Operations"])

cache = cachetools.TTLCache(maxsize=100, ttl=21600)

@cached(cache, key=lambda *args, **kwargs: "all_chambers_cache")
def cached_get_all_chambers_from_db():
    return get_all_chambers_from_db()

@cached(cache, key=lambda *args, **kwargs: "all_wires_cache")
def cached_get_all_wires_from_db():
    return get_all_wires_from_db()

@cached(cache, key=lambda *args, **kwargs: "all_centrals_cache")
def cached_get_all_centrals_from_db():
    return get_all_centrals_from_db()

@cached(cache, key=lambda *args, **kwargs: "all_splices_cache")
def cached_get_all_splices_from_db():
    return get_all_splices_from_db()

@cached(cache, key=lambda *args, **kwargs: "all_loops_cache")
def cached_get_all_loops_from_db():
    return get_all_loops_from_db()

@router.get(
    "/chambers",
    response_model=ChambersQueryResponse,
    summary="Get chambers",
    description="Get chambers within a specified radius around a point. If no parameters are specified, return the first 100 chambers.",
    response_description="GeoJSON FeatureCollection with the chambers found",
    responses={
        status.HTTP_401_UNAUTHORIZED: responses[status.HTTP_401_UNAUTHORIZED],
        status.HTTP_404_NOT_FOUND: {
            "model": responses[status.HTTP_404_NOT_FOUND]["model"],
            "description": "No chambers found with the specified criteria",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "code": "not_found",
                        "message": "No chambers found in the specified area",
                        "details": {
                            "external_radius": 500,
                            "latitude": 4.6737,
                            "longitude": -74.0617
                        }
                    }
                }
            }
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: responses[status.HTTP_422_UNPROCESSABLE_ENTITY]
    }
)
def get_chambers(
    latitude: float | None = Query(None, description="Latitude of the central search point (in decimal degrees)"),
    longitude: float | None = Query(None, description="Longitude of the central search point (in decimal degrees)"),
    internal_radius: float | None = Query(None, description="Internal radius in meters (exclude elements closer than this distance)"),
    external_radius: float | None = Query(None, description="External radius in meters (maximum search distance)"),
    user: str = Depends(authenticate)
):
    """
    Get chambers from the database, optionally filtered by location.
    
    Parameters:
    - **latitude**: Latitude of the central search point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central search point in decimal degrees (WGS84)
    - **internal_radius**: Internal radius in meters (exclude elements closer than this distance)
    - **external_radius**: External radius in meters (maximum search distance)
    
    If all parameters are provided, a spatial search is performed.
    If not, the first 100 chambers are returned from the database.
    
    The response includes a GeoJSON FeatureCollection with the chambers found.
    """
    return JSONResponse(content=get_chambers_from_db(latitude, longitude, internal_radius, external_radius))

@router.get(
    "/all_chambers",
    response_model=ChambersQueryResponse,
    summary="Get all chambers",
    description="Get all chambers registered in the database. Uses a cache with a time to live (TTL) of 6 hours to improve performance.",
    response_description="GeoJSON FeatureCollection with all chambers",
    responses={
        status.HTTP_401_UNAUTHORIZED: responses[status.HTTP_401_UNAUTHORIZED],
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": responses[status.HTTP_500_INTERNAL_SERVER_ERROR]["model"],
            "description": "Error querying the database",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "code": "database_error",
                        "message": "Error querying the database",
                        "details": {
                            "error_type": "connection_error"
                        }
                    }
                }
            }
        }
    }
)
def get_all_chambers(user: str = Depends(authenticate)):
    """
    Retrieve all chambers registered in the system.
    
    The response is a GeoJSON FeatureCollection that contains all chambers.
    
    This endpoint uses a cache with a time to live (TTL) of 6 hours to improve performance.
    """
    return JSONResponse(content=cached_get_all_chambers_from_db())

@router.get(
    "/wires",
    response_model=WiresQueryResponse,
    summary="Get wires",
    description="Get wires within a specified radius around a point. If no parameters are specified, return the first 100 wires.",
    response_description="GeoJSON FeatureCollection with the wires found"
)
def get_wires(
    latitude: float | None = Query(None, description="Latitude of the central search point (in decimal degrees)"),
    longitude: float | None = Query(None, description="Longitude of the central search point (in decimal degrees)"),
    external_radius: float | None = Query(None, description="External radius in meters (maximum search distance)"),
    user: str = Depends(authenticate)
):
    """
    Get wires from the database, optionally filtered by location.
    
    Parameters:
    - **latitude**: Latitude of the central search point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central search point in decimal degrees (WGS84)
    - **external_radius**: External radius in meters (maximum search distance)
    
    If all parameters are provided, a spatial search is performed.
    If not, the first 100 wires are returned from the database.
    """
    return JSONResponse(content=get_wires_from_db(latitude, longitude, 0, external_radius))

@router.get(
    "/all_wires",
    response_model=WiresQueryResponse,
    summary="Get all wires",
    description="Get all wires registered in the database. Uses a cache with a time to live (TTL) of 6 hours to improve performance.",
    response_description="GeoJSON FeatureCollection with all wires"
)
def get_all_wires(user: str = Depends(authenticate)):
    """
    Get all wires registered in the system.
    
    The response is a GeoJSON FeatureCollection that contains all wires.
    
    This endpoint uses a cache with a time to live (TTL) of 6 hours to improve performance.
    """
    return JSONResponse(content=cached_get_all_wires_from_db())

@router.get(
    "/centrals",
    response_model=CentralsQueryResponse,
    summary="Get centrals",
    description="Get centrals within a specified radius around a point. If no parameters are specified, return the first 100 centrals.",
    response_description="GeoJSON FeatureCollection with the centrals found"
)
def get_centrals(
    latitude: float | None = Query(None, description="Latitude of the central search point (in decimal degrees)"),
    longitude: float | None = Query(None, description="Longitude of the central search point (in decimal degrees)"),
    external_radius: float | None = Query(None, description="External radius in meters (maximum search distance)"),
    user: str = Depends(authenticate)
):
    """
    Get centrals from the database, optionally filtered by location.
    
    Parameters:
    - **latitude**: Latitude of the central search point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central search point in decimal degrees (WGS84)
    - **external_radius**: External radius in meters (maximum search distance)
    
    If all parameters are provided, a spatial search is performed.
    If not, the first 100 centrals are returned from the database.
    """
    return JSONResponse(content=get_centrals_from_db(latitude, longitude, 0, external_radius))

@router.get(
    "/all_centrals",
    response_model=CentralsQueryResponse,
    summary="Get all centrals",
    description="Get all centrals registered in the database. Uses a cache with a time to live (TTL) of 6 hours to improve performance.",
    response_description="GeoJSON FeatureCollection with all centrals"
)
def get_all_centrals(user: str = Depends(authenticate)):
    """
    Get all centrals registered in the system.
    
    The response is a GeoJSON FeatureCollection that contains all centrals.
    
    This endpoint uses a cache with a time to live (TTL) of 6 hours to improve performance.
    """
    return JSONResponse(content=cached_get_all_centrals_from_db())

@router.get(
    "/splices",
    response_model=SplicesQueryResponse,
    summary="Get splices",
    description="Get splices within a specified radius around a point. If no parameters are specified, return the first 100 splices.",
    response_description="GeoJSON FeatureCollection with the splices found"
)
def get_splices(
    latitude: float | None = Query(None, description="Latitude of the central search point (in decimal degrees)"),
    longitude: float | None = Query(None, description="Longitude of the central search point (in decimal degrees)"),
    internal_radius: float | None = Query(None, description="Internal radius in meters (exclude elements closer than this distance)"),
    external_radius: float | None = Query(None, description="External radius in meters (maximum search distance)"),
    user: str = Depends(authenticate)
):
    """
    Get splices from the database, optionally filtered by location.
    
    Parameters:
    - **latitude**: Latitude of the central search point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central search point in decimal degrees (WGS84)
    - **internal_radius**: Internal radius in meters (exclude elements closer than this distance)
    - **external_radius**: External radius in meters (maximum search distance)
    
    If all parameters are provided, a spatial search is performed.
    If not, the first 100 splices are returned from the database.
    """
    return JSONResponse(content=get_splices_from_db(latitude, longitude, internal_radius, external_radius))

@router.get(
    "/all_splices",
    response_model=SplicesQueryResponse,
    summary="Get all splices",
    description="Get all splices registered in the database. Uses a cache with a time to live (TTL) of 6 hours to improve performance.",
    response_description="GeoJSON FeatureCollection with all splices"
)
def get_all_splices(user: str = Depends(authenticate)):
    """
    Get all splices registered in the system.
    
    The response is a GeoJSON FeatureCollection that contains all splices.
    
    This endpoint uses a cache with a time to live (TTL) of 6 hours to improve performance.
    """
    return JSONResponse(content=cached_get_all_splices_from_db())

@router.get(
    "/loops",
    response_model=LoopsQueryResponse,
    summary="Get loops",
    description="Get loops within a specified radius around a point. If no parameters are specified, return the first 100 loops.",
    response_description="GeoJSON FeatureCollection with the loops found"
)
def get_loops(
    latitude: float | None = Query(None, description="Latitude of the central search point (in decimal degrees)"),
    longitude: float | None = Query(None, description="Longitude of the central search point (in decimal degrees)"),
    internal_radius: float | None = Query(None, description="Internal radius in meters (exclude elements closer than this distance)"),
    external_radius: float | None = Query(None, description="External radius in meters (maximum search distance)"),
    user: str = Depends(authenticate)
):
    """
    Get loops from the database, optionally filtered by location.
    
    Parameters:
    - **latitude**: Latitude of the central search point in decimal degrees (WGS84)
    - **longitude**: Longitude of the central search point in decimal degrees (WGS84)
    - **internal_radius**: Internal radius in meters (exclude elements closer than this distance)
    - **external_radius**: External radius in meters (maximum search distance)
    
    If all parameters are provided, a spatial search is performed.
    If not, the first 100 loops are returned from the database.
    """
    return JSONResponse(content=get_loops_from_db(latitude, longitude, internal_radius, external_radius))

@router.get(
    "/all_loops",
    response_model=LoopsQueryResponse,
    summary="Get all loops",
    description="Get all loops registered in the database. Uses a cache with a time to live (TTL) of 6 hours to improve performance.",
    response_description="GeoJSON FeatureCollection with all loops"
)
def get_all_loops(user: str = Depends(authenticate)):
    """
    Get all loops registered in the system.
    
    The response is a GeoJSON FeatureCollection that contains all loops.
    
    This endpoint uses a cache with a time to live (TTL) of 6 hours to improve performance.
    """
    return JSONResponse(content=cached_get_all_loops_from_db())
