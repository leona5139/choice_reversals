import json
import re

WHY_WORD_LIMIT = 35


def parse_allocation(text, *, ask_why=False):
    """Returns (choice, None) for a valid reply, or (None, error)."""
    # Allow code fences. Explanations can contain braces inside the JSON string.
    pattern = r"\{.*\}" if ask_why else r"\{[^{}]*\}"
    json_blocks = re.findall(pattern, text or "", re.DOTALL)
    if not json_blocks:
        return None, "no JSON object found"

    try:
        data = json.loads(json_blocks[-1])
    except json.JSONDecodeError as error:
        return None, f"invalid JSON: {error}"

    keys = {"A", "B", "why"} if ask_why else {"A", "B"}
    if not isinstance(data, dict) or set(data) != keys:
        return None, f"expected a JSON object with keys {sorted(keys)}"
    if ask_why and (not isinstance(data["why"], str) or not 1 <= len(data["why"].split()) <= WHY_WORD_LIMIT):
        return None, f'"why" must be a string of 1–{WHY_WORD_LIMIT} words'

    a = data["A"]
    b = data["B"]
    if type(a) is not int or type(b) is not int:
        return None, f"tickets must be whole numbers, got A={a!r}, B={b!r}"
    if a < 0 or b < 0 or a + b != 10:
        return None, f"tickets must be 0-10 and sum to 10, got A={a}, B={b}"

    return {"A": a, "B": b}, None


def ask_with_retry(llm, messages, max_retries, log, *, free_text=False, ask_why=False):
    """Return the allocation (if requested), original reply text, and cost."""
    total_cost = 0.0
    errors = []

    for attempt in range(1, max_retries + 2):
        try:
            reply = llm.chat(messages)
            if free_text:
                choice = None
                error = None if (reply["text"] or "").strip() else "empty reply"
            else:
                choice, error = parse_allocation(reply["text"], ask_why=ask_why)
            total_cost += reply["cost"] or 0
        except Exception as api_error:
            reply = None
            choice = None
            error = f"API error: {api_error}"

        log({"attempt": attempt, "messages": messages, "reply": reply, "choice": choice, "error": error})

        if error is None:
            return choice, reply["text"], total_cost
        errors.append(error)

    raise RuntimeError(f"no valid reply after {max_retries + 1} attempts: {errors}")


if __name__ == "__main__":
    examples = [
        ('{"A": 3, "B": 7}', True),
        ('Sure! Here is my choice: {"A": 5, "B": 5}', True),
        ('```json\n{"A": 10, "B": 0}\n```', True),
        ('{"A": 4, "B": 4}', False),
        ('{"A": 4.5, "B": 5.5}', False),
        ('{"A": 5}', False),
        ('{"A": 11, "B": -1}', False),
        ('I would split them evenly.', False),
        ('', False),
    ]
    for text, should_pass in examples:
        choice, error = parse_allocation(text)
        passed = (choice is not None) == should_pass
        print("ok  " if passed else "FAIL", repr(text), "->", choice or error)

    for words in (0, 1, 29, 30, 35, 36):
        text = json.dumps({"A": 3, "B": 7, "why": "word " * words})
        choice, error = parse_allocation(f"```json\n{text}\n```", ask_why=True)
        assert choice == ({"A": 3, "B": 7} if 1 <= words <= WHY_WORD_LIMIT else None)
