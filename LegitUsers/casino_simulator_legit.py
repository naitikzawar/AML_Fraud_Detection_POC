"""
casino_simulator_legit_v2.py
-------------------------------------
Simulates legitimate user activity on an online casino platform.

✅ Behavior:
- Legitimate player lifecycle:
  Register → Deposit → Bet → Optional Withdraw
- Realistic deposits (ZAR 1,000–50,000)
- Mix of bets on low/high odds games
- Random win/loss patterns
- Some users withdraw; some keep balance
- Currency fixed to ZAR for consistency with fraud dataset

📦 Output:
  - accounts_legit.json / .csv
  - transactions_legit.json / .csv
  - bets_legit.jsonl / .csv
All labeled as "legit".

-------------------------------------
CONFIG OPTIONS:
  - N_USERS, MAX_DAYS, BETS_PER_USER
  - MIN_DEPOSIT, MAX_DEPOSIT
  - WITHDRAW_PROBABILITY
  - CURRENCY
Run: python casino_simulator_legit_v2.py
"""

import uuid, random, json, csv, hashlib
from datetime import datetime, timedelta

# ----------------------------
# CONFIGURATION
# ----------------------------
N_USERS = 50
MAX_DAYS = 10
BETS_PER_USER = 200
MIN_DEPOSIT = 1000
MAX_DEPOSIT = 50000
WITHDRAW_PROBABILITY = 0.6
CURRENCY = "ZAR"

OUTPUT_JSONL = True
EXPORT_CSV = True
SEED = 42

START_DATE = datetime.utcnow() - timedelta(days=MAX_DAYS)
random.seed(SEED)

# ----------------------------
# GAME DEFINITIONS
# ----------------------------
GAMES = {
    "Limbo": {"win_prob": 0.48, "payout_on_win": 2.0},
    "Dice": {"win_prob": 0.49, "payout_on_win": 1.95},
    "Plinko": {"win_prob": 0.45, "payout_on_win": 3.0},
    "Blackjack": {"win_prob": 0.42, "payout_on_win": 2.4},
    "Baccarat": {"win_prob": 0.44, "payout_on_win": 2.0},
    "High-Lo": {"win_prob": 0.47, "payout_on_win": 2.0},
    "Pump": {"win_prob": 0.35, "payout_on_win": 5.0},
    "Crash": {"win_prob": 0.4, "payout_on_win": 3.0},
    "Bars": {"win_prob": 0.46, "payout_on_win": 2.5},
    "Tarot": {"win_prob": 0.5, "payout_on_win": 1.8},
}

# ----------------------------
# HELPERS
# ----------------------------
def epoch_ms(dt): return int(dt.timestamp() * 1000)
def rand_ip(): return f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}/32"
def server_seed_hash(seed): return hashlib.sha256(seed.encode()).hexdigest()

# ----------------------------
# USER PROFILE GENERATION
# ----------------------------
def make_user_profiles(n):
    profiles = []
    for _ in range(n):
        uid = str(uuid.uuid4())
        created = START_DATE - timedelta(days=random.randint(1, 365))
        profiles.append({
            "user_id": uid,
            "created_at": epoch_ms(created),
            "country": random.choice(["ZA", "NG", "GB", "IN", "US"]),
            "device": random.choice(["desktop", "mobile"]),
            "ip": rand_ip(),
            "currency": CURRENCY,
            "kyc": True,
            "label": "legit"
        })
    return profiles

# ----------------------------
# DEPOSIT / WITHDRAW SIMULATION
# ----------------------------
def generate_deposit_tx(user, t):
    amt = round(random.uniform(MIN_DEPOSIT, MAX_DEPOSIT), 2)
    return {
        "id": str(uuid.uuid4()),
        "type": "deposit",
        "user_id": user["user_id"],
        "amount": amt,
        "currency": user["currency"],
        "method": random.choice(["card", "bank", "paypal"]),
        "status": "success",  # consistent with fraud dataset
        "created_at": t.isoformat() + "Z",
        "label": "legit"
    }

def generate_withdraw_tx(user, t, balance):
    amt = round(random.uniform(balance * 0.2, balance * 0.9), 2)
    return {
        "id": str(uuid.uuid4()),
        "type": "withdraw",
        "user_id": user["user_id"],
        "amount": amt,
        "currency": user["currency"],
        "method": random.choice(["bank", "paypal"]),
        "dest_account": "acc_" + uuid.uuid4().hex[:10],
        "status": "success",
        "created_at": t.isoformat() + "Z",
        "label": "legit"
    }

# ----------------------------
# BET SIMULATION
# ----------------------------
def simulate_bets(user, start_time, balance):
    bets = []
    t = start_time
    current_balance = balance

    for _ in range(BETS_PER_USER):
        if current_balance <= 0:
            break

        game = random.choice(list(GAMES.keys()))
        bet_amount = round(random.uniform(1, min(50, current_balance)), 2)
        odds = random.choice([1.2, 1.5, 2.0, 3.0, 5.0])  # low & high odds
        win_prob = min(0.95, 1 / odds + 0.05)
        win = random.random() < win_prob
        payout = round(bet_amount * odds if win else 0, 2)
        current_balance = current_balance - bet_amount + payout
        t += timedelta(seconds=random.randint(5, 120))

        bets.append({
            "id": str(uuid.uuid4()),
            "user_id": user["user_id"],
            "data": {
                "type": "casino",
                "amount": bet_amount,
                "payout": payout,
                "currency": user["currency"],
                "gameName": game,
                "odds": odds,
                "won": win,
                "balance_after": round(current_balance, 2),
                "createdAt": epoch_ms(t),
                "ip": user["ip"],
                "serverSeedHash": server_seed_hash(user["user_id"])
            },
            "created_at": t.isoformat() + "Z",
            "label": "legit"
        })
    return bets, current_balance

# ----------------------------
# MAIN GENERATOR
# ----------------------------
def main():
    profiles = make_user_profiles(N_USERS)
    accounts, transactions, bets = [], [], []

    for user in profiles:
        dep_time = START_DATE + timedelta(seconds=random.random() * MAX_DAYS * 24 * 3600)
        deposit = generate_deposit_tx(user, dep_time)
        balance = deposit["amount"]
        transactions.append(deposit)

        user_bets, remaining_balance = simulate_bets(user, dep_time + timedelta(minutes=5), balance)
        bets.extend(user_bets)

        total_withdrawn = 0.0
        if random.random() < WITHDRAW_PROBABILITY and remaining_balance > 100:
            wd_time = dep_time + timedelta(hours=random.randint(12, 72))
            withdraw = generate_withdraw_tx(user, wd_time, remaining_balance)
            transactions.append(withdraw)
            total_withdrawn = withdraw["amount"]
            remaining_balance -= withdraw["amount"]

        accounts.append({
            "user_id": user["user_id"],
            "country": user["country"],
            "currency": user["currency"],
            "kyc": user["kyc"],
            "initial_deposit": deposit["amount"],
            "total_withdrawn": round(total_withdrawn, 2),
            "final_balance": round(remaining_balance, 2),
            "bets_placed": len(user_bets),
            "fraud_scenario": "none",  # to align with fraud dataset
            "label": "legit"
        })

    # ----------------------------
    # OUTPUT FILES
    # ----------------------------
    if OUTPUT_JSONL:
        with open("bets_legit.jsonl", "w") as f:
            for b in bets:
                f.write(json.dumps(b) + "\n")
        with open("transactions_legit.json", "w") as f:
            json.dump(transactions, f, indent=2)
        with open("accounts_legit.json", "w") as f:
            json.dump(accounts, f, indent=2)
        print(f"✅ Generated {len(accounts)} legit accounts, {len(transactions)} transactions, {len(bets)} bets")

    if EXPORT_CSV:
        with open("bets_legit.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "amount", "payout", "game", "odds", "currency", "label"])
            for b in bets:
                d = b["data"]
                writer.writerow([b["user_id"], d["amount"], d["payout"], d["gameName"], d["odds"], d["currency"], b["label"]])

        with open("transactions_legit.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "type", "amount", "currency", "method", "status", "created_at", "label"])
            for tx in transactions:
                writer.writerow([tx["user_id"], tx["type"], tx["amount"], tx["currency"], tx["method"], tx["status"], tx["created_at"], tx["label"]])

        with open("accounts_legit.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "country", "currency", "kyc", "initial_deposit", "total_withdrawn", "final_balance", "bets_placed", "fraud_scenario", "label"])
            for a in accounts:
                writer.writerow([a["user_id"], a["country"], a["currency"], a["kyc"], a["initial_deposit"], a["total_withdrawn"], a["final_balance"], a["bets_placed"], a["fraud_scenario"], a["label"]])

        print("📊 CSV exports: bets_legit.csv, transactions_legit.csv, accounts_legit.csv")

if __name__ == "__main__":
    main()
