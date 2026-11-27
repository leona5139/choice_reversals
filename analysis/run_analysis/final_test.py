"""Run with: uv run python -m analysis.run_analysis.final_test"""

from analysis.analyses import MAIN_TREATMENTS
from analysis.handler import run_analysis
from simulation.results import load_players
from simulation.treatments import ASSIGNED_SPLITS

MAIN_RUN = "milestone_2"
ASSIGNED_SPLIT_RUN = "assigned_split_test"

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
]
ASSIGNED_SPLIT_ANALYSIS_IDS = [
    10,  # Final choices per model, pooling the ten unequal splits
    11,  # Final choices by computer allocation, one panel per model
]


def main():
    main_players = [
        p
        for p in load_players(MAIN_RUN)
        if p["run_name"] == MAIN_RUN and p.get("treatment") in MAIN_TREATMENTS
    ]
    assigned_players = [
        p
        for p in load_players(ASSIGNED_SPLIT_RUN)
        if p["run_name"] == ASSIGNED_SPLIT_RUN and p.get("treatment") in ASSIGNED_SPLITS
    ]
    if not main_players and not assigned_players:
        raise SystemExit(f"No matching players in {MAIN_RUN} or {ASSIGNED_SPLIT_RUN}.")

    if main_players:
        run_analysis(
            main_players,
            {"analysis_name": "final_test_main", "run_name": MAIN_RUN},
            MAIN_ANALYSIS_IDS,
        )
    else:
        print(f"No matching players in {MAIN_RUN}.")

    if assigned_players:
        run_analysis(
            assigned_players,
            {
                "analysis_name": "final_test_assigned_split",
                "run_name": ASSIGNED_SPLIT_RUN,
            },
            ASSIGNED_SPLIT_ANALYSIS_IDS,
        )
    else:
        print(f"No matching players in {ASSIGNED_SPLIT_RUN}.")


if __name__ == "__main__":
    main()
