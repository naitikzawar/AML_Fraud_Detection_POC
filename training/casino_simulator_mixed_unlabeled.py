"""
casino_simulator_mixed_unlabeled_v2.py
-------------------------------------
Simulates a mix of legitimate and fraudulent user activity
for testing trained AML / fraud detection models.

✅ Behavior:
- Combines legit + fraud patterns in one unified dataset.
- Generates complete user journeys: registration, deposits, bets, withdrawals.
- Outputs one unlabeled JSON file ready for inference testing.

📦 Output:
  - casino_transactions_unlabeled.json (complete combined dataset)
  - casino_transactions_unlabeled.csv (optional summary)

-------------------------------------
CONFIG OPTIONS:
  - N_LEGIT_USERS
  - N_FRAUD_USERS
  - MAX_DAYS
  - CURRENCY
-------------------------------------
"""

import uuid, random, json, csv, hashlib
from datetime import datetime, timedelta

# ----------------------------
# CONFIGURATION
# ----------------------------
N_LEGIT_USERS = 60
N_FRAUD_USERS = 10
MAX_DAYS = 8
CURRENCY = "ZAR"

OUTPUT_JSON = True
EXPORT_CSV = False
SEED = 418

START_DATE = datetime.utcnow() - timedelta(days=MAX_DAYS)
random.seed(SEED)

# ----------------------------
# COMMON HELPERS
# ----------------------------
def epoch_ms(dt): return int(dt.timestamp() * 1000)
def rand_ip(): return f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}/32"
def server_seed_hash(seed): return hashlib.sha256(seed.encode()).hexdigest()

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

LOW_ODDS_GAMES = ["Baccarat", "Blackjack", "Dice", "High-Lo", "Limbo"]

# ----------------------------
# LEGITIMATE USER BEHAVIOR
# ----------------------------
def simulate_legit_user():
    uid = str(uuid.uuid4())
    dep_time = START_DATE + timedelta(seconds=random.random() * MAX_DAYS * 24 * 3600)
    deposit_amt = round(random.uniform(1000, 50000), 2)
    balance = deposit_amt
    remaining_balance = balance
    total_withdrawn = 0.0
    ip = rand_ip()

    # Bets
    bets = []
    t = dep_time + timedelta(minutes=5)
    for _ in range(random.randint(100, 200)):
        if remaining_balance <= 0:
            break
        game = random.choice(list(GAMES.keys()))
        bet_amount = round(random.uniform(1, min(50, remaining_balance)), 2)
        odds = random.choice([1.2, 1.5, 2.0, 3.0, 5.0])
        win_prob = min(0.95, 1 / odds + 0.05)
        win = random.random() < win_prob
        payout = round(bet_amount * odds if win else 0, 2)
        remaining_balance = remaining_balance - bet_amount + payout
        t += timedelta(seconds=random.randint(5, 60))
        bets.append({
            "type": "casino",
            "amount": bet_amount,
            "payout": payout,
            "game": game,
            "odds": odds,
            "won": win,
            "created_at": t.isoformat() + "Z",
        })

    # Withdraw (60% users)
    has_withdraw = random.random() < 0.6
    if has_withdraw and remaining_balance > 100:
        wd_time = t + timedelta(hours=random.randint(12, 48))
        withdraw_amt = round(random.uniform(remaining_balance * 0.2, remaining_balance * 0.9), 2)
        total_withdrawn = withdraw_amt
        remaining_balance -= withdraw_amt
    else:
        withdraw_amt = 0

    return {
        "user_id": uid,
        "country": random.choice(["ZA", "NG", "GB", "IN", "US"]),
        "currency": CURRENCY,
        "kyc": True,
        "ip": ip,
        "initial_deposit": deposit_amt,
        "total_withdrawn": total_withdrawn,
        "final_balance": round(remaining_balance, 2),
        "bets_placed": len(bets),
        "transactions": {
            "deposit": {"amount": deposit_amt, "method": random.choice(["card", "bank", "paypal"]), "status": "success"},
            "withdraw": withdraw_amt,
        },
        "bets": bets
    }

# ----------------------------
# FRAUDULENT USER BEHAVIOR
# ----------------------------
def simulate_fraud_user():
    uid = str(uuid.uuid4())
    start_time = START_DATE + timedelta(seconds=random.random() * MAX_DAYS * 24 * 3600)
    scenario = random.choice([1, 2, 3])
    ip = rand_ip()

    deposits = []
    if scenario == 1:
        for _ in range(random.randint(2, 4)):
            deposits.append({"amount": round(random.uniform(1000, 50000), 2), "status": "failed"})
        deposits.append({"amount": round(random.uniform(10000, 100000), 2), "status": "success"})
    elif scenario == 2:
        deposits.append({"amount": round(random.uniform(50000, 1000000), 2), "status": "success"})
    else:
        for src in random.sample(["card", "paypal", "bank"], k=random.randint(2, 3)):
            deposits.append({"amount": round(random.uniform(1000, 10000), 2), "status": "success", "method": src})

    deposit_amt = sum(d["amount"] for d in deposits if d["status"] == "success")
    balance = deposit_amt
    t = start_time
    bets = []

    bet_scenario = random.choice([1, 2, 3])
    if bet_scenario == 1:
        bet_amount = round(balance * random.uniform(0.9, 1.0), 2)
        payout = round(bet_amount * 1.05, 2)
        t += timedelta(minutes=2)
        bets.append({"type": "casino", "amount": bet_amount, "payout": payout, "game": "Blackjack", "odds": 1.05, "won": True, "created_at": t.isoformat() + "Z"})
        balance = payout
    elif bet_scenario == 2:
        for _ in range(random.randint(5, 15)):
            bet_amount = round(random.uniform(100, 1000), 2)
            payout = round(bet_amount * random.choice([1.05, 1.1, 1.2]), 2)
            t += timedelta(seconds=random.randint(20, 60))
            bets.append({"type": "casino", "amount": bet_amount, "payout": payout, "game": "Baccarat", "odds": 1.1, "won": True, "created_at": t.isoformat() + "Z"})
            balance = balance - bet_amount + payout
    else:
        for cycle in range(random.randint(2, 4)):
            bet_amount = round(random.uniform(1000, 10000), 2)
            payout = round(bet_amount * 1.1, 2)
            t += timedelta(minutes=random.randint(3, 10))
            bets.append({"type": "casino", "amount": bet_amount, "payout": payout, "game": "Dice", "odds": 1.1, "won": True, "created_at": t.isoformat() + "Z"})
            balance = balance - bet_amount + payout

    withdraws = []
    n_withdraws = random.randint(2, 4)
    for _ in range(n_withdraws):
        amt = round(balance / n_withdraws * random.uniform(0.8, 1.1), 2)
        t += timedelta(minutes=random.randint(1, 5))
        withdraws.append(amt)
    total_withdrawn = sum(withdraws)
    remaining_balance = round(balance - total_withdrawn, 2)

    return {
        "user_id": uid,
        "country": random.choice(["ZA", "NG", "RU", "BR", "CN"]),
        "currency": CURRENCY,
        "kyc": random.random() > 0.4,
        "ip": ip,
        "initial_deposit": deposit_amt,
        "total_withdrawn": total_withdrawn,
        "final_balance": remaining_balance,
        "bets_placed": len(bets),
        "transactions": {"deposit": deposits, "withdraw": withdraws},
        "bets": bets
    }

# ----------------------------
# MAIN COMBINED GENERATOR
# ----------------------------
def main():
    all_users = []

    for _ in range(N_LEGIT_USERS):
        all_users.append(simulate_legit_user())

    for _ in range(N_FRAUD_USERS):
        all_users.append(simulate_fraud_user())

    random.shuffle(all_users)

    if OUTPUT_JSON:
        with open("casino_transactions_unlabeled.json", "w") as f:
            json.dump(all_users, f, indent=2)
        print(f"✅ Generated {len(all_users)} unlabeled user sessions (Legit+Fraud mixed)")

    if EXPORT_CSV:
        with open("casino_transactions_unlabeled.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "user_id", "initial_deposit", "total_withdrawn", "final_balance",
                "bets_placed", "kyc", "country"
            ])
            for u in all_users:
                writer.writerow([
                    u["user_id"], u["initial_deposit"], u["total_withdrawn"],
                    u["final_balance"], u["bets_placed"], u["kyc"], u["country"]
                ])
        print("📊 CSV export ready: casino_transactions_unlabeled.csv")

if __name__ == "__main__":
    main()
