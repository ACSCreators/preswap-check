"""
Engine client for PreSwap Check.

`get_check(symbol_or_address)` resolves the 17-coin watchlist by symbol or
contract address and returns a verdict in the PreSwap Check JSON contract:

- Live first: computed from the CoinGecko Pro API by backend/live_service.py
  (verbatim production Stoch RSI engine), marked source
  "CoinGecko API (live)".
- Fallback: if the live compute fails entirely, the data/mock.json fixture
  for that symbol is served with source "CoinGecko API (mock fallback)".
  If no fixture exists either, a null-values record is returned whose
  verdict states plainly that live data could not be loaded — an outage is
  never dressed up as a signal.
- Anything outside the watchlist returns None (the API layer answers 404).
  Live any-token support is a later step; no data is invented here.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

try:
    from backend import live_service
except ImportError:  # Allows running from inside backend/
    import live_service

ROOT_DIR = Path(__file__).resolve().parent.parent
MOCK_DATA_PATH = ROOT_DIR / "data" / "mock.json"

log = logging.getLogger("preswap_engine_client")

WATCHLIST_SYMBOLS = [sym for sym, _, _ in live_service.TOKENS]
_ADDRESS_TO_SYMBOL = {addr: sym for sym, _, addr in live_service.TOKENS}
_ADDRESS_LOWER_TO_SYMBOL = {addr.lower(): sym for sym, _, addr in live_service.TOKENS}


def _load_mock_records() -> list[dict[str, Any]]:
    with MOCK_DATA_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("data/mock.json must contain a JSON array of token checks.")
    return data


def get_available_mock_symbols() -> list[str]:
    return [record["symbol"] for record in _load_mock_records()]


def get_supported_symbols() -> list[str]:
    return list(WATCHLIST_SYMBOLS)


def _resolve_symbol(symbol_or_address: str) -> Optional[str]:
    """Map a symbol or contract address to a watchlist symbol, or None."""
    query = (symbol_or_address or "").strip()
    if not query:
        return None
    # Exact address match first (Solana base58 addresses are case-sensitive).
    if query in _ADDRESS_TO_SYMBOL:
        return _ADDRESS_TO_SYMBOL[query]
    upper = query.upper()
    if upper in live_service.TOKEN_BY_SYMBOL:
        return upper
    return _ADDRESS_LOWER_TO_SYMBOL.get(query.lower())


def _mock_fallback(sym: str) -> Optional[dict[str, Any]]:
    for record in _load_mock_records():
        if record.get("symbol") == sym:
            fallback = json.loads(json.dumps(record))
            fallback["source"] = "CoinGecko API (mock fallback)"
            return fallback
    return None


def _unavailable_record(sym: str) -> dict[str, Any]:
    platform, addr = live_service.TOKEN_BY_SYMBOL[sym]
    return {
        "symbol": sym,
        "name": sym,
        "address": addr,
        "price_usd": None,
        "change_24h_pct": None,
        "daily": {"k": None, "d": None},
        "weekly": None,
        "criteria": {
            "oversold": False,
            "weekly_zero": False,
            "daily_zero": False,
            "red_day": False,
            "divergence": False,
        },
        "divergence_state": "none",
        "score": 0,
        "rating": "No Signal",
        "tier": "none",
        "daily_pinned": False,
        "weekly_pinned": False,
        "verdict": (
            f"Live data for {sym} could not be loaded just now — this is a "
            "data outage, not a signal. Try again in a few minutes."
        ),
        "source": "CoinGecko API (live)",
        "updated_at": None,
    }


def get_check(symbol_or_address: str) -> Optional[dict[str, Any]]:
    """
    Look up a token verdict by symbol or contract address.

    Returns a dict matching the PreSwap Check JSON contract for watchlist
    tokens, or None if the token is not on the 17-coin watchlist.
    """
    sym = _resolve_symbol(symbol_or_address)
    if sym is None:
        return None
    try:
        return live_service.get_live_check(sym)
    except Exception as exc:
        log.warning("live check failed for %s: %s", sym, exc)
    fallback = _mock_fallback(sym)
    if fallback is not None:
        return fallback
    return _unavailable_record(sym)
