"""Resume the simulation batches in parallel with the settings from main.py."""

from concurrent.futures import ThreadPoolExecutor

from main import (
    baseline_check,
    counterfactuals,
    milestone_2_main_treatments,
    milestone_2_main_treatments_models,
)


def main():
    models = milestone_2_main_treatments_models()
    if not models:
        return
    batches = (milestone_2_main_treatments, baseline_check, counterfactuals)
    print(f"Resuming {len(models)} model settings in parallel.", flush=True)
    with ThreadPoolExecutor(max_workers=len(models)) as pool:
        jobs = [pool.submit(batch, [model]) for batch in batches for model in models]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
