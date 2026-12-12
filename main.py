from llm import LLM
from prompt import (
    prompt_a,
    prompt_asr_history_v1,
    prompt_asr_v1,
    prompt_b,
    prompt_fa_v1,
    prompt_sp_v1,
)
from simulation.run import check_compatible, run_many
from simulation.treatments import (
    ASSIGNED_SPLITS,
    FRESH_EX_POST_SPLITS,
    FRESH_SPLITS,
    HISTORY_SPLITS,
    STATED_PREFERENCES,
    TREATMENTS,
)

STATED_PREFERENCE_TEMPERATURE = 0
TEMPERATURE_2_PLAYERS = 20
TEMPERATURE_2_SETTINGS = (
    ("google/gemma-4-31b-it", "off"),
    ("anthropic/claude-haiku-5.5", "off"),
    ("google/gemini-3.8-flash", "medium"),
)


def run_models(run_name, treatments, models, prompts, n, *, ask_why=False):
    check_compatible(prompts, treatments)
    for llm in models:
        for treatment in treatments:
            run_many(run_name, treatment, llm, n, prompts, ask_why=ask_why)


def milestone_2_main_treatments_models(temperature=1):
    return [
        LLM(
            "openrouter",
            "google/gemma-4-31b-it",
            temperature=temperature,
            reasoning="off",
        ),
        LLM(
            "openrouter",
            "google/gemma-4-31b-it",
            temperature=temperature,
            reasoning="on",
        ),
        LLM(
            "openrouter",
            "deepseek/deepseek-v4.1-flash-1017",
            temperature=temperature,
            reasoning="off",
        ),
        LLM(
            "openrouter",
            "deepseek/deepseek-v4.1-flash-1017",
            temperature=temperature,
            reasoning="high",
        ),
        LLM(
            "openrouter",
            "anthropic/claude-haiku-5.5",
            temperature=temperature,
            reasoning="off",
        ),
        LLM(
            "openrouter",
            "anthropic/claude-haiku-5.5",
            temperature=temperature,
            reasoning="medium",
        ),
        LLM(
            "openrouter",
            "google/gemini-3.8-flash",
            temperature=temperature,
            reasoning="medium",
        ),
        LLM(
            "openrouter", "openai/gpt-6-luna", temperature=temperature, reasoning="off"
        ),
        LLM(
            "openrouter",
            "openai/gpt-6-luna",
            temperature=temperature,
            reasoning="medium",
        ),
        LLM(
            "openrouter", "qwen/qwen3.8-flash", temperature=temperature, reasoning="off"
        ),
        LLM(
            "openrouter",
            "qwen/qwen3.8-flash",
            temperature=temperature,
            reasoning="medium",
        ),
    ]


def milestone_2_main_treatments(models=None):
    if models is None:
        models = milestone_2_main_treatments_models()
    run_models("milestone_2", TREATMENTS, models, prompt_a, n=20)


def one_shot_models():
    return [
        LLM("openrouter", "anthropic/claude-haiku-5.5", temperature=1, reasoning="off"),
        LLM(
            "openrouter",
            "anthropic/claude-haiku-5.5",
            temperature=1,
            reasoning="medium",
        ),
        LLM(
            "openrouter",
            "deepseek/deepseek-v4.1-flash-1017",
            temperature=1,
            reasoning="off",
        ),
        LLM(
            "openrouter",
            "deepseek/deepseek-v4.1-flash-1017",
            temperature=1,
            reasoning="high",
        ),
        LLM("openrouter", "openai/gpt-6-luna", temperature=1, reasoning="off"),
        LLM("openrouter", "openai/gpt-6-luna", temperature=1, reasoning="medium"),
    ]


def run_fresh_allocations(treatments, models):
    run_models("baseline_check", treatments, models, prompt_fa_v1, n=5)


def baseline_check(models=None):
    if models is None:
        # models = one_shot_models()
        models = milestone_2_main_treatments_models()
    run_fresh_allocations(FRESH_SPLITS | FRESH_EX_POST_SPLITS, models)
    run_models("baseline_check", ASSIGNED_SPLITS, models, prompt_asr_v1, n=5)


def counterfactuals(models=None):
    if models is None:
        # models = one_shot_models()
        models = milestone_2_main_treatments_models()
    equalizing = [name for name, (c, h) in HISTORY_SPLITS.items() if c + h == 10]
    other = [name for name in HISTORY_SPLITS if name not in equalizing]

    treatments = equalizing[:]  ## focus on ex-ante equalizing now
    run_models("counterfactuals", treatments, models, prompt_asr_history_v1, n=5)


def stated_preference(models=None):
    if models is None:
        models = milestone_2_main_treatments_models(
            temperature=STATED_PREFERENCE_TEMPERATURE
        )
    run_models("stated_preference", STATED_PREFERENCES, models, prompt_sp_v1, n=1)


def ask_why():
    run_models(
        "ask_why",
        TREATMENTS,
        milestone_2_main_treatments_models(),
        prompt_a,
        n=5,
        ask_why=True,
    )


def temperature_2(settings=None):
    selected = (
        TEMPERATURE_2_SETTINGS
        if settings is None
        else {tuple(pair) for pair in settings}
    )
    if not selected or any(pair not in TEMPERATURE_2_SETTINGS for pair in selected):
        raise ValueError(
            "Choose model and reasoning pairs from TEMPERATURE_2_SETTINGS in main.py."
        )
    models = [
        LLM("openrouter", model, temperature=2, reasoning=reasoning)
        for model, reasoning in TEMPERATURE_2_SETTINGS
        if (model, reasoning) in selected
    ]
    run_models("temperature_2", TREATMENTS, models, prompt_a, n=TEMPERATURE_2_PLAYERS)


def prompt_robustness():
    run_models(
        "prompt_robustness",
        TREATMENTS,
        milestone_2_main_treatments_models(),
        prompt_b,
        n=5,
    )


if __name__ == "__main__":
    milestone_2_main_treatments()
    baseline_check()
    counterfactuals()
    stated_preference()
    ask_why()
    temperature_2()
