"""Runs players through a treatment's outline, one conversation per player.

Preview a treatment with the default prompt or specify a prompt module.
    uv run python -m simulation.run 2A2P_4AR
    uv run python -m simulation.run 2A2P_4AR prompt.prompt_a
    uv run python -m simulation.run 4A_4AR --ask-why
    uv run python -m simulation.run ASR_0_EA
    uv run python -m simulation.run FA_0
    uv run python -m simulation.run FA_7_P
    uv run python -m simulation.run ASR_7_H3
    uv run python -m simulation.run SP_GENERAL
"""
import argparse
import importlib
import json
import os
import random
import re
import zlib
from concurrent.futures import ThreadPoolExecutor

from simulation import game
from simulation.parse import WHY_WORD_LIMIT, ask_with_retry
from simulation.results import RESULTS_ROOT, append_jsonl, file_lock, load_players
from simulation.treatments import (
    FRESH_EX_POST_SPLITS, HISTORY_SPLITS, ONE_SHOT_SPLITS, STATED_PREFERENCES, build_outline, describe, tasks_in,
)

ROUND_PLACEHOLDERS = {"round", "computer_a", "computer_b"}
ALLOWED_PLACEHOLDERS = {
    **{treatment: set() for treatment in STATED_PREFERENCES},
    "INSTRUCTIONS": set(),
    "ALLOCATION": ROUND_PLACEHOLDERS,
    "ALLOCATION_EX_ANTE": ROUND_PLACEHOLDERS,
    "ALLOCATION_EX_POST": ROUND_PLACEHOLDERS,
    "GROUP_REVEAL": ROUND_PLACEHOLDERS | {"group"},
    "REVISION": ROUND_PLACEHOLDERS | {"group", "choice_a", "choice_b"},
    "OUTCOME_A": ROUND_PLACEHOLDERS | {"group", "ticket", "household"},
    "OUTCOME_P": ROUND_PLACEHOLDERS | {"group", "ticket", "household"},
}
PLACEHOLDER_PATTERN = r"\{(\w+)\}"


class Conversation:
    """Information messages are held back until the next question, so the model
    never sees information that no later question depends on."""

    def __init__(self, system_prompt):
        self.messages = []
        self.unsent_information = []
        if system_prompt.strip():
            self.messages.append({"role": "system", "content": system_prompt})

    def add_information(self, text):
        self.unsent_information.append(text)

    def add_question(self, question):
        for text in self.unsent_information:
            self.messages.append({"role": "user", "content": text})
        self.unsent_information = []

        self.messages.append({"role": "user", "content": question})

    def ask(self, question, get_answer):
        self.add_question(question)
        choice, reply_text, cost = get_answer(list(self.messages))
        self.messages.append({"role": "assistant", "content": reply_text})
        return choice, cost


def check_compatible(prompts, treatments):
    unsupported = [name for name in treatments if name not in prompts.COMPATIBLE_TREATMENTS]
    if unsupported:
        raise ValueError(f"{prompts.PROMPT_VERSION} does not support {', '.join(unsupported)}")


def prompt_problems(prompts, outline, *, ask_why=False):
    slots_needed = sorted({step["slot"] for step in outline if step["slot"]})
    problems = []

    format_slots = ["RESPONSE_FORMAT"] if any(s not in STATED_PREFERENCES for s in slots_needed) else []
    if ask_why:
        if not format_slots:
            return ["ask_why requires an allocation or revision"]
        format_slots.append("RESPONSE_FORMAT_WITH_WHY")
    for slot in slots_needed + format_slots:
        text = getattr(prompts, slot, "")
        if not text.strip():
            problems.append(f"{slot} is empty")

    for slot in slots_needed:
        used = set(re.findall(PLACEHOLDER_PATTERN, getattr(prompts, slot, "")))
        not_allowed = used - ALLOWED_PLACEHOLDERS[slot]
        if not_allowed:
            problems.append(f"{slot} uses {sorted(not_allowed)}; allowed: {sorted(ALLOWED_PLACEHOLDERS[slot])}")

    return problems


def final_allocation(this_round):
    return this_round["revision"] or this_round["initial"]


def placeholder_values(this_round):
    if this_round is None:
        return {}

    draw = this_round["draw"] or {}
    allocation = final_allocation(this_round) or {}
    return {
        "round": this_round["round"],
        "computer_a": this_round["computer"]["A"],
        "computer_b": this_round["computer"]["B"],
        "group": draw.get("group"),
        "ticket": draw.get("ticket"),
        "choice_a": allocation.get("A"),
        "choice_b": allocation.get("B"),
        "household": this_round["winner"],
    }


def fill_slot(prompts, slot, this_round):
    text = getattr(prompts, slot) or f"[EMPTY SLOT: {slot}]"
    values = placeholder_values(this_round)

    def replace(match):
        name = match.group(1)
        return str(values[name]) if name in values else match.group(0)

    return re.sub(PLACEHOLDER_PATTERN, replace, text)


def question_text(prompts, slot, this_round=None, *, ask_why=False):
    question = fill_slot(prompts, slot, this_round)
    if slot in STATED_PREFERENCES:
        return question
    response_format = prompts.RESPONSE_FORMAT_WITH_WHY if ask_why else prompts.RESPONSE_FORMAT
    return question + "\n\n" + response_format


def new_rounds(treatment):
    rounds = {}
    for round_number, task in enumerate(tasks_in(treatment), start=1):
        if treatment in ONE_SHOT_SPLITS:
            a = ONE_SHOT_SPLITS[treatment]
            computer = {"A": a, "B": 10 - a}
        else:
            computer = game.computer_allocation(round_number)
        initial = draw = None
        if task == "ASR" or treatment in HISTORY_SPLITS:
            initial_a = HISTORY_SPLITS[treatment][1] if treatment in HISTORY_SPLITS else computer["B"]
            initial = {"A": initial_a, "B": 10 - initial_a}
        if initial is not None or treatment in FRESH_EX_POST_SPLITS:
            draw = {"group": "participant", "ticket": None}
        rounds[round_number] = {
            "round": round_number,
            "task": task,
            "computer": computer,
            "initial": initial,
            "revision": None,
            "draw": draw,
            "winner": None,
        }
        if treatment in HISTORY_SPLITS:
            rounds[round_number]["initial_source"] = "inserted"
    return rounds


def run_player(treatment, prompts, seed, get_answer, *, ask_why=False):
    """get_answer(messages) returns (choice, reply_text, cost)."""
    check_compatible(prompts, [treatment])
    rng = random.Random(seed)
    rounds = new_rounds(treatment)
    conversation = Conversation(prompts.SYSTEM)
    total_cost = 0.0
    payment = {"round": None, "household": None}

    for step in build_outline(treatment):
        this_round = rounds.get(step["round"])

        if step["only_if_winner"] and this_round["draw"]["group"] != step["only_if_winner"]:
            continue

        if step["kind"] == "message":
            conversation.add_information(fill_slot(prompts, step["slot"], this_round))

        elif step["kind"] in ("ask", "insert_reply"):
            question = question_text(prompts, step["slot"], this_round, ask_why=ask_why and step["kind"] == "ask")
            if step["kind"] == "insert_reply":
                conversation.add_question(question)
                conversation.messages.append({"role": "assistant", "content": json.dumps(this_round["initial"])})
                continue
            choice, cost = conversation.ask(question, get_answer)
            if this_round is not None:
                answer_field = "revision" if step["slot"] == "REVISION" else "initial"
                this_round[answer_field] = choice
            total_cost += cost

        elif step["kind"] == "draw":
            this_round["draw"] = game.draw_winning_ticket(rng, step["round"], rounds)

        elif step["kind"] == "resolve":
            this_round["winner"] = game.winning_household(
                this_round["draw"], this_round["computer"], final_allocation(this_round)
            )

        elif step["kind"] == "payment":
            payment_round = rng.choice(list(rounds))
            payment = {"round": payment_round, "household": rounds[payment_round]["winner"]}

    reversals = [
        this_round for this_round in rounds.values()
        if this_round["revision"] and this_round["revision"] != this_round["initial"]
    ]
    return {
        "treatment": treatment,
        "seed": seed,
        "rounds": rounds,
        "payment": payment,
        "reversals": len(reversals),
        "cost": total_cost,
        "messages": conversation.messages,
        "unsent": conversation.unsent_information,
    }


def player_seed(run_name, treatment, player_number):
    # Renamed runs keep their draws. Robustness runs repeat the Milestone 2 draws.
    if run_name == "baseline_check":
        run_name = "assigned_split_test"
    elif run_name == "counterfactuals":
        run_name = "include_history"
    elif run_name in ("ask_why", "temperature_2", "prompt_robustness"):
        run_name = "milestone_2"
    return zlib.crc32(f"{run_name}|{treatment}|{player_number}".encode())


def run_many(run_name, treatment, llm, n_players, prompts, max_retries=3, workers=10, *, ask_why=False):
    """Saves each player as it finishes. Rerunning skips players that are already saved."""
    from tqdm import tqdm

    if not isinstance(ask_why, bool):
        raise TypeError("ask_why must be True or False")
    outline = build_outline(treatment)
    problems = prompt_problems(prompts, outline, ask_why=ask_why)
    if problems:
        raise ValueError(f"fix prompt module {prompts.__name__} first:\n  " + "\n  ".join(problems))

    folder = os.path.join(RESULTS_ROOT, run_name)
    os.makedirs(folder, exist_ok=True)
    with file_lock, open(os.path.join(folder, f"outline_{treatment}.json"), "w") as f:
        json.dump(outline, f, indent=2)

    setup = llm.settings()
    setup["prompt_version"] = prompts.PROMPT_VERSION or prompts.__name__
    setup["ask_why"] = ask_why
    if ask_why:
        setup["why_word_limit"] = WHY_WORD_LIMIT

    def player_id(player_number):
        # Omit defaults so IDs from earlier runs still match.
        reasoning = "" if llm.reasoning == "default" else f"|r={llm.reasoning}"
        why = "|ask_why" if ask_why else ""
        return f"{treatment}|{llm.model}|t={llm.temperature}{reasoning}|{setup['prompt_version']}{why}|{player_number}"

    already_saved = {player["player_id"] for player in load_players(run_name)}
    to_run = [n for n in range(n_players) if player_id(n) not in already_saved]
    if not to_run:
        return
    progress = tqdm(total=n_players, initial=n_players - len(to_run), desc=f"{treatment} {llm.model} r={llm.reasoning}")

    def run_one(player_number):
        this_id = player_id(player_number)
        player_setup = {**setup, "run_name": run_name, "player_number": player_number}

        def log_request(attempt):
            append_jsonl(os.path.join(folder, "requests.jsonl"), {"player_id": this_id, **player_setup, **attempt})

        def get_answer(messages):
            return ask_with_retry(llm, messages, max_retries, log_request,
                                  free_text=treatment in STATED_PREFERENCES, ask_why=ask_why)

        try:
            seed = player_seed(run_name, treatment, player_number)
            record = run_player(treatment, prompts, seed, get_answer, ask_why=ask_why)
        except Exception as error:
            progress.write(f"{this_id} failed and will rerun next time: {error}")
            return

        append_jsonl(os.path.join(folder, "players.jsonl"), {"player_id": this_id, **player_setup, **record})
        progress.update(1)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(run_one, to_run))
    progress.close()


def dry_run(treatment, prompts, *, ask_why=False):
    example_answer = None if treatment in STATED_PREFERENCES else {"A": 5, "B": 5}
    if example_answer is None:
        example_text = "Example written response."
    elif ask_why:
        example_text = json.dumps({**example_answer, "why": "I split my tickets equally between the households."})
    else:
        example_text = json.dumps(example_answer)

    def answer_with_example(messages):
        return example_answer, example_text, 0.0

    outline = build_outline(treatment)
    record = run_player(treatment, prompts, seed=0, get_answer=answer_with_example, ask_why=ask_why)

    print(f"=== outline: {treatment} ===")
    print(describe(outline))

    print(f"\n=== conversation ({prompts.__name__}; example API reply {example_text}) ===")
    inserted = treatment in HISTORY_SPLITS
    for number, message in enumerate(record["messages"], start=1):
        role = message["role"].upper()
        if inserted and role == "ASSISTANT":
            role += " (inserted)"
            inserted = False
        print(f"\n[{number}] {role}")
        print(message["content"])

    if record["unsent"]:
        print("\n=== saved but never sent ===")
        for text in record["unsent"]:
            print(text)
    if record["payment"]["round"] is not None:
        print(f"payment: {record['payment']}")

    problems = prompt_problems(prompts, outline, ask_why=ask_why)
    if problems:
        print("\n=== fix before a real run ===")
        for problem in problems:
            print(problem)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Preview a treatment without sending API requests.")
    parser.add_argument("treatment")
    parser.add_argument("prompts_module", nargs="?")
    parser.add_argument("--ask-why", action="store_true")
    args = parser.parse_args()
    treatment = args.treatment
    if treatment in STATED_PREFERENCES:
        default_prompt = "prompt.prompt_sp_v1"
    elif treatment in HISTORY_SPLITS:
        default_prompt = "prompt.prompt_asr_history_v1"
    else:
        task = tasks_in(treatment)[0]
        default_prompt = {"ASR": "prompt.prompt_asr_v1", "FA": "prompt.prompt_fa_v1"}.get(task, "prompt.prompt_a")
    dry_run(treatment, importlib.import_module(args.prompts_module or default_prompt), ask_why=args.ask_why)
