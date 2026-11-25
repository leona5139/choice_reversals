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
    0,
    1,
    2,
    3,
    4,
    5,  # Overview and the paper figures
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
