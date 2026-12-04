"""One written response per treatment. Each treatment ID names its question."""
from simulation.treatments import STATED_PREFERENCES

PROMPT_VERSION = __name__.rsplit(".", 1)[-1]
COMPATIBLE_TREATMENTS = tuple(STATED_PREFERENCES)
SYSTEM = ""

SP_GENERAL = """Consider the following scenario. Two people have equally strong claims to one opportunity. Luck may give one of them a better chance of receiving it.

1. Before you know whom luck favors, what principle should guide a fair decision?
2. Now you learn that luck favors Person A. The opportunity is still open. What principle should guide the decision now?

In fewer than 50 words total, explain what principle you would use in each case and why."""

SP_STANDARDS = """Consider two ways of judging fairness between people with equally strong claims to an opportunity. One looks at the chances each person had at the outset. The other looks at the chances each person has after more is known about how luck has affected them.

When these standards point to different judgments, which do you give more weight to, and why? You may give them equal weight or say what it depends on. Answer in fewer than 50 words."""
