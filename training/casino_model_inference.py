"""
casino_model_inference.py
-------------------------------------
Loads trained fraud detection model and runs inference on
unlabeled simulated user data.

Inputs:
  - trained_model.pkl
  - casino_transactions_unlabeled.json

Outputs:
  - model_predictions.json
  - model_predictions.csv
"""

import json, joblib, numpy as np, pandas as pd
from pathlib import Path

# ----------------------------
# CONFIG
# ----------------------------
MODEL_PATH = Path("trained_model.pkl")
UNLABELED_PATH = Path("casino_transactions_unlabeled.json")
OUTPUT_JSON = Path("model_predictions.json")
OUTPUT_CSV = Path("model_predictions.csv")

# ----------------------------
# LOAD MODEL & DATA
# ----------------------------
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("❌ trained_model.pkl not found! Train the model first.")
    return joblib.load(MODEL_PATH)

def load_unlabeled_data():
    if not UNLABELED_PATH.exists():
        raise FileNotFoundError("❌ casino_transactions_unlabeled.json not found! Generate it using the mixed simulator.")
    with open(UNLABELED_PATH, "r") as f:
        return json.load(f)

# ----------------------------
# FEATURE ENGINEERING (same as training)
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

        # Derived ratios
        bet_to_deposit_ratio = total_bet / initial_deposit if initial_deposit > 0 else 0
        withdraw_to_deposit_ratio = total_withdrawn / initial_deposit if initial_deposit > 0 else 0
        net_gain = final_balance - initial_deposit

        # Flatten deposit info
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
# PREDICT
# ----------------------------
def predict_and_save(model, df):
    X = df.drop(columns=["user_id"])
    preds = model.predict(X)
    probs = model.predict_proba(X)[:, 1]  # probability of fraud

    df["predicted_label"] = ["fraud" if p == 1 else "legit" for p in preds]
    df["fraud_probability"] = np.round(probs, 3)

    results = df[["user_id", "predicted_label", "fraud_probability"]].to_dict(orient="records")

    with open(OUTPUT_JSON, "w") as f:
        json.dump(results, f, indent=2)
    df.to_csv(OUTPUT_CSV, index=False)

    print(f"✅ Predictions saved to {OUTPUT_JSON} and {OUTPUT_CSV}")
    print("\n📊 All predictions:\n", df[["user_id", "predicted_label", "fraud_probability"]])


# ----------------------------
# MAIN
# ----------------------------
def main():
    print("🔍 Loading model and unlabeled data...")
    model = load_model()
    users = load_unlabeled_data()

    print(f"📦 Loaded {len(users)} user sessions.")
    df_features = extract_features(users)

    print("🧠 Running inference...")
    predict_and_save(model, df_features)

if __name__ == "__main__":
    main()
