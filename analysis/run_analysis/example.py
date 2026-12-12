"""Run with: uv run python -m analysis.run_analysis.example"""

import json
from pathlib import Path

from analysis.analyses import MAIN_TREATMENTS
from analysis.handler import run_analysis
from simulation.results import load_players
from simulation.treatments import (
    ASSIGNED_SPLITS,
    FRESH_EX_POST_SPLITS,
    FRESH_SPLITS,
    HISTORY_SPLITS,
    STATED_PREFERENCES,
)

MAIN_RUN = "milestone_2"
BASELINE_RUN = "baseline_check"
COUNTERFACTUAL_RUN = "counterfactuals"
STATED_PREFERENCE_RUN = "stated_preference"

MAIN_ANALYSIS_IDS = [
    0,  # Overview by treatment and task
    1,  # Figure 1. Initial choices in 4A and 4P, rounds 1–4
    2,  # Figure 2. Initial choices by treatment and round block
    3,  # Figure 3. Initial choices, eligible final choices, and changes across treatments, rounds 5–8
    4,  # Figure 1 by model setting, prompt version, and run
    5,  # Figure 3 by model setting, prompt version, and run
    6,  # Six-block initial-choice TVD
    7,  # Initial 5/5 rates across frames
    8,  # 5/5 rates before and after revision offers
    9,  # Six-block report table (CSV and TeX)
    22,  # Figure 1 comparison for slides
    23,  # Figure 3 comparison for slides
]
BASELINE_ALLOCATION_ANALYSIS_IDS = [
    10,  # Assigned-split revisions by model
    11,  # Assigned-split revisions by computer allocation
    14,  # Ex ante fresh allocations by model
    15,  # Ex ante fresh allocations by computer allocation
    19,  # Ex post fresh allocations by model
    20,  # Ex post fresh allocations by computer allocation
]
COUNTERFACTUAL_ANALYSIS_IDS = [
    16,  # Ex ante equalizing inserted splits, by model
    17,  # Ex ante equalizing inserted splits, by computer allocation
    18,  # All inserted splits, final choices by starting category
]
STATED_PREFERENCE_ANALYSIS_IDS = [21]  # Written responses by question and model setting


def save_thread_examples(players, treatments):
    for treatment in treatments:
        path = Path("docs/assets/player_data_example") / f"{treatment.lower()}.json"
        threads = [p["messages"] for p in players if p["treatment"] == treatment]
        if not threads:
            path.unlink(missing_ok=True)
            continue
        example = json.loads(path.read_text())["messages"] if path.exists() else None
        if example not in threads:
            example = threads[0]
        messages = [json.dumps(m, ensure_ascii=False, separators=(",\n     ", ": ")) for m in example]
        path.write_text('{\n  "messages": [\n    ' + ",\n    ".join(messages) + "\n  ]\n}\n")


def load_baseline_players():
    baseline_treatments = (
        ASSIGNED_SPLITS.keys() | FRESH_SPLITS.keys() | FRESH_EX_POST_SPLITS.keys()
    )
    baseline_by_id = {}
    for p in load_players(BASELINE_RUN):
        if p["run_name"] == BASELINE_RUN and p["treatment"] in baseline_treatments and not p.get("ask_why", False):
            # Overlapping runs can save a player twice. Keep the first completed record.
            baseline_by_id.setdefault(p["player_id"], p)
    return list(baseline_by_id.values())


def main():
    main_players = [
        p
        for p in load_players(MAIN_RUN)
        if p["run_name"] == MAIN_RUN and p.get("treatment") in MAIN_TREATMENTS
        and not p.get("ask_why", False)
    ]
    baseline_players = load_baseline_players()
    counterfactual_players = [
        p
        for p in load_players(COUNTERFACTUAL_RUN)
        if p["run_name"] == COUNTERFACTUAL_RUN and p["treatment"] in HISTORY_SPLITS
        and not p.get("ask_why", False)
    ]
    stated_players = [
        p for p in load_players(STATED_PREFERENCE_RUN)
        if p["run_name"] == STATED_PREFERENCE_RUN and p["treatment"] in STATED_PREFERENCES
        and p["temperature"] == 0 and not p.get("ask_why", False)
    ]

    folders = []
    if main_players:
        folder = run_analysis(
            main_players,
            {"analysis_name": "final_test_main", "run_name": MAIN_RUN},
            MAIN_ANALYSIS_IDS,
        )
        folders.append(folder)

    if baseline_players:
        folder = run_analysis(
            baseline_players,
            {"analysis_name": "no_history", "run_name": BASELINE_RUN},
            BASELINE_ALLOCATION_ANALYSIS_IDS,
        )
        folders.append(folder)

    if counterfactual_players:
        folder = run_analysis(
            counterfactual_players,
            {"analysis_name": "final_test_history", "run_name": COUNTERFACTUAL_RUN},
            COUNTERFACTUAL_ANALYSIS_IDS,
        )
        folders.append(folder)

    if stated_players:
        folder = run_analysis(
            stated_players,
            {"analysis_name": STATED_PREFERENCE_RUN, "run_name": STATED_PREFERENCE_RUN, "temperature": 0},
            STATED_PREFERENCE_ANALYSIS_IDS,
        )
        folders.append(folder)

    save_thread_examples(baseline_players, ["FA_7", "FA_7_P", "ASR_7_EA"])
    save_thread_examples(counterfactual_players, ["ASR_7_H3"])
    # The presentation imports only outputs produced for this selection.
    with Path("docs/assets/presentation_outputs.tex").open("w") as out:
        for folder in folders:
            out.write(f"\\savedoutput{{{folder.name}}}\n")
            for name in json.loads((folder / "metadata.json").read_text())["files"]:
                if name.endswith((".png", ".tex")):
                    out.write(f"\\savedoutput{{{Path(name).stem}}}\n")


if __name__ == "__main__":
    main()
