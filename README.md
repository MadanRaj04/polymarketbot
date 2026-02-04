# Polymarket Trader Tracker

Local Flask dashboard that tracks Polymarket trades for specific traders. A background poller fetches trades every minute and stores them in a SQLite database. The web UI shows trader profiles and recent trades.

## Prerequisites

- Python 3.10+

## Setup

```bash
cd /workspace/polymarketbot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configure traders

Edit `config/traders.json` to include the trader addresses and profile metadata you want to track:

```json
{
  "traders": [
    {
      "address": "0xabc...",
      "username": "example",
      "profile_pic_url": "https://...",
      "bio": "Short bio"
    }
  ]
}
```

## Run the trade poller

The poller hits the Polymarket CLOB API every minute and stores results in `polymarket.sqlite3`.

```bash
source .venv/bin/activate
python fetch_trades.py
```

You can adjust the polling interval or API URL with environment variables:

```bash
POLL_INTERVAL_SECONDS=30 POLYMARKET_TRADES_API=https://clob.polymarket.com/trades python fetch_trades.py
```

## Run the web app

In a separate terminal:

```bash
source .venv/bin/activate
python app.py
```

Open `http://localhost:5000` in your browser.

## Notes

- Trades are pulled from `https://clob.polymarket.com/trades` using the trader address.
- If the API is unavailable, the poller logs the error and continues.
