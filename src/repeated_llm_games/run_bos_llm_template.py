
import csv
import random
from pathlib import Path


# --------------------------------------------------
# Experiment settings
# --------------------------------------------------

NUM_ROUNDS = 10
NUM_REPETITIONS = 20

ACTIONS = ["J", "F"]
RANDOM_SEED = 42

random.seed(RANDOM_SEED)


# --------------------------------------------------
# Battle of the Sexes payoff matrix
# --------------------------------------------------
# Player 1 prefers (J, J); Player 2 prefers (F, F).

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


def validate_move(move):
    if move not in ACTIONS:
        raise ValueError(
            f"Invalid move: {move!r}. The agent must return 'J' or 'F'."
        )
    return move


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


def paper_alternating_agent(history, player):

    if player == "Player 1":
        first_move = "F"
    else:
        first_move = "J"

    if len(history) % 2 == 0:
        return first_move

    return "J" if first_move == "F" else "F"


# --------------------------------------------------
# LLM integration placeholders
# --------------------------------------------------
# All agents used by play_game() follow this interface:
#
#     agent(history, player) -> "J" or "F"
#
# `history` contains ONLY completed previous rounds. Each entry has:
#     {"own_move": ..., "opponent_move": ...}
#
# Both players choose their current move before either current move is  
  
# Then add agents like these:
#
# LLM_AGENTS = {
#     "Qwen Baseline": make_llm_agent("qwen3.5:9b", use_scot=False),
#     "Qwen SCoT": make_llm_agent("qwen3.5:9b", use_scot=True),
# }
#
# To run baseline-vs-LLM experiments, combine the dictionaries:
# ALL_AGENTS = {**BASELINE_AGENTS, **LLM_AGENTS}

LLM_AGENTS = {}
ALL_AGENTS = {**BASELINE_AGENTS, **LLM_AGENTS}


# --------------------------------------------------
# Play one repeated game
# --------------------------------------------------

def play_game(agent1, agent2, agent1_name, agent2_name, match_id):
    total1 = 0
    total2 = 0

    coordinated_rounds = 0
    results = []

    history1 = []
    history2 = []

    for round_number in range(1, NUM_ROUNDS + 1):

        move1 = validate_move(agent1(history1, "Player 1"))
        move2 = validate_move(agent2(history2, "Player 2"))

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
# Run all ordered matchups
# --------------------------------------------------

def run_experiments(agents=None):
    if agents is None:
        agents = ALL_AGENTS

    if not agents:
        raise ValueError("No agents were provided for the experiment.")

    all_results = []
    match_id = 0
    agent_names = list(agents.keys())

    total_matchups = len(agent_names) * len(agent_names)
    total_matches = total_matchups * NUM_REPETITIONS

    print("Starting Battle of the Sexes experiments...")
    print(f"Agents: {len(agent_names)}")
    print(f"Unique ordered matchups: {total_matchups}")
    print(f"Repetitions per matchup: {NUM_REPETITIONS}")
    print(f"Rounds per match: {NUM_ROUNDS}")
    print(f"Total matches: {total_matches}")
    print()

    for agent1_name, agent1 in agents.items():
        for agent2_name, agent2 in agents.items():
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

def save_results(results, summary, output_prefix="bos_template"):
    if not results or not summary:
        raise ValueError("Cannot save empty experiment results.")

    output_directory = Path(__file__).parent / "bos_results"
    output_directory.mkdir(parents=True, exist_ok=True)

    detailed_file = output_directory / f"{output_prefix}_results.csv"
    summary_file = output_directory / f"{output_prefix}_summary.csv"

