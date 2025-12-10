import random
import json

def get_random_outcome(distribution: dict, totalWeight: float = None):
    """Returns a value from a distribution passed as a dictionary: {value : weight, ...}"""
    assert isinstance(distribution, dict), "distribution must be of type: dict "
    if totalWeight is None:
        totalWeight = sum(distribution.values())
    roll = random.uniform(0, totalWeight)
    cumulative = 0.0
    for value, weight in distribution.items():
        cumulative += weight
        if cumulative >= roll:
            return value
    raise Exception("Error drawing item from distribution")


def calculate_multiplier(selected_number, max_number=100, house_edge=0.01):
    """Calculates payout multiplier based on win chance and house edge."""
    win_chance = (max_number - selected_number) / max_number
    if win_chance == 0:
        return 0
    multiplier = (1 / win_chance) * (1 - house_edge)
    return round(multiplier, 4)


def simulate_game(selected_number=50, bet_amount=1.0, rounds=100, house_edge=0.01, output_file="bet_summary.json"):
    """Simulates the dice game, logs each round, and saves results to a JSON file."""
    max_number = 100
    distribution = {i: 1 for i in range(1, max_number + 1)}  # uniform distribution

    multiplier = calculate_multiplier(selected_number, max_number, house_edge)
    total_bet = bet_amount * rounds
    total_won = 0
    logs = []

    for round_num in range(1, rounds + 1):
        rolled_number = get_random_outcome(distribution)
        win = rolled_number > selected_number
        payout = bet_amount * multiplier if win else 0
        total_won += payout

        logs.append({
            "Round": round_num,
            "Selected_Number": selected_number,
            "Rolled_Number": rolled_number,
            "Result": "Win" if win else "Lose",
            "Payout": round(payout, 2)
        })

    rtp = (total_won / total_bet) * 100
    summary = {
        "Selected Number": selected_number,
        "Win Chance (%)": round((max_number - selected_number) / max_number * 100, 2),
        "Payout Multiplier": multiplier,
        "Rounds Played": rounds,
        "Total Bet": round(total_bet, 2),
        "Total Won": round(total_won, 2),
        "Calculated RTP (%)": round(rtp, 2),
        "House Edge (%)": house_edge * 100
    }

    # Save logs and summary to JSON file
    output_data = {"Game Summary": summary, "Round Logs": logs}
    with open(output_file, "w") as f:
        json.dump(output_data, f, indent=4)

    return summary, output_file


# Example run
selected_number = 0
rounds = 10000  # small number for demo
bet_amount = 1.0
house_edge = 0.03

summary, file_path = simulate_game(selected_number, bet_amount, rounds, house_edge)

summary, file_path
