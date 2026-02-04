import os
import sqlite3
from pathlib import Path
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

from db import init_db

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / os.getenv("POLYMARKET_DB", "polymarket.sqlite3")

app = Flask(__name__)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/traders")
def api_traders():
    conn = get_db_connection()
    traders = conn.execute(
        """
        SELECT address, username, profile_pic_url, bio
        FROM traders
        ORDER BY username COLLATE NOCASE
        """
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in traders])


@app.route("/api/trades")
def api_trades():
    address = request.args.get("address")
    conn = get_db_connection()
    if address:
        trades = conn.execute(
            """
            SELECT trade_id, trader_address, market, outcome, side, price, size, timestamp
            FROM trades
            WHERE trader_address = ?
            ORDER BY timestamp DESC
            LIMIT 200
            """,
            (address,),
        ).fetchall()
    else:
        trades = conn.execute(
            """
            SELECT trade_id, trader_address, market, outcome, side, price, size, timestamp
            FROM trades
            ORDER BY timestamp DESC
            LIMIT 200
            """
        ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in trades])


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
