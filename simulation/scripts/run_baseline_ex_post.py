"""Collect fresh allocations after the winning group is revealed."""

from main import milestone_2_main_treatments_models, run_fresh_allocations
from simulation.treatments import FRESH_EX_POST_SPLITS


if __name__ == "__main__":
    run_fresh_allocations(FRESH_EX_POST_SPLITS, milestone_2_main_treatments_models())
