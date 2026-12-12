"""Run with: uv run python -m analysis.run_analysis.robustness"""
from analysis.analyses import MAIN_TREATMENTS
from analysis.handler import run_analysis
from main import TEMPERATURE_2_SETTINGS
from simulation.results import load_players


def select_players(run_name, temperature, *, settings=None, ask_why=False):
    return [
        p for p in load_players(run_name)
        if p["run_name"] == run_name and p["treatment"] in MAIN_TREATMENTS
        and p["prompt_version"] == "prompt_a" and p["temperature"] == temperature
        and p.get("ask_why", False) == ask_why
        and (settings is None or (p["model"], p["reasoning"]) in settings)
    ]


def draw_key(player):
    return (player["model"], player["reasoning"], player["treatment"], player["player_number"], player["seed"])


def load_temperature_players():
    original = select_players("milestone_2", 1, settings=TEMPERATURE_2_SETTINGS)
    hotter = select_players("temperature_2", 2, settings=TEMPERATURE_2_SETTINGS)
    shared_draws = {draw_key(p) for p in original} & {draw_key(p) for p in hotter}
    paired = [p for p in original + hotter if draw_key(p) in shared_draws]
    return paired, hotter


def run_ask_why():
    explained = select_players("ask_why", 1, ask_why=True)
    run_analysis(explained, {"analysis_name": "ask_why", "run_name": "ask_why"}, [4, 5, 25])


def main():
    paired, hotter = load_temperature_players()
    run_analysis(paired, {"analysis_name": "temperature_comparison", "runs": ["milestone_2", "temperature_2"]}, [24])
    run_analysis(hotter, {"analysis_name": "temperature_2", "run_name": "temperature_2"}, [4, 5])
    run_ask_why()


if __name__ == "__main__":
    main()
