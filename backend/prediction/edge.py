"""Edge, expected value, and Kelly criterion calculations."""


def calculate_edge(model_prob_pct: float, market_yes_price: float) -> dict:
    """Calculate edge, EV, and Kelly fraction.

    Args:
        model_prob_pct: Model's estimated probability (0-100).
        market_yes_price: Current YES price on Kalshi (0.0 - 1.0).

    Returns dict with: signal, edge, ev_per_dollar, kelly_fraction,
        recommended_stake_fraction, side.
    """
    m = model_prob_pct / 100  # model probability as decimal
    p = market_yes_price      # market YES price

    # Edge on YES side
    edge_yes = m - p
    # EV per dollar on YES
    ev_yes = (m * (1 - p)) - ((1 - m) * p)

    # Edge on NO side
    edge_no = (1 - m) - (1 - p)  # equivalent to p - m
    ev_no = ((1 - m) * p) - (m * (1 - p))

    # Pick the side with positive edge
    if edge_yes > abs(edge_no):
        edge = edge_yes
        ev = ev_yes
        side = "YES"
        odds_against = (1 - p) if p > 0 else 1
        kelly = max(0, edge / odds_against) * 0.25  # quarter kelly
    elif edge_no > 0:
        edge = edge_no
        ev = ev_no
        side = "NO"
        odds_against = p if p < 1 else 1
        kelly = max(0, edge / odds_against) * 0.25
    else:
        edge = edge_yes  # report yes-side edge even if small
        ev = ev_yes
        side = "YES"
        kelly = 0.0

    # Determine signal
    if edge_yes > 0.07:
        signal = "BUY YES"
    elif edge_no > 0.07:
        signal = "BUY NO"
    else:
        signal = "NO EDGE"

    return {
        "signal": signal,
        "side": side,
        "edge": round(edge, 4),
        "ev_per_dollar": round(ev, 4),
        "kelly_fraction": round(kelly, 4),
        "recommended_stake_fraction": round(kelly, 4),
    }
