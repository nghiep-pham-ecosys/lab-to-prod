"""Shortcut distillation column: two minimums (stages and reflux), then the stages at real reflux ratios.

A fresh rewrite of the equations in process-sim-lab PR 33 (units/shortcut_column.py), with the inputs of its textbook
test: P. C. Wankat, Separation Process Engineering, 5th ed., Examples 7-1 and 7-2. Saturated vapour feed (q = 0) of
40 % benzene, 30 % toluene and 30 % cumene; 95 % of the toluene to the distillate, 98 % of the cumene to the bottoms.

    Fenske     N_min = ln[(r_LK / (1 - r_LK)) (r_HK / (1 - r_HK))] / ln(alpha_LK / alpha_HK)
    Underwood  sum alpha_i z_i / (alpha_i - theta) = 1 - q,   R_min + 1 = sum alpha_i x_Di / (alpha_i - theta)
    Gilliland  X = (R - R_min) / (R + 1), Y from the Molokanov equation, N = (N_min + Y) / (1 - Y)

Stage counts are equilibrium stages, include the partial reboiler and are not rounded. The vapour to condense is
V = (R + 1) D; the distillate D is fixed by the key recoveries, so V scales with R + 1.

Run: python shortcut.py   (output: shortcut.expected)
"""

import math

Z = {"benzene": 0.40, "toluene": 0.30, "cumene": 0.30}  # mole fractions of the feed
ALPHA = {"benzene": 2.25, "toluene": 1.0, "cumene": 0.21}  # relative volatility against toluene
LIGHT, HEAVY = "toluene", "cumene"
R_LK, R_HK = 0.95, 0.98  # recovery of each key in its own product
Q = 0.0  # saturated vapour feed

# Fenske: minimum stages, and where benzene goes at total reflux.
n_min = math.log(R_LK / (1 - R_LK) * R_HK / (1 - R_HK)) / math.log(ALPHA[LIGHT] / ALPHA[HEAVY])
d = {}  # distillate, mol per mol of feed
for c in Z:
    ratio = (ALPHA[c] / ALPHA[HEAVY]) ** n_min * (1 - R_HK) / R_HK  # distillate over bottoms
    d[c] = Z[c] * ratio / (1 + ratio)
total = sum(d.values())

# Underwood: the root between the keys by bisection (the sum rises from -inf to +inf there), then minimum reflux.
lo, hi = ALPHA[HEAVY], ALPHA[LIGHT]
for _ in range(100):
    theta = (lo + hi) / 2
    if sum(ALPHA[c] * Z[c] / (ALPHA[c] - theta) for c in Z) < 1 - Q:
        lo = theta
    else:
        hi = theta
r_min = sum(ALPHA[c] * d[c] / (ALPHA[c] - theta) for c in Z) / total - 1


def gilliland(r):
    x = (r - r_min) / (r + 1)
    y = 1 - math.exp((1 + 54.4 * x) / (11 + 117.2 * x) * (x - 1) / math.sqrt(x))
    return x, (n_min + y) / (1 - y)


print(f"N_min = {n_min:.4f} stages (total reflux)")
print(f"R_min = {r_min:.4f} (the book prints 0.6663, {abs(r_min / 0.6663 - 1):.2%} away)")
for factor in (1.05, 1.2, 1.5, 3.0):
    r = factor * r_min
    x, n = gilliland(r)
    print(f"R = {factor:.2f} R_min = {r:.3f}: X = {x:.3f}, N = {n:.1f} stages")

r_a, r_b = 1.5 * r_min, 1.05 * r_min
n_a, n_b = gilliland(r_a)[1], gilliland(r_b)[1]
print(f"from 1.5 to 1.05 R_min: stages {n_b / n_a - 1:+.0%}, reflux {r_b / r_a - 1:+.0%}, "
      f"vapour to condense {(r_b + 1) / (r_a + 1) - 1:+.0%}")
