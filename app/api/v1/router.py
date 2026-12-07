from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.profile import router as profile_router
from app.api.v1.detection import router as detection_router
from app.api.v1.inspections import router as inspections_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(profile_router, prefix="/profile", tags=["Officer Profile"])
api_router.include_router(detection_router, prefix="/detection", tags=["AI & Computer Vision Detection"])
api_router.include_router(inspections_router, prefix="/inspections", tags=["Inspection Records"])
