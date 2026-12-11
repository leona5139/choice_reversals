# Analysis

Choose players in the run script and call `run_analysis` once per output folder. This produces Figures 1 and 3 for Luna across two runs.

```python
players = load_players("pilot_1") + load_players("milestone_2")
luna = [p for p in players if p["model"] == "openai/gpt-6-luna"]
run_analysis(luna, {"analysis_name": "luna_main"}, [1, 3])
```

`analysis_name` sets the folder under `output/analysis/`. An empty list of IDs runs all available analyses.

From the repository folder:

```sh
uv run python -m analysis.run_analysis.pilot_1
```

- `metadata.json`: notes, timestamp, selected players, and files updated this run.
- `decisions.csv`: every player's rounds, allocations, and choice categories.
- `00_overview.csv`: counts by model setup, treatment, and task.
- `01_fig1_choices.csv` / `.png`: pure A/P treatments, rounds 1–4.
- `02_fig2_choices.csv` / `.png`: all treatments, rounds 1–2, 3–4, and 5–8.
- `03_fig3_revisions.csv` / `.png` pool rounds 5–8 of all four treatments. The panels show all initial choices, responses to revision offers (including keeps), and changed allocations. Both revision panels measure consistency over each player’s full set of responses to offers.
- `22_fig1_comparison` and `23_fig3_comparison` stack pooled LLMs above humans on a common scale. Each saves a slide-sized PNG and a CSV.
- `04_fig1_by_model` and `05_fig3_by_model` show category shares for each model setting. Pass `show_legend=True` to either by-model function to include within-player consistency. Large figures also have numbered PNGs with four or six settings per page, respectively.
- ID 6 saves `06_tvd_6_blocks`. ID 12 saves `12_tvd_12_blocks`. Each includes the heatmap and its counts. [TVD definition and block selection](../docs/analysis/tvd.md)
- `07_5_5_frames.csv` gives the initial 5/5 rates in 4A and 4P for rounds 1–4.
- `08_5_5_framing_and_revisions.png` pairs those rates with 5/5 choices before and after a revision offer. In `08_5_5_revisions.csv`, the summary sums counts and averages the four treatment rates equally. A treatment with no changes leaves its share of changes to 5/5 and the mean of that share blank.
- ID 9 saves `09_summary_6_blocks`. ID 13 saves `13_summary_12_blocks`. Each table averages its block TVDs with equal weight and exports to CSV and TeX.
- IDs 14 (ex ante allocation), 19 (ex post allocation), and 10 (assigned-split revision) pool replies across the ten unequal computer splits, with one bar per model setting.
- IDs 15, 20, and 11 show the same choices at each computer split. At the midpoint, the diamond shows the share choosing 5/5. Each chart includes a CSV of its counts.

- Counterfactuals (IDs 16–18) use an inserted reply. IDs 16 and 17 start from an ex ante equalizing split. ID 18 groups final replies, including keeps, by the inserted choice category. The 5/5 computer split is reported separately.

`uv run python -m analysis.run_analysis.example` reads the saved runs. `milestone_2` writes to `final_test_main`, `baseline_check` to `final_test_allocations`, and `counterfactuals` to `final_test_history`. Figures use saved players. The presentation shows illustrative threads for `FA_7_P` and `ASR_7_H3` until those treatments have saved examples. [Example run script](run_analysis/example.py)

ID 21 groups stated preferences at temperature 0 by question. It saves all replies in one CSV and a separate TeX table for each question in `output/analysis/stated_preference/`. Multiple replies from the same model setting are flagged and shown together.

The by-model charts group by model, temperature, reasoning, prompt version, and run. The CSVs keep the prompt version. Charts and tables label it only when the models use more than one version.
Baseline and counterfactual summaries show all model settings together. Charts by computer allocation fit 12 settings per PNG. Each CSV includes all settings.

Figures 1 and 2 pool initial choices across models and exclude skipped decisions. Figure 1 shades
each category by its frequency within a player's choices. Figure 2 uses plain bars.

Add plots to `analyses.py`. Each takes `(rows, folder)` and returns its output paths.
Register each in `handler.py` as `ID: (function, eligible_treatments)`. The handler writes every selected round to `decisions.csv` and passes only matching rows to each function. An ID with no matching players is skipped.
For ASR, `initial` holds the assigned split and `revision` holds the reply, including keeps. For FA, the reply goes in `initial`. Category columns are blank when the computer splits 5/5.
Keep shared calculations in `utils.py` and select players in the run script.

For the human figures, build `human_benchmark/processed/players.jsonl` once, then run the replication.

```sh
uv run python -m human_benchmark.process_sessions
uv run python -m analysis.run_analysis.human_replication
```

To verify the saved runs, use `uv run python -m analysis.checks.pilot_replies` or `uv run python -m analysis.checks.replay_milestone_2`.
