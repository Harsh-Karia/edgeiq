"""Alert routes — view and act on alerts."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Alert, get_db

router = APIRouter(prefix="/alerts", tags=["alerts"])


class AlertActionRequest(BaseModel):
    action: str  # sell, hold, dismiss, review


@router.get("")
async def list_alerts(
    user_id: str | None = None,
    unread_only: bool = True,
    db: AsyncSession = Depends(get_db),
):
    """List alerts, optionally filtered to unread only."""
    query = select(Alert).order_by(Alert.created_at.desc())

    if unread_only:
        query = query.where(Alert.is_read == False)
    if user_id:
        query = query.where(Alert.user_id == UUID(user_id))

    result = await db.execute(query)
    alerts = result.scalars().all()

    return [
        {
            "id": str(a.id),
            "user_id": str(a.user_id),
            "position_id": str(a.position_id) if a.position_id else None,
            "market_id": a.market_id,
            "type": a.type,
            "severity": a.severity,
            "message": a.message,
            "action_options": a.action_options,
            "is_read": a.is_read,
            "is_acted_on": a.is_acted_on,
            "created_at": str(a.created_at),
        }
        for a in alerts
    ]


@router.post("/{alert_id}/act")
async def act_on_alert(
    alert_id: str,
    body: AlertActionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Act on an alert (sell, hold, dismiss)."""
    result = await db.execute(select(Alert).where(Alert.id == UUID(alert_id)))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(404, "Alert not found")

    alert.is_acted_on = True
    alert.is_read = True

    if body.action == "sell" and alert.position_id:
        # Trigger sell via positions router logic
        from routers.positions import sell_position_route
        # In a real app, call the sell function directly
        pass

    await db.commit()
    return {"status": "acted", "action": body.action}


@router.post("/{alert_id}/read")
async def mark_read(alert_id: str, db: AsyncSession = Depends(get_db)):
    """Mark an alert as read."""
    result = await db.execute(select(Alert).where(Alert.id == UUID(alert_id)))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(404, "Alert not found")

    alert.is_read = True
    await db.commit()
    return {"status": "read"}
