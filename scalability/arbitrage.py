"""
Arbitrage Detection — compares 15-min prediction vs 3 consecutive 5-min predictions.
When they disagree, an internal arbitrage opportunity exists.
"""

from models.schemas import KronosPrediction
from core.logger import logger
from typing import Literal

_log = logger.bind(module="arbitrage")


def detect_arbitrage(
    fifteen_min_pred: KronosPrediction,
    five_min_preds: list[KronosPrediction],
) -> dict:
    """
    Compare 15-min prediction vs 3 consecutive 5-min predictions.
    If they disagree, flag an arbitrage opportunity.

    Args:
        fifteen_min_pred: Single prediction from a 15-minute bar analysis
        five_min_preds: Must be exactly 3 predictions from consecutive 5-min bars

    Returns:
        Dict with opportunity flag, directions, vote counts, and recommendation
    """
    if len(five_min_preds) != 3:
        _log.warning(
            "arbitrage.skip",
            reason="Need exactly 3 five-min predictions",
            got=len(five_min_preds),
        )
        return {
            "opportunity": False,
            "reason": "insufficient_5min_preds",
        }

    five_min_votes: dict[str, int] = {"UP": 0, "DOWN": 0}
    for p in five_min_preds:
        five_min_votes[p.direction] += 1

    dominant_5min: Literal["UP", "DOWN"] = (
        "UP" if five_min_votes["UP"] > five_min_votes["DOWN"] else "DOWN"
    )
    disagree = dominant_5min != fifteen_min_pred.direction

    result = {
        "opportunity": disagree,
        "fifteen_min_direction": fifteen_min_pred.direction,
        "dominant_5min_direction": dominant_5min,
        "five_min_vote_counts": five_min_votes,
        "fifteen_min_confidence": fifteen_min_pred.confidence,
        "recommendation": (
            f"Fade the 15-min position: {fifteen_min_pred.direction} signal "
            f"conflicts with 3x5-min consensus: {dominant_5min}"
        )
        if disagree
        else "No arbitrage — signals aligned",
    }
    _log.info("arbitrage.result", **result)
    return result
