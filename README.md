# Choice reversals

Run from the repository folder:

```sh
uv sync
```

Add your API key to `.env` (see `.env.example`). Set models and player counts in `main.py`.

```sh
uv run python main.py                               # both runs; comment one out in main.py to skip it
uv run python -m analysis.run_analysis.final_test   # analyze both runs
```

Each run skips its saved players. Preview a treatment offline with `uv run python -m simulation.run FA_0`.

If you are not using uv for package management, remove `uv run` and call `python` directly.

For analysis settings and outputs, see [analysis/README.md](analysis/README.md).

## Treatments

The player and computer each have ten tickets for households A and B. In **A** (ex ante), the player splits their tickets before the draw. In **P** (ex post), they choose only after learning one of their tickets was drawn.

| Treatment | Rounds 1–4 |
|---|---|
| `4A_4AR` | A, A, A, A |
| `4P_4AR` | P, P, P, P |
| `2A2P_4AR` | A, A, P, P |
| `2P2A_4AR` | P, P, A, A |

In rounds 5–8 (**4AR**), the player submits all four splits first. As each winning group is revealed, they can revise that round’s split once if the ticket is theirs.

Both one-question treatments use `assigned_split_test`. The computer gives `n` of its ten tickets to A and the rest to B.

- **Assigned Split Revision** (`ASR_n_EA`). Someone else gives A `10 - n` of the player’s tickets, so each household starts with ten overall (*ex ante equalizing*). The player learns one of their tickets was drawn and can keep or change the split.
- **Fresh Allocation** (`FA_n`). The player sees the computer’s split and decides how to divide their ten tickets before the draw.
