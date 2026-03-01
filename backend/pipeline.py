"""Full pipeline orchestration — ties research, prediction, and edge together."""

import logging
from uuid import uuid4

from sqlalchemy import select

from agent.context_assembler import assemble_prediction_context
from agent.research_agent import run_research_agent
from database import MarketAnalysis, async_session
from prediction.edge import calculate_edge
from prediction.predictor import get_prediction

logger = logging.getLogger(__name__)


async def run_full_pipeline(market: dict) -> dict:
    """Run the complete analysis pipeline for a single market.

    Steps:
        1. Research agent gathers data
        2. Context assembler builds prompt
        3. Predictor estimates probability
        4. Edge calculator determines signal

    Returns a combined dict with all results.
    """
    market_id = market.get("id", "unknown")
    logger.info("Running pipeline for market: %s", market_id)

    # 1. Research
    brief = await run_research_agent(market)
    logger.info("Research complete for %s — confidence: %s", market_id, brief.get("data_confidence"))

    # 2. Assemble context
    context = assemble_prediction_context(market, brief)

    # 3. Predict
    prediction = await get_prediction(context)
    logger.info(
        "Prediction for %s: %d%% (%s confidence)",
        market_id,
        prediction.get("probability", 50),
        prediction.get("confidence", "low"),
    )

    # 4. Calculate edge
    yes_price = market.get("yes_price", 0.5)
    edge_data = calculate_edge(prediction["probability"], yes_price)
    logger.info("Edge for %s: %s (%.1f%%)", market_id, edge_data["signal"], edge_data["edge"] * 100)

    # 5. Persist analysis
    analysis_id = uuid4()
    analysis_row = MarketAnalysis(
        id=analysis_id,
        market_id=market_id,
        model_probability=prediction["probability"],
        confidence=prediction.get("confidence", "low"),
        edge=edge_data["edge"],
        ev=edge_data["ev_per_dollar"],
        kelly_fraction=edge_data["kelly_fraction"],
        signal=edge_data["signal"],
        key_factors=prediction.get("key_drivers", []),
        reasoning=prediction.get("reasoning", ""),
        research_brief=brief,
        agent_tool_calls=brief.get("tool_calls", []),
    )

    try:
        async with async_session() as session:
            session.add(analysis_row)
            await session.commit()
    except Exception:
        logger.exception("Failed to persist analysis for %s", market_id)

    return {
        "analysis_id": str(analysis_id),
        "market_id": market_id,
        "question": market.get("question", ""),
        "sport": market.get("sport"),
        "teams": market.get("teams", []),
        "yes_price": yes_price,
        "no_price": market.get("no_price", 1 - yes_price),
        "closes_at": market.get("closes_at"),
        "probability": prediction["probability"],
        "confidence": prediction.get("confidence", "low"),
        "key_drivers": prediction.get("key_drivers", []),
        "reasoning": prediction.get("reasoning", ""),
        "signal": edge_data["signal"],
        "side": edge_data["side"],
        "edge": edge_data["edge"],
        "ev_per_dollar": edge_data["ev_per_dollar"],
        "kelly_fraction": edge_data["kelly_fraction"],
        "research_brief": brief,
    }
