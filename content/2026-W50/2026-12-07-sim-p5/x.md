<!-- X post for 2026-12-07. Schedule on x.com for Mon 07 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card: passes to converge a recycle loop by plain substitution against Wegstein. Purge 0.5: 34 against 5. Purge 0.2: 98 against 5. Purge 0.1: 199 against 27. No purge: no steady state, never converges.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-07-sim-p5/
-->

Raising max_iter on a recycle loop that will not converge: check the purge first.

Plain substitution: 98 passes at 20% purge, 199 at 10%. Wegstein: 5 and 27.

With no purge, the recycle gains 10 mol/s every pass. No limit fixes a loop with no steady state.
