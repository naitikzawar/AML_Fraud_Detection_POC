import joblib
import pandas as pd
import numpy as np
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "trained_model.pkl"

class ModelManager:
    def __init__(self):
        self.model = None
        self.load_model()

    def load_model(self):
        if MODEL_PATH.exists():
            self.model = joblib.load(MODEL_PATH)
            print("✅ Model loaded successfully.")
        else:
            print(f"❌ Model not found at {MODEL_PATH}")

    def predict(self, user_data):
        if not self.model:
            return "unknown", 0.0
        
        df = self.extract_features([user_data])
        X = df.drop(columns=["user_id"])
        
        # Handle case where model expects specific columns
        # For now assuming the model was trained on the exact output of extract_features
        try:
            pred = self.model.predict(X)[0]
            prob = self.model.predict_proba(X)[0, 1]
            return ("fraud" if pred == 1 else "legit"), prob
        except Exception as e:
            print(f"Prediction error: {e}")
            return "error", 0.0

    def extract_features(self, users):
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
