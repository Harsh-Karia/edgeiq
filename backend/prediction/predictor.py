"""Single deterministic Mistral call for probability estimation."""

import json
import logging

from mistralai import Mistral

from agent.prompts import PREDICTION_SYSTEM_PROMPT, PREDICTION_USER_TEMPLATE
from config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

DEFAULT_PREDICTION = {
    "probability": 50,
    "confidence": "low",
    "key_drivers": ["insufficient data"],
    "reasoning": "Unable to parse model output; defaulting to 50%.",
}


def _parse_prediction(text: str) -> dict:
    """Robustly parse prediction JSON."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start:end])
            except json.JSONDecodeError:
                pass
    return dict(DEFAULT_PREDICTION)


async def get_prediction(context: str) -> dict:
    """Call Mistral to get a calibrated probability estimate.

    Returns dict with: probability, confidence, key_drivers, reasoning
    """
    client = Mistral(api_key=settings.mistral_api_key)

    try:
        response = client.chat.complete(
            model="mistral-large-latest",
            messages=[
                {"role": "system", "content": PREDICTION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": PREDICTION_USER_TEMPLATE.format(assembled_context=context),
                },
            ],
            temperature=0.2,
            max_tokens=500,
        )
        text = response.choices[0].message.content or ""
        prediction = _parse_prediction(text)

        # Clamp probability to [5, 95]
        prob = prediction.get("probability", 50)
        if isinstance(prob, (int, float)):
            prediction["probability"] = max(5, min(95, int(prob)))
        else:
            prediction["probability"] = 50

        return prediction

    except Exception:
        logger.exception("Prediction call failed")
        return dict(DEFAULT_PREDICTION)
