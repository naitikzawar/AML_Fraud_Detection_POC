import json
import asyncio
import time
import requests
from pathlib import Path
from model_utils import ModelManager

DATA_PATH = Path(__file__).parent / "casino_transactions_unlabeled.json"
BOT_TOKEN = "8555639174:AAGThHLwm5QuYqov0SJP34OcqyAl7FrVNCw"
CHAT_ID = "-5033122980"

class SimulationManager:
    def __init__(self):
        self.is_running = False
        self.users = []
        self.current_index = 0
        self.model_manager = ModelManager()
        self.flagged_users = {}  # user_id -> user_data
        self.processed_count = 0
        self.load_data()

    def load_data(self):
        if DATA_PATH.exists():
            with open(DATA_PATH, "r") as f:
                self.users = json.load(f)
            print(f"✅ Loaded {len(self.users)} users for simulation.")
        else:
            print(f"❌ Data file not found at {DATA_PATH}")

    def start(self):
        self.is_running = True
        self.current_index = 0
        self.processed_count = 0
        self.flagged_users = {}

    def stop(self):
        self.is_running = False

    async def stream_transactions(self):
        while self.is_running and self.current_index < len(self.users):
            user = self.users[self.current_index]
            self.current_index += 1
            self.processed_count += 1

            # Predict
            label, prob = self.model_manager.predict(user)
            
            # Logic: Auto-approve legit, Flag fraud
            status = "approved"
            if label == "fraud" and prob > 0.65: # Threshold
                status = "flagged"
                self.flagged_users[user["user_id"]] = {
                    **user,
                    "fraud_probability": prob,
                    "review_status": "pending"
                }
                # Send Telegram Alert
                self.send_telegram_alert(user, prob)

            result = {
                **user,  # Include all user data (bets, transactions, etc.)
                "status": status,
                "fraud_prob": prob,
                "timestamp": time.time()
            }

            yield result
            
            # Simulate delay
            await asyncio.sleep(1) 

    def send_telegram_alert(self, user_info, prob):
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

    def get_flagged_user(self, user_id):
        return self.flagged_users.get(user_id)

    def review_user(self, user_id, action):
        if user_id in self.flagged_users:
            self.flagged_users[user_id]["review_status"] = action
            return True
        return False

    def get_stats(self):
        return {
            "total_processed": self.processed_count,
            "flagged_count": len(self.flagged_users),
            "pending_review": sum(1 for u in self.flagged_users.values() if u["review_status"] == "pending")
        }
