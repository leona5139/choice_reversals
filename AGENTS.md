# Analysis flow

1. Create or edit a script in `analysis/run_analysis/`. Load the saved players and filter by run, treatment, or model setting.
2. Set `analysis_name`, select the analysis IDs, and call `run_analysis` once per output folder. See [example.py](analysis/run_analysis/example.py). For a new ID, follow the steps below.
3. Run the script from the repo root. For the example, use `uv run python -m analysis.run_analysis.example`.
4. Use `\input{...}` for TeX tables and `\includegraphics{...}` for figures from `output/analysis/<analysis_name>/` in the writeup.

## Add a graph or table

1. Add a function that takes `(rows, folder)` in [analyses.py](analysis/analyses.py). Group decisions there and reuse calculations from [utils.py](analysis/utils.py).
2. Register the function and its eligible treatments under the next free ID in [handler.py](analysis/handler.py).
3. Use the ID as the filename prefix. Save `NN_name.csv` and any matching PNG or TeX file, then return the list of output paths.
