"""Run with: uv run python -m analysis.run_analysis.human_replication"""

from analysis.analyses import MAIN_TREATMENTS
from analysis.handler import run_analysis
from human_benchmark.process_sessions import PLAYERS, RAW_SESSIONS, RUN_NAME, load_human_players

ANALYSIS_IDS = [
    1,  # Figure 1. Initial choices in 4A and 4P
    2,  # Figure 2. Initial choices across treatments and round blocks
    3,  # Figure 3. Initial choices, revision offers, and changes across all four treatments
]
METADATA = {
    "analysis_name": "human_replication",
    "run_name": RUN_NAME,
    "selection": "Completed responses in the four main lottery treatments",
    "source": str(RAW_SESSIONS),
    "player_data": str(PLAYERS),
}


def main():
    if not PLAYERS.is_file():
        raise SystemExit(f"Missing {PLAYERS}. Run uv run python -m human_benchmark.process_sessions first.")
    players = [
        p for p in load_human_players()
        if p["run_name"] == RUN_NAME and p.get("treatment") in MAIN_TREATMENTS
    ]
    if not players:
        raise SystemExit(f"No matching players in {RUN_NAME}.")
    run_analysis(players, METADATA, ANALYSIS_IDS)


if __name__ == "__main__":
    main()
