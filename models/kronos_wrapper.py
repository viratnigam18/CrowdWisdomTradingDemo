"""
Kronos Model Wrapper — wraps the Kronos time-series foundation model for financial prediction.

Kronos is a decoder-only foundation model for financial K-line (candlestick) sequences.
It uses a specialized tokenizer + autoregressive transformer trained on data from 45+ exchanges.

Real API (from shiyu-coder/Kronos repo):
  - KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base")
  - Kronos.from_pretrained("NeoQuasar/Kronos-small")
  - KronosPredictor(model, tokenizer, max_context=512)
  - predictor.predict(df, x_timestamp, y_timestamp, pred_len, T, top_p, sample_count)

We fall back to Amazon Chronos (a simpler time-series model) if Kronos is not available.
"""

import sys
import numpy as np
import torch
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
from models.schemas import OHLCVBar, KronosPrediction
from core.logger import logger

# Inject Kronos into sys.path
KRONOS_PATH = Path("vendor/kronos")
if KRONOS_PATH.exists():
    sys.path.insert(0, str(KRONOS_PATH))

_log = logger.bind(module="kronos_wrapper")


class KronosWrapper:
    """
    Wrapper around the Kronos time-series foundation model.
    Falls back to Chronos (Amazon's model) if Kronos is not installed.
    """

    def __init__(self, model_path: str | None = None) -> None:
        self._log = _log
        self._predictor = None
        self._model = None
        self._tokenizer = None
        self._model_path = model_path
        self._backend: str = "none"  # "kronos" | "chronos" | "statistical"

    def _ensure_loaded(self) -> None:
        """Lazy-load the model on first use."""
        if self._backend != "none":
            return

        # Try 1: Load actual Kronos model
        try:
            self._log.info("kronos.load_model.try_kronos")
            from model import Kronos, KronosTokenizer, KronosPredictor  # type: ignore

            tokenizer = KronosTokenizer.from_pretrained(
                "NeoQuasar/Kronos-Tokenizer-base"
            )
            model = Kronos.from_pretrained("NeoQuasar/Kronos-small")
            self._predictor = KronosPredictor(model, tokenizer, max_context=512)
            self._backend = "kronos"
            self._log.info("kronos.load_model.done", backend="kronos")
            return
        except Exception as e:
            self._log.warning(
                "kronos.load_model.kronos_unavailable", error=str(e)
            )

        # Try 2: Load Amazon Chronos as fallback
        try:
            self._log.info("kronos.load_model.try_chronos")
            from chronos import ChronosPipeline  # type: ignore

            self._predictor = ChronosPipeline.from_pretrained(
                "amazon/chronos-t5-tiny",
                device_map="cpu",
                torch_dtype=torch.float32,
            )
            self._backend = "chronos"
            self._log.info("kronos.load_model.done", backend="chronos")
            return
        except Exception as e:
            self._log.warning(
                "kronos.load_model.chronos_unavailable", error=str(e)
            )

        # Fallback: statistical prediction (no ML model needed)
        self._backend = "statistical"
        self._log.info(
            "kronos.load_model.done",
            backend="statistical",
            note="Using momentum-based statistical predictor as fallback",
        )

    def predict(self, asset: str, bars: list[OHLCVBar]) -> KronosPrediction:
        """Run prediction using available backend."""
        self._ensure_loaded()
        self._log.info(
            "kronos.predict.start",
            asset=asset,
            n_bars=len(bars),
            backend=self._backend,
        )

        if self._backend == "kronos":
            return self._predict_kronos(asset, bars)
        elif self._backend == "chronos":
            return self._predict_chronos(asset, bars)
        else:
            return self._predict_statistical(asset, bars)

    def _predict_kronos(
        self, asset: str, bars: list[OHLCVBar]
    ) -> KronosPrediction:
        """Predict using the real Kronos model."""
        try:
            # Build DataFrame in expected format
            df = pd.DataFrame(
                {
                    "open": [b.open for b in bars],
                    "high": [b.high for b in bars],
                    "low": [b.low for b in bars],
                    "close": [b.close for b in bars],
                    "volume": [b.volume for b in bars],
                }
            )
            timestamps = pd.Series([b.timestamp for b in bars])

            # Use last 400 bars as context, predict 1 bar ahead
            lookback = min(len(bars), 400)
            x_df = df.iloc[-lookback:]
            x_timestamps = timestamps.iloc[-lookback:]

            # Generate a future timestamp (5 min ahead)
            last_ts = bars[-1].timestamp
            future_ts = pd.Series(
                [last_ts + pd.Timedelta(minutes=5)]
            )

            pred_df = self._predictor.predict(
                df=x_df.reset_index(drop=True),
                x_timestamp=x_timestamps.reset_index(drop=True),
                y_timestamp=future_ts,
                pred_len=1,
                T=1.0,
                top_p=0.9,
                sample_count=5,
            )

            predicted_close = float(pred_df["close"].iloc[0])
            last_close = bars[-1].close
            direction = "UP" if predicted_close > last_close else "DOWN"
            confidence = min(
                abs(predicted_close - last_close) / last_close * 10, 0.99
            )

            self._log.info(
                "kronos.predict.done",
                asset=asset,
                direction=direction,
                confidence=round(confidence, 4),
                last_close=last_close,
                forecast=predicted_close,
            )
            return KronosPrediction(
                asset=asset,
                direction=direction,
                confidence=confidence,
                predicted_at=datetime.now(timezone.utc),
                bars_used=len(bars),
            )
        except Exception as e:
            self._log.error(
                "kronos.predict.kronos_error", asset=asset, error=str(e)
            )
            # Fall back to statistical
            return self._predict_statistical(asset, bars)

    def _predict_chronos(
        self, asset: str, bars: list[OHLCVBar]
    ) -> KronosPrediction:
        """Predict using Amazon Chronos as fallback."""
        try:
            closes = np.array([b.close for b in bars], dtype=np.float32)
            context = torch.tensor(closes).unsqueeze(0)

            forecast = self._predictor.predict(
                context=context,
                prediction_length=1,
                num_samples=100,
            )
            median_forecast = float(np.median(forecast[0].numpy(), axis=0)[0])
            last_close = closes[-1]
            direction = "UP" if median_forecast > last_close else "DOWN"
            confidence = min(
                abs(median_forecast - last_close) / last_close * 10, 0.99
            )

            self._log.info(
                "kronos.predict.done",
                asset=asset,
                direction=direction,
                confidence=round(confidence, 4),
                backend="chronos",
            )
            return KronosPrediction(
                asset=asset,
                direction=direction,
                confidence=confidence,
                predicted_at=datetime.now(timezone.utc),
                bars_used=len(bars),
            )
        except Exception as e:
            self._log.error(
                "kronos.predict.chronos_error", asset=asset, error=str(e)
            )
            return self._predict_statistical(asset, bars)

    def _predict_statistical(
        self, asset: str, bars: list[OHLCVBar]
    ) -> KronosPrediction:
        """
        Statistical fallback predictor using momentum analysis.
        Uses exponential weighted moving averages and RSI-like signals.
        """
        self._log.info(
            "kronos.predict.statistical",
            asset=asset,
            n_bars=len(bars),
        )
        closes = np.array([b.close for b in bars], dtype=np.float64)

        # Calculate momentum signals
        # 1. Short-term momentum (last 5 bars)
        short_window = min(5, len(closes))
        short_returns = (closes[-1] - closes[-short_window]) / closes[
            -short_window
        ]

        # 2. Medium-term momentum (last 20 bars)
        med_window = min(20, len(closes))
        med_returns = (closes[-1] - closes[-med_window]) / closes[-med_window]

        # 3. RSI-like signal (14 periods)
        rsi_window = min(14, len(closes) - 1)
        if rsi_window > 1:
            deltas = np.diff(closes[-rsi_window - 1 :])
            gains = np.maximum(deltas, 0)
            losses = np.maximum(-deltas, 0)
            avg_gain = np.mean(gains) if len(gains) > 0 else 0
            avg_loss = np.mean(losses) if len(losses) > 0 else 1e-10
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        else:
            rsi = 50.0

        # Combine signals
        momentum_score = 0.4 * np.sign(short_returns) + 0.3 * np.sign(
            med_returns
        ) + 0.3 * ((rsi - 50) / 50)

        direction = "UP" if momentum_score > 0 else "DOWN"
        confidence = min(abs(momentum_score) * 0.7, 0.99)
        confidence = max(confidence, 0.1)  # floor at 10%

        self._log.info(
            "kronos.predict.done",
            asset=asset,
            direction=direction,
            confidence=round(confidence, 4),
            backend="statistical",
            short_momentum=round(short_returns, 6),
            rsi=round(rsi, 2),
        )
        return KronosPrediction(
            asset=asset,
            direction=direction,
            confidence=round(confidence, 4),
            predicted_at=datetime.now(timezone.utc),
            bars_used=len(bars),
        )
