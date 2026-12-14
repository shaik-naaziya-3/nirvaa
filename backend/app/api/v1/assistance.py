from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.notification import NearbyAssistanceResponse
from app.services.assistance_service import fetch_nearby_assistance

router = APIRouter(prefix="/assistance", tags=["Nearby Assistance"])


@router.get("/nearby", response_model=NearbyAssistanceResponse)
async def get_nearby_assistance(
    latitude: float = Query(ge=-90.0, le=90.0),
    longitude: float = Query(ge=-180.0, le=180.0),
    radius_m: int = Query(default=2500, ge=250, le=10000),
    _: User = Depends(get_current_user),
) -> NearbyAssistanceResponse:
    return await fetch_nearby_assistance(latitude, longitude, radius_m)
