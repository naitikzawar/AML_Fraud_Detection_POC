"""
casino_simulator_fraud.py
-------------------------------------
Simulates fraudulent user behavior patterns for AML / Fraud detection training.

📦 Outputs:
  - accounts_fraud.json / .csv
  - transactions_fraud.json / .csv
  - bets_fraud.jsonl / .csv

Behavior Scenarios:
-------------------
DEPOSITS:
1. Multiple failed transactions from different cards → one successful payment.
2. Single very large deposit (50,000 – 1,000,000 ZAR).
3. Multiple small deposits from different payment sources (bank, PayPal, card).

BETTING:
1. Places entire balance on low-odds (1.01–1.2x) bets and withdraws instantly (whitewashing).
2. Bets repeatedly on same low-odds game.
3. Deposit → few small safe bets → instant withdrawal → repeat cycle.

WITHDRAWALS:
- Instant withdrawals after few bets.
- Multiple small withdrawals to different payment destinations.

-------------------------------------
CONFIG OPTIONS
-------------------------------------
"""

import uuid, random, json, csv, hashlib
from datetime import datetime, timedelta

# ----------------------------
# CONFIGURATION
# ----------------------------
N_USERS = 30
MAX_DAYS = 7
BETS_PER_USER = 50
CURRENCY = "ZAR"

OUTPUT_JSONL = True
EXPORT_CSV = True
SEED = 99

START_DATE = datetime.utcnow() - timedelta(days=MAX_DAYS)
random.seed(SEED)

# ----------------------------
# GAME DEFINITIONS
# ----------------------------
LOW_ODDS_GAMES = ["Baccarat", "Blackjack", "Dice", "High-Lo", "Limbo"]
HIGH_ODDS_GAMES = ["Pump", "Crash", "Plinko"]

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
        created = START_DATE - timedelta(days=random.randint(1, 90))
        profiles.append({
            "user_id": uid,
            "created_at": epoch_ms(created),
            "country": random.choice(["ZA", "NG", "RU", "BR", "CN"]),
            "device": random.choice(["desktop", "mobile"]),
            "ip": rand_ip(),
            "currency": CURRENCY,
            "kyc": random.random() > 0.4,  # 40% missing KYC
            "label": "fraud"
        })
    return profiles

# ----------------------------
# DEPOSIT SIMULATION (fraud patterns)
# ----------------------------
def generate_fraud_deposits(user, t):
    deposits = []
    scenario = random.choice([1, 2, 3])

    if scenario == 1:
        # multiple failed attempts from different cards before one success
        for _ in range(random.randint(2, 4)):
            deposits.append({
                "id": str(uuid.uuid4()),
                "type": "deposit_failed",
                "user_id": user["user_id"],
                "amount": round(random.uniform(1000, 50000), 2),
                "currency": user["currency"],
                "method": "card",
                "status": "failed",
                "created_at": (t + timedelta(minutes=random.randint(1, 10))).isoformat() + "Z",
                "label": "fraud"
            })
        # one successful
        deposits.append({
            "id": str(uuid.uuid4()),
            "type": "deposit",
            "user_id": user["user_id"],
            "amount": round(random.uniform(10000, 100000), 2),
            "currency": user["currency"],
            "method": "card",
            "status": "success",
            "created_at": (t + timedelta(minutes=15)).isoformat() + "Z",
            "label": "fraud"
        })

    elif scenario == 2:
        # single large deposit
        deposits.append({
            "id": str(uuid.uuid4()),
            "type": "deposit",
            "user_id": user["user_id"],
            "amount": round(random.uniform(50000, 1000000), 2),
            "currency": user["currency"],
            "method": random.choice(["bank", "crypto"]),
            "status": "success",
            "created_at": t.isoformat() + "Z",
            "label": "fraud"
        })

    elif scenario == 3:
        # multiple small deposits from different sources
        for src in random.sample(["card", "paypal", "bank"], k=random.randint(2, 3)):
            deposits.append({
                "id": str(uuid.uuid4()),
                "type": "deposit",
                "user_id": user["user_id"],
                "amount": round(random.uniform(1000, 10000), 2),
                "currency": user["currency"],
                "method": src,
                "status": "success",
                "created_at": (t + timedelta(minutes=random.randint(1, 60))).isoformat() + "Z",
                "label": "fraud"
            })
    return deposits

# ----------------------------
# BET SIMULATION (fraud patterns)
# ----------------------------
def simulate_fraud_bets(user, deposits):
    bets = []
    t = datetime.fromisoformat(deposits[-1]["created_at"].rstrip("Z"))
    balance = sum(d["amount"] for d in deposits if d["type"] == "deposit")
    scenario = random.choice([1, 2, 3])

    if scenario == 1:
        # all-in bet on low odds
        game = random.choice(LOW_ODDS_GAMES)
        bet_amount = round(balance * random.uniform(0.9, 1.0), 2)
        payout = round(bet_amount * 1.05, 2)  # low-odds "guaranteed" win
        t += timedelta(minutes=2)
        bets.append({
            "id": str(uuid.uuid4()),
            "user_id": user["user_id"],
            "data": {
                "type": "casino",
                "amount": bet_amount,
                "payout": payout,
                "currency": user["currency"],
                "gameName": game,
                "odds": 1.05,
                "won": True,
                "createdAt": epoch_ms(t),
                "ip": user["ip"]
            },
            "created_at": t.isoformat() + "Z",
            "label": "fraud"
        })
        balance = payout

    elif scenario == 2:
        # repeated small low-odds bets on one game
        game = random.choice(LOW_ODDS_GAMES)
        for _ in range(random.randint(5, 15)):
            bet_amount = round(random.uniform(100, 1000), 2)
            payout = round(bet_amount * random.choice([1.05, 1.1, 1.2]), 2)
            balance = balance - bet_amount + payout
            t += timedelta(seconds=random.randint(30, 90))
            bets.append({
                "id": str(uuid.uuid4()),
                "user_id": user["user_id"],
                "data": {
                    "type": "casino",
                    "amount": bet_amount,
                    "payout": payout,
                    "currency": user["currency"],
                    "gameName": game,
                    "odds": 1.1,
                    "won": True,
                    "createdAt": epoch_ms(t),
                    "ip": user["ip"]
                },
                "created_at": t.isoformat() + "Z",
                "label": "fraud"
            })

    elif scenario == 3:
        # deposit-bet-withdraw cycle
        for cycle in range(random.randint(2, 4)):
            game = random.choice(LOW_ODDS_GAMES)
            bet_amount = round(random.uniform(1000, 10000), 2)
            payout = round(bet_amount * random.choice([1.05, 1.1, 1.2]), 2)
            t += timedelta(minutes=random.randint(3, 10))
            balance = balance - bet_amount + payout
            bets.append({
                "id": str(uuid.uuid4()),
                "user_id": user["user_id"],
                "data": {
                    "type": "casino",
                    "amount": bet_amount,
                    "payout": payout,
                    "currency": user["currency"],
                    "gameName": game,
                    "odds": 1.1,
                    "won": True,
                    "createdAt": epoch_ms(t),
                    "ip": user["ip"]
                },
                "created_at": t.isoformat() + "Z",
                "label": "fraud"
            })
    return bets, balance

# ----------------------------
# WITHDRAW SIMULATION (fraud patterns)
# ----------------------------
def generate_fraud_withdrawals(user, balance, t):
    withdraws = []
    # Withdraw to multiple small accounts
    n_withdraws = random.randint(2, 5)
    portion = balance / n_withdraws

    for _ in range(n_withdraws):
        amt = round(random.uniform(portion * 0.8, portion * 1.1), 2)
        t += timedelta(minutes=random.randint(1, 5))
        withdraws.append({
            "id": str(uuid.uuid4()),
            "type": "withdraw",
            "user_id": user["user_id"],
            "amount": amt,
            "currency": user["currency"],
            "method": random.choice(["bank", "paypal"]),
            "dest_account": "acc_" + uuid.uuid4().hex[:10],
            "created_at": t.isoformat() + "Z",
            "label": "fraud"
        })
    return withdraws

# ----------------------------
# MAIN GENERATOR
# ----------------------------
def main():
    profiles = make_user_profiles(N_USERS)
    accounts = []
    transactions = []
    bets = []

    for user in profiles:
        start_time = START_DATE + timedelta(seconds=random.random() * MAX_DAYS * 24 * 3600)
        # Deposits
        deposits = generate_fraud_deposits(user, start_time)
        transactions.extend(deposits)

        # Bets
        user_bets, balance = simulate_fraud_bets(user, deposits)
        bets.extend(user_bets)

        # Withdrawals (small multiple)
        wd_time = datetime.fromisoformat(user_bets[-1]["created_at"].rstrip("Z")) + timedelta(minutes=5)
        withdraws = generate_fraud_withdrawals(user, balance, wd_time)
        transactions.extend(withdraws)

        # Account summary
        accounts.append({
            "user_id": user["user_id"],
            "country": user["country"],
            "currency": user["currency"],
            "kyc": user["kyc"],
            "initial_deposit": sum(d["amount"] for d in deposits if d["type"] == "deposit"),
            "total_withdrawn": sum(w["amount"] for w in withdraws),
            "final_balance": round(balance - sum(w["amount"] for w in withdraws), 2),
            "bets_placed": len(user_bets),
            "fraud_scenario": "mix",
            "label": "fraud"
        })

    # ----------------------------
    # OUTPUT FILES
    # ----------------------------
    if OUTPUT_JSONL:
        with open("bets_fraud.jsonl", "w") as f:
            for b in bets:
                f.write(json.dumps(b) + "\n")

        with open("transactions_fraud.json", "w") as f:
            json.dump(transactions, f, indent=2)

        with open("accounts_fraud.json", "w") as f:
            json.dump(accounts, f, indent=2)

        print(f"🚨 Generated {len(accounts)} FRAUD accounts, {len(transactions)} transactions, {len(bets)} bets")

    if EXPORT_CSV:
        with open("bets_fraud.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "amount", "payout", "game", "odds", "currency", "label"])
            for b in bets:
                d = b["data"]
                writer.writerow([b["user_id"], d["amount"], d["payout"], d["gameName"], d["odds"], d["currency"], b["label"]])

        with open("transactions_fraud.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "type", "amount", "currency", "method", "created_at", "label"])
            for tx in transactions:
                writer.writerow([tx["user_id"], tx["type"], tx["amount"], tx["currency"], tx["method"], tx["created_at"], tx["label"]])

        with open("accounts_fraud.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "country", "currency", "kyc", "initial_deposit", "total_withdrawn", "final_balance", "bets_placed", "label"])
            for a in accounts:
                writer.writerow([a["user_id"], a["country"], a["currency"], a["kyc"], a["initial_deposit"], a["total_withdrawn"], a["final_balance"], a["bets_placed"], a["label"]])

        print("📊 CSV exports: bets_fraud.csv, transactions_fraud.csv, accounts_fraud.csv")

if __name__ == "__main__":
    main()
