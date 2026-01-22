from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union
from enum import Enum

class ErrorCode(str, Enum):
    VALIDATION_ERROR = "validation_error"
    AUTHENTICATION_ERROR = "authentication_error"
    NOT_FOUND = "not_found"
    DATABASE_ERROR = "database_error"
    DUPLICATE_ENTRY = "duplicate_entry"
    INTERNAL_ERROR = "internal_error"
    GEOMETRY_ERROR = "geometry_error"

class ErrorResponse(BaseModel):
    status: str = Field("error", description="Status of the response, always 'error' for errors")
    code: ErrorCode = Field(..., description="Identifying code of the error")
    message: str = Field(..., description="Descriptive message of the error")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional details of the error")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "error",
                "code": "not_found",
                "message": "The requested resource was not found",
                "details": {
                    "resource_type": "chamber",
                    "resource_id": 123
                }
            }
        }

class ChamberResponse(BaseModel):
    message: str = Field(..., description="Confirmation message")
    id: int = Field(..., description="Generated ID for the chamber")
    objectid: int = Field(..., description="ObjectID for the chamber (equal to the ID)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Chamber inserted correctly",
                "id": 123,
                "objectid": 123
            }
        }

class WireResponse(BaseModel):
    message: str = Field(..., description="Confirmation message")
    id: int = Field(..., description="Generated ID for the wire")
    objectid: int = Field(..., description="ObjectID for the wire (equal to the ID)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Wire inserted correctly",
                "id": 123,
                "objectid": 123
            }
        }

class CentralResponse(BaseModel):
    message: str = Field(..., description="Confirmation message")
    id: int = Field(..., description="Generated ID for the central")
    objectid: int = Field(..., description="ObjectID for the central (equal to the ID)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Central inserted correctly",
                "id": 123,
                "objectid": 123
            }
        }

class SpliceResponse(BaseModel):
    message: str = Field(..., description="Confirmation message")
    id: int = Field(..., description="Generated ID for the splice")
    objectid: int = Field(..., description="ObjectID for the splice (equal to the ID)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Splice inserted correctly",
                "id": 123,
                "objectid": 123
            }
        }

class LoopResponse(BaseModel):
    message: str = Field(..., description="Confirmation message")
    id: int = Field(..., description="Generated ID for the loop")
    objectid: int = Field(..., description="ObjectID for the loop (equal to the ID)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Loop inserted correctly",
                "id": 123,
                "objectid": 123
            }
        }

class GeographicPoint(BaseModel):
    longitude: float = Field(..., description="Longitude in decimal degrees (WGS84)")
    latitude: float = Field(..., description="Latitude in decimal degrees (WGS84)")

class GeoJSONGeometry(BaseModel):
    type: str = Field(..., description="Type of GeoJSON geometry (Point, LineString, etc.)")
    coordinates: List[Union[float, List[float], List[List[float]]]] = Field(
        ..., description="Coordinates of the geometry"
    )

class GeoJSONProperties(BaseModel):
    id: Optional[int] = Field(None, description="Unique identifier of the object")
    id_text: Optional[str] = Field(None, description="Textual identifier of the object")
    name: Optional[str] = Field(None, description="Name of the object")
    type: Optional[str] = Field(None, description="Type of the object")

    class Config:
        extra = "allow"

class GeoJSONFeature(BaseModel):
    type: str = Field("Feature", description="Type of GeoJSON object, always 'Feature'")
    geometry: GeoJSONGeometry = Field(..., description="Geometry of the object")
    properties: GeoJSONProperties = Field(..., description="Properties of the object")
    id: Optional[int] = Field(None, description="Optional identifier of the Feature")

class GeoJSONFeatureCollection(BaseModel):
    type: str = Field("FeatureCollection", description="Type of GeoJSON object, always 'FeatureCollection'")
    features: List[GeoJSONFeature] = Field(..., description="List of GeoJSON Features")
    
    class Config:
        json_schema_extra = {
            "example": {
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
                            "id_text": "CAM-001",
                            "type": "Subway",
                            "location": "100 Main St #15-20"
                        }
                    }
                ]
            }
        }

class PaginatedResponse(BaseModel):
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Elements per page")
    total_items: int = Field(..., description="Total items available")
    total_pages: int = Field(..., description="Total pages available")
    data: Any = Field(..., description="Data of the response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "page": 1,
                "page_size": 20,
                "total_items": 150,
                "total_pages": 8,
                "data": {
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
                                "name": "Main Chamber"
                            }
                        }
                    ]
                }
            }
        }

class ChambersQueryResponse(GeoJSONFeatureCollection):
    pass

class WiresQueryResponse(GeoJSONFeatureCollection):
    pass

class CentralsQueryResponse(GeoJSONFeatureCollection):
    pass

class SplicesQueryResponse(GeoJSONFeatureCollection):
    pass

class LoopsQueryResponse(GeoJSONFeatureCollection):
    pass

class ChambersPaginatedResponse(PaginatedResponse):
    data: GeoJSONFeatureCollection

class WiresPaginatedResponse(PaginatedResponse):
    data: GeoJSONFeatureCollection

class CentralsPaginatedResponse(PaginatedResponse):
    data: GeoJSONFeatureCollection

class ChambersInFailureResponse(BaseModel):
    chambers_nearby: GeoJSONFeatureCollection = Field(..., description="Chambers nearby outside the main radius")
    chambers_in_radius: GeoJSONFeatureCollection = Field(..., description="Chambers inside the search radius")
    
    class Config:
        json_schema_extra = {
            "example": {
                "chambers_nearby": {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [-74.0620, 4.6740]
                            },
                            "properties": {
                                "id": 125,
                                "id_text": "CAM-003",
                                "type": "Subway"
                            }
                        }
                    ]
                },
                "chambers_in_radius": {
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
                                "id_text": "CAM-001",
                                "type": "Subway"
                            }
                        }
                    ]
                }
            }
        }

class WirePathResponse(BaseModel):
    status: str = Field(..., description="Status of the operation ('success' or 'error')")
    message: Optional[str] = Field(None, description="Informative or error message")
    line: Optional[Dict[str, Any]] = Field(None, description="GeoJSON of the line that represents the path")
    final_point: Optional[Dict[str, Any]] = Field(None, description="GeoJSON of the final point of the path")
    requested_distance: Optional[float] = Field(None, description="Requested distance in meters")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "line": {
                    "type": "Feature",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [-74.0617, 4.6737],
                            [-74.0618, 4.6738],
                            [-74.0620, 4.6740]
                        ]
                    },
                    "properties": {
                        "distance_meters": 150.25
                    }
                },
                "final_point": {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [-74.0620, 4.6740]
                    },
                    "properties": {}
                },
                "requested_distance": 150
            }
        }
