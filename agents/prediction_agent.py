"""Agent 3: Prediction Agent — runs Kronos model to predict next 5-min direction."""

from models.schemas import AgentContext
from models.kronos_wrapper import KronosWrapper
from core.logger import logger


class PredictionAgent:
    """Uses Kronos time-series model (or fallback) to predict price direction."""

    name = "prediction_agent"

    def __init__(self, kronos: KronosWrapper | None = None) -> None:
        self._kronos = kronos or KronosWrapper()
        self._log = logger.bind(agent=self.name)

    def run(self, ctx: AgentContext) -> AgentContext:
        """Run prediction on the bars in context."""
        self._log.info(
            "agent.start", asset=ctx.asset, n_bars=len(ctx.bars)
        )
        if not ctx.bars:
            msg = "No bars available for prediction"
            self._log.warning("agent.skip", reason=msg)
            ctx.errors.append(msg)
            return ctx
        try:
            prediction = self._kronos.predict(ctx.asset, ctx.bars)
            ctx.kronos_prediction = prediction
            self._log.info(
                "agent.done",
                direction=prediction.direction,
                confidence=prediction.confidence,
            )
        except Exception as e:
            msg = f"Kronos prediction failed: {e}"
            self._log.error("agent.error", error=str(e))
            ctx.errors.append(msg)
        return ctx
