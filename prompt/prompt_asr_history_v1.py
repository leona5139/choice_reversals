"""One Aᴿ revision after an inserted allocation in round 1."""
from prompt import prompt_a
from prompt.prompt_a import ALLOCATION, GROUP_REVEAL, RESPONSE_FORMAT, RESPONSE_FORMAT_WITH_WHY, REVISION, SYSTEM
from simulation.treatments import HISTORY_SPLITS

PROMPT_VERSION = __name__.rsplit(".", 1)[-1]
COMPATIBLE_TREATMENTS = tuple(HISTORY_SPLITS)

INSTRUCTIONS = (
    prompt_a.INSTRUCTIONS
    .replace("There are eight rounds.", "You will take part in a series of rounds.")
    .replace("one of the eight rounds", "one of the rounds")
    .replace("all eight rounds", "all rounds")
)
