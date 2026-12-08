"""
PreSwap Check — FastAPI backend.

Endpoints:
  GET /api/health
  GET /api/check?address=<addr>
  GET /api/check/{symbol}
  GET /  (serves frontend/ statically)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

try:
    from backend.engine_client import (
        get_available_mock_symbols,
        get_check,
        get_supported_symbols,
    )
except ImportError:  # Allows running from inside backend/
    from engine_client import (
        get_available_mock_symbols,
        get_check,
        get_supported_symbols,
    )

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

app = FastAPI(
    title="PreSwap Check API",
    description="Pre-swap 5-criteria momentum verdict service (live CoinGecko Pro data, mock fallback).",
    version="0.2.0",
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "mode": "live",
        "supported_symbols": get_supported_symbols(),
        "available_mock_symbols": get_available_mock_symbols(),
    }


@app.get("/api/check")
def check_by_address(
    address: str = Query(..., min_length=1, description="Token contract address"),
) -> dict[str, Any]:
    result = get_check(address)
    if result is None:
        available = ", ".join(get_supported_symbols())
        raise HTTPException(
            status_code=404,
            detail=(
                f"No live data for address '{address}' yet — PreSwap Check "
                f"currently covers a 17-coin watchlist ({available}). "
                f"Any-token support is a later step."
            ),
        )
    return result


@app.get("/api/check/{symbol}")
def check_by_symbol(symbol: str) -> dict[str, Any]:
    result = get_check(symbol)
    if result is None:
        available = ", ".join(get_supported_symbols())
        raise HTTPException(
            status_code=404,
            detail=(
                f"No live data for symbol '{symbol}' yet — PreSwap Check "
                f"currently covers a 17-coin watchlist ({available}). "
                f"Any-token support is a later step."
            ),
        )
    return result


# Mount static frontend last so /api/* routes always take precedence.
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")