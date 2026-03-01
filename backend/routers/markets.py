"""Market routes — list analyzed markets and get detail."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Market, MarketAnalysis, get_db

router = APIRouter(prefix="/markets", tags=["markets"])


@router.get("")
async def list_markets(
    sport: str | None = None,
    signal: str | None = None,
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List analyzed markets with their latest analysis.

    Optional filters: sport (NBA, NFL, ...), signal (BUY YES, BUY NO, NO EDGE).
    """
    query = (
        select(Market, MarketAnalysis)
        .outerjoin(MarketAnalysis, MarketAnalysis.market_id == Market.id)
        .where(Market.status == "open")
        .order_by(MarketAnalysis.created_at.desc().nullslast(), Market.volume.desc())
        .limit(limit)
    )

    if sport:
        query = query.where(Market.sport == sport.upper())
    if signal:
        query = query.where(MarketAnalysis.signal == signal.upper())

    result = await db.execute(query)
    rows = result.all()

    return [
        {
            "market_id": m.id,
            "question": m.question,
            "sport": m.sport,
            "teams": m.teams,
            "yes_price": m.yes_price,
            "no_price": m.no_price,
            "volume": m.volume,
            "closes_at": str(m.closes_at) if m.closes_at else None,
            "model_probability": a.model_probability if a else None,
            "confidence": a.confidence if a else None,
            "edge": a.edge if a else None,
            "ev": a.ev if a else None,
            "signal": a.signal if a else None,
            "key_factors": a.key_factors if a else None,
            "reasoning": a.reasoning if a else None,
            "analyzed_at": str(a.created_at) if a else None,
        }
        for m, a in rows
    ]


@router.get("/{market_id}")
async def get_market_detail(market_id: str, db: AsyncSession = Depends(get_db)):
    """Full detail for a single market: analysis, agent trace, research brief."""
    # Get market
    market_result = await db.execute(select(Market).where(Market.id == market_id))
    market = market_result.scalar_one_or_none()
    if not market:
        raise HTTPException(404, "Market not found")

    # Get latest analysis
    analysis_result = await db.execute(
        select(MarketAnalysis)
        .where(MarketAnalysis.market_id == market_id)
        .order_by(MarketAnalysis.created_at.desc())
        .limit(1)
    )
    analysis = analysis_result.scalar_one_or_none()

    return {
        "market": {
            "id": market.id,
            "question": market.question,
            "sport": market.sport,
            "teams": market.teams,
            "yes_price": market.yes_price,
            "no_price": market.no_price,
            "volume": market.volume,
            "closes_at": str(market.closes_at) if market.closes_at else None,
            "status": market.status,
        },
        "analysis": {
            "id": str(analysis.id),
            "model_probability": analysis.model_probability,
            "confidence": analysis.confidence,
            "edge": analysis.edge,
            "ev": analysis.ev,
            "kelly_fraction": analysis.kelly_fraction,
            "signal": analysis.signal,
            "key_factors": analysis.key_factors,
            "reasoning": analysis.reasoning,
            "research_brief": analysis.research_brief,
            "agent_tool_calls": analysis.agent_tool_calls,
            "analyzed_at": str(analysis.created_at),
        }
        if analysis
        else None,
    }
