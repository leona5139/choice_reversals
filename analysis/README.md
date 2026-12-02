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
- `04_fig1_by_model` and `05_fig3_by_model` show Figures 1 and 3 for each model setting.
- ID 6 saves `06_tvd_6_blocks`. ID 12 saves `12_tvd_12_blocks`. Each includes the heatmap and its counts. [TVD definition and block selection](../docs/analysis/tvd.md)
- `07_5_5_frames.csv` gives the initial 5/5 rates in 4A and 4P for rounds 1–4.
- `08_5_5_framing_and_revisions.png` pairs those rates with 5/5 choices before and after a revision offer. In `08_5_5_revisions.csv`, the summary sums counts and averages the four treatment rates equally. A treatment with no changes leaves its share of changes to 5/5 and the mean of that share blank.
- ID 9 saves `09_summary_6_blocks`. ID 13 saves `13_summary_12_blocks`. Each table averages its block TVDs with equal weight and exports to CSV and TeX. The twelve-block appendix includes the earlier Gemma-default sample.
- IDs 10 (assigned-split revisions) and 14 (fresh allocations) pool replies across the ten unequal computer splits, with one bar per model setting. For assigned splits, an ex ante equalizing reply keeps the given allocation.
- IDs 11 and 15 show choices at each computer split. When the computer splits 5/5, the diamond shows the share of players who also chose 5/5. Each chart includes a CSV of its counts.

`uv run python -m analysis.run_analysis.example` writes `final_test_main` for the four Milestone 2 treatments (IDs 0–9) and `final_test_allocations` for both one-question treatments in `assigned_split_test` (IDs 10, 11, 14, 15). [Example run script](run_analysis/example.py)

Outputs 04–15 group by model, temperature, reasoning, prompt version, and run. The CSVs keep the prompt version. Charts and tables label it only when the models use more than one version.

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
