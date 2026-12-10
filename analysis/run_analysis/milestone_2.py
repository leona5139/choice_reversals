"""Run with: uv run python -m analysis.run_analysis.milestone_2"""

from analysis.analyses import MAIN_TREATMENTS
from analysis.handler import run_analysis
from simulation.results import load_players

RUN_NAME = "milestone_2"
ANALYSIS_IDS = [
    0,  # Overview by treatment and task
    1,  # Figure 1. Initial choices in 4A and 4P, rounds 1–4
    2,  # Figure 2. Initial choices by treatment and round block
    3,  # Figure 3. Initial choices, eligible final choices, and changes across treatments, rounds 5–8
    4,  # Figure 1 by model setting, prompt version, and run
    5,  # Figure 3 by model setting, prompt version, and run
    6,  # Six-block initial-choice TVD
    7,  # Initial 5/5 counts in 4A and 4P, rounds 1–4
    8,  # Combined 5/5 figure and revision rates by treatment
    9,  # Six-block report table (CSV and TeX)
    12,  # Twelve-block initial-choice TVD
    13,  # Twelve-block report table (CSV and TeX)
]

METADATA = {
    "analysis_name": "milestone_2",
    "run_name": RUN_NAME,
    "title": "Milestone 2 analysis",
    "selection": f"All rounds from {RUN_NAME} for {', '.join(MAIN_TREATMENTS)}",
    "notes": "",
}


def main():
    players = [
        p for p in load_players(RUN_NAME)
        if p["run_name"] == RUN_NAME and p.get("treatment") in MAIN_TREATMENTS
        and not p.get("ask_why", False)
    ]
    if not players:
        raise SystemExit(f"No matching players in {RUN_NAME}.")
    run_analysis(players, METADATA, ANALYSIS_IDS)


if __name__ == "__main__":
    main()
