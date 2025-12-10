"""
casino_fraud_model_train.py
-------------------------------------
Merges legit + fraud simulated data,
builds features per user,
and trains a simple fraud classifier.

Inputs:
  - accounts_legit.json
  - transactions_legit.json
  - bets_legit.jsonl
  - accounts_fraud.json
  - transactions_fraud.json
  - bets_fraud.jsonl

Outputs:
  - combined_accounts.csv (feature table)
  - trained_model.pkl (saved classifier)
  - metrics.json (evaluation report)
"""

import json, pandas as pd, numpy as np, joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from pathlib import Path

# ----------------------------
# CONFIG
# ----------------------------
DATA_DIR = Path(".")
MODEL_PATH = DATA_DIR / "trained_model.pkl"
FEATURE_CSV = DATA_DIR / "combined_accounts.csv"

# ----------------------------
# LOAD AND MERGE DATASETS
# ----------------------------
def load_json(path):
    with open(path, "r") as f:
        return json.load(f)

def load_jsonl(path):
    with open(path, "r") as f:
        return [json.loads(line) for line in f]

def load_datasets():
    legit_acc = load_json("accounts_legit.json")
    fraud_acc = load_json("accounts_fraud.json")
    accounts = legit_acc + fraud_acc

    legit_tx = load_json("transactions_legit.json")
    fraud_tx = load_json("transactions_fraud.json")
    transactions = legit_tx + fraud_tx

    legit_bets = load_jsonl("bets_legit.jsonl")
    fraud_bets = load_jsonl("bets_fraud.jsonl")
    bets = legit_bets + fraud_bets

    return accounts, transactions, bets

# ----------------------------
# FEATURE ENGINEERING
# ----------------------------
def build_feature_table(accounts, transactions, bets):
    df_acc = pd.DataFrame(accounts)
    df_tx = pd.DataFrame(transactions)
    df_bets = pd.DataFrame(bets)

    # Flatten nested bet data
    bets_flat = pd.json_normalize(df_bets["data"])
    bets_flat["user_id"] = df_bets["user_id"]
    bets_flat["label"] = df_bets["label"]

    # Transaction-level aggregations
    tx_agg = df_tx.groupby("user_id").agg({
        "amount": ["sum", "mean", "count"],
    })
    tx_agg.columns = ["tx_total_amt", "tx_avg_amt", "tx_count"]
    tx_agg = tx_agg.reset_index()

    # Bet-level aggregations
    bet_agg = bets_flat.groupby("user_id").agg({
        "amount": ["sum", "mean", "count", "std"],
        "payout": ["sum", "mean"],
        "won": ["mean"]
    })
    bet_agg.columns = [
        "bet_total_amt", "bet_avg_amt", "bet_count", "bet_std_amt",
        "bet_total_payout", "bet_avg_payout", "win_rate"
    ]
    bet_agg = bet_agg.reset_index()

    # Merge all
    df = df_acc.merge(tx_agg, on="user_id", how="left").merge(bet_agg, on="user_id", how="left")

    # Replace NaN
    df = df.fillna(0)

    # Label encoding
    df["label_num"] = df["label"].apply(lambda x: 1 if x == "fraud" else 0)

    # Simple derived features
    df["net_gain"] = df["final_balance"] - df["initial_deposit"]
    df["bet_to_deposit_ratio"] = np.where(df["initial_deposit"] > 0, df["bet_total_amt"] / df["initial_deposit"], 0)
    df["withdraw_to_deposit_ratio"] = np.where(df["initial_deposit"] > 0, df["total_withdrawn"] / df["initial_deposit"], 0)
    df["win_rate"] = df["win_rate"].fillna(0)

    # Final cleaned dataframe
    df_final = df[[
        "user_id", "initial_deposit", "total_withdrawn", "final_balance",
        "bets_placed", "bet_total_amt", "bet_avg_amt", "bet_std_amt", "bet_total_payout",
        "win_rate", "bet_to_deposit_ratio", "withdraw_to_deposit_ratio", "net_gain",
        "tx_total_amt", "tx_avg_amt", "tx_count", "label_num"
    ]]

    return df_final

# ----------------------------
# MODEL TRAINING
# ----------------------------
def train_model(df):
    X = df.drop(columns=["user_id", "label_num"])
    y = df["label_num"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        class_weight="balanced",
        random_state=42
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print("\n📊 Classification Report:\n")
    print(classification_report(y_test, y_pred, target_names=["Legit", "Fraud"]))
    print("\nConfusion Matrix:\n", confusion_matrix(y_test, y_pred))

    joblib.dump(model, MODEL_PATH)
    print(f"\n✅ Model saved to {MODEL_PATH}")

    # Export feature CSV
    df.to_csv(FEATURE_CSV, index=False)
    print(f"📁 Features exported to {FEATURE_CSV}")

# ----------------------------
# MAIN
# ----------------------------
def main():
    accounts, transactions, bets = load_datasets()
    df_features = build_feature_table(accounts, transactions, bets)
    train_model(df_features)

if __name__ == "__main__":
    main()
