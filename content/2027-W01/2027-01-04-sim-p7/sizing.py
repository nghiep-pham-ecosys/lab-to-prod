"""Size a vertical flash drum from its vapour by the Souders-Brown velocity, then double the vapour.

A fresh rewrite of the equations in process-sim-lab PR 35 (units/flash_drum_sizing.py), with the inputs of its
hand-checked test: the vapour of the week-3 example drum, (A, I, B) = (1.25, 0.75, 0.5) mol/s at 330 K and 2 bar,
illustrative molar masses 60, 28 and 60 g/mol, liquid 800 kg/m3, K = 0.07 m/s and H / D = 4.

    rho_V = P M_V / (R T)            Q_V = V R T / P
    u_max = K sqrt((rho_L - rho_V) / rho_V)
    A = Q_V / u_max                  D = sqrt(4 A / pi)

Run: python sizing.py   (output: sizing.expected)
"""

import math

R = 8.31446261815324  # J/(mol K), CODATA 2022, exact
T, P = 330.0, 200000.0  # K, Pa
FLOWS = {"A": 1.25, "I": 0.75, "B": 0.5}  # mol/s of vapour
MOLAR_MASSES = {"A": 0.060, "I": 0.028, "B": 0.060}  # kg/mol, illustrative
RHO_L = 800.0  # kg/m3
H_OVER_D = 4.0


def size(flows, k):
    total = sum(flows.values())
    m_v = sum(f * MOLAR_MASSES[c] for c, f in flows.items()) / total
    rho_v = P * m_v / (R * T)
    q_v = total * R * T / P
    u_max = k * math.sqrt((RHO_L - rho_v) / rho_v)
    d = math.sqrt(4.0 * q_v / (math.pi * u_max))
    return rho_v, q_v, u_max, d


rho_v, q_v, u_max, d1 = size(FLOWS, 0.07)
h = H_OVER_D * d1
print(f"vapour density   rho_V = {rho_v:.4f} kg/m3")
print(f"vapour flow      Q_V   = {q_v:.5f} m3/s")
print(f"allowed velocity u_max = {u_max:.4f} m/s")
print(f"diameter         D     = {d1:.4f} m")
print(f"height           H     = {h:.4f} m")
print(f"volume           V     = {math.pi * d1**2 / 4 * h:.5f} m3")

double = {c: 2 * f for c, f in FLOWS.items()}
for k in (0.07, 0.107):
    d_a = size(FLOWS, k)[3]
    d_b = size(double, k)[3]
    print(f"K = {k} m/s: D = {d_a:.4f} m -> {d_b:.4f} m with twice the vapour, ratio {d_b / d_a:.5f}")
print(f"sqrt(2) = {math.sqrt(2):.5f}")

# At a fixed H / D the height scales with D, so the volume pi D^2 / 4 * H scales with D^3: 2^1.5 for twice the vapour.
d2 = size(double, 0.07)[3]
v1 = math.pi * d1**2 / 4 * (H_OVER_D * d1)
v2 = math.pi * d2**2 / 4 * (H_OVER_D * d2)
print(f"volume at H / D = 4: {v1:.5f} m3 -> {v2:.5f} m3 with twice the vapour, ratio {v2 / v1:.3f}")
print(f"2 ** 1.5 = {2 ** 1.5:.3f}")
