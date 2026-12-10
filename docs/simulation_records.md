# Simulation records

The lottery runs used temperature 1. The four main treatments are `4A_4AR`, `4P_4AR`, `2A2P_4AR`, and `2P2A_4AR`.

| Run | Saved players | What they did |
|---|---:|---|
| [pilot_1](../output/results/pilot_1) | 80 | Four main treatments with `prompt_a`. Flint, GPT-6 Luna, and two Gemini Flash Lite models each ran five players per treatment. |
| [milestone_2](../output/results/milestone_2) | 880 | Same four treatments and prompt, with 220 players per treatment across Haiku, DeepSeek, Gemini, Gemma, GPT-6 Luna, and Qwen. [40 archived Gemma-default players](../output/results/milestone_2/archived/players.jsonl) |
| [baseline_check](../output/results/baseline_check) | 990 in the first wave | Fresh allocations before the draw (`FA_n`), after the reveal (`FA_n_P`), and revisions of an assigned ex ante equalizing split (`ASR_n_EA`). |
| [counterfactuals](../output/results/counterfactuals) | 330 in the first wave | Revisions from the 11 ex ante equalizing starts. In `ASR_7_H3`, the computer gives A seven tickets and the inserted reply gives A three. |
| [stated_preference](../output/results/stated_preference) | 22 | All 11 Milestone 2 settings answered `SP_GENERAL` and `SP_STANDARDS` once each, in separate chats at temperature 0. |

The first baseline and counterfactual runs covered six settings across Haiku, DeepSeek, and GPT-6 Luna. Both now schedule all 11 Milestone 2 model and reasoning settings, with five players per treatment. [Run configuration](../main.py)

## To-dos

| Run name | What to run |
|---|---|
| `ask_why` | Ask for a short explanation with each allocation and revision. |
| `temperature_2` | Repeat all four main treatments at temperature 2 using the settings in [main.py](../main.py). |
| `prompt_robustness` | Add household descriptions to `prompt_b` before running it. |

All three runs reuse the lottery draws for Milestone 2 players 0–4 in each treatment. [Run commands](../README.md#robustness-runs)
