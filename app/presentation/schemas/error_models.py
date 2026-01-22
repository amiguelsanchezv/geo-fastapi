"""
Models of error responses for common errors in the API.
This module defines the models and standard responses for handling errors.
"""

from fastapi import HTTPException, status
from pydantic import BaseModel
from typing import Dict, Any, Optional, List, Union, Type
from enum import Enum

class ErrorCode(str, Enum):
    """Standardized error codes for the API."""
    VALIDATION_ERROR = "validation_error"
    AUTHENTICATION_ERROR = "authentication_error"
    NOT_FOUND = "not_found"
    DATABASE_ERROR = "database_error"
    DUPLICATE_ENTRY = "duplicate_entry"
    INTERNAL_ERROR = "internal_error"
    GEOMETRY_ERROR = "geometry_error"
    PERMISSION_DENIED = "permission_denied"

class ErrorResponseModel(BaseModel):
    """Base model for error responses."""
    status: str = "error"
    code: ErrorCode
    message: str
    details: Optional[Dict[str, Any]] = None

class ValidationError(BaseModel):
    """Specific validation error model."""
    loc: List[Union[str, int]]
    msg: str
    type: str

responses = {
    status.HTTP_401_UNAUTHORIZED: {
        "model": ErrorResponseModel,
        "description": "Authentication error",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "code": "authentication_error",
                    "message": "Incorrect credentials or not provided"
                }
            }
        }
    },
    status.HTTP_404_NOT_FOUND: {
        "model": ErrorResponseModel,
        "description": "Resource not found",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "code": "not_found",
                    "message": "The requested resource does not exist",
                    "details": {
                        "resource_type": "chamber",
                        "resource_id": 123
                    }
                }
            }
        }
    },
    status.HTTP_422_UNPROCESSABLE_ENTITY: {
        "model": ErrorResponseModel,
        "description": "Data validation error",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "code": "validation_error",
                    "message": "Validation error in the input data",
                    "details": {
                        "errors": [
                            {
                                "loc": ["body", "latitude"],
                                "msg": "The value must be between -90 and 90",
                                "type": "value_error.number.not_gt"
                            }
                        ]
                    }
                }
            }
        }
    },
    status.HTTP_500_INTERNAL_SERVER_ERROR: {
        "model": ErrorResponseModel,
        "description": "Internal server error",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "code": "internal_error",
                    "message": "Internal server error"
                }
            }
        }
    }
}

def create_error_response(
    status_code: int, 
    code: ErrorCode, 
    message: str, 
    details: Optional[Dict[str, Any]] = None
) -> HTTPException:
    """
    Create an HTTP error response with consistent format.
    
    Args:
        status_code: HTTP error code
        code: Specific application error code
        message: Descriptive error message
        details: Optional additional details
        
    Returns:
        Formatted HTTPException
    """
    return HTTPException(
        status_code=status_code,
        detail={
            "status": "error",
            "code": code,
            "message": message,
            "details": details
        }
    )
