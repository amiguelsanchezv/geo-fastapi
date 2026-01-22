from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles
from .presentation.api.routes import cache_routes, logic_routes, write_routes
from .presentation.schemas.api_models import ErrorResponse, ErrorCode
import traceback

app = FastAPI(
    title="GeoAPIs",
    description="API for management of GEO infrastructure",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[
        {
            "name": "Write Operations",
            "description": "Endpoints to create new geospatial elements in the database like chambers, wires, centrals, splices and loops."
        },
        {
            "name": "Read Operations",
            "description": "Endpoints to query existing geospatial elements, with filtering options by location and distance."
        },
        {
            "name": "Logical Operations",
            "description": "Endpoints to perform analytical and logical operations on geospatial data, like failure detection and route calculation."
        }
    ],
    debug=True,
    contact={
        "name": "Development Team GeoAPIs",
        "email": "geo-apis@example.com"
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    }
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_request_origin(request: Request, call_next):
    referer = request.headers.get("referer", "")
    x_forwarded_for = request.headers.get("x-forwarded-for", "")
    import re
    referer_ok = bool(re.match(r"^https://plugins-[^/]+(\.[^/]+)*\.fs\.ocs\.oraclecloud\.com/", referer))
    ip_ok = x_forwarded_for.strip() == ""
    if not (referer_ok or ip_ok):
        print(f"[API LOG] Blocked: Referer={referer} | X-Forwarded-For={x_forwarded_for}")
        return JSONResponse(status_code=403, content={
            "status": "error",
            "message": "Access denied",
            "referer": referer,
            "x_forwarded_for": x_forwarded_for
        })
    print(f"[API LOG] Referer: {referer}")
    print(f"[API LOG] X-Forwarded-For: {x_forwarded_for}")
    response = await call_next(request)
    return response

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Global error handler for validation errors"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            code=ErrorCode.VALIDATION_ERROR,
            message="Validation error in the input data",
            details={"errors": exc.errors()}
        ).dict()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Global error handler for unhandled exceptions"""
    error_details = {"traceback": traceback.format_exception(type(exc), exc, exc.__traceback__)} if app.debug else None
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            code=ErrorCode.INTERNAL_ERROR,
            message=f"Internal server error: {str(exc)}",
            details=error_details
        ).dict()
    )

app.include_router(cache_routes.router, prefix="/api")
app.include_router(logic_routes.router, prefix="/api")
app.include_router(write_routes.router, prefix="/api")