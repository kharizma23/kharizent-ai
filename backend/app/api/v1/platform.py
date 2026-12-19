from fastapi import APIRouter

from app.schemas.twin_preview import PlatformOverviewResponse, TwinDemoPreviewResponse
from app.services.preview_service import get_platform_overview, get_twin_demo_preview

router = APIRouter(tags=["Platform & Twin Preview"])


@router.get(
    "/platform/overview",
    response_model=PlatformOverviewResponse,
    summary="KHARIZENT AI platform overview and 17 signature modules",
)
def read_platform_overview() -> PlatformOverviewResponse:
    """Return KHARIZENT AI identity, continuous feedback loop, and module roadmap."""
    return get_platform_overview()


@router.get(
    "/twin/demo-preview",
    response_model=TwinDemoPreviewResponse,
    summary="Phase 1 clearly labeled demonstration Kharizent Twin preview",
)
def read_twin_demo_preview() -> TwinDemoPreviewResponse:
    """Return deterministic demonstration Twin metrics, Potential DNA, and NextMove priorities."""
    return get_twin_demo_preview()
