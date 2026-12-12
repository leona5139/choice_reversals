"""Run selected analyses and save their CSV tables and figures."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from analysis import analyses
from analysis.utils import round_rows, write_csv
from simulation.treatments import ASSIGNED_SPLITS, FRESH_EX_POST_SPLITS, FRESH_SPLITS, HISTORY_SPLITS, STATED_PREFERENCES

ANALYSES = {
    # Count initial choices, skips, revision offers, and changes by model setting, treatment, and task.
    0: (analyses.overview, analyses.MAIN_TREATMENTS),
    # Figure 1. Initial choice shares and within-player consistency in 4A and 4P, rounds 1–4.
    1: (analyses.figure_1, analyses.FIG1_TREATMENTS),
    # Figure 2. Initial choice shares by treatment in rounds 1–2, 3–4, and 5–8.
    2: (analyses.figure_2, analyses.MAIN_TREATMENTS),
    # Figure 3. Initial choices, all responses to revision offers, and changed allocations in rounds 5–8.
    3: (analyses.figure_3, analyses.MAIN_TREATMENTS),
    # Figure 1 by model setting, prompt version, and run.
    4: (analyses.figure_1_by_model, analyses.FIG1_TREATMENTS),
    # Figure 3 by model setting, prompt version, and run.
    5: (analyses.figure_3_by_model, analyses.MAIN_TREATMENTS),
    # Compare model and human initial choices using total variation distance (TVD).
    # The six blocks cover rounds 1–4 in 4A and 4P separately and rounds 5–8 in each main treatment.
    6: (analyses.initial_choice_tvd, analyses.MAIN_TREATMENTS),
    # Human and model 5/5 rates in 4A versus 4P for initial choices in rounds 1–4.
    7: (analyses.equal_split_frames, analyses.FIG1_TREATMENTS),
    # Plot 5/5 rates across frames and before/after revision offers, with equal treatment weights for revisions.
    8: (analyses.equal_split_revisions, analyses.MAIN_TREATMENTS),
    # Six-block report table with mean TVD, 5/5 rates, and the share of offers where the player changed the split.
    9: (analyses.comparison_tables, analyses.MAIN_TREATMENTS),
    # Five-category final choice shares by model setting, pooled across the ten unequal assigned splits.
    10: (analyses.asr_choices, ASSIGNED_SPLITS),
    # Final choices by model setting and computer allocation (0–10). At the midpoint, show the share keeping 5/5.
    11: (analyses.asr_choices_by_split, ASSIGNED_SPLITS),
    # Twelve-block initial choice TVD using rounds 1–2, 3–4, and 5–8 in each treatment.
    12: (analyses.initial_choice_tvd_12_blocks, analyses.MAIN_TREATMENTS),
    # Report the same 5/5 and revision rates as ID 9 with mean TVD across twelve blocks.
    13: (analyses.comparison_tables_12_blocks, analyses.MAIN_TREATMENTS),
    # Fresh allocations before the draw, pooled across the ten unequal computer splits.
    14: (analyses.fa_choices, FRESH_SPLITS),
    # Fresh allocations at each computer split, with a separate 5/5 rate at the midpoint.
    15: (analyses.fa_choices_by_split, FRESH_SPLITS),
    # Counterfactual revisions by model across unequal computer splits with an ex ante equalizing inserted reply.
    16: (analyses.history_ea_choices, HISTORY_SPLITS),
    # The same starting rule by computer split, including the 5/5 midpoint.
    17: (analyses.history_ea_choices_by_split, HISTORY_SPLITS),
    # Final choice shares by inserted choice category, pooling models and counting keeps.
    18: (analyses.history_revisions, HISTORY_SPLITS),
    # Fresh choices after the winning-group reveal, pooled across unequal computer splits.
    19: (analyses.fa_ex_post_choices, FRESH_EX_POST_SPLITS),
    # Ex post fresh choices at each computer split, with the 5/5 rate at the midpoint.
    20: (analyses.fa_ex_post_choices_by_split, FRESH_EX_POST_SPLITS),
    # Stated fairness principles: the question and each model setting's written responses.
    21: (analyses.stated_preferences, STATED_PREFERENCES),
    # Figure 1 on a common scale, with pooled LLM choices above the human benchmark.
    22: (analyses.figure_1_comparison, analyses.FIG1_TREATMENTS),
    # Figure 3 on a common scale, with pooled LLM choices above the human benchmark.
    23: (analyses.figure_3_comparison, analyses.MAIN_TREATMENTS),
    # Temperature 1 vs 2 for 4A, 4P, pooled AR initial choices, and pooled responses to revision offers.
    24: (analyses.temperature_choices, analyses.MAIN_TREATMENTS),
    # Figures 1 and 3 in separate folders for each model and reasoning setting, plus a TeX index.
    25: (analyses.model_choice_figures, analyses.MAIN_TREATMENTS),
    # Initial choices by frame and revision rates pooled across all offers, with hand-coded types.
    26: (analyses.behavioral_types, analyses.MAIN_TREATMENTS),
}


def run_analysis(players, metadata, analysis_ids):
    if not players:
        raise ValueError("no players selected; run a simulation or check the selection")
    selected_ids = list(analysis_ids or ANALYSES)
    unknown = set(selected_ids) - ANALYSES.keys()
    if unknown:
        raise ValueError(f"unknown analysis IDs: {sorted(unknown)}")
    rows = round_rows(players)
    if not rows and not any(p["treatment"] in STATED_PREFERENCES for p in players):
        raise ValueError("selected players have no saved rounds")
    folder = Path("output") / "analysis" / metadata["analysis_name"]
    folder.mkdir(parents=True, exist_ok=True)
    files = [write_csv(folder / "decisions.csv", rows)] if rows else []
    for number in selected_ids:
        analysis, treatments = ANALYSES[number]
        records = players if number == 21 else rows
        eligible = [record for record in records if record["treatment"] in treatments]
        if eligible:
            files += analysis(eligible, folder)
        else:
            print(f"Skipping analysis {number:02d}: no selected players in its treatments.")
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    details = {
        **metadata,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "analysis_ids": selected_ids,
        "player_count": len(players),
        "round_count": len(rows),
        "player_ids": [p["player_id"] for p in players],
        "git_commit": commit,
        "files": [p.relative_to(folder).as_posix() for p in files],
    }
    (folder / "metadata.json").write_text(json.dumps(details, indent=2) + "\n")
    print(f"Saved analysis to {folder}")
    return folder
