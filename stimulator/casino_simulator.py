"""
casino_simulator_with_scoring.py

Simulator + behavior-driven explainable fraud scoring (Option A).

Outputs:
  - bets.jsonl        (bet events; annotated with risk_score & risk_level)
  - accounts.json     (account records; include risk_score, risk_level, triggered_rules)
  - transactions.json (deposits & withdraws; annotated)
  - bets.csv / transactions.csv (optional csv exports)

Run: python casino_simulator_with_scoring.py
"""

import uuid, random, json, hashlib, csv
from datetime import datetime, timedelta
from collections import defaultdict, Counter

# ----------------------------
# CONFIG
# ----------------------------
N_USERS = 50
DAYS = 14
EVENTS_PER_USER = 300
SEED = 53
OUTPUT_JSONL = True
EXPORT_CSV = True

START_DATE = datetime.utcnow() - timedelta(days=DAYS)
CLIENT_SEED_POOL = [uuid.uuid4().hex[:16] for _ in range(400)]
SERVER_SEED = uuid.uuid4().hex
random.seed(SEED)

# Currencies and small helper mapping for AML thresholds (example)
CURRENCIES = ["btc", "eth", "usdt", "eur", "usd", "inr"]
PAYMENT_METHODS = ["card", "paypal", "bank", "crypto"]
COUNTRIES = ["US","GB","IN","BR","RU","DE","NG","CA","AU","CN","KP"]
HIGH_RISK_COUNTRIES = {"KP","IR","SY","CU","SD"}  # example set

# ----------------------------
# GAMES
# ----------------------------
GAMES = {
    "limbo": {"win_prob": 0.48, "payout_on_win": 2.0, "variance": 0.3},
    "dice": {"win_prob": 0.49, "payout_on_win": 1.95, "variance": 0.2},
    "plinko": {"win_prob": 0.45, "payout_on_win": 3.0, "variance": 1.0},
    "blackjack": {"win_prob": 0.42, "payout_on_win": 2.4, "variance": 0.6},
    "baccarat": {"win_prob": 0.44, "payout_on_win": 2.0, "variance": 0.4},
    "high-lo": {"win_prob": 0.47, "payout_on_win": 2.0, "variance": 0.2},
    "pump": {"win_prob": 0.35, "payout_on_win": 5.0, "variance": 2.0},
    "crash": {"win_prob": 0.40, "payout_on_win": 3.0, "variance": 1.5},
    "bars": {"win_prob": 0.46, "payout_on_win": 2.5, "variance": 1.0},
    "tarot": {"win_prob": 0.5, "payout_on_win": 1.8, "variance": 0.2},
}

# ----------------------------
# HELPERS
# ----------------------------
def epoch_ms(dt): return int(dt.timestamp() * 1000)
def rand_ip(): return f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}/32"
def server_seed_hash(seed): return hashlib.sha256(seed.encode()).hexdigest()

def generate_amount(currency: str, purpose="deposit", approx=None):
    """Return realistic amounts depending on currency & purpose."""
    # purpose: deposit, withdraw, bet
    if currency == "btc":
        if purpose == "deposit": return round(random.uniform(0.0005, 0.05), 8)
        if purpose == "withdraw": return round(random.uniform(0.0002, 0.03), 8)
        if purpose == "bet": return round(random.uniform(0.000001, 0.005), 8)
    if currency == "eth":
        if purpose == "deposit": return round(random.uniform(0.005, 0.5), 6)
        if purpose == "withdraw": return round(random.uniform(0.001, 0.3), 6)
        if purpose == "bet": return round(random.uniform(0.0001, 0.05), 6)
    if currency == "usdt":
        if purpose == "deposit": return round(random.uniform(10, 2000), 2)
        if purpose == "withdraw": return round(random.uniform(5, 1000), 2)
        if purpose == "bet": return round(random.uniform(1, 500), 2)
    if currency in ("usd","eur"):
        if purpose == "deposit": return round(random.uniform(20, 10000), 2)
        if purpose == "withdraw": return round(random.uniform(10, 5000), 2)
        if purpose == "bet": return round(random.uniform(1, 1000), 2)
    if currency == "inr":
        if purpose == "deposit": return round(random.uniform(500, 500000), 2)
        if purpose == "withdraw": return round(random.uniform(200, 200000), 2)
        if purpose == "bet": return round(random.uniform(50, 50000), 2)
    # fallback
    return round(random.uniform(1, 1000), 2)

def choose_bet_amount(balance, currency, risk):
    """Choose bet amount relative to balance and currency scale."""
    if currency in ("btc","eth"):
        base = {"low": 0.0005, "medium": 0.002, "high": 0.01}[risk]
        amt = random.uniform(base*0.5, base*4)
        # cap to portion of balance
        return round(min(amt, balance, 0.5), 8)
    else:
        base = {"low": 5, "medium": 25, "high": 100}[risk]
        amt = random.triangular(base*0.5, base*3, base)
        return round(min(amt, balance if balance>0 else base*10), 2)

# ----------------------------
# MAKE USER PROFILES
# ----------------------------
def make_user_profiles(n):
    profiles = []
    for _ in range(n):
        uid = str(uuid.uuid4())
        created = START_DATE - timedelta(days=random.randint(0, 900))
        currency = random.choice(CURRENCIES)
        profiles.append({
            "user_id": uid,
            "created_at": epoch_ms(created),
            "country": random.choice(COUNTRIES),
            "currency": currency,
            "device": random.choice(["desktop", "mobile"]),
            "device_id": uuid.uuid4().hex[:12],
            "ip": rand_ip(),
            "payment_method": random.choice(PAYMENT_METHODS),
            "initial_balance": generate_amount(currency, "deposit"),
            "kyc": random.random() < 0.75,  # 75% have KYC
            "risk_profile": random.choice(["low","medium","high"]),
            "client_seed": random.choice(CLIENT_SEED_POOL)
        })
    return profiles

# ----------------------------
# SIMULATION: bets, deposits, withdrawals
# ----------------------------
def simulate_single_bet(user, t, game, bet_amt):
    g = GAMES[game]
    win = random.random() < g["win_prob"]
    payout_mult = round(max(0.0, random.gauss(g["payout_on_win"], g["variance"])) if win else 0, 8)
    # payout rounding depends on currency
    payout = round(bet_amt * payout_mult, 2 if user["currency"] not in ("btc","eth") else 8)
    user["_balance"] = round(user["_balance"] - bet_amt + payout, 2 if user["currency"] not in ("btc","eth") else 8)
    return {
        "id": str(uuid.uuid4()),
        "user_id": user["user_id"],
        "data": {
            "type": "casino",
            "amount": bet_amt,
            "payout": payout,
            "currency": user["currency"],
            "gameName": game,
            "createdAt": epoch_ms(t),
            "clientSeed": user["client_seed"],
            "serverSeedHash": server_seed_hash(SERVER_SEED)
        },
        "created_at": t.isoformat() + "Z"
    }

def simulate_user_bets(user, n_events, start_time):
    bets = []
    user["_balance"] = user["initial_balance"]
    t = start_time
    game = random.choice(list(GAMES.keys()))
    for _ in range(n_events):
        t += timedelta(seconds=random.randint(5, 60))
        bet_amt = choose_bet_amount(user["_balance"], user["currency"], user["risk_profile"])
        # fraud-like random behaviors (to create signals)
        if random.random() < 0.04 and user["risk_profile"] == "high":
            bet_amt *= random.uniform(5, 30)  # occasional spike
        if random.random() < 0.02 and user["risk_profile"] == "high":
            user["currency"] = random.choice(CURRENCIES)  # currency switch
        if random.random() < 0.01:
            user["ip"] = rand_ip()  # IP hopping
        b = simulate_single_bet(user, t, game, bet_amt)
        bets.append(b)
        if random.random() < 0.08:
            game = random.choice(list(GAMES.keys()))
        if random.random() < 0.03:
            t += timedelta(minutes=random.randint(5, 120))
    return bets

def generate_deposit_tx(user, t):
    # generate payment_source id (card id or wallet)
    method = user["payment_method"]
    if method == "card":
        payment_source = "card_" + uuid.uuid4().hex[:8]
        source_country = user["country"]  # often same, but sometimes mismatch
    elif method == "paypal":
        payment_source = "paypal_" + uuid.uuid4().hex[:8]
        source_country = user["country"]
    elif method == "bank":
        payment_source = "bank_" + uuid.uuid4().hex[:8]
        source_country = user["country"]
    else:
        payment_source = "wallet_" + uuid.uuid4().hex[:12]
        source_country = random.choice(COUNTRIES)
    amt = generate_amount(user["currency"], "deposit")
    return {
        "id": str(uuid.uuid4()),
        "type": "deposit",
        "user_id": user["user_id"],
        "amount": amt,
        "currency": user["currency"],
        "created_at": t.isoformat() + "Z",
        "method": method,
        "payment_source": payment_source,
        "source_country": source_country
    }

def generate_withdraw_tx(user, t, out_currency=None, amount_override=None):
    method = user["payment_method"]
    if out_currency is None:
        out_currency = user["currency"]
    if amount_override is None:
        amt = generate_amount(out_currency, "withdraw")
    else:
        amt = amount_override
    # sometimes withdraws to different payment_source (mule)
    payment_dest = ("wallet_" + uuid.uuid4().hex[:12]) if out_currency in ("btc","eth","usdt") else ("bank_" + uuid.uuid4().hex[:8])
    return {
        "id": str(uuid.uuid4()),
        "type": "withdraw",
        "user_id": user["user_id"],
        "amount": amt,
        "currency": out_currency,
        "created_at": t.isoformat() + "Z",
        "method": method,
        "payment_dest": payment_dest
    }

# ----------------------------
# SCORING RULES
# ----------------------------
# Weight table (points)
WEIGHTS = {
    # Transactional
    "repeated_small_deposits": 10,
    "high_deposit_freq": 5,
    "low_play_ratio": 10,
    "rapid_withdraw_after_deposit": 10,
    "multiple_withdrawals_per_day": 5,
    "deposit_withdraw_match": 5,
    # Identity
    "shared_ip_multi_accounts": 10,
    "shared_device_multi_accounts": 8,
    "new_account_high_deposit": 7,
    # Betting pattern
    "extreme_win_rate": 10,
    "unnatural_bet_timing": 5,
    "bet_spike": 8,
    # Payment & banking
    "multiple_cards_24h": 8,
    "geo_ip_card_mismatch": 5,
    "crypto_in_fiat_out_quick": 7,
    # Compliance
    "kyc_missing": 5,
    "high_risk_country_ip": 10,
    "vpn_proxy_use": 5,
}

# Risk level thresholds (0-100)
def risk_level(score):
    if score < 30: return "Low"
    if score < 60: return "Medium"
    if score < 80: return "High"
    return "Critical"

# ----------------------------
# AGGREGATION & SCORING
# ----------------------------
def analyze_and_score(profiles, all_bets, txs):
    # Build lookups
    bets_by_user = defaultdict(list)
    for b in all_bets:
        bets_by_user[b["user_id"]].append(b)
    txs_by_user = defaultdict(list)
    for tx in txs:
        txs_by_user[tx["user_id"]].append(tx)

    # global maps for shared IP/device/payment source
    ip_to_users = defaultdict(set)
    device_to_users = defaultdict(set)
    payment_source_to_users = defaultdict(set)
    for p in profiles:
        ip_to_users[p["ip"]].add(p["user_id"])
        device_to_users[p["device_id"]].add(p["user_id"])
    for tx in txs:
        if tx.get("payment_source"):
            payment_source_to_users[tx["payment_source"]].add(tx["user_id"])

    # scoring results
    scores = {}
    for p in profiles:
        uid = p["user_id"]
        score = 0
        triggers = []

        # basic feature extraction
        user_bets = sorted(bets_by_user.get(uid, []), key=lambda x: x["data"]["createdAt"])
        user_txs = sorted(txs_by_user.get(uid, []), key=lambda x: x["created_at"])
        deposits = [t for t in user_txs if t["type"]=="deposit"]
        withdraws = [t for t in user_txs if t["type"]=="withdraw"]

        total_deposits_amt = sum(d["amount"] for d in deposits) if deposits else 0
        total_withdraw_amt = sum(w["amount"] for w in withdraws) if withdraws else 0
        total_bet_amt = sum(b["data"]["amount"] for b in user_bets) if user_bets else 0

        # 1) Transactional behavior
        # repeated small deposits: >=3 deposits in 1 hour each < currency threshold
        # set threshold currency-specific (approx)
        def small_deposit_threshold(currency):
            if currency in ("btc","eth"): return 0.01
            if currency=="usdt": return 200
            if currency in ("usd","eur"): return 100
            if currency=="inr": return 10000
            return 100
        thr = small_deposit_threshold(p["currency"])
        # sliding window count
        times = [datetime.fromisoformat(d["created_at"].rstrip("Z")) for d in deposits]
        for i in range(len(times)):
            window_end = times[i] + timedelta(hours=1)
            cnt = sum(1 for j in range(i,len(times)) if times[j] <= window_end and deposits[j]["amount"] < thr)
            if cnt >= 3:
                score += WEIGHTS["repeated_small_deposits"]
                triggers.append("repeated_small_deposits")
                break

        # high deposit frequency >10 per hour
        for i in range(len(times)):
            window_end = times[i] + timedelta(hours=1)
            cnt = sum(1 for j in range(i,len(times)) if times[j] <= window_end)
            if cnt > 10:
                score += WEIGHTS["high_deposit_freq"]
                triggers.append("high_deposit_freq")
                break

        # low play ratio
        if total_deposits_amt > 0:
            play_ratio = (total_bet_amt / total_deposits_amt)
            if play_ratio < 0.1:
                score += WEIGHTS["low_play_ratio"]
                triggers.append("low_play_ratio")

        # rapid withdraw after deposit: any withdraw within 5 minutes of deposit
        dep_times = [datetime.fromisoformat(d["created_at"].rstrip("Z")) for d in deposits]
        w_times = [datetime.fromisoformat(w["created_at"].rstrip("Z")) for w in withdraws]
        found_rapid = False
        for dt in dep_times:
            for wt in w_times:
                if wt > dt and (wt - dt) <= timedelta(minutes=5):
                    score += WEIGHTS["rapid_withdraw_after_deposit"]
                    triggers.append("rapid_withdraw_after_deposit")
                    found_rapid = True
                    break
            if found_rapid: break

        # multiple withdrawals per day >5
        # group withdraws by date
        w_by_day = defaultdict(int)
        for wt in w_times:
            w_by_day[wt.date()] += 1
            if w_by_day[wt.date()] > 5:
                score += WEIGHTS["multiple_withdrawals_per_day"]
                triggers.append("multiple_withdrawals_per_day")
                break

        # deposit ≈ withdraw amount within 5%
        if total_deposits_amt > 0 and total_withdraw_amt > 0:
            if abs(total_deposits_amt - total_withdraw_amt) / max(total_deposits_amt, 1e-9) < 0.05:
                score += WEIGHTS["deposit_withdraw_match"]
                triggers.append("deposit_withdraw_match")

        # 2) Identity & account integrity
        # shared IP across >=3 accounts
        if len(ip_to_users.get(p["ip"], set())) >= 3:
            score += WEIGHTS["shared_ip_multi_accounts"]
            triggers.append("shared_ip_multi_accounts")

        # shared device across >=2
        if len(device_to_users.get(p["device_id"], set())) >= 2:
            score += WEIGHTS["shared_device_multi_accounts"]
            triggers.append("shared_device_multi_accounts")

        # new account + high deposit
        acct_age_days = (datetime.utcnow() - datetime.fromtimestamp(p["created_at"]/1000)).days
        if acct_age_days < 1 and total_deposits_amt > (1000 if p["currency"] in ("usd","eur") else 100000 if p["currency"]=="inr" else 0.1):
            score += WEIGHTS["new_account_high_deposit"]
            triggers.append("new_account_high_deposit")

        # 3) betting pattern
        # extreme win rate >80% over 50+ bets
        if len(user_bets) >= 50:
            wins = sum(1 for b in user_bets if b["data"]["payout"] > 0)
            if wins / len(user_bets) > 0.80:
                score += WEIGHTS["extreme_win_rate"]
                triggers.append("extreme_win_rate")

        # unnatural bet timing: average inter-bet <5s over 50+ bets
        if len(user_bets) >= 50:
            times_b = [datetime.fromtimestamp(b["data"]["createdAt"]/1000) for b in user_bets]
            diffs = [(times_b[i+1]-times_b[i]).total_seconds() for i in range(len(times_b)-1)]
            if diffs and (sum(diffs)/len(diffs) < 5):
                score += WEIGHTS["unnatural_bet_timing"]
                triggers.append("unnatural_bet_timing")

        # bet spikes: any bet > 10x mean bet
        bet_amounts = [b["data"]["amount"] for b in user_bets]
        if bet_amounts:
            mean_bet = sum(bet_amounts)/len(bet_amounts)
            for a in bet_amounts:
                if mean_bet > 0 and a > 10 * mean_bet:
                    score += WEIGHTS["bet_spike"]
                    triggers.append("bet_spike")
                    break

        # 4) payment & banking
        # multiple cards (payment_source) >3 in 24h
        # collect payment_source per day
        ps_by_day = defaultdict(set)
        for d in deposits:
            dt = datetime.fromisoformat(d["created_at"].rstrip("Z"))
            ps_by_day[dt.date()].add(d.get("payment_source"))
        for day, s in ps_by_day.items():
            if len(s - {None}) > 3:
                score += WEIGHTS["multiple_cards_24h"]
                triggers.append("multiple_cards_24h")
                break

        # geo/IP != card country (if available)
        for d in deposits:
            if d.get("source_country") and d.get("source_country") != p["country"]:
                score += WEIGHTS["geo_ip_card_mismatch"]
                triggers.append("geo_ip_card_mismatch")
                break

        # crypto in + fiat out <1hr
        # check latest crypto deposit time and fiat withdraw time
        crypto_deposit_times = [datetime.fromisoformat(d["created_at"].rstrip("Z")) for d in deposits if d["currency"] in ("btc","eth","usdt")]
        fiat_withdraw_times = [datetime.fromisoformat(w["created_at"].rstrip("Z")) for w in withdraws if w["currency"] in ("usd","eur","inr")]
        for cd in crypto_deposit_times:
            for fw in fiat_withdraw_times:
                if fw > cd and (fw - cd) <= timedelta(hours=1):
                    score += WEIGHTS["crypto_in_fiat_out_quick"]
                    triggers.append("crypto_in_fiat_out_quick")
                    break
            if "crypto_in_fiat_out_quick" in triggers:
                break

        # 5) compliance & geo
        if not p.get("kyc", False):
            score += WEIGHTS["kyc_missing"]
            triggers.append("kyc_missing")

        if p.get("country") in HIGH_RISK_COUNTRIES:
            score += WEIGHTS["high_risk_country_ip"]
            triggers.append("high_risk_country_ip")

        # frequent IP country changes (VPN/proxy). We simulate by counting ip changes in bets/txs
        ip_changes = 0
        seen_ips = set()
        for b in user_bets:
            ip = b["data"].get("ip")
            if ip and ip not in seen_ips:
                seen_ips.add(ip)
                ip_changes += 1
        if ip_changes > 3:
            score += WEIGHTS["vpn_proxy_use"]
            triggers.append("vpn_proxy_use")

        # Final score capping and normalization (cap at 100)
        final_score = min(int(score), 100)
        scores[uid] = {"score": final_score, "triggers": list(set(triggers)), "level": risk_level(final_score)}
    return scores

# ----------------------------
# MAIN: generate + score + annotate
# ----------------------------
def main():
    profiles = make_user_profiles(N_USERS)

    # generate deposits & withdraws first (so betting can reference deposits)
    all_txs = []
    for p in profiles:
        # deposit cadence 1..4 deposits across DAYS
        n_deposits = random.choices([1,2,3,4], weights=[35,35,20,10])[0]
        dep_time = START_DATE + timedelta(seconds=random.random()*DAYS*24*3600)
        for _ in range(n_deposits):
            dep_time += timedelta(hours=random.randint(1, 72))
            tx = generate_deposit_tx(p, dep_time)
            all_txs.append(tx)
        # possibly a withdrawal (some accounts more)
        if random.random() < 0.6:
            wd_time = dep_time + timedelta(hours=random.randint(1, 72))
            # fraud-prone: sometimes withdraw different currency and larger
            if random.random() < 0.12:
                out_cur = random.choice(CURRENCIES)
            else:
                out_cur = p["currency"]
            txw = generate_withdraw_tx(p, wd_time, out_currency=out_cur)
            all_txs.append(txw)

    # generate bets for each user
    all_bets = []
    for p in profiles:
        st = START_DATE + timedelta(seconds=random.random()*DAYS*24*3600)
        user_bets = simulate_user_bets(p, EVENTS_PER_USER, st)
        # attach IP to bet data
        for b in user_bets:
            b["data"]["ip"] = p["ip"]
        all_bets.extend(user_bets)

    # sort events chronologically (not required but nicer)
    all_bets.sort(key=lambda x: x["data"]["createdAt"])
    all_txs.sort(key=lambda x: x["created_at"])

    # analyze & score
    scores = analyze_and_score(profiles, all_bets, all_txs)

    # annotate accounts, txs and bets with scores & risk_level
    accounts_out = []
    txs_out = []
    bets_out = []

    for p in profiles:
        uid = p["user_id"]
        sc = scores[uid]
        accounts_out.append({
            "type": "register",
            "user_id": uid,
            "created_at": datetime.utcfromtimestamp(p["created_at"]/1000).isoformat() + "Z",
            "country": p["country"],
            "device": p["device"],
            "device_id": p["device_id"],
            "currency": p["currency"],
            "kyc": p["kyc"],
            "initial_balance": p["initial_balance"],
            "risk_score": sc["score"],
            "risk_level": sc["level"],
            "triggered_rules": sc["triggers"],
            "label": "fraud" if sc["score"] >= 60 else "legit"
        })

    # annotate transactions
    for tx in all_txs:
        uid = tx["user_id"]
        sc = scores[uid]
        tx_annot = dict(tx)
        tx_annot["risk_score"] = sc["score"]
        tx_annot["risk_level"] = sc["level"]
        tx_annot["label"] = "fraud" if sc["score"] >= 60 else "legit"
        txs_out.append(tx_annot)

    # annotate bets
    for b in all_bets:
        uid = b["user_id"]
        sc = scores[uid]
        bet_annot = dict(b)
        bet_annot["risk_score"] = sc["score"]
        bet_annot["risk_level"] = sc["level"]
        bet_annot["label"] = "fraud" if sc["score"] >= 60 else "legit"
        bets_out.append(bet_annot)

    # write outputs
    if OUTPUT_JSONL:
        with open("bets.jsonl","w") as f:
            for b in bets_out:
                f.write(json.dumps(b) + "\n")
        with open("accounts.json","w") as f:
            json.dump(accounts_out, f, indent=2)
        with open("transactions.json","w") as f:
            json.dump(txs_out, f, indent=2)
        print(f"Generated {len(accounts_out)} accounts, {len(txs_out)} transactions, {len(bets_out)} bets")

    # CSV exports
    if EXPORT_CSV:
        with open("bets.csv","w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id","amount","payout","currency","game","risk_score","risk_level","label"])
            for b in bets_out:
                d = b["data"]
                writer.writerow([b["user_id"], d["amount"], d.get("payout",0), d["currency"], d["gameName"], b["risk_score"], b["risk_level"], b["label"]])
        with open("transactions.csv","w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id","type","amount","currency","payment_source_or_dest","created_at","risk_score","risk_level","label"])
            for tx in txs_out:
                ps = tx.get("payment_source") or tx.get("payment_dest") or ""
                writer.writerow([tx["user_id"], tx["type"], tx["amount"], tx["currency"], ps, tx["created_at"], tx["risk_score"], tx["risk_level"], tx["label"]])
        with open("accounts_summary.csv","w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id","country","currency","kyc","initial_balance","risk_score","risk_level","triggered_rules","label"])
            for a in accounts_out:
                writer.writerow([a["user_id"], a["country"], a["currency"], a["kyc"], a["initial_balance"], a["risk_score"], a["risk_level"], ";".join(a["triggered_rules"]), a["label"]])

        print("CSV exports: bets.csv, transactions.csv, accounts_summary.csv")

if __name__ == "__main__":
    main()
