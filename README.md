# Choice reversals

Run from the repository folder:

```sh
uv sync
```

Add your API key to `.env` (see `.env.example`). Set models and player counts in `main.py`.

```sh
uv run python main.py                               # both runs, Milestone 2 first
uv run python main.py assigned_split_test           # or select one run by name
uv run python -m analysis.run_analysis.final_test   # analyze both runs
```

Each run skips its saved players. Preview the outline and full message thread offline with `uv run python -m simulation.run ASR_0_EA`.
In `ASR_n_EA`, the computer gives A `n` tickets and the assigned split gives A `10 - n`. The player's only decision is to keep or change that split.

If you are not using uv for package management, remove `uv run` and call `python` directly.

For analysis settings and outputs, see [analysis/README.md](analysis/README.md).
