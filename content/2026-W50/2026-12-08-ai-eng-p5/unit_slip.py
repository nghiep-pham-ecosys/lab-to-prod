"""What a schema check catches in a tool call, and what only the unit in the description can prevent.

Toy example, written fresh for this note. The numbers come from evaluation case 01 of
process-sim-lab PR #22 (evals/cases/01-cstr-first-order.json): an isothermal CSTR, first-order
A -> B, k = 0.01 1/s, V = 2 m3, Q = 0.004 m3/s, so tau = V / Q = 500 s and X = k tau / (1 + k tau) = 5/6.

The schema below copies the constraints of the cstr tool in PR #20: volume and volumetric_flow
must be > 0, and each description states the SI unit. The validator is a tiny stand-in for the
library's, with the same error format ("$.field: message").

Run (Python 3.12, stdlib only):  python unit_slip.py
"""

SCHEMA = {
    "rate_constant": {"description": "first-order rate constant k, 1/s, >= 0", "minimum": 0},
    "volume": {"description": "reactor liquid volume V, m3, > 0", "exclusiveMinimum": 0},
    "volumetric_flow": {"description": "volumetric flow Q, m3/s, > 0", "exclusiveMinimum": 0},
}


def check(args):
    issues = []
    for name, rule in SCHEMA.items():
        if name not in args:
            issues.append(f"$.{name}: required field is missing")
            continue
        v = args[name]
        if "minimum" in rule and v < rule["minimum"]:
            issues.append(f"$.{name}: must be >= {rule['minimum']}, got {v!r}")
        if "exclusiveMinimum" in rule and v <= rule["exclusiveMinimum"]:
            issues.append(f"$.{name}: must be > {rule['exclusiveMinimum']}, got {v!r}")
    return issues


def cstr(args):
    tau = args["volume"] / args["volumetric_flow"]
    da = args["rate_constant"] * tau
    return da / (1.0 + da)


calls = {
    "right units (m3, m3/s)": {"rate_constant": 0.01, "volume": 2.0, "volumetric_flow": 0.004},
    "negative volume": {"rate_constant": 0.01, "volume": -2.0, "volumetric_flow": 0.004},
    "flow typed in L/s": {"rate_constant": 0.01, "volume": 2.0, "volumetric_flow": 4.0},
}
for label, args in calls.items():
    issues = check(args)
    if issues:
        print(f"{label:24} rejected: {'; '.join(issues)}")
    else:
        print(f"{label:24} accepted: X = {cstr(args):.4f}")
