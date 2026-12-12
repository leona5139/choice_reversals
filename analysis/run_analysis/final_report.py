"""Run with: uv run python -m analysis.run_analysis.final_report"""

from analysis.analyses import FIG1_TREATMENTS
from analysis.handler import run_analysis
from analysis.run_analysis.example import (
    BASELINE_ALLOCATION_ANALYSIS_IDS, BASELINE_RUN, MAIN_RUN, load_baseline_players,
)
from analysis.run_analysis.human_replication import main as run_human_replication
from analysis.run_analysis.robustness import load_temperature_players, run_ask_why, select_players


def main():
    run_human_replication()
    players = select_players(MAIN_RUN, 1)
    run_analysis(
        [p for p in players if p["treatment"] in FIG1_TREATMENTS],
        {"analysis_name": "initial_choices", "run_name": MAIN_RUN},
        [4],  # Figure 1 by model setting
    )
    run_analysis(
        players,
        {"analysis_name": "behavioral_types", "run_name": MAIN_RUN},
        [5, 26],  # Figure 3 by model setting and the main comparison table
    )
    paired, _ = load_temperature_players()
    run_analysis(
        paired,
        {"analysis_name": "temperature_comparison", "runs": ["milestone_2", "temperature_2"]},
        [24],  # Matched choices at temperatures 1 and 2
    )
    run_analysis(
        load_baseline_players(),
        {"analysis_name": "no_history", "run_name": BASELINE_RUN},
        BASELINE_ALLOCATION_ANALYSIS_IDS,
    )
    run_ask_why()


if __name__ == "__main__":
    main()
