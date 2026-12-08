# AGENTS.md

## How this scaffold was built
This scaffold was generated with Google Gemini.

## Scoring engine
The scoring engine is a separate verified module integrated by the project owner. backend/engine_client.py is only a stub that reads data/mock.json. Do NOT implement Stochastic RSI or scoring math in this scaffold.

## Rules for agents
- Do not invent contract addresses, prices, or statistics. Use only the values in data/mock.json and the watchlist in frontend/app.js.
- All sample data is mock and must be labeled as such.
- Keep CoinGecko attribution ("Data by CoinGecko") wherever data is shown.
- Dark theme, CoinGecko-green accent #97ce34, no build step.