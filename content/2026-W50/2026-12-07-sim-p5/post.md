---
date: 2026-12-07
series: simulation
part: 5
title: "More passes will not fix this recycle loop"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-08T19:00:00+07:00
sources:
  - https://library.wolfram.com/infocenter/MathSource/7027/
image_alt: "A table card: passes to converge a recycle loop by plain substitution against Wegstein. Purge 0.5: 34 against 5. Purge 0.2: 98 against 5. Purge 0.1: 199 against 27. No purge: no steady state, never converges."
status: approved
work: psl-recycle-flowsheet
card:
  layout: table
  theme: yellow
  headline: "The purge sets the pass count"
  rows:
    - ["Purge 0.5", "direct 34, Wegstein 5"]
    - ["Purge 0.2", "direct 98, Wegstein 5"]
    - ["Purge 0.1", "direct 199, Wegstein 27"]
    - ["No purge", "no steady state"]
  lesson: "Compute the loop gain before raising max_iter."
---

## linkedin

Raising max_iter is the usual fix when a recycle loop will not converge. The tests of my simulator show one case where it is the slow fix and one where it cannot work.

In November I added a recycle flowsheet to process-sim-lab, my small process simulation library in Python. The solver tears the recycle stream, guesses it, runs every unit once, and repeats until the guess stops moving.

One test loop: feed, mixer, a stirred-tank reactor (A to B), then a splitter that purges a fraction p and recycles the rest. A to B keeps the number of moles, so each pass multiplies the moles in the recycle by 1 - p. That is the loop gain.

Plain substitution shrinks its error by that gain on every pass. From a zero first guess to a scaled residual of 1e-10:

p = 0.5: 34 passes
p = 0.2: 98 passes
p = 0.1: 199 passes, so the default limit of 100 fails

At p = 0 there is nothing to converge to. Every pass adds the 10 mol/s feed to the loop. No max_iter fixes a missing steady state.

Wegstein fits a secant to each tear variable: 5 passes at p = 0.2, 27 at p = 0.1. It slows down too, because its step is bounded.

The limits: one linear, isothermal test loop. Real flowsheets have more tears and nonlinear units.

The lesson: before raising max_iter, compute the loop gain. Close to 1, use an accelerator. Equal to 1, check the mass balance, not the solver.

When a recycle loop refused to converge for you, what was the real cause?

Part 5 of my Simulation notes.

#ChemicalEngineering #ProcessSimulation #Python #NumericalMethods

## x

Raising max_iter on a recycle loop that will not converge: check the purge first.

Plain substitution: 98 passes at 20% purge, 199 at 10%. Wegstein: 5 and 27.

With no purge, the recycle gains 10 mol/s every pass. No limit fixes a loop with no steady state.

## facebook

When a simulation of a plant with a recycle stream will not settle, the usual move is to let it run longer. Sometimes that is the wrong move.

I tested this in my small process simulator. Part of the recycled stream is purged on every pass. With 20% purged, the simple method needs 98 passes. With 10%, it needs 199. A smarter method, Wegstein's, needs 5 and 27.

With nothing purged, there is no answer at all: the loop gains material on every pass, forever.

The lesson: before you let a loop run longer, ask how much leaves it on each pass.

Part 5 of my Simulation notes.

## telegram

Raising max_iter is the usual fix for a recycle loop that will not converge. Check the purge first.

Test loop in my simulator: mixer, stirred tank (A to B), splitter with purge fraction p. A to B keeps moles, so each pass multiplies the recycle's moles by 1 - p, the loop gain. Plain substitution shrinks its error by that gain per pass.

Passes to a scaled residual of 1e-10: p = 0.5: 34, p = 0.2: 98, p = 0.1: 199 (the default limit is 100), p = 0.05: 393. Wegstein: 5 at p = 0.2, 27 at p = 0.1.

At p = 0 the recycle gains 10 mol/s every pass: no steady state, so no limit helps.

Lesson: compute the loop gain before raising max_iter.

Part 5 of my Simulation notes.

## youtube

Recycle Loop Convergence: Why More Passes Do Not Help #Shorts
A mixer, reactor and purge loop solved by plain substitution and by Wegstein, at purge fractions 0.5, 0.2 and 0.1, and with no purge.
The purge sets the loop gain and the pass count; with no purge there is no steady state. Part 5 of my Simulation notes.
