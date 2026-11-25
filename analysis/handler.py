"""Run selected analyses and save their CSV tables and figures."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from analysis import analyses
from analysis.utils import round_rows, write_csv
from simulation.treatments import ASSIGNED_SPLITS

ANALYSES = {
    0: (analyses.overview, analyses.MAIN_TREATMENTS),
    1: (analyses.figure_1, analyses.FIG1_TREATMENTS),
    2: (analyses.figure_2, analyses.MAIN_TREATMENTS),
    3: (analyses.figure_3, analyses.MAIN_TREATMENTS),
    4: (analyses.figure_1_by_model, analyses.FIG1_TREATMENTS),
    5: (analyses.figure_3_by_model, analyses.MAIN_TREATMENTS),
    6: (analyses.initial_choice_tvd, analyses.MAIN_TREATMENTS),
    7: (analyses.equal_split_frames, analyses.FIG1_TREATMENTS),
    8: (analyses.equal_split_revisions, analyses.MAIN_TREATMENTS),
    9: (analyses.comparison_tables, analyses.MAIN_TREATMENTS),
    10: (analyses.asr_choices, ASSIGNED_SPLITS),
    11: (analyses.asr_choices_by_split, ASSIGNED_SPLITS),
    12: (analyses.initial_choice_tvd_12_blocks, analyses.MAIN_TREATMENTS),
    13: (analyses.comparison_tables_12_blocks, analyses.MAIN_TREATMENTS),
}


def run_analysis(players, analysis_id, metadata=None, analysis_ids=None):
    if not players:
        raise ValueError("no players selected; run a simulation or check the selection")
    selected_ids = list(analysis_ids or ANALYSES)
    unknown = set(selected_ids) - ANALYSES.keys()
    if unknown:
        raise ValueError(f"unknown analysis IDs: {sorted(unknown)}")
    rows = round_rows(players)
    if not rows:
        raise ValueError("selected players have no saved rounds")
    folder = Path("output") / "analysis" / analysis_id
    folder.mkdir(parents=True, exist_ok=True)
    files = [write_csv(folder / "decisions.csv", rows)]
    skipped = set()
    for number in selected_ids:
        analysis, treatments = ANALYSES[number]
        eligible = [row for row in rows if row["treatment"] in treatments]
        if eligible:
            files += analysis(eligible, folder)
        else:
            skipped.add(f"{number:02d}")
            print(f"Skipping analysis {number:02d}: no selected players in its treatments.")
    metadata_path = folder / "metadata.json"
    if skipped and metadata_path.is_file():
        for name in json.loads(metadata_path.read_text()).get("files", ()):
            if Path(name).name == name and name.partition("_")[0] in skipped:
                (folder / name).unlink(missing_ok=True)
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    details = {
        **(metadata or {}),
        "analysis_id": analysis_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "analysis_ids": selected_ids,
        "player_count": len(players),
        "round_count": len(rows),
        "player_ids": [p["player_id"] for p in players],
        "git_commit": commit,
        "files": [p.name for p in files],
    }
    metadata_path.write_text(json.dumps(details, indent=2) + "\n")
    print(f"Saved analysis to {folder}")
    return folder
