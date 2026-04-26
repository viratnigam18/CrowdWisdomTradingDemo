# CWT Predictions Agent — CrowdWisdomTrading

> **Multi-agent crypto prediction backend** that combines prediction market signals (Polymarket, Kalshi) with time-series ML models (Kronos) and Kelly Criterion position sizing.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│                  Hermes Agent Loop               │
│  (LLM orchestrator via OpenRouter)               │
├────────┬────────┬─────────────┬─────────────────┤
│ Agent 1│ Agent 2│   Agent 3   │     Agent 4     │
│ Market │  Data  │  Prediction │      Risk       │
│ Search │ Fetch  │   (Kronos)  │    (Kelly)      │
├────────┼────────┼─────────────┼─────────────────┤
│Polymarket│ Apify │Kronos Model │Kelly Criterion  │
│ Kalshi  │Binance│ Foundation  │Position Sizing  │
└─────────┴───────┴─────────────┴─────────────────┘
```

### Agent Pipeline

1. **Market Search Agent** — Queries Polymarket + Kalshi for 5-minute crypto direction predictions
2. **Data Fetch Agent** — Uses Apify's Binance actor to fetch 1000 OHLCV bars
3. **Prediction Agent** — Runs Kronos (time-series foundation model) for UP/DOWN prediction
4. **Risk Agent** — Applies Kelly Criterion to determine optimal position size
5. **Hermes Orchestrator** — LLM-powered loop (via OpenRouter) that coordinates all agents

## 📋 Prerequisites

- Python 3.11+
- API keys (see Configuration below)

## ⚡ Quick Start

### 1. Clone & Setup

```bash
git clone <your-repo-url>
cd CrowdWisdomTradingDemo

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your keys:

```bash
cp .env.example .env
```

Required keys:

| Key | Source | Notes |
|-----|--------|-------|
| `OPENROUTER_API_KEY` | [openrouter.ai](https://openrouter.ai) | Free tier available |
| `OPENROUTER_MODEL` | OpenRouter | Default: `mistralai/mistral-7b-instruct:free` |
| `APIFY_API_TOKEN` | [apify.com](https://apify.com) | Free tier available |
| `POLYMARKET_API_BASE` | Public API | Default: `https://gamma-api.polymarket.com` |
| `KALSHI_EMAIL` | [kalshi.com](https://kalshi.com) | Optional |
| `KALSHI_PASSWORD` | Kalshi | Optional |

### 3. (Optional) Install Kronos Model

```bash
bash scripts/clone_kronos.sh
```

> Without Kronos, the system uses a statistical momentum-based fallback predictor.

### 4. Run the CLI

```bash
# Single prediction for Bitcoin
python scripts/run_agent.py --asset BTC --iterations 1

# Ethereum prediction with 2 iterations
python scripts/run_agent.py --asset ETH --iterations 2
```

### 5. Run the API Server

```bash
uvicorn api.server:app --reload --port 8000
```

API Endpoints:
- `GET /health` — Health check
- `GET /assets` — List supported assets
- `POST /predict/BTC?iterations=1` — Run prediction for BTC
- `POST /predict/ETH?iterations=1` — Run prediction for ETH

### 6. Run Tests

```bash
pytest tests/ -v
```

## 🔑 API Configuration Guide

### OpenRouter (Required)

1. Sign up at [openrouter.ai](https://openrouter.ai)
2. Get your free API key from the dashboard
3. Set `OPENROUTER_API_KEY` in `.env`
4. The default model `mistralai/mistral-7b-instruct:free` is free to use

### Apify (Required)

1. Sign up at [apify.com](https://apify.com)
2. Get your API token from Settings → Integrations
3. Set `APIFY_API_TOKEN` in `.env`
4. Uses the free `drobnikj/binance-ohlcv-data` actor

### Polymarket (No key needed)

- Uses the public Gamma API (`https://gamma-api.polymarket.com`)
- No authentication required

### Kalshi (Optional)

- Sign up at [kalshi.com](https://kalshi.com)
- Set `KALSHI_EMAIL` and `KALSHI_PASSWORD` in `.env`
- If not configured, Kalshi signals are simply skipped

## 📁 Project Structure

```
CrowdWisdomTradingDemo/
├── config/settings.py          # Pydantic BaseSettings (single source of truth)
├── core/
│   ├── logger.py               # structlog setup
│   └── retry.py                # tenacity retry decorators
├── integrations/
│   ├── apify_client.py         # Apify OHLCV fetcher
│   ├── polymarket_client.py    # Polymarket API
│   └── kalshi_client.py        # Kalshi API
├── models/
│   ├── schemas.py              # Pydantic data models
│   └── kronos_wrapper.py       # Kronos model wrapper (3-tier fallback)
├── agents/
│   ├── market_search_agent.py  # Agent 1: prediction market search
│   ├── data_fetch_agent.py     # Agent 2: OHLCV data fetcher
│   ├── prediction_agent.py     # Agent 3: Kronos predictor
│   ├── risk_agent.py           # Agent 4: Kelly position sizer
│   └── orchestrator.py         # Agent 5: sequential pipeline
├── hermes/
│   ├── hermes_runner.py        # LLM agent loop (OpenRouter)
│   └── tools.py                # Tool definitions for LLM
├── scalability/
│   ├── asset_registry.py       # Multi-asset configuration
│   └── arbitrage.py            # 15-min vs 3×5-min arbitrage detection
├── api/server.py               # FastAPI server
├── tests/                      # pytest test suite
└── scripts/
    ├── clone_kronos.sh         # Kronos repo setup
    └── run_agent.py            # CLI entrypoint
```

## 🚀 Future Scaling

### 1. More Assets
Add entries to `ASSET_REGISTRY` in `scalability/asset_registry.py`. All agents already accept the `asset` parameter dynamically — no code changes needed.

### 2. Internal Arbitrage
`scalability/arbitrage.py` detects when a 15-minute prediction conflicts with the consensus of 3 consecutive 5-minute predictions. Wire it by running `PredictionAgent` with `interval="15m"` and compare using `detect_arbitrage()`.

### 3. Parallel Asset Processing
Use `asyncio.gather` in the CLI to run BTC + ETH predictions simultaneously:

```python
import asyncio
results = await asyncio.gather(
    asyncio.to_thread(run_hermes_loop, "BTC", 1),
    asyncio.to_thread(run_hermes_loop, "ETH", 1),
)
```

### 4. Persistence
Replace in-memory `AgentContext` with a Redis or PostgreSQL store for auditability and historical tracking.

### 5. Scheduling
Add APScheduler to run the Hermes loop every 5 minutes automatically:

```python
from apscheduler.schedulers.background import BackgroundScheduler
scheduler = BackgroundScheduler()
scheduler.add_job(run_hermes_loop, 'interval', minutes=5, args=['BTC'])
scheduler.start()
```

### 6. User Dashboard
The FastAPI `/predict` endpoint can be called from:
- React/Next.js frontend
- Telegram bot
- Discord bot
- Mobile app

## 📊 Output Example

```json
{
  "asset": "BTC",
  "direction": "UP",
  "confidence": 0.65,
  "position_pct": 15.0,
  "market_signals": [
    {
      "asset": "BTC",
      "source": "polymarket",
      "direction": "UP",
      "probability": 0.62,
      "timeframe_minutes": 5
    }
  ],
  "errors": []
}
```

## 📝 License

MIT