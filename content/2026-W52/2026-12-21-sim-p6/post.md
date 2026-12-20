---
date: 2026-12-21
series: simulation
part: 6
title: "Two right answers, one NaN"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-22T19:00:00+07:00
sources:
  - https://sites.engineering.ucsb.edu/~jbraw/chemreacfun/ch4/slides-matbal.pdf
  - https://docs.python.org/3/library/sys.html
image_alt: "A table card about a stirred-tank model at the float64 edge: with V = 1e308 m3 and Q = 1e-300 m3/s the space time V / Q becomes infinity; with no reaction the physics gives conversion 0 and the float gives NaN; with a fast reaction the physics gives a conversion that tends to 1 and the float again gives NaN."
status: approved
work: [psl-cstr-skeleton, psl-runner-overflow]
card:
  layout: table
  theme: yellow
  headline: "Two right answers, one NaN"
  rows:
    - ["Inputs", "V = 1e308 m3, Q = 1e-300 m3/s"]
    - ["Space time", "tau = V / Q = inf"]
    - ["No reaction", "physics X = 0, float NaN"]
    - ["Fast reaction", "physics X tends to 1, float NaN"]
  lesson: "Code the limit, or refuse."
---

## linkedin

1 is the right conversion for a fast reaction in a huge stirred tank. My model returned NaN. It did the same where the answer is 0.

The model is the isothermal CSTR in process-sim-lab, my process simulation library: tau = V / Q, Da = k * tau, X = Da / (1 + Da). It is the textbook design equation for a first-order reaction.

I used the volume and flow of a test from pull request 39: V = 1e308 m3, Q = 1e-300 m3/s. On paper, tau is 1e608 s. The largest float64 is about 1.8e308, so tau becomes inf.

k = 0.01 1/s: Da = inf, X = inf / inf = NaN. The physics says X tends to 1.
k = 0, the test's value: Da = 0 * inf = NaN. The physics says X = 0.

Two clear limits. One float answer for both: NaN.

The merged fix does not guess either limit. The runner refuses with a model_error that ends "the inputs are outside the range the model can compute". Part 8 of my AI Engineering notes was about that check. This note is about the formula under it, and the fast-reaction case the test does not cover.

What I did not do: code the limits into the model. Neither input is a real reactor. 1e308 m3 is not a plant.

The lesson: run a formula at the float64 edges, including the cases where the physics has an answer. Then code the limit, or refuse. Never return NaN as an answer.

In your models, do you code the limiting cases, or reject inputs outside a range, and what made you choose?

Part 6 of my Simulation notes.

#ChemicalEngineering #ProcessSimulation #Python #NumericalMethods

## x

1 is the right conversion for a fast reaction in a huge stirred tank. My model said NaN.

V = 1e308 m3, Q = 1e-300 m3/s: tau = V / Q overflows to inf, so X = inf / inf = NaN. With no reaction the answer is 0, and the float says 0 * inf = NaN.

## facebook

A reactor with no reaction converts nothing. The answer is 0, however long the liquid stays inside.

My small process simulator gave "not a number" instead. A test fed it a huge volume and a tiny flow. Their ratio was too big for the computer to store, so it became infinity, and zero times infinity is not a number.

With a fast reaction the answer should be close to 1. It gave "not a number" again.

Now the tool checks every result and answers with a clear error instead of passing on a broken number.

The lesson: test your formulas at the extremes, not only in the middle.

Part 6 of my Simulation notes.

## telegram

1 is the right conversion for a fast reaction in a huge stirred tank. My model returned NaN.

process-sim-lab CSTR: tau = V / Q, Da = k * tau, X = Da / (1 + Da). With the volume and flow of a test in pull request 39, V = 1e308 m3 and Q = 1e-300 m3/s, tau is 1e608 s on paper; the largest float64 is about 1.8e308, so tau = inf.

k = 0.01 1/s: Da = inf, X = inf / inf = NaN, where the physics says X tends to 1. k = 0 (the test's value): Da = 0 * inf = NaN, where the physics says X = 0.

The runner now refuses both results with a model_error ("the result is not finite at $.outlet.flows.A; the inputs are outside the range the model can compute") instead of guessing a limit. I did not code the limits into the model: neither input is a real reactor.

Lesson: run a formula at the float64 edges, then code the limit or refuse. Never return NaN as an answer.

Part 6 of my Simulation notes.

## youtube

CSTR Model at the float64 Edge: Two Right Answers, One NaN #Shorts
A first-order stirred-tank model fed V = 1e308 m3 and Q = 1e-300 m3/s: tau overflows to inf, and the conversion is NaN both with no reaction (physics: 0) and with a fast reaction (physics: tends to 1).
The rule: code the limit, or refuse. Never return NaN as an answer. Part 6 of my Simulation notes.
