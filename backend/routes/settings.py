from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user, require_roles
from backend.database.session import get_db
from backend.models import User, UserRole
from backend.schemas.settings import SystemSettingsOut, SystemSettingsUpdateRequest
from backend.services.settings_service import (
    get_all_institutional_settings,
    update_institutional_settings,
)

router = APIRouter(prefix="/api/settings", tags=["System Settings"])


@router.get("", response_model=SystemSettingsOut)
def read_system_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return institutional configuration settings."""
    return get_all_institutional_settings(db)


@router.put("", response_model=SystemSettingsOut)
def update_system_settings(
    payload: SystemSettingsUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Update institutional configuration settings (Admin only)."""
    updates = payload.model_dump(exclude_none=True)
    return update_institutional_settings(db, updates)
