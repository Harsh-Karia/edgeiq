"""User settings routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import User, get_db

settings = get_settings()
router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsUpdate(BaseModel):
    sports_preferences: list[str] | None = None
    default_stake_cents: int | None = None
    min_edge_threshold: float | None = None
    autopilot_enabled: bool | None = None
    autopilot_min_confidence: str | None = None


@router.get("")
async def get_settings(user_id: str | None = None, db: AsyncSession = Depends(get_db)):
    """Fetch user preferences."""
    if user_id:
        result = await db.execute(select(User).where(User.id == UUID(user_id)))
    else:
        result = await db.execute(select(User).limit(1))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")

    return {
        "id": str(user.id),
        "email": user.email,
        "sports_preferences": user.sports_preferences or [],
        "default_stake_cents": user.default_stake_cents,
        "min_edge_threshold": user.min_edge_threshold,
        "autopilot_enabled": user.autopilot_enabled,
        "autopilot_min_confidence": user.autopilot_min_confidence,
        "kalshi_connected": bool(settings.kalshi_key_id),
    }


@router.put("")
async def update_settings(
    body: SettingsUpdate,
    user_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Update user preferences."""
    if user_id:
        result = await db.execute(select(User).where(User.id == UUID(user_id)))
    else:
        result = await db.execute(select(User).limit(1))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")

    if body.sports_preferences is not None:
        user.sports_preferences = body.sports_preferences
    if body.default_stake_cents is not None:
        user.default_stake_cents = body.default_stake_cents
    if body.min_edge_threshold is not None:
        user.min_edge_threshold = body.min_edge_threshold
    if body.autopilot_enabled is not None:
        user.autopilot_enabled = body.autopilot_enabled
    if body.autopilot_min_confidence is not None:
        user.autopilot_min_confidence = body.autopilot_min_confidence

    await db.commit()
    return {"status": "updated"}
