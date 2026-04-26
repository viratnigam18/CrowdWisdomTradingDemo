#!/usr/bin/env python3
"""
CWT Prediction Agent CLI Entrypoint.

Usage:
  python scripts/run_agent.py --asset BTC --iterations 2
  python scripts/run_agent.py --asset ETH
  python scripts/run_agent.py --asset BTC --arbitrage
"""
import argparse
import json
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hermes.hermes_runner import run_hermes_loop
from scalability.arbitrage import detect_arbitrage
from core.logger import logger

_log = logger.bind(module="cli")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CWT Prediction Agent CLI"
    )
    parser.add_argument(
        "--asset",
        default="BTC",
        choices=["BTC", "ETH"],
        help="Crypto asset to predict",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=1,
        help="Number of Hermes loop iterations",
    )
    parser.add_argument(
        "--arbitrage",
        action="store_true",
        help="Run 3x5-min vs 15-min arbitrage check",
    )
    args = parser.parse_args()

    _log.info(
        "cli.start", asset=args.asset, iterations=args.iterations
    )
    ctx = run_hermes_loop(
        asset=args.asset, max_iterations=args.iterations
    )

    output = {
        "asset": ctx.asset,
        "direction": (
            ctx.kronos_prediction.direction
            if ctx.kronos_prediction
            else "UNKNOWN"
        ),
        "confidence": (
            ctx.kronos_prediction.confidence
            if ctx.kronos_prediction
            else None
        ),
        "position_pct": (
            ctx.kelly_result.recommended_position_pct
            if ctx.kelly_result
            else None
        ),
        "market_signals": [
            p.model_dump(mode="json") for p in ctx.market_predictions
        ],
        "errors": ctx.errors,
    }
    print("\n" + "=" * 60)
    print("CWT PREDICTION RESULT")
    print("=" * 60)
    print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
