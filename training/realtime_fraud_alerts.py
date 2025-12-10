"""
realtime_fraud_alerts.py
-------------------------------------
Streams unlabeled user data through a trained AML/Fraud model
and sends Telegram alerts for any detected frauds.

Requirements:
    pip install pandas joblib requests

Config:
    - BOT_TOKEN: Telegram bot token
    - CHAT_ID: Telegram channel or group chat ID
"""

import time
import json
import joblib
import pandas as pd
import numpy as np
import requests
from pathlib import Path

# ----------------------------
# CONFIG
# ----------------------------
MODEL_PATH = Path("trained_model.pkl")
DATA_PATH = Path("casino_transactions_unlabeled.json")

BOT_TOKEN = "8555639174:AAGThHLwm5QuYqov0SJP34OcqyAl7FrVNCw"
CHAT_ID = "-5033122980"

STREAM_INTERVAL = 1  # seconds between users

# ----------------------------
# TELEGRAM ALERT FUNCTION
# ----------------------------
def send_telegram_alert(user_info, prob):
    """Send fraud alert message to Telegram channel."""
    msg = (
        f"🚨 <b>FRAUD ALERT DETECTED!</b>\n\n"
        f"<b>User ID:</b> <code>{user_info['user_id']}</code>\n"
        f"<b>Country:</b> {user_info.get('country', 'N/A')}\n"
        f"<b>Initial Deposit:</b> {user_info.get('initial_deposit', 0):,.2f} {user_info.get('currency', 'ZAR')}\n"
        f"<b>Total Withdrawn:</b> {user_info.get('total_withdrawn', 0):,.2f}\n"
        f"<b>Bets Placed:</b> {user_info.get('bets_placed', 0)}\n"
        f"<b>Final Balance:</b> {user_info.get('final_balance', 0):,.2f}\n\n"
        f"<b>Fraud Probability:</b> {prob*100:.1f}%\n"
        f"<i>Detected in real time by AML model.</i>"
    )
    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"},
            timeout=10,
            verify=False
        )
        print(f"✅ Alert sent for {user_info['user_id']}")
    except Exception as e:
        print(f"❌ Failed to send alert: {e}")

# ----------------------------
# FEATURE ENGINEERING (same as model training)
# ----------------------------
def extract_features(users):
    rows = []
    for user in users:
        bets = user.get("bets", [])
        tx = user.get("transactions", {})

        bet_amounts = [b["amount"] for b in bets] if bets else [0]
        payouts = [b["payout"] for b in bets] if bets else [0]
        wins = [1 if b["payout"] > 0 else 0 for b in bets] if bets else [0]

        total_bet = np.sum(bet_amounts)
        avg_bet = np.mean(bet_amounts)
        std_bet = np.std(bet_amounts)
        total_payout = np.sum(payouts)
        win_rate = np.mean(wins)

        initial_deposit = user.get("initial_deposit", 0)
        total_withdrawn = user.get("total_withdrawn", 0)
        final_balance = user.get("final_balance", 0)
        bets_placed = user.get("bets_placed", 0)

        bet_to_deposit_ratio = total_bet / initial_deposit if initial_deposit > 0 else 0
        withdraw_to_deposit_ratio = total_withdrawn / initial_deposit if initial_deposit > 0 else 0
        net_gain = final_balance - initial_deposit

        if isinstance(tx.get("deposit"), list):
            total_deposit_tx = sum(d.get("amount", 0) for d in tx["deposit"] if d.get("status") == "success")
            tx_count = len(tx["deposit"])
        else:
            total_deposit_tx = tx.get("deposit", {}).get("amount", initial_deposit)
            tx_count = 1

        avg_tx = total_deposit_tx / tx_count if tx_count > 0 else 0

        rows.append({
            "user_id": user["user_id"],
            "initial_deposit": initial_deposit,
            "total_withdrawn": total_withdrawn,
            "final_balance": final_balance,
            "bets_placed": bets_placed,
            "bet_total_amt": total_bet,
            "bet_avg_amt": avg_bet,
            "bet_std_amt": std_bet,
            "bet_total_payout": total_payout,
            "win_rate": win_rate,
            "bet_to_deposit_ratio": bet_to_deposit_ratio,
            "withdraw_to_deposit_ratio": withdraw_to_deposit_ratio,
            "net_gain": net_gain,
            "tx_total_amt": total_deposit_tx,
            "tx_avg_amt": avg_tx,
            "tx_count": tx_count,
        })

    df = pd.DataFrame(rows)
    df = df.fillna(0)
    return df

# ----------------------------
# MAIN REAL-TIME SIMULATION
# ----------------------------
def main():
    print("🧠 Loading model and unlabeled dataset...")
    model = joblib.load(MODEL_PATH)

    with open(DATA_PATH, "r") as f:
        all_users = json.load(f)

    print(f"📦 Streaming {len(all_users)} users with {STREAM_INTERVAL}s interval...")

    for user in all_users:
        df_user = extract_features([user])
        X = df_user.drop(columns=["user_id"])
        pred = model.predict(X)[0]
        prob = model.predict_proba(X)[0, 1]

        label = "fraud" if pred == 1 else "legit"
        print(f"User {user['user_id']} → {label.upper()} (prob={prob:.2f})")

        if label == "fraud" and prob > 0.75:
            send_telegram_alert(user, prob)

        time.sleep(STREAM_INTERVAL)

    print("✅ Streaming complete.")

if __name__ == "__main__":
    main()
