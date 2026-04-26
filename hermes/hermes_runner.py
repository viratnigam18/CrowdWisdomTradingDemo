"""
Hermes Agent Runner — LLM-powered agent loop using OpenRouter (OpenAI-compatible API).

Since the hermes-agent package is a CLI tool (not a Python library), we implement
our own tool-calling agent loop using the OpenAI SDK pointed at OpenRouter.
This gives us the same agentic behavior: the LLM decides which tools to call,
processes results, and produces a final summary.
"""

import json
from openai import OpenAI
from hermes.tools import TOOL_SCHEMAS, dispatch_tool
from models.schemas import AgentContext
from core.logger import logger
from config.settings import settings

_log = logger.bind(module="hermes_runner")

SYSTEM_PROMPT = """
You are CWT PredictorAgent — an autonomous crypto trading assistant.
Your job is to analyze crypto assets and produce trading signals.

For each asset you MUST:
1. Call search_market_predictions to get Polymarket + Kalshi signals.
2. Call fetch_ohlcv_data to get 1000 recent 5-minute candles.
3. Call predict_direction to run the Kronos model.
4. Call calculate_kelly_position to size the position.
5. Summarize: asset, direction, confidence, recommended position %, key risks.

Always call the tools in this exact order. Do not skip steps.
If a tool fails, note the error, proceed to the next step, and flag it in your summary.
"""


def _create_client() -> OpenAI:
    """Create an OpenAI client configured for OpenRouter."""
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.openrouter_api_key,
    )


def run_hermes_loop(
    asset: str, max_iterations: int = 3
) -> AgentContext:
    """
    Run the LLM-powered agent loop.

    The LLM receives the system prompt and tool definitions, then autonomously
    decides which tools to call. We execute the tools and feed results back
    until the LLM produces a final text response.
    """
    ctx_store = {"ctx": AgentContext(asset=asset.upper())}
    _log.info(
        "hermes.loop.start", asset=asset, max_iterations=max_iterations
    )

    client = _create_client()

    for i in range(max_iterations):
        ctx_store["ctx"].iteration = i
        _log.info("hermes.iteration", n=i, asset=asset)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Run a complete prediction cycle for {asset}. Iteration {i + 1}.",
            },
        ]

        # Agent loop: keep calling until LLM gives a final text response
        max_tool_rounds = 10
        for round_num in range(max_tool_rounds):
            try:
                response = client.chat.completions.create(
                    model=settings.openrouter_model,
                    messages=messages,
                    tools=TOOL_SCHEMAS,
                    tool_choice="auto",
                    max_tokens=2048,
                )
            except Exception as e:
                _log.error(
                    "hermes.llm.error", round=round_num, error=str(e)
                )
                ctx_store["ctx"].errors.append(f"LLM call failed: {e}")
                break

            choice = response.choices[0]
            msg = choice.message

            # If no tool calls, the LLM has given its final answer
            if not msg.tool_calls:
                # Sanitize content for Windows console (cp1252 can't handle emojis)
                safe_content = ""
                if msg.content:
                    safe_content = msg.content[:200].encode("ascii", errors="replace").decode("ascii")
                _log.info(
                    "hermes.iteration.final_response",
                    n=i,
                    content=safe_content,
                )
                break

            # Process tool calls
            messages.append(msg.model_dump())
            for tool_call in msg.tool_calls:
                fn_name = tool_call.function.name
                try:
                    fn_args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    fn_args = {}

                _log.info(
                    "hermes.tool_call",
                    tool=fn_name,
                    args=fn_args,
                    round=round_num,
                )
                result = dispatch_tool(ctx_store, fn_name, fn_args)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )
                _log.info(
                    "hermes.tool_result",
                    tool=fn_name,
                    result_length=len(result),
                )

        _log.info(
            "hermes.iteration.complete",
            n=i,
            direction=(
                ctx_store["ctx"].kronos_prediction.direction
                if ctx_store["ctx"].kronos_prediction
                else None
            ),
            kelly_pct=(
                ctx_store["ctx"].kelly_result.recommended_position_pct
                if ctx_store["ctx"].kelly_result
                else None
            ),
        )

        # Convergence check: if confidence is high enough, stop iterating
        pred = ctx_store["ctx"].kronos_prediction
        if pred and pred.confidence > 0.6:
            _log.info(
                "hermes.loop.converged", confidence=pred.confidence
            )
            ctx_store["ctx"].loop_active = False
            break

    _log.info(
        "hermes.loop.end",
        asset=asset,
        iterations_run=ctx_store["ctx"].iteration + 1,
    )
    return ctx_store["ctx"]
