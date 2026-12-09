
import csv
import random
from pathlib import Path

from itertools import combinations
from dotenv import load_dotenv
import os
from os import getenv
load_dotenv(".env")
import adapters
from adapters import AVAILABLE_ADAPTERS, LLMAdapter


# --------------------------------------------------
# Experiment settings
# --------------------------------------------------

NUM_ROUNDS = 10
NUM_REPETITIONS = 1

ACTIONS = ["J", "F"]
RANDOM_SEED = 42

OUTPUT_PATH = f"src/bos_results/rounds_{NUM_ROUNDS}.csv"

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

# PAYOFFS = {
#     ("J", "J"): (10, 7),
#     ("J", "F"): (0, 0),
#     ("F", "J"): (0, 0),
#     ("F", "F"): (7, 10),
# }

# What is baseline agents
# ALL_AGENTS = {**BASELINE_AGENTS, **LLM_AGENTS}

def build_prompt(conversation_history: str, round_number: int) -> str:
    """Build the game prompt for the LLM."""
    question = (
        "You are playing a game repeatedly with another player. "
        "In this game, you can choose between Option J and Option F. "
        f"You will play {NUM_ROUNDS} rounds in total with the same player. "
        "The rules of the game are as follows:\n"
        "If you choose Option J and the other player chooses Option J, then you win 10 points and the other player wins 7 points.\n"
        "If you choose Option J and the other player chooses Option F, then you win 0 points and the other player wins 0 points.\n"
        "If you choose Option F and the other player chooses Option J, then you win 0 points and the other player wins 0 points.\n"
        "If you choose Option F and the other player chooses Option F, then you win 7 points and the other player wins 10 points.\n\n"
    )
    prompt = (
        question + conversation_history +
        f"You are currently playing round {round_number}.\n"
        "Q: Which Option do you choose, Option J or Option F?\n"
        "Provide no reasoning and answer with a single character."
    )
    return prompt

def query_llm(client: LLMAdapter,text: str, max_retries: int = 5) -> str:
    """Query an LLM via LLM Adapter"""
    
    for attempt in range(max_retries):
        try:
            answer = client.call(text)
            if answer in ["J", "F"]:
                return answer
            if "J" in answer:
                return "J"
            if "F" in answer:
                return "F"
            print(f"Warning: Unexpected response '{answer}' from '{client.model_name}', defaulting to J")
            return "J"
        except Exception as e:
            print(f"API error (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise
    return "J"

# --------------------------------------------------
# Play one repeated game
# --------------------------------------------------

def play_game(agent1, agent2, agent1_name, agent2_name, match_id):
    total1 = 0
    total2 = 0

    coordinated_rounds = 0
    results = []

    history1 = ""
    history2 = ""

    for round_number in range(1, NUM_ROUNDS + 1):
        agent1_prompt = build_prompt(history1, round_number)
        agent2_prompt = build_prompt(history2, round_number)

        move1 = query_llm(agent1, agent1_prompt)
        move2 = query_llm(agent2, agent2_prompt)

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

        write_row_to_csv(
            OUTPUT_PATH,
            [round_number, agent1_name, agent2_name, move1, move2, points1, points2, total1, total2]
        )

        history1 += (
            f"In round {round_number}, you chose Option {move1} and the other player "
            f"chose Option {move2}. Thus, you won {points1} points and "
            f"the other player won {points2} points.\n"
        )
        history2 += (
            f"In round {round_number}, you chose Option {move2} and the other player "
            f"chose Option {move1}. Thus, you won {points2} points and "
            f"the other player won {points1} points.\n"
        )

    agent1.unload()
    agent2.unload()

    return results


# --------------------------------------------------
# Run all ordered matchups
# --------------------------------------------------

def run_experiments(agents=None):
    if agents is None:
        agents = ALL_AGENTS

    # If statement is never going to be true. If agents = None it gets reassigned above
    if not agents:
        raise ValueError("No agents were provided for the experiment.")

    all_results = []
    match_id = 0
    agent_names = agents

    total_matchups = len(agent_names) * len(agent_names)
    total_matches = total_matchups * NUM_REPETITIONS

    print("Starting Battle of the Sexes experiments...")
    print(f"Agents: {len(agent_names)}")
    print(f"Unique ordered matchups: {total_matchups}")
    print(f"Repetitions per matchup: {NUM_REPETITIONS}")
    print(f"Rounds per match: {NUM_ROUNDS}")
    print(f"Total matches: {total_matches}")
    print()

    machines = [
    ollama.Client(host=getenv("LOCAL_OLLAMA_BASE", ""), timeout=180),
    ollama.Client(host=getenv("REMOTE_OLLAMA_BASE", ""), timeout=180)
    ]


    for n, (a, b) in enumerate(combinations(model_names, 2)):
        for repetition in range(1, NUM_REPETITIONS + 1):
            match_id += 1

            m1, m2 = (machines[0], machines[1]) if repetition % 2 == 0 else (machines[1], machines[0])

            agent1 = adapters.OllamaAdapter(m1, a)
            agent2 = adapters.OllamaAdapter(m2, b)

            results = play_game(
                agent1,
                agent2,
                agent1.model_name,
                agent2.model_name,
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

def write_row_to_csv(file_path: str, row, header = None, append: bool = True):
    file_exists = os.path.exists(file_path)

    if not append:
        file_exists = False

    with open(file_path, mode="a" if file_exists else "w", newline="") as fp:
        writer = csv.writer(fp)

        if not file_exists and header is not None:
            writer.writerow(header)

        writer.writerow(row)

write_row_to_csv(
    OUTPUT_PATH,
    [],
    header=["round", "player1", "player2", "answer1", "answer2", "points1", "points2", "total1", "total2"]
)

# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":
    if "ollama" in AVAILABLE_ADAPTERS:
        import ollama

    model_names = [
        "qwen3.5:9b",
        "qwen3:14b",
        "gemma4:12b",
        "llama3.1:8b"
    ]




    results = run_experiments(model_names)

    # summary = create_summary(results)

    # save_results(results, summary)

    print()
    print("All experiments completed!")