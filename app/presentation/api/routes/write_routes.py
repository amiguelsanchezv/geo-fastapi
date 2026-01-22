from fastapi import APIRouter, Depends, Query, Body, Path, HTTPException, status, Header, Request
from pydantic import BaseModel, Field, validator
from typing import Optional, Union, List, Dict, Any
from app.application.services.auth_service import authenticate
from app.infrastructure.database.repositories.db_access import (
    insert_chamber_db, insert_wire_db, 
    insert_central_db, insert_splice_db, insert_loop_db
)
from ...schemas.api_models import (
    ChamberResponse, WireResponse, CentralResponse, 
    SpliceResponse, LoopResponse, GeographicPoint
)
from ...schemas.error_models import responses, create_error_response, ErrorCode

router = APIRouter(tags=["Write Operations"])

class Chamber(BaseModel):
    type: Optional[str] = Field(None, description="Type of chamber (ej. 'Subway', 'Aerial')")
    id_text: Optional[str] = Field(None, description="Textual identifier of the chamber")
    location: Optional[str] = Field(None, description="Location of the chamber")
    name: Optional[str] = Field(None, description="Special name of the chamber")
    opening_type: Optional[str] = Field(None, description="Opening type of the chamber")
    owner: Optional[str] = Field(None, description="Owner of the chamber")
    construction: Optional[str] = Field(None, description="Construction of the chamber")
    state: Optional[str] = Field(None, description="State of the chamber (ej. 'Operative', 'Maintenance')")
    code: Optional[str] = Field(None, description="Code of the chamber")
    latitude: float = Field(..., description="Latitude in decimal degrees (WGS84)")
    longitude: float = Field(..., description="Longitude in decimal degrees (WGS84)")
    geometry: Optional[str] = Field(None, description="Geometry in WKT (Well-Known Text), if provided, overwrites latitude/longitude")
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "Subway",
                "id_text": "CAM-001",
                "name": "Main Chamber",
                "location": "100 Main St #15-20",
                "longitude": -74.0617,
                "latitude": 4.6737
            }
        }
        
    @validator('latitude')
    def validate_latitude(cls, v):
        if v < -90 or v > 90:
            raise ValueError('Latitude must be between -90 and 90 degrees')
        return v
        
    @validator('longitude')
    def validate_longitude(cls, v):
        if v < -180 or v > 180:
            raise ValueError('Longitude must be between -180 and 180 degrees')
        return v
        
    @validator('geometry')
    def validate_geometry(cls, v):
        if v is not None and not (v.lower().startswith('point') or v.lower().startswith('multipoint')):
            raise ValueError('Geometry must be of type POINT or MULTIPOINT in WKT format')
        return v

class Wire(BaseModel):
    id_text: Optional[str] = Field(None, description="Textual identifier of the wire")
    name: Optional[str] = Field(None, description="Wire name")
    previous_name: Optional[str] = Field(None, description="Previous name of the wire")
    special_name: Optional[str] = Field(None, description="Special name of the wire")
    placement: Optional[str] = Field(None, description="Placement type (ej. Trunk, Access)")
    construction: Optional[str] = Field(None, description="Constructor of the wire")
    loss_db: Optional[float] = Field(None, description="Loss in decibelios")
    contractor: Optional[str] = Field(None, description="Contractor")
    segment: Optional[str] = Field(None, description="Segment to which the wire belongs")
    owner: Optional[str] = Field(None, description="Owner of the wire")
    calculated: Optional[float] = Field(None, description="Calculation of the capacity of the wire")
    id_specification: Optional[float] = Field(None, description="Identifier of the specification of the wire")
    measured_length: Optional[float] = Field(None, description="Measured length of the wire")
    points: List[GeographicPoint] = Field([], description="List of geographic points that form the wire")
    geometry: Optional[str] = Field(None, description="Geometry in WKT (LINESTRING), if provided, overwrites the list of points")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id_text": "WIRE-001",
                "name": "Wire Trunk North",
                "special_name": "Optical Fiber 48h",
                "placement": "Trunk",
                "points": [
                    {"longitude": -74.0617, "latitude": 4.6737},
                    {"longitude": -74.0618, "latitude": 4.6738},
                    {"longitude": -74.0619, "latitude": 4.6739}
                ]
            }
        }
    
    @validator('points')
    def validate_points(cls, v, values):
        if values.get('geometry') is not None:
            return v
        
        if len(v) < 2:
            raise ValueError('At least 2 points are required to form a wire (LineString)')
        return v
    
    @validator('geometry')
    def validate_geometry(cls, v):
        if v is not None and not v.lower().startswith('linestring'):
            raise ValueError('Geometry must be of type LINESTRING in WKT format')
        return v
    
    @validator('loss_db')
    def validate_loss_db(cls, v):
        if v is not None and v < 0:
            raise ValueError('Loss in decibelios cannot be negative')
        return v

class Central(BaseModel):
    id_text: Optional[str] = Field(None, description="Textual identifier of the central")
    name: Optional[str] = Field(None, description="Name of the central")
    code: Optional[str] = Field(None, description="Unique code of the central")
    address: Optional[str] = Field(None, description="Physical address of the central")
    type: Optional[str] = Field(None, description="Type of the central")
    latitude: float = Field(..., description="Latitude in decimal degrees (WGS84)")
    longitude: float = Field(..., description="Longitude in decimal degrees (WGS84)")
    geometry: Optional[str] = Field(None, description="Geometry in WKT (Well-Known Text), if provided, overwrites latitude/longitude")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id_text": "CTL-001",
                "name": "Central North",
                "code": "CN-001",
                "address": "165 Calle #25-30",
                "type": "Switching",
                "longitude": -74.0616,
                "latitude": 4.7437
            }
        }

class Splice(BaseModel):
    id_text: Optional[str] = Field(None, description="Textual identifier of the splice")
    name: Optional[str] = Field(None, description="Name of the splice")
    x: Optional[float] = Field(None, description="Alternative name of the splice")
    y: Optional[float] = Field(None, description="Alternative name of the splice")
    type: Optional[str] = Field(None, description="Type of the splice")
    bleed: Optional[float] = Field(None, description="Bleed of the splice (ej. 'Bleed 1')")
    segment: Optional[str] = Field(None, description="Segment to which the splice belongs")
    location_x: Optional[float] = Field(None, description="Location of the splice on the X axis")
    location_y: Optional[float] = Field(None, description="Location of the splice on the Y axis")
    owner: Optional[str] = Field(None, description="Owner of the splice")
    splice_type: Optional[str] = Field(None, description="Type of the splice (ej. 'Optical Fiber Splice')")
    count_mayorista: Optional[float] = Field(None, description="Number of majorist wires in the splice")
    mayorista_gather: Optional[str] = Field(None, description="Majorist to which the splice belongs")
    symbol_annotation: Optional[str] = Field(None, description="Symbol annotation of the splice")
    symbol_location_x: Optional[float] = Field(None, description="Symbol location on the X axis")
    symbol_location_y: Optional[float] = Field(None, description="Symbol location on the Y axis")
    id_specification: Optional[str] = Field(None, description="Identifier of the specification of the splice")
    construction_status: Optional[str] = Field(None, description="Construction status of the splice (ej. 'Under Construction', 'Operative')")
    specification_name: Optional[str] = Field(None, description="Name of the specification of the splice")
    location_splice_camera_x: Optional[float] = Field(None, description="Location of the splice in the camera on the X axis")
    location_splice_camera_y: Optional[float] = Field(None, description="Location of the splice in the camera on the Y axis")
    location_splice_post_x: Optional[float] = Field(None, description="Location of the splice in the post on the X axis")
    location_splice_post_y: Optional[float] = Field(None, description="Location of the splice in the post on the Y axis")
    location_splice_building_x: Optional[float] = Field(None, description="Location of the splice in the building on the X axis")
    location_splice_building_y: Optional[float] = Field(None, description="Location of the splice in the building on the Y axis")
    location_splice_access_point_x: Optional[float] = Field(None, description="Location of the splice in the access point on the X axis")
    location_splice_access_point_y: Optional[float] = Field(None, description="Location of the splice in the access point on the Y axis")
    latitude: float = Field(..., description="Latitude in decimal degrees (WGS84)")
    longitude: float = Field(..., description="Longitude in decimal degrees (WGS84)")
    geometry: Optional[str] = Field(None, description="Geometry in WKT (Well-Known Text), if provided, overwrites latitude/longitude")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id_text": "EMP-001",
                "name": "Splice Principal",
                "type": "Optical Fiber Splice",
                "capacity": "96 wires",
                "location": "80 Calle #30",
                "longitude": -74.0917,
                "latitude": 4.6647
            }
        }

class Loop(BaseModel):
    id_text: Optional[str] = Field(None, description="Textual identifier of the loop")
    name: Optional[str] = Field(None, description="Name of the loop")
    type: Optional[str] = Field(None, description="Type of loop")
    capacity: Optional[str] = Field(None, description="Capacity of the loop (ej. '48 wires')")
    location: Optional[str] = Field(None, description="Description of the location of the loop")
    latitude: float = Field(..., description="Latitude in decimal degrees (WGS84)")
    longitude: float = Field(..., description="Longitude in decimal degrees (WGS84)")
    geometry: Optional[str] = Field(None, description="Geometry in WKT (Well-Known Text), if provided, overwrites latitude/longitude")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id_text": "RES-001",
                "name": "Reservation Principal",
                "type": "Optical Fiber Reservation",
                "capacity": "48 wires",
                "location": "26 Calle con Avenida Caracas",
                "longitude": -74.0816,
                "latitude": 4.6147
            }
        }

@router.post(
    "/chambers/", 
    response_model=ChamberResponse,
    summary="Create new chamber",
    description="Insert a new chamber in the database using geographic coordinates or WKT geometry.",
    response_description="Confirmation object with generated ID and ObjectID",
    responses={
        status.HTTP_401_UNAUTHORIZED: responses[status.HTTP_401_UNAUTHORIZED],
        status.HTTP_422_UNPROCESSABLE_ENTITY: responses[status.HTTP_422_UNPROCESSABLE_ENTITY],
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": responses[status.HTTP_500_INTERNAL_SERVER_ERROR]["model"],
            "description": "Error inserting the chamber in the database",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "code": "database_error",
                        "message": "Error inserting the chamber in the database",
                        "details": {
                            "error": "Unique constraint violation"
                        }
                    }
                }
            }
        }
    }
)
def insert_chamber(
    chamber: Chamber = Body(..., description="Data of the new chamber"),
    request: Request = None,
    auth_user: str = Depends(authenticate),
    user_header: Optional[str] = Header(None, description="User for tracking (optional)")
):
    """
    Insert a new chamber in the database.
    
    The coordinates can be provided directly using the 'longitude' and 'latitude' fields,
    or the WKT geometry can be provided using the 'geometry' field.
    
    The 'objectid' field will be automatically generated with the same value as the primary key (id).
    The 'created_by' and 'updated_by' fields will be automatically set to the username.
    The user can be specified in the 'user-header' header, or the authenticated user will be used.
    
    The initial state of the chamber will be 'pending'.
    """
    username = user_header if user_header else auth_user
    return insert_chamber_db(chamber, username=username)

@router.post(
    "/wires", 
    response_model=WireResponse,
    summary="Create new wire",
    description="Insert a new wire in the database using a list of points or WKT geometry.",
    response_description="Confirmation object with generated ID",
    responses={
        status.HTTP_401_UNAUTHORIZED: responses[status.HTTP_401_UNAUTHORIZED],
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": responses[status.HTTP_422_UNPROCESSABLE_ENTITY]["model"],
            "description": "Invalid input data",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "code": "validation_error",
                        "message": "Validation error in the input data",
                        "details": {
                            "errors": [
                                {
                                    "loc": ["body", "puntos"],
                                    "msg": "The list must contain at least 2 points to form a line",
                                    "type": "value_error.list.min_items"
                                }
                            ]
                        }
                    }
                }
            }
        },
        status.HTTP_500_INTERNAL_SERVER_ERROR: responses[status.HTTP_500_INTERNAL_SERVER_ERROR]
    }
)
def insert_wire(
    wire: Wire = Body(..., description="Data of the new wire"),
    request: Request = None,
    auth_user: str = Depends(authenticate),
    user_header: Optional[str] = Header(None, description="User for tracking (optional)")
):
    """
    Insert a new wire in the database.
    
    The coordinates can be provided directly using the 'longitude' and 'latitude' fields,
    or the WKT geometry can be provided using the 'geometry' field.
    
    The 'created_by' and 'updated_by' fields will be automatically set to the username.
    The user can be specified in the 'user-header' header, or the authenticated user will be used.
    
    The initial state of the wire will be 'pending'.
    
    Possible error codes:
    - 401: Invalid authentication credentials
    - 422: Invalid input data (e.g. insufficient number of points)
    - 500: Internal server error
    """
    username = user_header if user_header else auth_user
    return insert_wire_db(wire, username=username)

@router.post(
    "/centrals/", 
    response_model=CentralResponse,
    summary="Create new central",
    description="Insert a new central in the database using geographic coordinates or WKT geometry.",
    response_description="Confirmation object with generated ID"
)
def insert_central(
    central: Central = Body(..., description="Data of the new central"),
    request: Request = None,
    auth_user: str = Depends(authenticate),
    user_header: Optional[str] = Header(None, description="User for tracking (optional)")
):
    """
    Insert a new central in the database.
    
    The coordinates can be provided directly using the 'longitude' and 'latitude' fields,
    or the WKT geometry can be provided using the 'geometry' field.
    
    The 'created_by' and 'updated_by' fields will be automatically set to the username.
    The user can be specified in the 'user-header' header, or the authenticated user will be used.
    
    The initial state of the central will be 'pending'.
    """
    username = user_header if user_header else auth_user
    return insert_central_db(central, username=username)

@router.post(
    "/splices/", 
    response_model=SpliceResponse,
    summary="Create new splice",
    description="Insert a new splice in the database using geographic coordinates or WKT geometry.",
    response_description="Confirmation object with generated ID"
)
def insert_splice(
    splice: Splice = Body(..., description="Data of the new splice"),
    request: Request = None,
    auth_user: str = Depends(authenticate),
    user_header: Optional[str] = Header(None, description="User for tracking (optional)")
):
    """
    Insert a new splice in the database.
    
    The coordinates can be provided directly using the 'longitude' and 'latitude' fields,
    or the WKT geometry can be provided using the 'geometry' field.
    
    The 'created_by' and 'updated_by' fields will be automatically set to the username.
    The user can be specified in the 'user-header' header, or the authenticated user will be used.
    
    The initial state of the splice will be 'pending'.
    """
    username = user_header if user_header else auth_user
    return insert_splice_db(splice, username=username)

@router.post(
    "/loops/", 
    response_model=LoopResponse,
    summary="Create new loop",
    description="Insert a new loop in the database using geographic coordinates or WKT geometry.",
    response_description="Confirmation object with generated ID"
)
def insert_loop(
    loop: Loop = Body(..., description="Data of the new loop"),
    request: Request = None,
    auth_user: str = Depends(authenticate),
    user_header: Optional[str] = Header(None, description="User for tracking (optional)")
):
    """
    Insert a new loop in the database.
    
    The coordinates can be provided directly using the 'longitude' and 'latitude' fields,
    or the WKT geometry can be provided using the 'geometry' field.
    
    The 'created_by' and 'updated_by' fields will be automatically set to the username.
    The user can be specified in the 'user-header' header, or the authenticated user will be used.
    
    The initial state of the loop will be 'pending'.
    """
    username = user_header if user_header else auth_user
    return insert_loop_db(loop, username=username)
