"""A cost cap checked after each model call against one checked before it.

Toy example, written fresh for this note. No API is called: the token counts are made up.
Prices: Claude Haiku 5.5, $0.10 per million input tokens and $0.50 per million output tokens
(prompts up to 100,000 tokens; above that, $0.50 and $2.50), from the Claude pricing page. max_tokens = 1024, as in the
course's cost estimate (claude-for-everyone-vi commit bafc376).

The "before" rule is the one in the course's module 08 agent loop (commit e3825e3): before each
call, stop if spent + the output ceiling of the next call (max_tokens x output price) would pass
the cap. The check leaves the input of the next call out, so it is a lower bound.

Run (Python 3.12, stdlib only):  python cost_cap.py
"""

IN_PRICE, OUT_PRICE = 0.10 / 1e6, 0.50 / 1e6   # USD per token
MAX_TOKENS, CAP = 1024, 0.004                  # cap in USD for one agent run
CEILING = MAX_TOKENS * OUT_PRICE

# Toy turns: the input grows as the history is sent again; the output stays under max_tokens.
TURNS = [(3000, 900), (4500, 1024), (6000, 700), (7500, 1024), (9000, 800), (10500, 1024)]


def run(check):
    spent = 0.0
    for n, (tokens_in, tokens_out) in enumerate(TURNS, start=1):
        if check == "before" and spent + CEILING > CAP:
            return n - 1, spent
        spent += tokens_in * IN_PRICE + tokens_out * OUT_PRICE
        if check == "after" and spent > CAP:
            return n, spent
    return len(TURNS), spent


print(f"output ceiling of one call: {MAX_TOKENS} x ${OUT_PRICE * 1e6:.2f}/MTok = ${CEILING:.6f}")
for check in ("after", "before"):
    calls, spent = run(check)
    print(f"check {check:6}: {calls} calls, spent ${spent:.6f} of a ${CAP:.3f} cap"
          f" ({'over' if spent > CAP else 'under'})")

# The course's worst case for every script against the real API, module by module (commit bafc376).
modules = {"01": 0.003, "02": 0.004, "03": 0.007, "04": 0.005, "05": 0.005, "06": 0.001,
           "07": 0.004, "08": 0.041, "capstone": 0.002}
total = sum(modules.values())
print(f"course worst case: ${total:.3f}; module 08 (agents) is ${modules['08']:.3f}, {modules['08'] / total:.0%}")
