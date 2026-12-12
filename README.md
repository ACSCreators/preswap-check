# PreSwap Check

**PreSwap Check** is a pre-swap momentum check for Solana (and long-tail) swappers. Paste a watchlist token's contract address — or tap a watchlist coin — before swapping to get one plain-language verdict page. Live coverage is the 19-coin watchlist; addresses or symbols outside it return a 404 rather than invented data (any-token support is a later step).

- **5-criteria momentum scorecard**: oversold, weekly zero hit, daily zero hit, red day, and bullish divergence
- **Rating & tier**: `5/5 Strong Buy`, `4/5 Buy`, `3/5 Lean Buy`, `2/5 Hold`, `1/5 Watch`, `0/5 No Signal` (`none` / `minor` / `buy signal` / `major`)
- **Daily & weekly Stoch RSI (`%K / %D`)**, current USD price, 24h change, divergence state, and a plain-language verdict sentence

Built during the hackathon (Dec 1-15, 2026) for the **Long Tail CoinGecko x Superteam** hackathon (Consumer Apps track).

> **Note:** Checks run **live first**: `backend/engine_client.py` resolves the watchlist by symbol or contract address and `backend/live_service.py` computes the verdict from live CoinGecko Pro data using the verified Stochastic RSI engine (a separate module, imported — never re-implemented here). The labeled **mock** fixtures in `data/mock.json` are served, marked `"CoinGecko API (mock fallback)"`, only when a live compute fails entirely.

## Setup

1. Create and activate a Python 3.10+ virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install fastapi "uvicorn[standard]"
   ```

3. Configure environment variables — copy the example file and add your CoinGecko API key:
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` so `COINGECKO_API_KEY` holds your own key (the shipped `.env.example` value is a placeholder only). The key is sent to the CoinGecko Pro API as the `x-cg-pro-api-key` header; never commit a real key.

4. Run the app from the project root:
   ```bash
   uvicorn backend.app:app --reload --port 8124
   ```

5. Open `http://localhost:8124` in your browser.

### API Endpoints

- `GET /api/health` — service status and available mock symbols
- `GET /api/check/{symbol}` — check by token symbol (e.g., `/api/check/SOL`)
- `GET /api/check?address=<addr>` — check by contract address (e.g., `/api/check?address=So11111111111111111111111111111111111111112`)

## How CoinGecko API is used

PreSwap Check computes each check live from the **CoinGecko Pro API** (`https://pro-api.coingecko.com/api/v3`), authenticated via `COINGECKO_API_KEY` in `.env`:

1. Fetch 365 days of daily prices via `market_chart` **by contract address** (`/coins/{platform}/contract/{address}/market_chart`); tokens CoinGecko routes by coin ID (BTC, ETH, HYPE, VIRTUAL) use the coin-ID fallback (`/coins/{id}/market_chart`).
2. Compute Stochastic RSI locally with the separate verified engine — daily from that series, weekly from a Monday-start resample of the daily closes — and score the 5 criteria. CoinGecko supplies the prices; no indicator values are read from CoinGecko.
3. Compute the 24-hour percentage change from a short hourly `market_chart` fetch (`days=2`), and resolve the token name from CoinGecko metadata by contract address (or coin ID on the fallback route).
4. Fall back to the labeled mock fixtures in `data/mock.json` only when the live compute fails entirely.
5. Display required **Data by CoinGecko** attribution wherever market data is rendered.

## How Solana is used

Tokens are identified by their **Solana contract/mint addresses**, which route every CoinGecko query per token: each watchlist coin is defined by its mint address, and that address is what the contract-address `market_chart` and metadata requests are keyed on (and what a user can paste to run a check). That is the extent of the Solana integration — there is **no** wallet, payment, or on-chain program integration in this project.

## What was built during the hackathon (Dec 1–15, 2026)

- The FastAPI + vanilla-frontend scaffold for the check-by-symbol / check-by-address verdict page (scorecard, rating & tier, daily/weekly Stoch RSI, plain-language verdict sentence).
- Live CoinGecko Pro wiring (`backend/live_service.py`): the verified Stochastic RSI engine, vendored verbatim in this repo's `engine/` folder, imported and pointed at the Pro API, with per-coin caching and mock fallback.
- The deterministic verdict templates in `live_service.py`, keyed strictly on each coin's actual criteria hits, tier, and Stoch RSI values.

## Attribution

Data by [CoinGecko](https://www.coingecko.com/en/api).