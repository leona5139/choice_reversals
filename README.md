# Choice reversals

Run from the repository folder:

```sh
uv sync
```

Add your API key to `.env` (see `.env.example`). Set models and player counts in `main.py`.

```sh
uv run python main.py                           # run the groups listed below
uv run python -m simulation.scripts.run_parallel # resume across model settings in parallel
uv run python -m analysis.run_analysis.example  # analyze saved players
```

Run individual batches from the repo root.

```sh
uv run python -m simulation.scripts.run_baseline_ex_post
uv run python -m simulation.scripts.run_counterfactuals
```

Stop the active runner before switching. Both resume from saved players. Select groups in `main.py` for a sequential run or in `simulation/scripts/run_parallel.py` for a parallel run. Preview a treatment offline with `uv run python -m simulation.run FA_7_P`.

If you are not using uv for package management, remove `uv run` and call `python` directly.

For analysis settings and outputs, see [analysis/README.md](analysis/README.md).

## Robustness runs

Each run repeats the four main treatments and reuses the Milestone 2 lottery draws for the same player numbers.

```sh
uv run python -m simulation.scripts.run_ask_why
uv run python -m simulation.scripts.run_temperature_2
uv run python -m simulation.scripts.run_prompt_b
```

- `ask_why` asks all 11 settings for an explanation in fewer than 30 words and accepts up to 35. Explanations are saved in `messages`. Earlier records without `why_word_limit` used a limit of 29. Preview with `uv run python -m simulation.run 4A_4AR --ask-why`.
- `temperature_2` runs 20 players per main treatment for each setting in `TEMPERATURE_2_SETTINGS`. Use `--setting MODEL REASONING` to run a subset. [Run configuration](main.py)
- `prompt_robustness` uses all 11 settings. Edit [prompt B](prompt/prompt_b.py) before running it.

`python main.py` runs the original batches, then `ask_why` and `temperature_2`.

## Treatments

**Main treatments** (`milestone_2`). The player and computer each have ten tickets for households A and B. In **A** (ex ante), the player splits their tickets before the draw. In **P** (ex post), they choose only after learning one of their tickets was drawn.

| Treatment | Rounds 1–4 |
|---|---|
| `4A_4AR` | A, A, A, A |
| `4P_4AR` | P, P, P, P |
| `2A2P_4AR` | A, A, P, P |
| `2P2A_4AR` | P, P, A, A |

In rounds 5–8 (**4AR**), the player submits all four splits first. As each winning group is revealed, they can revise that round’s split once if the ticket is theirs.

**Baseline check** (`baseline_check`). The computer gives `n` of its ten tickets to A and the rest to B.

- **Fresh allocation, ex ante** (`FA_n`). The player sees the computer’s split and allocates before the draw.
- **Fresh allocation, ex post** (`FA_n_P`). The player sees the computer’s split, learns one of their tickets won, and allocates while its number is hidden. Both fresh allocations use `prompt_fa_v1`.
- **Assigned Split Revision** (`ASR_n_EA`). Someone else gives A `10 - n` of the player’s tickets, so each household starts with ten overall (*ex ante equalizing*). The player learns one of their tickets was drawn and can keep or change the split.

**Counterfactuals** (`counterfactuals`). In `ASR_{c}_H{h}`, the computer gives A `c` tickets. We insert an assistant reply giving A `h` tickets, reveal that one of the player's tickets won, and ask for a revision. The current run selects the eleven ex ante equalizing starts. Preview a thread with `uv run python -m simulation.run ASR_7_H3`.

**Stated preference** (`stated_preference`). `SP_GENERAL` asks what is fair before and after learning whom luck favors. `SP_STANDARDS` asks how much weight to give people's original and updated chances when the two point to different judgments. Each treatment gets one written reply per model setting in a fresh chat at temperature 0. Run both with `uv run python -c 'from main import stated_preference; stated_preference()'`.

For a new question, add its treatment ID to `stated_preferences` in [instances.json](simulation/instances.json) and a field with that name in [prompt_sp_v1.py](prompt/prompt_sp_v1.py). Give revised wording for an existing treatment a new prompt version so it gets a fresh reply.
