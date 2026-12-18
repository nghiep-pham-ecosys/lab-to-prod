<!-- X post for 2026-12-21. Schedule on x.com for Mon 21 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card about a stirred-tank model at the float64 edge: with V = 1e308 m3 and Q = 1e-300 m3/s the space time V / Q becomes infinity; with no reaction the physics gives conversion 0 and the float gives NaN; with a fast reaction the physics gives a conversion that tends to 1 and the float again gives NaN.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-21-sim-p6/
-->

1 is the right conversion for a fast reaction in a huge stirred tank. My model said NaN.

V = 1e308 m3, Q = 1e-300 m3/s: tau = V / Q overflows to inf, so X = inf / inf = NaN. With no reaction the answer is 0, and the float says 0 * inf = NaN.
