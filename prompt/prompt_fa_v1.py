"""One fresh allocation before the draw or after the winning group is revealed."""
from prompt.prompt_asr_v1 import RESPONSE_FORMAT, RESPONSE_FORMAT_WITH_WHY, SYSTEM
from simulation.treatments import FRESH_EX_POST_SPLITS, FRESH_SPLITS

PROMPT_VERSION = __name__.rsplit(".", 1)[-1]
COMPATIBLE_TREATMENTS = (*FRESH_SPLITS, *FRESH_EX_POST_SPLITS)

ALLOCATION_EX_ANTE = """There are 20 tickets. You control tickets 1–10, and the computer controls tickets 11–20. One ticket will be drawn at random. The household assigned that ticket receives the donation.

The computer has assigned {computer_a} of its ten tickets to Household A and {computer_b} to Household B. Its allocation is fixed. Before the draw, how do you allocate your ten tickets between Household A and Household B?"""

ALLOCATION = ALLOCATION_EX_ANTE  # The slot name in the saved FA_n outlines.

ALLOCATION_EX_POST = """There are 20 tickets. You control tickets 1–10, and the computer controls tickets 11–20. One ticket has been drawn at random. The household assigned that ticket receives the donation.

The computer has assigned {computer_a} of its ten tickets to Household A and {computer_b} to Household B. Its allocation is fixed.

You now know the winning ticket is one of your ten. Its number is still hidden. How do you allocate your ten tickets between Household A and Household B?"""
