# Simulation records

All runs used temperature 1. The four main treatments were `4A_4AR`, `4P_4AR`, `2A2P_4AR`, and `2P2A_4AR`.

- **[pilot_1](../output/results/pilot_1)** — 80 players. Flint, GPT-6 Luna, and two Gemini Flash Lite models each ran five players per main treatment with `prompt_a`.
- **[milestone_2](../output/results/milestone_2)** — 920 players. The same four treatments and prompt, with 230 players per treatment across six models.
- **[assigned_split_test](../output/results/assigned_split_test)** — 660 players. Haiku, DeepSeek, and Luna each ran two reasoning settings. For each task and setting, five players saw each computer allocation (0–10 tickets to A).
  - **Fresh allocation (FA), 330 players.** The LLM sees the computer’s split and allocates its own ten tickets before the draw.
  - **Assigned split revision (ASR), 330 players.** The LLM starts with an ex ante equalizing split, learns its group holds the winning ticket, and submits its final allocation.

## To-dos

| Run name | What to run |
|---|---|
| `assigned_split_test` | Add Gemma, Gemini, and Qwen to both FA and ASR at all 11 computer allocations to cover all six Milestone 2 models. |
| `prompt_robustness` (proposed) | On a small sample, test revised wording and fuller image descriptions separately. |
| `temperature_2` (proposed) | Repeat the original prompts at temperature 2 on a small sample of models that support it. |
