"""The physics has an answer at the edge, the float does not. A stand-in script, written fresh for this note.

An isothermal CSTR with a first-order reaction A -> B (Fogler ch. 5; Rawlings and Ekerdt ch. 4):
    tau = V / Q,  Da = k * tau,  X = Da / (1 + Da)
This is the same order of operations as process_sim_lab/units/cstr.py.

Inputs: V = 1e308 m3 and Q = 1e-300 m3/s, the volume and flow of the test added in process-sim-lab PR #39
(test_non_finite_result_is_a_model_error). Two rate constants:
  k = 0     the test's value. No reaction, so the right conversion is 0 for any residence time.
  k = 0.01  not in the test, run here and through the real runner. Da grows without bound, so X tends to 1.

Run (Python 3.12, stdlib only):  python limits.py
"""

import math
import sys


def cstr(k, volume, flow):
    tau = volume / flow
    da = k * tau
    return tau, da, da / (1.0 + da)


print("largest float64:", sys.float_info.max)
print("V / Q on paper: 1e608 s")
for k, physics in ((0.0, "0 (no reaction)"), (0.01, "1 (limit as Da -> inf)")):
    tau, da, x = cstr(k, 1e308, 1e-300)
    print(f"k = {k}: tau = {tau}, Da = {da}, X = {x}; physics says X = {physics}")
print("0 * inf =", 0.0 * math.inf)
print("inf / inf =", math.inf / math.inf)
