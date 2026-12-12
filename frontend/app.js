(() => {
  "use strict";

  // Watchlist (exact symbols and contract addresses from project brief)
  const WATCHLIST = [
    { symbol: "HYPE", address: "98sMhvDwXj1RQi5c5Mndm3vPe9cBqPrbLaufMXFNMh5g" },
    { symbol: "PUMP", address: "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn" },
    { symbol: "CARDS", address: "CARDSccUMFKoPRZxt5vt3ksUbxEFEcnZ3H2pd3dKxYjp" },
    { symbol: "ANSEM", address: "9cRCn9rGT8V2imeM2BaKs13yhMEais3ruM3rPvTGpump", hasMock: true },
    { symbol: "CATE", address: "Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump" },
    { symbol: "SWORDCAT", address: "5tCju6YNxHq5zrA6tGndr6F7TK42mpUFmeE31cSFpump" },
    { symbol: "ACS", address: "5MAYDfq5yxtudAhtfyuMBuHZjgAbaS9tbEyEQYAhDS5y" },
    { symbol: "BP", address: "BPxxfRCXkUVhig4HS1Lh7kZqV6SPJhzfEk4x6fVBjPCy" },
    { symbol: "SOL", address: "So11111111111111111111111111111111111111112", hasMock: true },
    { symbol: "VIRTUAL", address: "0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b", chain: "Base", hasMock: true },
    { symbol: "KMNO", address: "KMNo3nJsBXfcpJTVhZcXLW7RmTwTt4GVFE7suUBo9sS" },
    { symbol: "JUP", address: "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN" },
    { symbol: "MET", address: "METvsvVRapdj9cFLzq4Tr43xK4tAjQfwX76z3n6mWQL" },
    { symbol: "JTO", address: "jtojtomepa8beP8AuQc6eXt5FriJwfFMwQx2v2f9mCL" },
    { symbol: "PYTH", address: "HZ1JovNiVvGrGNiiYvEozEVgZ58xaU3RKwX8eACQBCt3" },
    { symbol: "MIHAO", address: "4CxjZyMNoF1p6eXHXHv1TWpS2X47CuUmLwtGe18spump" },
    { symbol: "ZEC", address: "A7bdiYdS5GjqGFtxf17ppRHtDKPkkRqbKtR27dxvQXaS", hasMock: true },
    { symbol: "BTC", address: "BTC", chain: "Bitcoin", hasMock: true },
    { symbol: "ETH", address: "ETH", chain: "Ethereum", hasMock: true }
  ];

  const CRITERIA_META = [
    { key: "oversold", label: "Oversold" },
    { key: "weekly_zero", label: "Weekly zero hit" },
    { key: "daily_zero", label: "Daily zero hit" },
    { key: "red_day", label: "Red day" },
    { key: "divergence", label: "Bullish divergence" }
  ];

  const form = document.getElementById("checkForm");
  const tokenInput = document.getElementById("tokenInput");
  const pasteBtn = document.getElementById("pasteBtn");
  const clipboardNote = document.getElementById("clipboardNote");
  const watchlistChips = document.getElementById("watchlistChips");
  const resultArea = document.getElementById("resultArea");

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatPrice(price) {
    if (typeof price !== "number" || Number.isNaN(price)) return "—";
    if (price >= 1) {
      return `$${price.toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 4
      })}`;
    }
    return `$${price.toLocaleString("en-US", {
      minimumFractionDigits: 4,
      maximumFractionDigits: 6
    })}`;
  }

  function formatChange(pct) {
    if (typeof pct !== "number" || Number.isNaN(pct)) return "—";
    const sign = pct > 0 ? "+" : "";
    return `${sign}${pct.toFixed(2)}% (24h)`;
  }

  function formatOsc(pair) {
    if (!pair || typeof pair.k !== "number" || typeof pair.d !== "number") {
      return null;
    }
    return `%K ${pair.k.toFixed(2)} / %D ${pair.d.toFixed(2)}`;
  }

  function ratingClass(rating) {
    const slug = String(rating || "")
      .toLowerCase()
      .replace(/\s+/g, "-");
    return `rating-${slug || "no-signal"}`;
  }

  function isLikelyAddress(value) {
    const trimmed = value.trim();
    return trimmed.startsWith("0x") || trimmed.length >= 30;
  }

  function setActiveChip(addressOrSymbol) {
    const target = (addressOrSymbol || "").trim().toLowerCase();
    const chips = watchlistChips.querySelectorAll(".chip");
    chips.forEach((chip) => {
      const match =
        chip.dataset.address.toLowerCase() === target ||
        chip.dataset.symbol.toLowerCase() === target;
      chip.classList.toggle("active", match);
    });
  }

  function renderWatchlist() {
    watchlistChips.innerHTML = "";
    WATCHLIST.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.setAttribute("role", "listitem");
      btn.dataset.symbol = item.symbol;
      btn.dataset.address = item.address;
      btn.title = `${item.symbol} — ${item.address}`;

      const chainHtml = item.chain
        ? `<span class="chip-chain">(${escapeHtml(item.chain)})</span>`
        : "";

      btn.innerHTML = `<span>${escapeHtml(item.symbol)}</span>${chainHtml}`;
      btn.addEventListener("click", () => {
        tokenInput.value = item.address;
        clipboardNote.textContent = "";
        runCheck(item.address, true);
      });
      watchlistChips.appendChild(btn);
    });
  }

  function renderLoading(query) {
    resultArea.innerHTML = `
      <div class="notice-card">
        <h2>Checking token…</h2>
        <p>Looking up <code>${escapeHtml(query)}</code></p>
      </div>
    `;
  }

  function renderNotFound(query, detail) {
    const matchedWatch = WATCHLIST.find(
      (item) =>
        item.address.toLowerCase() === query.toLowerCase() ||
        item.symbol.toLowerCase() === query.toLowerCase()
    );

    const heading = matchedWatch
      ? `${matchedWatch.symbol} — Live Engine Pending`
      : "Token Not in Watchlist";

    const addressLine = matchedWatch
      ? `<div class="token-address">${escapeHtml(matchedWatch.address)}${matchedWatch.chain ? ` (${escapeHtml(matchedWatch.chain)})` : ""}</div>`
      : "";

    resultArea.innerHTML = `
      <div class="notice-card">
        <div class="token-title-row">
          <h2>${escapeHtml(heading)}</h2>
          <span class="mock-badge">NO VERDICT</span>
        </div>
        ${addressLine}
        <p>${escapeHtml(detail)}</p>
        <div class="quick-actions" id="quickMockActions"></div>
        <div class="card-footer">
          <span>
            <a href="https://www.coingecko.com/en/api" target="_blank" rel="noopener noreferrer" class="cg-link">Data by CoinGecko</a>
          </span>
          <span>Source: no live verdict for this token</span>
        </div>
      </div>
    `;

    const quick = document.getElementById("quickMockActions");
    WATCHLIST.slice(0, 6).forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-ghost";
      btn.textContent = `Try: ${item.symbol}`;
      btn.addEventListener("click", () => {
        tokenInput.value = item.address;
        runCheck(item.address, true);
      });
      quick.appendChild(btn);
    });
  }

  function renderVerdict(data) {
    const isMock = String(data.source || "").toLowerCase().includes("mock");
    const changeClass = data.change_24h_pct >= 0 ? "pos" : "neg";
    const dailyStr = formatOsc(data.daily);
    const weeklyStr = formatOsc(data.weekly);
    const divState = String(data.divergence_state || "none").toLowerCase();

    const criteriaHtml = CRITERIA_META.map((item) => {
      const hit = Boolean(data.criteria && data.criteria[item.key]);
      const pinned =
        (item.key === "weekly_zero" && data.weekly_pinned) ||
        (item.key === "daily_zero" && data.daily_pinned);
      return `
        <li class="criteria-item ${hit ? "hit" : "miss"}">
          <span>${escapeHtml(item.label)}${pinned ? " 📌 pinned" : ""}</span>
          <span class="criteria-status">${hit ? "✓ HIT" : "✕ MISS"}</span>
        </li>
      `;
    }).join("");

    resultArea.innerHTML = `
      <article class="verdict-card">
        <div class="card-top">
          <div>
            <div class="token-title-row">
              <span class="token-symbol">${escapeHtml(data.symbol)}</span>
              <span class="token-name">${escapeHtml(data.name)}</span>
              ${isMock ? '<span class="mock-badge">MOCK DATA</span>' : ""}
            </div>
            <div class="token-address">${escapeHtml(data.address)}</div>
          </div>
          <div class="price-block">
            <div class="price-usd">${escapeHtml(formatPrice(data.price_usd))}</div>
            <div class="change-24h ${changeClass}">${escapeHtml(formatChange(data.change_24h_pct))}</div>
          </div>
        </div>

        <div class="verdict-banner">
          <div class="verdict-badges">
            <span class="rating-badge ${ratingClass(data.rating)}">${escapeHtml(data.rating)}</span>
            <span class="score-pill">Score: ${escapeHtml(data.score)}/5</span>
            <span class="tier-pill">Tier: ${escapeHtml(data.tier)}</span>
          </div>
          <p class="verdict-sentence">${escapeHtml(data.verdict)}</p>
        </div>

        <div class="two-col">
          <div class="panel-box">
            <h3>5-Criteria Momentum Scorecard</h3>
            <ul class="criteria-list">
              ${criteriaHtml}
            </ul>
          </div>

          <div class="panel-box">
            <h3>Stoch RSI &amp; Divergence</h3>
            <div class="osc-grid">
              <div class="osc-row">
                <span class="osc-label">Daily (%K / %D)</span>
                <span class="osc-value ${dailyStr ? "" : "null-val"}">
                  ${escapeHtml(dailyStr || "Unavailable")}
                </span>
              </div>
              <div class="osc-row">
                <span class="osc-label">Weekly (%K / %D)</span>
                <span class="osc-value ${weeklyStr ? "" : "null-val"}">
                  ${escapeHtml(weeklyStr || "N/A (no weekly history)")}
                </span>
              </div>
            </div>
            <div class="div-line">
              <span class="osc-label">Bullish Divergence</span>
              <span class="div-state ${escapeHtml(divState)}">${escapeHtml(divState)}</span>
            </div>
          </div>
        </div>

        <div class="card-footer">
          <span>
            <a href="https://www.coingecko.com/en/api" target="_blank" rel="noopener noreferrer" class="cg-link">Data by CoinGecko</a>
          </span>
          <span>Source: ${escapeHtml(data.source)} · Updated: ${escapeHtml(data.updated_at)}</span>
        </div>
      </article>
    `;
  }

  async function runCheck(rawInput, forceAddressEndpoint = false) {
    const query = (rawInput || "").trim();
    if (!query) {
      clipboardNote.textContent = "Enter a token contract address or symbol.";
      return;
    }

    setActiveChip(query);
    renderLoading(query);

    const endpoint =
      forceAddressEndpoint || isLikelyAddress(query)
        ? `/api/check?address=${encodeURIComponent(query)}`
        : `/api/check/${encodeURIComponent(query)}`;

    try {
      const response = await fetch(endpoint);
      const payload = await response.json();

      if (!response.ok) {
        renderNotFound(
          query,
          payload.detail || "No verdict available for this token yet."
        );
        return;
      }

      setActiveChip(payload.address || payload.symbol);
      renderVerdict(payload);
    } catch (err) {
      renderNotFound(
        query,
        "Unable to reach the PreSwap Check backend. Make sure FastAPI is running."
      );
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    clipboardNote.textContent = "";
    runCheck(tokenInput.value);
  });

  pasteBtn.addEventListener("click", async () => {
    clipboardNote.textContent = "";
    if (!navigator.clipboard || !navigator.clipboard.readText) {
      clipboardNote.textContent = "Clipboard access unavailable in this browser — paste manually with Ctrl+V / Cmd+V.";
      tokenInput.focus();
      return;
    }

    try {
      const text = (await navigator.clipboard.readText()).trim();
      if (!text) {
        clipboardNote.textContent = "Clipboard is empty.";
        return;
      }
      tokenInput.value = text;
      runCheck(text);
    } catch {
      clipboardNote.textContent = "Clipboard permission denied — paste directly into the input box.";
      tokenInput.focus();
    }
  });

  // Boot
  renderWatchlist();
  const params = new URLSearchParams(window.location.search);
  const initialQuery = params.get("address") || params.get("symbol") || "VIRTUAL";
  const initialWatch = WATCHLIST.find(
    (item) =>
      item.symbol.toLowerCase() === initialQuery.toLowerCase() ||
      item.address.toLowerCase() === initialQuery.toLowerCase()
  );
  tokenInput.value = initialWatch ? initialWatch.address : initialQuery;
  runCheck(tokenInput.value, Boolean(initialWatch));
})();