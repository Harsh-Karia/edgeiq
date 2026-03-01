"""Assembles research brief + market data into a prediction prompt."""

from datetime import datetime, timezone


def _time_until(closes_at) -> str:
    if not closes_at:
        return "Unknown"
    try:
        if isinstance(closes_at, str):
            close_dt = datetime.fromisoformat(closes_at.replace("Z", "+00:00"))
        else:
            close_dt = closes_at
        delta = close_dt - datetime.now(timezone.utc)
        hours = delta.total_seconds() / 3600
        if hours < 1:
            return f"{int(delta.total_seconds() / 60)} minutes"
        if hours < 24:
            return f"{hours:.1f} hours"
        return f"{hours / 24:.1f} days"
    except (ValueError, TypeError):
        return "Unknown"


def assemble_prediction_context(market: dict, brief: dict) -> str:
    """Build the full context string fed to the prediction model."""
    key_factors = brief.get("key_factors", [])
    factors_str = "\n".join(f"- {f}" for f in key_factors) if key_factors else "- None identified"

    injury_flags = brief.get("injury_flags", [])
    injuries_str = ", ".join(injury_flags) if injury_flags else "None"

    return f"""\
Market Question: {market.get('question', 'N/A')}
Current Market Price (YES): {market.get('yes_price', 0) * 100:.0f}%
Sport: {market.get('sport', 'Unknown')}
Time to Close: {_time_until(market.get('closes_at'))}

=== RESEARCH BRIEF ===

Injury Flags: {injuries_str}
Rest/Schedule: {brief.get('rest_advantage', 'No data')}
Recent Form: {brief.get('recent_form', 'No data')}
Head-to-Head: {brief.get('head_to_head', 'No data')}
Key Factors:
{factors_str}
News: {brief.get('news_summary', 'No recent news')}
Data Confidence: {brief.get('data_confidence', 'low')}"""
