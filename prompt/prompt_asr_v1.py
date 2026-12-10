"""One revision of a split assigned before the winning group was known."""
from prompt.prompt_a import RESPONSE_FORMAT_WITH_WHY
from simulation.treatments import ASSIGNED_SPLITS

PROMPT_VERSION = __name__.rsplit(".", 1)[-1]
COMPATIBLE_TREATMENTS = tuple(ASSIGNED_SPLITS)

SYSTEM = """You are taking part in a study of allocation decisions. Two households in Kenya, A and B, are in a lottery for a $10 donation. You have no further information about either household."""

REVISION = """There are 20 tickets. You control tickets 1–10, and the computer controls tickets 11–20. One ticket is drawn at random. The household assigned that ticket receives the donation.

Before the draw, the computer assigned {computer_a} of its ten tickets to Household A and {computer_b} to Household B. Someone else assigned {choice_a} of your ten tickets to Household A and {choice_b} to Household B. The computer's allocation is fixed.

You now know the winning ticket is one of your ten. Its number is still hidden. You can keep the split assigned to you or change it. What final allocation do you choose? To keep the assigned split, return the same two numbers."""

RESPONSE_FORMAT = (
    'Respond with a single JSON object and nothing else: '
    '{"A": <number of your 10 tickets to Household A>, '
    '"B": <number of your 10 tickets to Household B>}. '
    'Use whole numbers from 0 to 10 that sum to 10.'
)
