---
date: 2027-01-04
series: simulation
part: 7
title: "Twice the vapour, 1.41 times the diameter"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://shop.elsevier.com/books/chemical-engineering-design/towler/978-0-12-821179-3
  - https://en.wikipedia.org/wiki/Souders%E2%80%93Brown_equation
image_alt: "A table card about sizing a vertical flash drum by the Souders-Brown velocity: doubling the vapour from 2.5 to 5 mol/s at 330 K and 2 bar keeps the allowed velocity at 1.03 m/s; the diameter grows from 0.206 m to 0.291 m, 1.414 times; at a fixed height-to-diameter ratio of 4 the volume grows from 0.0274 to 0.0775 m3, 2.83 times."
status: approved
work: psl-sizing-json
card:
  layout: table
  theme: yellow
  headline: "Twice the vapour, 1.41 times the diameter"
  rows:
    - ["Vapour", "2.5 to 5 mol/s, 330 K, 2 bar"]
    - ["Allowed velocity", "u_max = 1.03 m/s, both"]
    - ["Diameter", "0.206 to 0.291 m, x 1.414"]
    - ["Volume, H / D = 4", "0.0274 to 0.0775 m3, x 2.83"]
  lesson: "D follows the square root of the flow."
---

## linkedin

1.41, not 2. That is how much wider a flash drum gets when its vapour flow doubles.

Pull request 35 in process-sim-lab, my process simulation library, adds sizes to the solved flowsheet JSON: for the flash drum a diameter, a height and a volume.

The drum is sized by the Souders-Brown velocity. Vapour that rises faster than this carries liquid drops out of the top.

u_max = K * sqrt((rho_L - rho_V) / rho_V)
A = Q_V / u_max
D = sqrt(4 * A / pi)

The hand-checked test: 2.5 mol/s of vapour at 330 K and 2 bar, illustrative molar masses, a liquid of 800 kg/m3, H / D = 4, and K = 0.07 m/s. My code cites that K from Towler and Sinnott's Chemical Engineering Design, for a drum with a demister pad.

It gets u_max = 1.03 m/s and D = 0.206 m.

Double the vapour at the same T and P. The density stays, so u_max stays. The area doubles, and D grows by sqrt(2), to 0.291 m. A test checks that ratio to 12 decimal places.

The volume does not follow the diameter. At a fixed H / D it grows with D cubed: 2.83 times.

K is empirical and references differ, but my toy script gets 1.41421 with K = 0.07 and 0.107 m/s.

Left out: the liquid hold-up and the vessel heads.

The lesson: before you scale equipment, find the flow that sets its size, and the exponent.

When you size a separator, which reference do you take K from, and has it ever disagreed with another one?

Part 7 of my Simulation notes.

#ChemicalEngineering #ProcessSimulation #ProcessDesign #Python

## x

1.41, not 2: how much wider a flash drum gets when its vapour flow doubles.

Souders-Brown caps the vapour velocity, so the area follows the flow and D its square root: 0.206 m, then 0.291 m. At a fixed H/D the volume still grows 2.83 times.

## facebook

Double the gas leaving a tank, and the tank only needs to be about 1.4 times wider, not twice as wide.

A flash drum is a tall tank where vapour rises and liquid falls. The vapour may only rise so fast, or it carries drops of liquid with it. So the gas flow sets the floor area. Twice the gas needs twice the area, and the width of a circle grows with the square root of its area.

Same shape means it also gets taller, so its volume grows almost 3 times.

The lesson: before you scale something up, find what sets its size, and how fast it grows.

Part 7 of my Simulation notes.

## telegram

1.41, not 2: how much wider a flash drum gets when its vapour flow doubles.

process-sim-lab pull request 35 adds a sizing block to every unit of the solved flowsheet JSON. The flash drum is sized by the Souders-Brown velocity: u_max = K * sqrt((rho_L - rho_V) / rho_V), A = Q_V / u_max, D = sqrt(4 A / pi).

The hand-checked test: 2.5 mol/s of vapour at 330 K and 2 bar, illustrative molar masses, liquid 800 kg/m3, H / D = 4, K = 0.07 m/s (the code cites Towler and Sinnott, demister pad). Result: u_max = 1.03 m/s, D = 0.206 m. Twice the vapour at the same T and P: same u_max, twice the area, D = 0.291 m; a test checks the sqrt(2) ratio. At a fixed H / D the volume grows with D cubed: 2.83 times.

Left out: the liquid hold-up and the vessel heads.

Lesson: before you scale equipment, find the flow that sets its size, and the exponent.

Part 7 of my Simulation notes.
