"""Parse raw Kalshi market data into structured objects and triage."""

import re
from datetime import datetime, timedelta, timezone
from dateutil.parser import isoparse

# Sport keywords used to classify markets
SPORT_KEYWORDS: dict[str, list[str]] = {
    "NBA": ["nba", "basketball", "lakers", "celtics", "warriors", "bucks", "nuggets",
            "76ers", "suns", "heat", "knicks", "nets", "clippers", "mavericks",
            "cavaliers", "thunder", "grizzlies", "kings", "timberwolves", "pelicans",
            "hawks", "bulls", "raptors", "magic", "pacers", "pistons", "hornets",
            "wizards", "spurs", "rockets", "jazz", "blazers"],
    "NFL": ["nfl", "football", "chiefs", "49ers", "eagles", "bills", "cowboys",
            "ravens", "lions", "dolphins", "packers", "jets", "bengals", "texans",
            "steelers", "broncos", "chargers", "bears", "vikings", "seahawks",
            "rams", "commanders", "saints", "falcons", "cardinals", "browns",
            "colts", "jaguars", "titans", "giants", "patriots", "raiders", "buccaneers",
            "panthers"],
    "MLB": ["mlb", "baseball", "yankees", "dodgers", "astros", "braves", "phillies",
            "padres", "mets", "mariners", "orioles", "twins", "guardians", "rangers",
            "rays", "blue jays", "red sox", "cubs", "brewers", "cardinals",
            "diamondbacks", "marlins", "rockies", "pirates", "reds", "giants",
            "athletics", "royals", "tigers", "white sox", "nationals", "angels"],
    "NHL": ["nhl", "hockey", "bruins", "panthers", "rangers", "oilers", "stars",
            "avalanche", "hurricanes", "canucks", "jets", "golden knights",
            "maple leafs", "lightning", "islanders", "kings", "wild", "flames",
            "penguins", "senators", "devils", "capitals", "kraken", "blues",
            "predators", "flyers", "red wings", "sabres", "coyotes", "ducks",
            "blackhawks", "blue jackets", "sharks"],
    "NCAAB": ["ncaa", "college basketball", "march madness", "duke", "kansas",
              "kentucky", "unc", "north carolina", "gonzaga", "baylor", "villanova",
              "purdue", "uconn", "houston", "arizona", "creighton", "tennessee",
              "alabama", "marquette", "iowa state"],
}

# NBA / NFL / etc team name patterns (simplified)
TEAM_PATTERN = re.compile(
    r"\b("
    + "|".join(
        sorted(
            {name for names in SPORT_KEYWORDS.values() for name in names if len(name) > 3},
            key=len,
            reverse=True,
        )
    )
    + r")\b",
    re.IGNORECASE,
)


def classify_sport(text: str) -> str | None:
    """Return the sport category based on keywords found in text."""
    lower = text.lower()
    for sport, keywords in SPORT_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                return sport
    return None


def extract_teams(text: str) -> list[str]:
    """Extract team names from market text."""
    matches = TEAM_PATTERN.findall(text)
    # Deduplicate while preserving order
    seen: set[str] = set()
    teams: list[str] = []
    for m in matches:
        key = m.lower()
        if key not in seen:
            seen.add(key)
            teams.append(m.title())
    return teams[:2]  # at most two teams


def _classify_from_ticker(ticker: str) -> str | None:
    """Classify sport from the market ticker prefix."""
    t = ticker.upper()
    if "NBA" in t:
        return "NBA"
    if "NFL" in t:
        return "NFL"
    if "MLB" in t:
        return "MLB"
    if "NHL" in t:
        return "NHL"
    if "NCAAB" in t or "NCAA" in t:
        return "NCAAB"
    return None


def parse_market(raw: dict) -> dict:
    """Transform a raw Kalshi market dict into our standardized form."""
    title = raw.get("title") or raw.get("subtitle") or raw.get("ticker", "")
    yes_price = raw.get("yes_ask", 0) or raw.get("last_price", 0)
    if isinstance(yes_price, int) and yes_price > 1:
        yes_price = yes_price / 100  # cents → dollars

    no_price = 1 - yes_price if yes_price else 0

    # Parse closes_at to a real datetime
    raw_close = raw.get("close_time") or raw.get("expiration_time")
    closes_at = None
    if raw_close:
        try:
            closes_at = isoparse(raw_close)
        except (ValueError, TypeError):
            pass

    resolution = raw.get("result") or None  # ensure empty string becomes None

    # Sport: prefer the _sport tag from client, then try ticker, then try title
    sport = raw.get("_sport") or _classify_from_ticker(raw.get("ticker", "")) or classify_sport(title)

    return {
        "id": raw.get("ticker", raw.get("id", "")),
        "question": title,
        "sport": sport,
        "teams": extract_teams(title),
        "yes_price": round(yes_price, 2),
        "no_price": round(no_price, 2),
        "volume": raw.get("volume", 0) or 0,
        "closes_at": closes_at,
        "status": "resolved" if resolution else "open",
        "resolution": resolution,
    }


def triage_markets(
    markets: list[dict],
    user_sports: list[str] | None = None,
    analyzed_ids: set[str] | None = None,
    min_volume: int = 500,
    max_hours_until_close: int = 72,
) -> list[dict]:
    """Filter markets to only actionable ones."""
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(hours=max_hours_until_close)
    result: list[dict] = []

    for raw in markets:
        m = parse_market(raw)

        # Must be a sport we recognize
        if not m["sport"]:
            continue

        # Must match user prefs if provided
        if user_sports and m["sport"] not in user_sports:
            continue

        # Liquidity filter
        if m["volume"] < min_volume:
            continue

        # Time filter (closes_at is already a datetime or None)
        close_dt = m["closes_at"]
        if close_dt:
            try:
                if close_dt > cutoff or close_dt < now:
                    continue
            except TypeError:
                continue

        # Skip recently analyzed
        if analyzed_ids and m["id"] in analyzed_ids:
            continue

        result.append(m)

    return result
