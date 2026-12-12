"""Live engine service for PreSwap Check.

Computes one watchlist coin at a time from the CoinGecko Pro API using the
VERBATIM production Stoch RSI functions in this repo's vendored copy at
engine/stoch_engine.py (imported, never re-implemented) — the same approach
as the screener project's backend/engine_service.py, whose per-coin computation
this mirrors exactly: 365d market_chart by contract address, Monday-start
weekly resample, partial-candle headline values, 24h change from the hourly
(days=2) series, the 5-criteria scorecard, rating, and tier.

Pro routing: the engine module's BASE/get are pointed at the Pro host with
the x-cg-pro-api-key header at import time (fetch_chart resolves both from
module globals, so its coin-id fallback for HYPE/VIRTUAL keeps working).
The API key is loaded from this project's .env and is never printed or
logged.

Caching: per-coin records are cached in memory for TTL_SECONDS. A failed
refresh falls back to the last cached record for that coin when one exists;
with no cache it raises, so engine_client can fall back to mock fixtures.
"""

import os
import datetime
import json
import logging
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT_DIR / "engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

import stoch_engine  # noqa: E402
from stoch_engine import divergence_closes, pack, stoch_rsi  # noqa: E402

log = logging.getLogger("preswap_live_service")

PRO_BASE = "https://pro-api.coingecko.com/api/v3"
TTL_SECONDS = 600
NAME_TTL_SECONDS = 24 * 3600

# (symbol, CoinGecko platform, contract address) — same universe and routing
# as the screener / production stoch_cg.py.
TOKENS = [
    ("HYPE", "solana-ecosystem", "98sMhvDwXj1RQi5c5Mndm3vPe9cBqPrbLaufMXFNMh5g"),
    ("PUMP", "solana-ecosystem", "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn"),
    ("CARDS", "solana-ecosystem", "CARDSccUMFKoPRZxt5vt3ksUbxEFEcnZ3H2pd3dKxYjp"),
    ("ANSEM", "solana-ecosystem", "9cRCn9rGT8V2imeM2BaKs13yhMEais3ruM3rPvTGpump"),
    ("CATE", "solana-ecosystem", "Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump"),
    ("SWORDCAT", "solana-ecosystem", "5tCju6YNxHq5zrA6tGndr6F7TK42mpUFmeE31cSFpump"),
    ("ACS", "solana-ecosystem", "5MAYDfq5yxtudAhtfyuMBuHZjgAbaS9tbEyEQYAhDS5y"),
    ("BP", "solana-ecosystem", "BPxxfRCXkUVhig4HS1Lh7kZqV6SPJhzfEk4x6fVBjPCy"),
    ("SOL", "solana-ecosystem", "So11111111111111111111111111111111111111112"),
    ("VIRTUAL", "base", "0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b"),
    ("KMNO", "solana-ecosystem", "KMNo3nJsBXfcpJTVhZcXLW7RmTwTt4GVFE7suUBo9sS"),
    ("JUP", "solana-ecosystem", "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"),
    ("MET", "solana-ecosystem", "METvsvVRapdj9cFLzq4Tr43xK4tAjQfwX76z3n6mWQL"),
    ("JTO", "solana-ecosystem", "jtojtomepa8beP8AuQc6eXt5FriJwfFMwQx2v2f9mCL"),
    ("PYTH", "solana-ecosystem", "HZ1JovNiVvGrGNiiYvEozEVgZ58xaU3RKwX8eACQBCt3"),
    ("MIHAO", "solana-ecosystem", "4CxjZyMNoF1p6eXHXHv1TWpS2X47CuUmLwtGe18spump"),
    ("ZEC", "solana-ecosystem", "A7bdiYdS5GjqGFtxf17ppRHtDKPkkRqbKtR27dxvQXaS"),
    ("BTC", "bitcoin", "0x0000000000000000000000000000000000000000"),
    ("ETH", "ethereum", "0x0000000000000000000000000000000000000000"),
]
TOKEN_BY_SYMBOL = {sym: (platform, addr) for sym, platform, addr in TOKENS}
RATINGS = {5: "Strong Buy", 4: "Buy", 3: "Lean Buy", 2: "Hold", 1: "Watch", 0: "No Signal"}


def _load_api_key() -> str:
    from_env = os.environ.get("COINGECKO_API_KEY", "").strip()
    if from_env:
        return from_env
    env_path = ROOT_DIR / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("COINGECKO_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("COINGECKO_API_KEY not set (environment or .env)")


API_KEY = _load_api_key()


def _pro_get(url):
    """Same retry semantics as the engine's get(), plus the Pro key header."""
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "Mozilla/5.0",
                    "x-cg-pro-api-key": API_KEY,
                },
            )
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(10 * (attempt + 1))
                continue
            raise


# Point the verbatim engine functions at the Pro host + key.
stoch_engine.BASE = PRO_BASE
stoch_engine.get = _pro_get
fetch_chart = stoch_engine.fetch_chart

_ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"


def _fetch_chart(platform, addr, sym, days):
    """ID-route tokens (BTC/ETH, zero-address placeholders) skip the contract
    route entirely: on the Pro host the zero address resolves to unrelated
    tokens instead of 404ing or returning empty, so production's fallbacks
    never fire there. Everyone else uses the verbatim engine fetch_chart."""
    if addr == _ZERO_ADDRESS and sym in stoch_engine.ID_FALLBACK:
        return stoch_engine.get(
            f"{stoch_engine.BASE}/coins/{stoch_engine.ID_FALLBACK[sym]}/market_chart?vs_currency=usd&days={days}")
    return fetch_chart(platform, addr, sym, days)


# ---------------------------------------------------------------- names ----

_name_cache: dict[str, tuple[str, float]] = {}


def _fetch_name(sym: str, platform: str, addr: str) -> str:
    cached = _name_cache.get(sym)
    if cached and time.time() - cached[1] < NAME_TTL_SECONDS:
        return cached[0]
    name = sym
    try:
        if addr == _ZERO_ADDRESS and sym in stoch_engine.ID_FALLBACK:
            meta = _pro_get(f"{PRO_BASE}/coins/{stoch_engine.ID_FALLBACK[sym]}")
        else:
            meta = _pro_get(f"{PRO_BASE}/coins/{platform}/contract/{addr}")
        name = meta.get("name") or sym
    except urllib.error.HTTPError as e:
        if e.code == 404 and sym in stoch_engine.ID_FALLBACK:
            try:
                meta = _pro_get(f"{PRO_BASE}/coins/{stoch_engine.ID_FALLBACK[sym]}")
                name = meta.get("name") or sym
            except Exception:
                pass
    except Exception:
        pass
    _name_cache[sym] = (name, time.time())
    return name


# ------------------------------------------------------------- computing ----

def _is_zero(v) -> bool:
    return v is not None and v == 0.0


def _compute_coin(sym: str, platform: str, addr: str) -> dict:
    """One coin, computed exactly the way the screener's engine_service does
    it, then reshaped into the PreSwap Check JSON contract."""
    data = _fetch_chart(platform, addr, sym, 365)
    prices = data["prices"]
    dates = [datetime.datetime.utcfromtimestamp(ms / 1000).strftime("%Y-%m-%d") for ms, _ in prices]
    closes = [float(p) for _, p in prices]
    _, Kd, Dd = stoch_rsi(closes)
    last = len(closes) - 1
    daily_p = pack(closes, Kd, Dd, dates, last)

    # Weekly resample: Monday-start UTC weeks, last close per week, current
    # week partial (verbatim from the production scan loop).
    weeks, order = {}, []
    for dstr, c in zip(dates, closes):
        d = datetime.date.fromisoformat(dstr)
        monday = (d - datetime.timedelta(days=d.weekday())).isoformat()
        if monday not in weeks:
            weeks[monday] = []
            order.append(monday)
        weeks[monday].append(c)
    wcloses = [weeks[k][-1] for k in order]
    _, Kw, Dw = stoch_rsi(wcloses)
    wlast = len(wcloses) - 1
    weekly_p = pack(wcloses, Kw, Dw, order, wlast)

    div = divergence_closes(closes, Kd, dates)

    price = closes[-1]
    h24 = None
    try:
        h = _fetch_chart(platform, addr, sym, 2)["prices"]
        last_ms, last_v = h[-1]
        target = last_ms - 86400000
        prev = min(h, key=lambda x: abs(x[0] - target))
        h24 = round((last_v / prev[1] - 1) * 100, 2)
        price = float(last_v)
    except Exception:
        h24 = None

    dk, dd = daily_p["K"], daily_p["D"]
    wk, wd = weekly_p["K"], weekly_p["D"]
    weekly = None if (wk is None or wd is None) else {"k": wk, "d": wd}

    daily_zero = _is_zero(dk) or _is_zero(dd)
    weekly_zero = _is_zero(wk) or _is_zero(wd)
    any_zero = daily_zero or weekly_zero
    if daily_zero and weekly_zero:
        tier = "major" if (_is_zero(dk) and _is_zero(dd) and _is_zero(wk) and _is_zero(wd)) else "buy signal"
    elif any_zero:
        tier = "minor"
    else:
        tier = "none"

    div_flag = div.get("status")
    criteria = {
        "oversold": dk is not None and dk < 20,
        "weekly_zero": weekly_zero,
        "daily_zero": daily_zero,
        "red_day": h24 is not None and h24 < 0,
        "divergence": div_flag in ("confirmed", "forming"),
    }
    score = sum(1 for v in criteria.values() if v)

    coin = {
        "symbol": sym,
        "name": _fetch_name(sym, platform, addr),
        "address": addr,
        "price_usd": price,
        "change_24h_pct": h24,
        "daily": {"k": dk, "d": dd},
        "weekly": weekly,
        "criteria": criteria,
        "divergence_state": div_flag if div_flag in ("confirmed", "forming") else "none",
        "score": score,
        "rating": RATINGS[score],
        "tier": tier,
        "daily_pinned": _is_zero(dk) and _is_zero(dd),
        "weekly_pinned": _is_zero(wk) and _is_zero(wd),
        "source": "CoinGecko API (live)",
        "updated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        # Internal fields for the verdict template; stripped before serving.
        "_weekly_zero": weekly_zero,
    }
    coin["verdict"] = make_verdict(coin)
    del coin["_weekly_zero"]
    return coin


# --------------------------------------------------------------- verdict ----

def make_verdict(coin: dict) -> str:
    """Deterministic verdict sentence keyed on the scorecard result.

    Every claim in the sentence is derived from the coin's actual criteria
    hits, tier, and Stoch RSI values — no free-form market commentary.
    """
    score = coin["score"]
    tier = coin["tier"]
    crit = coin["criteria"]
    any_zero = crit["weekly_zero"] or crit["daily_zero"]
    dk = coin["daily"]["k"]
    div_state = coin["divergence_state"]

    if tier == "major":
        return (
            "Zero on both %K and %D, daily and weekly — the strongest setup "
            "this system scores. This is the entry zone the system waits for."
        )
    if tier == "buy signal":
        return (
            "Zero hits on both the daily and the weekly — a full buy-signal "
            "setup, the zone this system waits for."
        )
    if score == 5:
        # Cleaned-up scorecard (Dec 4, 2026): 5/5 requires both zeros,
        # which already returns a tier verdict above — fallback only.
        return (
            "Every available criterion is lit, including a daily zero — the "
            "strongest setup this coin can show on its current history."
        )
    if score == 4:
        return (
            "Four of five criteria hit, including a zero — a strong setup, "
            "one criterion short of perfect."
        )
    if score == 3:
        if any_zero and crit["divergence"] and not crit["oversold"]:
            tf = "daily" if crit["daily_zero"] else "weekly"
            return (
                f"A {tf} zero with a {div_state} bullish divergence — the "
                "setup is forming, but the daily is not oversold yet."
            )
        if any_zero and crit["oversold"]:
            return (
                "Oversold with a zero hit in play — a lean-buy setup on this "
                "system's scorecard."
            )
        if crit["oversold"] and crit["divergence"]:
            return (
                f"Oversold with a {div_state} bullish divergence — momentum "
                "is turning, but no zero hit yet, so this rates a lean setup."
            )
        if crit["oversold"] and crit["red_day"]:
            return (
                "Oversold on a red day with a third criterion lit — a lean "
                "setup, though the scorecard still wants a zero hit."
            )
        return (
            "Three of five criteria hit — a lean setup; the scorecard wants "
            "a zero hit or deeper oversold before it turns stronger."
        )
    if score == 2:
        if crit["oversold"] and not any_zero:
            return (
                "Oversold after the drop — no zero hit yet, so the system "
                "waits."
            )
        if dk is not None and dk > 80:
            return "Overextended on the daily — chasing here is the expensive entry."
        return (
            "Two of five criteria hit — a hold at best; no entry signal on "
            "this scorecard."
        )
    if score == 1:
        if dk is not None and dk > 80:
            return "Overextended — chasing here is the expensive entry."
        return "Mid-range and drifting — no edge here yet."
    # score == 0
    if dk is not None and dk > 80:
        return (
            "Overextended with nothing on the scorecard — chasing here is "
            "the expensive entry."
        )
    return "Nothing on the scorecard — no edge here yet."


# ---------------------------------------------------------------- cache ----

_cache: dict[str, tuple[float, dict]] = {}


def get_live_check(sym: str) -> dict:
    """Live PreSwap record for a watchlist symbol (cached, 10-min TTL).

    Raises only when the live compute fails and no cached record exists, so
    the caller can fall back to mock fixtures.
    """
    platform, addr = TOKEN_BY_SYMBOL[sym]
    now = time.time()
    entry = _cache.get(sym)
    if entry and now - entry[0] < TTL_SECONDS:
        return entry[1]
    try:
        record = _compute_coin(sym, platform, addr)
    except Exception:
        if entry:
            log.warning("live refresh failed for %s; serving cached record", sym)
            return entry[1]
        raise
    _cache[sym] = (now, record)
    return record
