# Gemini brief — PreSwap Check (Consumer Apps track, Long Tail hackathon)

Generate a complete app scaffold. RULES:
1. Do NOT invent contract addresses, prices, or statistics — use ONLY the values in this brief.
2. Do NOT implement Stochastic RSI or scoring math. A separate verified engine exists; your backend calls a stub service returning mock JSON in the exact contract below. All sample data must be labeled mock.
3. CoinGecko attribution ("Data by CoinGecko") wherever data is shown.
4. Dark theme, CoinGecko-green accent #97ce34, clean single-page design, no build step.

## Product
PreSwap Check: a Solana swapper pastes any token contract address (or taps a watchlist coin) BEFORE swapping and gets one plain verdict page: the token's score on a 5-criteria momentum scorecard (oversold / zero hit on either timeframe / daily zero hit / red day / bullish divergence), a rating (5/5 Strong Buy, 4/5 Buy, 3/5 Lean Buy, 2/5 Hold, 1/5 Watch, 0/5 No Signal), a tier (none / minor / buy signal / major), daily and weekly Stoch RSI %K/%D, price and 24h change, and one plain-language verdict sentence (e.g. "Oversold with a weekly zero — this is the zone the system waits for" vs "Overextended — chasing here is the expensive entry").

## Files to generate (complete, runnable)
- `backend/app.py` — FastAPI: GET /api/check/{symbol}, GET /api/check?address=<addr>, GET /api/health; serves `frontend/` statically.
- `backend/engine_client.py` — stub: `get_check(symbol_or_address)` returns mock JSON from `data/mock.json` in the contract below. A real engine is swapped in later behind this same function.
- `frontend/index.html`, `frontend/app.js`, `frontend/styles.css` — address input with paste button, watchlist chips for the 17 coins below, verdict card: rating badge, score x/5 with the 5 criteria as a hit/miss checklist, daily/weekly %K/%D, price + 24h change (red/green), divergence line, verdict sentence, CoinGecko attribution footer.
- `data/mock.json` — the 3 examples below.
- `README.md` — what it is, setup steps, "How CoinGecko API is used", "Built during the hackathon (Dec 1–15, 2026)".
- `.env.example` — `COINGECKO_API_KEY=`
- `AGENTS.md` — note: scaffold generated with Google Gemini; scoring engine is a separate verified module integrated by the project owner.

## JSON contract (exact field names)
{"symbol","name","address","price_usd","change_24h_pct","daily":{"k","d"},"weekly":{"k","d"}|null,"criteria":{"oversold","weekly_zero","daily_zero","red_day","divergence"},"divergence_state":"none|forming|confirmed","score","rating","tier","verdict","source","updated_at"}

## Mock examples (use verbatim)
- VIRTUAL, Virtuals Protocol, Base contract 0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b, price 0.3543, change_24h_pct -2.13, daily 87.55/72.78, weekly 0.0/1.3, criteria: oversold false, weekly_zero true, daily_zero false, red_day true, divergence true, divergence_state confirmed, score 3, rating "Lean Buy", tier "minor", verdict "A weekly zero with a confirmed bullish divergence — the setup is forming, but the daily is not oversold yet."
- SOL, Solana, So11111111111111111111111111111111111111112, price 71.35, change_24h_pct -1.84, daily 22.41/18.03, weekly 35.20/28.44, criteria all false except red_day true, divergence_state none, score 1, rating "Watch", tier "none", verdict "Mid-range and drifting — no edge here yet."
- ANSEM, Ansem, 9cRCn9rGT8V2imeM2BaKs13yhMEais3ruM3rPvTGpump, price 0.01621, change_24h_pct -59.3, daily 4.12/6.85, weekly null, criteria: oversold true, weekly_zero false, daily_zero false, red_day true, divergence false, divergence_state none, score 2, rating "Hold", tier "none", verdict "Deeply oversold after a hard drop — no zero hit yet, so the system waits."

## Watchlist (symbol — address; use verbatim, never invent)
HYPE 98sMhvDwXj1RQi5c5Mndm3vPe9cBqPrbLaufMXFNMh5g · PUMP pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn · CARDS CARDSccUMFKoPRZxt5vt3ksUbxEFEcnZ3H2pd3dKxYjp · ANSEM 9cRCn9rGT8V2imeM2BaKs13yhMEais3ruM3rPvTGpump · CATE Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump · SWORDCAT 5tCju6YNxHq5zrA6tGndr6F7TK42mpUFmeE31cSFpump · ACS 5MAYDfq5yxtudAhtfyuMBuHZjgAbaS9tbEyEQYAhDS5y · BP BPxxfRCXkUVhig4HS1Lh7kZqV6SPJhzfEk4x6fVBjPCy · SOL So11111111111111111111111111111111111111112 · VIRTUAL 0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b (Base) · KMNO KMNo3nJsBXfcpJTVhZcXLW7RmTwTt4GVFE7suUBo9sS · JUP JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN · MET METvsvVRapdj9cFLzq4Tr43xK4tAjQfwX76z3n6mWQL · MIHAO 4CxjZyMNoF1p6eXHXHv1TWpS2X47CuUmLwtGe18spump
