"""Root router for API v1."""

from fastapi import APIRouter

from app.api.v1.assignments import router as assignments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.digital_twin import router as digital_twin_router
from app.api.v1.geography import router as geography_router
from app.api.v1.hydrometeorology import router as hydrometeorology_router
from app.api.v1.incidents import router as incidents_router
from app.api.v1.national import router as national_router
from app.api.v1.operations import audit_router
from app.api.v1.operations import router as operations_router
from app.api.v1.predictions import router as predictions_router
from app.api.v1.resources import router as resources_router
from app.api.v1.road_closures import router as road_closures_router
from app.api.v1.shelters import router as shelters_router
from app.api.v1.system import router as system_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
api_v1_router.include_router(geography_router)
api_v1_router.include_router(hydrometeorology_router)
api_v1_router.include_router(predictions_router)
api_v1_router.include_router(digital_twin_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(incidents_router)
api_v1_router.include_router(shelters_router)
api_v1_router.include_router(resources_router)
api_v1_router.include_router(assignments_router)
api_v1_router.include_router(road_closures_router)
api_v1_router.include_router(operations_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(national_router)
