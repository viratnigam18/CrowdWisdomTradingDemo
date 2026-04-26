"""
Tool definitions for the Hermes LLM agent loop.
Each tool wraps an agent and mutates the shared context in-place.
"""

from agents.market_search_agent import MarketSearchAgent
from agents.data_fetch_agent import DataFetchAgent
from agents.prediction_agent import PredictionAgent
from agents.risk_agent import RiskAgent
from models.schemas import AgentContext
import json


# Tool function definitions
def _search_market_predictions(ctx_store: dict, asset: str) -> str:
    """Search Polymarket and Kalshi for 5-min crypto direction predictions."""
    ctx: AgentContext = ctx_store["ctx"]
    ctx.asset = asset.upper()
    ctx = MarketSearchAgent().run(ctx)
    ctx_store["ctx"] = ctx
    return json.dumps(
        [p.model_dump(mode="json") for p in ctx.market_predictions],
        default=str,
    )


def _fetch_ohlcv_data(ctx_store: dict, asset: str, limit: int = 1000) -> str:
    """Fetch OHLCV bars via Apify."""
    ctx: AgentContext = ctx_store["ctx"]
    ctx.asset = asset.upper()
    ctx = DataFetchAgent().run(ctx, limit=limit)
    ctx_store["ctx"] = ctx
    return json.dumps({"bars_fetched": len(ctx.bars)})


def _predict_direction(ctx_store: dict, asset: str) -> str:
    """Run Kronos model to predict UP or DOWN."""
    ctx: AgentContext = ctx_store["ctx"]
    ctx = PredictionAgent().run(ctx)
    ctx_store["ctx"] = ctx
    if ctx.kronos_prediction:
        return json.dumps(
            ctx.kronos_prediction.model_dump(mode="json"), default=str
        )
    return json.dumps({"error": "Prediction failed", "errors": ctx.errors})


def _calculate_kelly_position(ctx_store: dict, asset: str) -> str:
    """Apply Kelly Criterion for position sizing."""
    ctx: AgentContext = ctx_store["ctx"]
    ctx = RiskAgent().run(ctx)
    ctx_store["ctx"] = ctx
    if ctx.kelly_result:
        return json.dumps(ctx.kelly_result.model_dump(mode="json"))
    return json.dumps(
        {"error": "Kelly calculation failed", "errors": ctx.errors}
    )


# OpenAI function-calling schema for the tools
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_market_predictions",
            "description": "Search Polymarket and Kalshi for the next 5-minute up/down prediction for BTC or ETH.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset": {
                        "type": "string",
                        "description": "Asset symbol: BTC or ETH",
                    }
                },
                "required": ["asset"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_ohlcv_data",
            "description": "Use Apify to fetch the last N OHLCV bars for the given asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset": {"type": "string"},
                    "limit": {"type": "integer", "default": 1000},
                },
                "required": ["asset"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "predict_direction",
            "description": "Run the Kronos time-series model to predict UP or DOWN for the next 5 minutes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset": {"type": "string"}
                },
                "required": ["asset"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_kelly_position",
            "description": "Apply the Kelly Criterion to determine recommended position size percentage.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset": {"type": "string"}
                },
                "required": ["asset"],
            },
        },
    },
]


def dispatch_tool(
    ctx_store: dict, tool_name: str, arguments: dict
) -> str:
    """Dispatch a tool call by name to the appropriate function."""
    dispatch_map = {
        "search_market_predictions": lambda args: _search_market_predictions(
            ctx_store, **args
        ),
        "fetch_ohlcv_data": lambda args: _fetch_ohlcv_data(
            ctx_store, **args
        ),
        "predict_direction": lambda args: _predict_direction(
            ctx_store, **args
        ),
        "calculate_kelly_position": lambda args: _calculate_kelly_position(
            ctx_store, **args
        ),
    }
    handler = dispatch_map.get(tool_name)
    if handler:
        return handler(arguments)
    return json.dumps({"error": f"Unknown tool: {tool_name}"})
