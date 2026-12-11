"""A tool call that raises nothing can still return NaN. Toy example, written fresh for this note.

The inputs come from the test added in process-sim-lab PR #39 (test_non_finite_result_is_a_model_error):
an isothermal CSTR, first-order A -> B, with k = 0 1/s, V = 1e308 m3 and Q = 1e-300 m3/s. Each value passes
a schema that asks for k >= 0, V > 0 and Q > 0. Then tau = V / Q overflows to infinity, Da = k * tau is
0 * inf = NaN, and so is the conversion.

check() is a small stand-in for the runner's new check (_non_finite_path in agent/runner.py): it walks the
result and returns the path of the first NaN or infinity.

Run (Python 3.12, stdlib only):  python nan_result.py
"""

import json
import math


def cstr(k, volume, flow):
    tau = volume / flow
    da = k * tau
    return {"space_time": tau, "damkohler": da, "conversion": da / (1.0 + da)}


def check(value, path="$"):
    if isinstance(value, float):
        return None if math.isfinite(value) else path
    if isinstance(value, dict):
        for key, sub in value.items():
            found = check(sub, f"{path}.{key}")
            if found:
                return found
    return None


result = cstr(k=0.0, volume=1e308, flow=1e-300)
print("result:", result)
print("json.dumps:", json.dumps({"ok": True, "result": result}))
try:
    json.dumps(result, allow_nan=False)
except ValueError as exc:
    print("allow_nan=False:", exc)
print("first non-finite value at:", check(result))
try:
    math.isfinite(10**400)
except OverflowError as exc:
    print("math.isfinite(10**400):", exc)
