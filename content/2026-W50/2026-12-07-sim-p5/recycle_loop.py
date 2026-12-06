"""Passes to converge a recycle loop with a purge: direct substitution against Wegstein.

The loop is the linear test loop of process-sim-lab PR #11 (tests/test_flowsheet.py, linear_spec):
feed 10 mol/s of A -> mixer -> isothermal CSTR, first order A -> B, k = 0.01 1/s, V = 2 m3,
Q = 0.02 m3/s (Da = k V / Q = 1, so X = 0.5) -> splitter: a fraction p is purged, 1 - p recycled.
The recycle stream is the tear stream; its first guess is zero flow.

A -> B keeps the number of moles, so the total moles in the recycle are multiplied by 1 - p on
every pass. That is the loop gain: direct substitution shrinks its error by 1 - p per pass.

Same convergence test as the library: scaled residual max_i |g_i - x_i| / max(1, |x_i|) <= 1e-10.
Wegstein as in the library: q_i = s_i / (s_i - 1), bounded to [-5, 0], first step direct.

Run (Python 3.12, stdlib only):  python recycle_loop.py
"""

FEED_A, DA, TOL = 10.0, 1.0, 1e-10


def one_pass(recycle, p):
    """Run mixer, CSTR and splitter once with the guessed recycle (A, B); return the new recycle."""
    a_in, b_in = FEED_A + recycle[0], recycle[1]
    a_out = a_in / (1.0 + DA)                 # CSTR closed form, X = Da / (1 + Da)
    b_out = b_in + (a_in - a_out)
    return [(1.0 - p) * a_out, (1.0 - p) * b_out]


def residual(x, gx):
    return max(abs(g - xi) / max(1.0, abs(xi)) for xi, g in zip(x, gx))


def solve(p, method, max_iter):
    """Number of passes to converge, or None when max_iter passes are not enough."""
    x, x_prev, g_prev = [0.0, 0.0], None, None
    for n in range(1, max_iter + 1):
        gx = one_pass(x, p)
        if residual(x, gx) <= TOL:
            return n
        if method == "wegstein" and x_prev is not None:
            new = []
            for xi, gi, xp, gp in zip(x, gx, x_prev, g_prev):
                q = 0.0
                if xi != xp:
                    s = (gi - gp) / (xi - xp)
                    q = 0.0 if s == 1.0 else min(0.0, max(-5.0, s / (s - 1.0)))
                new.append(q * xi + (1.0 - q) * gi)
        else:
            new = gx
        x_prev, g_prev, x = x, gx, [max(0.0, v) for v in new]
    return None


print(f"{'purge p':>8} {'gain 1-p':>9} {'direct':>8} {'wegstein':>9}")
for p in (0.5, 0.2, 0.1, 0.05):
    d, w = solve(p, "direct", 2000), solve(p, "wegstein", 2000)
    print(f"{p:>8} {1 - p:>9} {d:>8} {w:>9}")

d100 = solve(0.1, "direct", 100)
print(f"p = 0.1, direct, limit 100 passes: {'converged' if d100 else 'not converged'}")

# No purge: every pass adds the 10 mol/s feed to the loop, so the recycle has no steady state.
x = [0.0, 0.0]
for n in range(1, 4):
    x = one_pass(x, 0.0)
    print(f"p = 0, pass {n}: recycle holds {sum(x):.0f} mol/s")
print(f"p = 0, wegstein, 2000 passes: {'converged' if solve(0.0, 'wegstein', 2000) else 'not converged'}")
