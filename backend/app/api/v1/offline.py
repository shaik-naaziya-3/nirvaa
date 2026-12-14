from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.offline import OfflineSyncRequest, OfflineSyncResponse
from app.services.offline_service import process_offline_sync

router = APIRouter(prefix="/offline", tags=["Offline Resilience"])


@router.post("/sync", response_model=OfflineSyncResponse)
def sync_offline_events(
    payload: OfflineSyncRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OfflineSyncResponse:
    return process_offline_sync(db, current_user, payload)
