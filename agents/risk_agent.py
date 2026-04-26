"""Agent 4: Risk Agent — applies Kelly Criterion for position sizing."""

from models.schemas import AgentContext, KellyResult
from core.logger import logger

MAX_KELLY_CAP = 0.25  # Never bet more than 25% of bankroll


class RiskAgent:
    """Calculates optimal position size using the Kelly Criterion."""

    name = "risk_agent"

    def __init__(self) -> None:
        self._log = logger.bind(agent=self.name)

    @staticmethod
    def kelly_fraction(win_prob: float, odds: float) -> float:
        """
        Kelly formula: f* = (b*p - q) / b
        b = net odds (e.g. 1.0 for even money)
        p = win probability
        q = 1 - p
        """
        q = 1 - win_prob
        if odds <= 0:
            return 0.0
        f = (odds * win_prob - q) / odds
        return max(f, 0.0)  # never negative

    def run(self, ctx: AgentContext) -> AgentContext:
        """Calculate Kelly fraction and recommended position size."""
        self._log.info("agent.start", asset=ctx.asset)

        # Aggregate win probability: average Kronos confidence + market predictions
        probs: list[float] = []

        if ctx.kronos_prediction:
            probs.append(ctx.kronos_prediction.confidence)

        for mp in ctx.market_predictions:
            if mp.direction == (
                ctx.kronos_prediction.direction
                if ctx.kronos_prediction
                else "UP"
            ):
                probs.append(mp.probability)
            else:
                probs.append(1 - mp.probability)

        if not probs:
            self._log.warning(
                "agent.skip", reason="No probabilities to aggregate"
            )
            return ctx

        win_prob = sum(probs) / len(probs)
        odds = 1.0  # assume even money binary market

        raw_kelly = self.kelly_fraction(win_prob=win_prob, odds=odds)
        capped_kelly = min(raw_kelly, MAX_KELLY_CAP)

        ctx.kelly_result = KellyResult(
            asset=ctx.asset,
            kelly_fraction=round(raw_kelly, 4),
            recommended_position_pct=round(capped_kelly * 100, 2),
            edge=round(win_prob - 0.5, 4),
            odds=odds,
        )
        self._log.info(
            "agent.done",
            win_prob=round(win_prob, 4),
            raw_kelly=raw_kelly,
            capped_pct=capped_kelly * 100,
        )
        return ctx
