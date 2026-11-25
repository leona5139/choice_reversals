"""Run with: uv run python -m analysis.run_analysis.final_test"""

from pathlib import Path

from analysis.analyses import MAIN_TREATMENTS
from analysis.handler import run_analysis
from simulation.results import load_players
from simulation.treatments import ASSIGNED_SPLITS

RUN_TREATMENTS = {
    "milestone_2": MAIN_TREATMENTS,
    "assigned_split_test": ASSIGNED_SPLITS,
}
ANALYSIS_IDS = [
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
    10,  # Final choices per model, pooling the ten unequal splits
    11,  # Final choices by computer allocation, one panel per model
]
METADATA = {"runs": list(RUN_TREATMENTS)}


def main():
    players = []
    for run_name, treatments in RUN_TREATMENTS.items():
        selected = [
            {**p, "run_name": run_name}
            for p in load_players(run_name)
            if p.get("run_name", run_name) == run_name and p["treatment"] in treatments
        ]
        players.extend(selected)
        print(f"{run_name}: {len(selected)} players")

    run_analysis(players, Path(__file__).stem, METADATA, ANALYSIS_IDS)


if __name__ == "__main__":
    main()
