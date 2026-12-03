"""Collect fresh allocations after the winning group is revealed."""

from main import one_shot_models, run_fresh_allocations
from simulation.treatments import FRESH_EX_POST_SPLITS


if __name__ == "__main__":
    run_fresh_allocations(FRESH_EX_POST_SPLITS, one_shot_models())
