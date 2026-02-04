const traderCards = document.getElementById("trader-cards");
const tradeTable = document.getElementById("trade-table");

let selectedAddress = null;

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

function renderTraders(traders) {
  traderCards.innerHTML = "";
  if (traders.length === 0) {
    traderCards.innerHTML = "<p class=\"empty-state\">No traders configured yet.</p>";
    return;
  }

  traders.forEach((trader, index) => {
    const card = document.createElement("div");
    card.className = "trader-card";
    if (index === 0 && !selectedAddress) {
      selectedAddress = trader.address;
    }
    if (trader.address === selectedAddress) {
      card.classList.add("active");
    }

    card.innerHTML = `
      <img src="${trader.profile_pic_url || "https://via.placeholder.com/80"}" alt="${trader.username}" />
      <div>
        <h3>${trader.username}</h3>
        <p>${trader.address}</p>
        <p>${trader.bio || ""}</p>
      </div>
    `;
    card.addEventListener("click", () => {
      selectedAddress = trader.address;
      document.querySelectorAll(".trader-card").forEach((el) => el.classList.remove("active"));
      card.classList.add("active");
      loadTrades();
    });
    traderCards.appendChild(card);
  });
}

function renderTrades(trades) {
  if (trades.length === 0) {
    tradeTable.innerHTML = "<p class=\"empty-state\">No trades found yet. Wait for the poller to fetch data.</p>";
    return;
  }

  const rows = trades
    .map(
      (trade) => `
      <tr>
        <td>${trade.market || ""}</td>
        <td>${trade.outcome || ""}</td>
        <td>${trade.side || ""}</td>
        <td>${trade.price ?? ""}</td>
        <td>${trade.size ?? ""}</td>
        <td>${trade.timestamp || ""}</td>
      </tr>
    `
    )
    .join("");

  tradeTable.innerHTML = `
    <table class="table">
      <thead>
        <tr>
          <th>Market</th>
          <th>Outcome</th>
          <th>Side</th>
          <th>Price</th>
          <th>Size</th>
          <th>Time</th>
        </tr>
      </thead>
      <tbody>
        ${rows}
      </tbody>
    </table>
  `;
}

async function loadTraders() {
  try {
    const traders = await fetchJson("/api/traders");
    renderTraders(traders);
  } catch (error) {
    traderCards.innerHTML = `<p class=\"empty-state\">${error.message}</p>`;
  }
}

async function loadTrades() {
  if (!selectedAddress) {
    tradeTable.innerHTML = "<p class=\"empty-state\">Select a trader to view trades.</p>";
    return;
  }
  try {
    const trades = await fetchJson(`/api/trades?address=${selectedAddress}`);
    renderTrades(trades);
  } catch (error) {
    tradeTable.innerHTML = `<p class=\"empty-state\">${error.message}</p>`;
  }
}

async function init() {
  await loadTraders();
  await loadTrades();
  setInterval(loadTrades, 30000);
}

init();
