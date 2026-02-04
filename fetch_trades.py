import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

from db import get_connection, init_db

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
TRADERS_CONFIG = BASE_DIR / "config" / "traders.json"
API_BASE_URL = os.getenv("POLYMARKET_TRADES_API", "https://clob.polymarket.com/trades")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "15"))


def load_traders():
    if not TRADERS_CONFIG.exists():
        raise FileNotFoundError(
            f"Missing traders config at {TRADERS_CONFIG}. Create it based on config/traders.json."
        )
    with TRADERS_CONFIG.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload.get("traders", [])


def upsert_trader(conn, trader):
    conn.execute(
        """
        INSERT INTO traders (address, username, profile_pic_url, bio)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(address) DO UPDATE SET
            username=excluded.username,
            profile_pic_url=excluded.profile_pic_url,
            bio=excluded.bio
        """,
        (
            trader["address"],
            trader.get("username", trader["address"][:6]),
            trader.get("profile_pic_url"),
            trader.get("bio"),
        ),
    )


def normalize_trade(raw, trader_address):
    trade_id = str(raw.get("id") or raw.get("trade_id") or raw.get("hash") or "")
    if not trade_id:
        trade_id = f"{trader_address}-{raw.get('timestamp', '')}-{raw.get('price', '')}-{raw.get('size', '')}"
    timestamp = raw.get("timestamp") or raw.get("time")
    if isinstance(timestamp, (int, float)):
        timestamp = datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()
    return {
        "trade_id": trade_id,
        "trader_address": trader_address,
        "market": raw.get("market") or raw.get("market_title") or raw.get("market_id"),
        "outcome": raw.get("outcome") or raw.get("side"),
        "side": raw.get("side"),
        "price": float(raw.get("price")) if raw.get("price") is not None else None,
        "size": float(raw.get("size")) if raw.get("size") is not None else None,
        "timestamp": timestamp,
    }


def fetch_trades_for_trader(trader_address):
    response = requests.get(
        API_BASE_URL,
        params={"trader": trader_address, "limit": 50},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict):
        return payload.get("data", []) or payload.get("trades", []) or []
    return payload


def store_trades(conn, trades):
    for trade in trades:
        conn.execute(
            """
            INSERT OR IGNORE INTO trades
            (trade_id, trader_address, market, outcome, side, price, size, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trade["trade_id"],
                trade["trader_address"],
                trade.get("market"),
                trade.get("outcome"),
                trade.get("side"),
                trade.get("price"),
                trade.get("size"),
                trade.get("timestamp"),
            ),
        )


def poll_once():
    init_db()
    traders = load_traders()
    if not traders:
        print("No traders configured. Add entries in config/traders.json")
        return
    conn = get_connection()
    try:
        for trader in traders:
            address = trader.get("address")
            if not address:
                continue
            upsert_trader(conn, trader)
            try:
                raw_trades = fetch_trades_for_trader(address)
            except requests.RequestException as exc:
                print(f"Failed to fetch trades for {address}: {exc}")
                continue
            normalized = [normalize_trade(raw, address) for raw in raw_trades]
            store_trades(conn, normalized)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    print("Starting Polymarket trade poller...")
    while True:
        poll_once()
        time.sleep(POLL_INTERVAL)
