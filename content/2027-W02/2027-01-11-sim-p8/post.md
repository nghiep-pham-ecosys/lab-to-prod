---
date: 2027-01-11
series: simulation
part: 8
title: "Two minimums, no column at either"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://en.wikipedia.org/wiki/Fenske_equation
  - https://www.informit.com/store/separation-process-engineering-includes-mass-transfer-9780137468041
image_alt: "A table card about a shortcut distillation column for benzene, toluene and cumene: the minimum is 4.38 stages at total reflux; at 1.05 times the minimum reflux it needs 15.0 stages, at 1.5 times 9.5 stages, and at 3 times 6.5 stages. Lesson: the design sits between the two minimums."
status: approved
work: psl-shortcut-column
card:
  layout: table
  theme: dark
  headline: "Two minimums, no column at either"
  rows:
    - ["Total reflux", "4.38 stages, no product"]
    - ["1.05 x minimum reflux", "15.0 stages"]
    - ["1.5 x minimum reflux", "9.5 stages"]
    - ["3 x minimum reflux", "6.5 stages"]
  lesson: "The design sits between the two minimums."
---

## linkedin

4.38 stages is the minimum for this distillation column. A column that runs there makes no product.

The number comes from the shortcut column in process-sim-lab, my process simulation library (pull request 33). It chains three classic methods, and the first two each give a limit.

Fenske gives the fewest stages, 4.38. It assumes total reflux: all the condensed vapour goes back down, and nothing is drawn off.

Underwood gives the least reflux, R_min = 0.666, where R is the liquid sent back per unit of distillate. Running there would take infinitely many stages.

Gilliland's correlation fills the space between them. The test case is benzene, toluene and cumene from Wankat's Separation Process Engineering, with 95% of the toluene sent up and 98% of the cumene sent down. It needs:

R = 1.05 R_min: 15.0 stages
R = 1.5 R_min: 9.5 stages
R = 3 R_min: 6.5 stages

Going from 1.5 down to 1.05 times R_min cuts the reflux by 30%, but the column grows from 9.5 to 15.0 stages. The vapour to condense drops by only 15%, because it scales with R + 1.

Left out: costs and stage efficiency. The method also assumes constant relative volatilities, so I read the stage count as a first estimate, not a design.

The lesson: a minimum shows where the wall is, not where to stand. Compute both limits, then read the curve between them.

What multiple of R_min do you start a column design from, and what makes you move away from it?

Part 8 of my Simulation notes.

#ChemicalEngineering #Distillation #ProcessSimulation #Python

## x

4.38 stages is the minimum for this distillation column, and it makes no product there: Fenske assumes total reflux.

The other limit, minimum reflux, needs infinite stages. In between: 15.0 stages at 1.05 x R_min, 9.5 at 1.5 x, 6.5 at 3 x.

## facebook

A distillation column separates liquids by boiling, over and over, on a stack of stages. My small simulator says one mixture, split to a set purity, needs at least 4.38 stages. But a column running at that limit makes no product at all: everything it condenses is sent back down.

There is a second limit. Send back as little liquid as possible, and the column would have to be endlessly tall.

Every real column sits between the two. In my example, sending back 30% less liquid takes 15.0 stages instead of 9.5.

The lesson: a minimum shows you where the wall is, not where to stand.

Part 8 of my Simulation notes.

## telegram

4.38 stages is the minimum for this distillation column. A column that runs there makes no product.

process-sim-lab pull request 33 adds a shortcut column. Fenske: the fewest stages, 4.38, at total reflux. Underwood: the least reflux, R_min = 0.666, which would take infinitely many stages. Gilliland's correlation fills the space between.

The test case (benzene, toluene, cumene, from Wankat's Separation Process Engineering): 15.0 stages at 1.05 R_min, 11.8 at 1.2, 9.5 at 1.5 and 6.5 at 3. From 1.5 down to 1.05 R_min the reflux falls 30%, the stages rise from 9.5 to 15.0, and the vapour to condense falls only 15%, because it scales with R + 1.

Left out: costs and stage efficiency; relative volatilities are constant.

Lesson: compute both limits, then read the curve between them.

Part 8 of my Simulation notes.
