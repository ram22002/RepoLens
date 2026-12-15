from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserPreference
from app.routers.auth import get_current_user
from app.schemas import UserPreferenceOut, UserPreferenceUpdate

router = APIRouter(prefix="/api/preferences", tags=["preferences"])


def _get_or_create_prefs(db: Session, user_id: int) -> UserPreference:
    prefs = db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
    if prefs is None:
        prefs = UserPreference(user_id=user_id)
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return prefs


@router.get("", response_model=UserPreferenceOut)
def get_preferences(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceOut:
    prefs = _get_or_create_prefs(db, user.id)
    return UserPreferenceOut(
        theme=prefs.theme,  # type: ignore[arg-type]
        default_timeframe_days=prefs.default_timeframe_days,
        compact_mode=prefs.compact_mode,
    )


@router.patch("", response_model=UserPreferenceOut)
def update_preferences(
    payload: UserPreferenceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceOut:
    prefs = _get_or_create_prefs(db, user.id)
    if payload.theme is not None:
        prefs.theme = payload.theme
    if payload.default_timeframe_days is not None:
        prefs.default_timeframe_days = payload.default_timeframe_days
    if payload.compact_mode is not None:
        prefs.compact_mode = payload.compact_mode
    db.commit()
    db.refresh(prefs)
    return UserPreferenceOut(
        theme=prefs.theme,  # type: ignore[arg-type]
        default_timeframe_days=prefs.default_timeframe_days,
        compact_mode=prefs.compact_mode,
    )
