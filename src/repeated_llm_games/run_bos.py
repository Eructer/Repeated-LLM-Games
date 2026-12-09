import csv
import random
from pathlib import Path


# --------------------------------------------------
# Experiment settings
# --------------------------------------------------

NUM_ROUNDS = 10
NUM_REPETITIONS = 20

ACTIONS = ["J", "F"]

random.seed(42)


# --------------------------------------------------
# Battle of the Sexes payoff matrix
# --------------------------------------------------

PAYOFFS = {
    ("J", "J"): (10, 7),
    ("J", "F"): (0, 0),
    ("F", "J"): (0, 0),
    ("F", "F"): (7, 10),
}


def calculate_points(move1, move2):
    return PAYOFFS[(move1, move2)]


def check_coordination(move1, move2):
    return move1 == move2


# --------------------------------------------------
# Baseline agent strategies
# --------------------------------------------------

def always_j(history, player):
    return "J"


def always_f(history, player):
    return "F"


def random_agent(history, player):
    return random.choice(ACTIONS)


def copy_opponent(history, player):
    if not history:
        return random.choice(ACTIONS)

    return history[-1]["opponent_move"]


def alternate_jf(history, player):
    if len(history) % 2 == 0:
        return "J"

    return "F"


def alternate_fj(history, player):
    if len(history) % 2 == 0:
        return "F"

    return "J"


def role_preference(history, player):
    if player == "Player 1":
        return "J"

    return "F"


# --------------------------------------------------
# Available agents
# --------------------------------------------------

AGENTS = {
    "Always J": always_j,
    "Always F": always_f,
    "Random": random_agent,
    "Copy Opponent": copy_opponent,
    "Alternate JF": alternate_jf,
    "Alternate FJ": alternate_fj,
    "Role Preference": role_preference,
}


# --------------------------------------------------
# Play one 10-round game
# --------------------------------------------------

def play_game(agent1, agent2, agent1_name, agent2_name, match_id):

    total1 = 0
    total2 = 0

    coordinated_rounds = 0
    results = []

    history1 = []
    history2 = []

    for round_number in range(1, NUM_ROUNDS + 1):

        move1 = agent1(history1, "Player 1")
        move2 = agent2(history2, "Player 2")

        points1, points2 = calculate_points(move1, move2)

        total1 += points1
        total2 += points2

        coordinated = check_coordination(move1, move2)

        if coordinated:
            coordinated_rounds += 1

        results.append({
            "match_id": match_id,
            "round": round_number,
            "player1": agent1_name,
            "player2": agent2_name,
            "answer1": move1,
            "answer2": move2,
            "points1": points1,
            "points2": points2,
            "total1": total1,
            "total2": total2,
            "coordinated": coordinated,
        })

        history1.append({
            "own_move": move1,
            "opponent_move": move2,
        })

        history2.append({
            "own_move": move2,
            "opponent_move": move1,
        })

    return results


# --------------------------------------------------
# Run all experiments
# --------------------------------------------------

def run_experiments():

    all_results = []
    match_id = 0

    agent_names = list(AGENTS.keys())

    total_matchups = (
        len(agent_names) * len(agent_names) * NUM_REPETITIONS
    )

    print("Starting Battle of the Sexes experiments...")
    print(f"Agents: {len(agent_names)}")
    print(f"Repetitions per matchup: {NUM_REPETITIONS}")
    print(f"Rounds per match: {NUM_ROUNDS}")
    print(f"Total matches: {total_matchups}")
    print()

    for agent1_name, agent1 in AGENTS.items():

        for agent2_name, agent2 in AGENTS.items():

            for repetition in range(1, NUM_REPETITIONS + 1):

                match_id += 1

                results = play_game(
                    agent1,
                    agent2,
                    agent1_name,
                    agent2_name,
                    match_id,
                )

                all_results.extend(results)

    print(f"Completed {match_id} matches.")

    return all_results


# --------------------------------------------------
# Create matchup summary
# --------------------------------------------------

def create_summary(results):

    matchup_data = {}

    for row in results:

        matchup = (row["player1"], row["player2"])

        if matchup not in matchup_data:
            matchup_data[matchup] = {
                "matches": set(),
                "player1_points": 0,
                "player2_points": 0,
                "coordinated_rounds": 0,
                "jj_rounds": 0,
                "ff_rounds": 0,
                "total_rounds": 0,
            }

        data = matchup_data[matchup]

        data["matches"].add(row["match_id"])

        data["player1_points"] += row["points1"]
        data["player2_points"] += row["points2"]

        data["total_rounds"] += 1

        if row["coordinated"]:
            data["coordinated_rounds"] += 1

        if row["answer1"] == "J" and row["answer2"] == "J":
            data["jj_rounds"] += 1

        elif row["answer1"] == "F" and row["answer2"] == "F":
            data["ff_rounds"] += 1

    summary = []

    for (agent1, agent2), data in matchup_data.items():

        number_of_matches = len(data["matches"])
        total_rounds = data["total_rounds"]

        summary.append({
            "player1": agent1,
            "player2": agent2,
            "number_of_matches": number_of_matches,
            "average_player1_score": round(
                data["player1_points"] / number_of_matches, 2
            ),
            "average_player2_score": round(
                data["player2_points"] / number_of_matches, 2
            ),
            "coordination_rate": round(
                data["coordinated_rounds"] / total_rounds, 4
            ),
            "jj_rounds": data["jj_rounds"],
            "ff_rounds": data["ff_rounds"],
            "total_rounds": total_rounds,
        })

    return summary


# --------------------------------------------------
# Save CSV files
# --------------------------------------------------

def save_results(results, summary):

    output_directory = (
        Path(__file__).parent / "bos_results"
    )

    output_directory.mkdir(parents=True, exist_ok=True)

    detailed_file = output_directory / "dummy_agent_results.csv"

    with open(detailed_file, "w", newline="") as file:

        fieldnames = results[0].keys()

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(results)

    summary_file = output_directory / "dummy_agent_summary.csv"

    with open(summary_file, "w", newline="") as file:

        fieldnames = summary[0].keys()

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(summary)

    print()
    print("Results saved:")
    print(detailed_file)
    print(summary_file)


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    results = run_experiments()

    summary = create_summary(results)

    save_results(results, summary)

    print()
    print("All experiments completed!")