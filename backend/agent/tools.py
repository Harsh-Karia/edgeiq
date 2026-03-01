"""Tool implementations for the research agent.

Each tool is a plain async function. The TOOL_DEFINITIONS list contains the
Mistral-compatible JSON-schema tool descriptions for function calling.
"""

import json
import logging
from datetime import datetime, timezone

import httpx

from config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

_http = httpx.AsyncClient(timeout=20)

# ── ESPN sport path mapping ─────────────────────────────────────────

ESPN_SPORT_MAP: dict[str, str] = {
    "NBA": "basketball/nba",
    "NFL": "football/nfl",
    "MLB": "baseball/mlb",
    "NHL": "hockey/nhl",
    "NCAAB": "basketball/mens-college-basketball",
}


def _espn_base(sport: str) -> str:
    path = ESPN_SPORT_MAP.get(sport.upper(), "basketball/nba")
    return f"{settings.espn_api_base}/{path}"


# ── Tool 1: get_team_stats ──────────────────────────────────────────

async def get_team_stats(team: str, sport: str, **_) -> dict:
    """Fetch team record, standings, and recent stats from ESPN."""
    base = _espn_base(sport)
    try:
        # Scoreboard gives current season overview
        resp = await _http.get(f"{base}/scoreboard")
        resp.raise_for_status()
        scoreboard = resp.json()

        # Try teams endpoint for record
        resp2 = await _http.get(f"{base}/teams")
        resp2.raise_for_status()
        teams_data = resp2.json()

        # Search for our team
        team_lower = team.lower()
        for t in teams_data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", []):
            t_info = t.get("team", {})
            name = t_info.get("displayName", "").lower()
            short = t_info.get("shortDisplayName", "").lower()
            abbr = t_info.get("abbreviation", "").lower()
            if team_lower in name or team_lower in short or team_lower == abbr:
                record = t_info.get("record", "N/A")
                return {
                    "team": t_info.get("displayName"),
                    "record": record,
                    "sport": sport,
                    "id": t_info.get("id"),
                }

        return {"team": team, "record": "not found", "sport": sport}
    except Exception as e:
        logger.warning("ESPN get_team_stats failed: %s", e)
        return {"team": team, "error": str(e)}


# ── Tool 2: get_injury_report ───────────────────────────────────────

async def get_injury_report(team: str, sport: str, **_) -> list[dict]:
    """Fetch injury report for a team from ESPN."""
    base = _espn_base(sport)
    try:
        # First get team ID
        resp = await _http.get(f"{base}/teams")
        resp.raise_for_status()
        teams_data = resp.json()

        team_id = None
        team_lower = team.lower()
        for t in teams_data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", []):
            t_info = t.get("team", {})
            name = t_info.get("displayName", "").lower()
            short = t_info.get("shortDisplayName", "").lower()
            if team_lower in name or team_lower in short:
                team_id = t_info.get("id")
                break

        if not team_id:
            return [{"error": f"Team '{team}' not found"}]

        # Fetch injuries
        resp2 = await _http.get(f"{base}/teams/{team_id}/injuries")
        resp2.raise_for_status()
        injuries_data = resp2.json()

        injuries = []
        for item in injuries_data.get("injuries", []):
            for entry in item.get("injuries", []):
                athlete = entry.get("athlete", {})
                injuries.append({
                    "player": athlete.get("displayName", "Unknown"),
                    "status": entry.get("status", "Unknown"),
                    "description": entry.get("longComment") or entry.get("shortComment", ""),
                })
        return injuries if injuries else [{"message": "No injuries reported"}]
    except Exception as e:
        logger.warning("ESPN get_injury_report failed: %s", e)
        return [{"error": str(e)}]


# ── Tool 3: get_head_to_head ────────────────────────────────────────

async def get_head_to_head(team_a: str, team_b: str, sport: str, num_games: int = 5, **_) -> list[dict]:
    """Fetch recent head-to-head matchup results."""
    base = _espn_base(sport)
    try:
        # Use scoreboard + recent games to find H2H
        resp = await _http.get(f"{base}/scoreboard")
        resp.raise_for_status()
        data = resp.json()

        matchups = []
        a_lower, b_lower = team_a.lower(), team_b.lower()

        for event in data.get("events", []):
            competitors = event.get("competitions", [{}])[0].get("competitors", [])
            names = [c.get("team", {}).get("displayName", "").lower() for c in competitors]

            if any(a_lower in n for n in names) and any(b_lower in n for n in names):
                scores = {
                    c.get("team", {}).get("displayName", ""): c.get("score", "0")
                    for c in competitors
                }
                winner = next(
                    (c.get("team", {}).get("displayName") for c in competitors if c.get("winner")),
                    "N/A",
                )
                matchups.append({
                    "date": event.get("date", ""),
                    "scores": scores,
                    "winner": winner,
                })

        if not matchups:
            return [{"message": f"No recent H2H data found for {team_a} vs {team_b}"}]
        return matchups[:num_games]
    except Exception as e:
        logger.warning("ESPN get_head_to_head failed: %s", e)
        return [{"error": str(e)}]


# ── Tool 4: get_schedule ────────────────────────────────────────────

async def get_schedule(team: str, sport: str, **_) -> list[dict]:
    """Fetch recent and upcoming schedule to calculate rest days."""
    base = _espn_base(sport)
    try:
        resp = await _http.get(f"{base}/scoreboard")
        resp.raise_for_status()
        data = resp.json()

        team_lower = team.lower()
        games = []
        for event in data.get("events", []):
            competitors = event.get("competitions", [{}])[0].get("competitors", [])
            names = [c.get("team", {}).get("displayName", "").lower() for c in competitors]
            if any(team_lower in n for n in names):
                opponent = next(
                    (c.get("team", {}).get("displayName") for c in competitors
                     if team_lower not in c.get("team", {}).get("displayName", "").lower()),
                    "Unknown",
                )
                home_away = next(
                    (c.get("homeAway") for c in competitors
                     if team_lower in c.get("team", {}).get("displayName", "").lower()),
                    "unknown",
                )
                games.append({
                    "date": event.get("date", ""),
                    "opponent": opponent,
                    "home_away": home_away,
                    "status": event.get("status", {}).get("type", {}).get("description", ""),
                })

        return games if games else [{"message": f"No schedule data found for {team}"}]
    except Exception as e:
        logger.warning("ESPN get_schedule failed: %s", e)
        return [{"error": str(e)}]


# ── Tool 5: search_news ────────────────────────────────────────────

async def search_news(query: str, days_back: int = 5, **_) -> list[dict]:
    """Search recent sports news using Tavily API."""
    try:
        resp = await _http.post(
            "https://api.tavily.com/search",
            json={
                "api_key": settings.tavily_api_key,
                "query": query,
                "search_depth": "basic",
                "max_results": 5,
                "days": days_back,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        results = []
        for r in data.get("results", []):
            results.append({
                "title": r.get("title", ""),
                "summary": r.get("content", "")[:500],
                "url": r.get("url", ""),
                "published_at": r.get("published_date", ""),
            })
        return results if results else [{"message": "No recent news found"}]
    except Exception as e:
        logger.warning("Tavily search_news failed: %s", e)
        return [{"error": str(e)}]


# ── Tool dispatch map ───────────────────────────────────────────────

TOOL_FUNCTIONS = {
    "get_team_stats": get_team_stats,
    "get_injury_report": get_injury_report,
    "get_head_to_head": get_head_to_head,
    "get_schedule": get_schedule,
    "search_news": search_news,
}


async def execute_tool(name: str, arguments: str | dict) -> dict | list:
    """Execute a tool by name with the given arguments."""
    fn = TOOL_FUNCTIONS.get(name)
    if not fn:
        return {"error": f"Unknown tool: {name}"}

    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError:
            return {"error": f"Invalid JSON arguments: {arguments}"}

    return await fn(**arguments)


# ── Mistral tool definitions ────────────────────────────────────────

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_team_stats",
            "description": "Get team record, standings, and recent stats from ESPN.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {
                        "type": "string",
                        "description": "Team name, e.g. 'Lakers' or 'Warriors'",
                    },
                    "sport": {
                        "type": "string",
                        "description": "Sport category: NBA, NFL, MLB, NHL, or NCAAB",
                    },
                },
                "required": ["team", "sport"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_injury_report",
            "description": "Get the current injury report for a team.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {
                        "type": "string",
                        "description": "Team name, e.g. 'Lakers'",
                    },
                    "sport": {
                        "type": "string",
                        "description": "Sport category: NBA, NFL, MLB, NHL, or NCAAB",
                    },
                },
                "required": ["team", "sport"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_head_to_head",
            "description": "Get recent head-to-head matchup results between two teams.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team_a": {
                        "type": "string",
                        "description": "First team name",
                    },
                    "team_b": {
                        "type": "string",
                        "description": "Second team name",
                    },
                    "sport": {
                        "type": "string",
                        "description": "Sport category",
                    },
                    "num_games": {
                        "type": "integer",
                        "description": "Number of recent games to return (default 5)",
                    },
                },
                "required": ["team_a", "team_b", "sport"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_schedule",
            "description": "Get recent and upcoming schedule for a team to calculate rest days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {
                        "type": "string",
                        "description": "Team name",
                    },
                    "sport": {
                        "type": "string",
                        "description": "Sport category",
                    },
                },
                "required": ["team", "sport"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_news",
            "description": "Search recent sports news for injury updates, trades, lineup changes, or other relevant information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query, e.g. 'Lakers injury update' or 'Warriors lineup news'",
                    },
                    "days_back": {
                        "type": "integer",
                        "description": "Number of days to search back (default 5)",
                    },
                },
                "required": ["query"],
            },
        },
    },
]
