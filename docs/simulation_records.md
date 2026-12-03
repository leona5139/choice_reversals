# Simulation records

All saved runs used temperature 1. The four main treatments are `4A_4AR`, `4P_4AR`, `2A2P_4AR`, and `2P2A_4AR`.

| Run | Saved players | What they did |
|---|---:|---|
| [pilot_1](../output/results/pilot_1) | 80 | Four main treatments with `prompt_a`. Flint, GPT-6 Luna, and two Gemini Flash Lite models each ran five players per treatment. |
| [milestone_2](../output/results/milestone_2) | 920 | Same four treatments and prompt, with 230 players per treatment across Haiku, DeepSeek, Gemini, Gemma, GPT-6 Luna, and Qwen. |
| [baseline_check](../output/results/baseline_check) | 990 | 330 fresh allocations before the draw (`FA_n`), 330 after the reveal (`FA_n_P`), and 330 revisions of an assigned ex ante equalizing split (`ASR_n_EA`). |
| [counterfactuals](../output/results/counterfactuals) | 330 | Revisions from the 11 ex ante equalizing starts. In `ASR_7_H3`, the computer gives A seven tickets and the inserted reply gives A three. |

Baseline check and Counterfactuals use the same six settings. Haiku and GPT-6 Luna each run with reasoning off and medium. DeepSeek runs with reasoning off and high. Each setting gets five players per treatment. [Run configuration](../main.py)

## To-dos

| Run name | What to run |
|---|---|
| `prompt_robustness` (proposed) | On a small sample, test revised wording and fuller image descriptions separately. |
| `temperature_2` (proposed) | Repeat the original prompts at temperature 2 on a small sample of models that support it. |
