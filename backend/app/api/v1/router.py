from fastapi import APIRouter

from app.api.v1.assessments import router as assessments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.codearena import router as codearena_router
from app.api.v1.health import router as health_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.interviews import router as interviews_router
from app.api.v1.pathforge import router as pathforge_router
from app.api.v1.platform import router as platform_router
from app.api.v1.profile import router as profile_router
from app.api.v1.resume import router as resume_router
from app.api.v1.twin import router as twin_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(platform_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(profile_router)
api_v1_router.include_router(twin_router)
api_v1_router.include_router(resume_router)
api_v1_router.include_router(pathforge_router)
api_v1_router.include_router(assessments_router)
api_v1_router.include_router(codearena_router)
api_v1_router.include_router(interviews_router)
api_v1_router.include_router(intelligence_router)
