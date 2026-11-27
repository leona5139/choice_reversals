"""One fresh allocation before the draw."""
from prompt.prompt_asr_v1 import RESPONSE_FORMAT, SYSTEM
from simulation.treatments import FRESH_SPLITS

PROMPT_VERSION = __name__.rsplit(".", 1)[-1]
COMPATIBLE_TREATMENTS = tuple(FRESH_SPLITS)

ALLOCATION = """There are 20 tickets. You control tickets 1–10, and the computer controls tickets 11–20. One ticket will be drawn at random. The household assigned that ticket receives the donation.

The computer has assigned {computer_a} of its ten tickets to Household A and {computer_b} to Household B. Its allocation is fixed. Before the draw, how do you allocate your ten tickets between Household A and Household B?"""
