"""FastAPI server — user visibility / webhook endpoint for CWT Predictions."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from scalability.asset_registry import get_all_assets, ASSET_REGISTRY
from hermes.hermes_runner import run_hermes_loop
from core.logger import logger
import asyncio

app = FastAPI(
    title="CWT Predictions API",
    version="1.0.0",
    description="CrowdWisdomTrading Prediction Agent — multi-agent crypto prediction backend",
)

# Allow CORS for frontend integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_log = logger.bind(module="api")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "CWT Predictions API"}


@app.get("/assets")
def list_assets():
    """List all supported assets."""
    return {"assets": get_all_assets()}


@app.post("/predict/{asset}")
async def predict(asset: str, iterations: int = 1):
    """
    Run a full prediction cycle for the given asset.

    Args:
        asset: Crypto asset symbol (BTC, ETH)
        iterations: Number of Hermes loop iterations (1-5)
    """
    asset = asset.upper()
    if asset not in ASSET_REGISTRY:
        raise HTTPException(
            status_code=404, detail=f"Asset {asset} not supported"
        )

    iterations = min(max(iterations, 1), 5)  # clamp to 1-5
    _log.info("api.predict.start", asset=asset, iterations=iterations)

    try:
        ctx = await asyncio.to_thread(
            run_hermes_loop, asset, iterations
        )
        return JSONResponse(
            content={
                "asset": ctx.asset,
                "kronos_prediction": (
                    ctx.kronos_prediction.model_dump(mode="json")
                    if ctx.kronos_prediction
                    else None
                ),
                "market_predictions": [
                    p.model_dump(mode="json")
                    for p in ctx.market_predictions
                ],
                "kelly_result": (
                    ctx.kelly_result.model_dump(mode="json")
                    if ctx.kelly_result
                    else None
                ),
                "errors": ctx.errors,
                "iterations": ctx.iteration + 1,
            }
        )
    except Exception as e:
        _log.error("api.predict.error", asset=asset, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
