"""Position routes — view, open, and close positions."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Market, MarketAnalysis, Position, User, get_db
from kalshi.client import kalshi_client
from kalshi.trader import sell_position_on_kalshi

router = APIRouter(prefix="/positions", tags=["positions"])


class OpenPositionRequest(BaseModel):
    market_id: str
    analysis_id: str | None = None
    side: str  # YES or NO
    stake_cents: int = 2500


@router.get("")
async def list_positions(
    status: str | None = None,
    user_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List positions. Filter by status (open, closed, resolved)."""
    query = select(Position).order_by(Position.opened_at.desc())

    if status:
        query = query.where(Position.status == status)
    if user_id:
        query = query.where(Position.user_id == UUID(user_id))

    result = await db.execute(query)
    positions = result.scalars().all()

    return [
        {
            "id": str(p.id),
            "user_id": str(p.user_id),
            "market_id": p.market_id,
            "side": p.side,
            "entry_price": p.entry_price,
            "stake_cents": p.stake_cents,
            "num_contracts": p.num_contracts,
            "current_price": p.current_price,
            "unrealized_pnl_cents": p.unrealized_pnl_cents,
            "status": p.status,
            "close_price": p.close_price,
            "realized_pnl_cents": p.realized_pnl_cents,
            "opened_at": str(p.opened_at) if p.opened_at else None,
            "closed_at": str(p.closed_at) if p.closed_at else None,
        }
        for p in positions
    ]


@router.post("")
async def open_position(body: OpenPositionRequest, db: AsyncSession = Depends(get_db)):
    """Manually open a position (confirm trade from frontend)."""
    # Get user (hackathon shortcut: use first user, auto-create if none)
    user_result = await db.execute(select(User).limit(1))
    user = user_result.scalar_one_or_none()
    if not user:
        user = User(
            id=uuid4(),
            email="demo@edgeiq.io",
            password_hash="demo",
            sports_preferences=["NBA", "NFL", "NHL", "MLB", "NCAAB"],
        )
        db.add(user)
        await db.flush()

    # Get market data
    market_result = await db.execute(select(Market).where(Market.id == body.market_id))
    market = market_result.scalar_one_or_none()
    if not market:
        raise HTTPException(404, "Market not found")

    side = body.side.upper()
    entry_price = market.yes_price if side == "YES" else market.no_price
    price_cents = max(1, int(entry_price * 100))
    num_contracts = max(1, body.stake_cents // price_cents)

    # Resolve analysis_id: use provided, or look up latest for this market
    analysis_id = None
    if body.analysis_id:
        try:
            analysis_id = UUID(body.analysis_id)
        except (ValueError, AttributeError):
            pass
    if not analysis_id:
        a_result = await db.execute(
            select(MarketAnalysis)
            .where(MarketAnalysis.market_id == body.market_id)
            .order_by(MarketAnalysis.created_at.desc())
            .limit(1)
        )
        a = a_result.scalar_one_or_none()
        if a:
            analysis_id = a.id

    # Place order on Kalshi (uses RSA-signed auth from client singleton)
    kalshi_order_id = None
    try:
        order = await kalshi_client.place_order(
            ticker=body.market_id,
            side=side.lower(),
            count=num_contracts,
            price_cents=price_cents,
        )
        kalshi_order_id = order.get("order_id") or order.get("id")
    except Exception:
        pass  # Record position locally even if Kalshi order fails (demo mode)

    # Record position
    position = Position(
        id=uuid4(),
        user_id=user.id,
        market_id=body.market_id,
        analysis_id=analysis_id,
        side=side,
        entry_price=entry_price,
        stake_cents=body.stake_cents,
        num_contracts=num_contracts,
        current_price=entry_price,
        unrealized_pnl_cents=0,
        status="open",
        kalshi_order_id=kalshi_order_id,
    )
    db.add(position)
    await db.commit()

    return {
        "id": str(position.id),
        "market_id": body.market_id,
        "side": side,
        "entry_price": entry_price,
        "num_contracts": num_contracts,
        "stake_cents": body.stake_cents,
        "kalshi_order_id": kalshi_order_id,
    }


@router.post("/{position_id}/sell")
async def sell_position_route(position_id: str, db: AsyncSession = Depends(get_db)):
    """Manually close/sell a position."""
    result = await db.execute(
        select(Position).where(Position.id == UUID(position_id))
    )
    pos = result.scalar_one_or_none()
    if not pos:
        raise HTTPException(404, "Position not found")
    if pos.status != "open":
        raise HTTPException(400, "Position is not open")

    # Get current market price
    try:
        raw_market = await kalshi_client.get_market(pos.market_id)
        yes_price = raw_market.get("yes_ask", 0)
        if isinstance(yes_price, int) and yes_price > 1:
            yes_price = yes_price / 100
    except Exception:
        yes_price = pos.current_price or pos.entry_price

    # Sell on Kalshi
    try:
        market_dict = {"yes_price": yes_price, "no_price": 1 - yes_price}
        await sell_position_on_kalshi(
            position={
                "market_id": pos.market_id,
                "side": pos.side,
                "num_contracts": pos.num_contracts,
            },
            market=market_dict,
        )
    except Exception:
        pass  # still close locally even if Kalshi fails

    # Update position
    close_price = yes_price if pos.side == "YES" else (1 - yes_price)
    if pos.side == "YES":
        realized_pnl = int((close_price - pos.entry_price) * pos.num_contracts * 100)
    else:
        realized_pnl = int((pos.entry_price - (1 - close_price)) * pos.num_contracts * 100)

    pos.status = "closed"
    pos.close_price = close_price
    pos.realized_pnl_cents = realized_pnl
    pos.closed_at = datetime.now(timezone.utc)
    await db.commit()

    return {
        "id": str(pos.id),
        "status": "closed",
        "close_price": close_price,
        "realized_pnl_cents": realized_pnl,
    }
