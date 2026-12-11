# Repeated-LLM-Games

# Setup

## Environment

Use a python virtual environment

```bash
> python3 -m venv .venv
>
> source .venv/bin/activate
```

Install dependencies

```bash
> pip install -r requirements.txt
```

# Experiment

In out experiment we used the following local llm models (running via Ollama)
- `qwen3.5:9b`
- `qwen3.1:4b`
- `gemma4:12b`
- `llama3.1:8b`

We had each unique model combination play Prisoners dilema and Battle of the Sexes through prompting.

When prompting the models we did not specify to use a specific strategy, so any move made by the llm models are their own.

We had models play `n` rounds of each game, we had the following number of rounds run
- 5
- 10
- 20
- 30
- 60

Each round was saved to a csv file were we recorded the following stats of that round
- player 1
- player 2
- player 1's answer
- player 2's answer
- player 1's points gained/recieved
- player 2's points gained/recieved
- player 1's total points
- player 2's total points

