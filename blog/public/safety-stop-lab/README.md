# Stopping-distance lab 3D

An interactive page that the blog serves as a static file at `/lab-to-prod/safety-stop-lab/`.
A small two-wheel cart drives straight at a wall in a 6.0 × 4.0 m room. A distance sensor feeds a
`stop_guard` rule that stops the cart when the reading drops below `min_gap`. Set the speed, `min_gap`,
sensor rate, latency and braking (and whether the stop command is delayed too), run the cart and read the gap
that is left. The panel puts that gap next to the worst-case formula `d_stop = v·t_react + v²/(2a)`.

| File | What |
| --- | --- |
| `index.html` | the page: one file, plain JavaScript, no build step |
| `three.min.js` | three.js r128 (npm `three@0.128.0`, `build/three.min.js`), loaded locally, so the page makes no third-party request |
| `three.LICENSE.txt` | the three.js MIT licence |

Astro copies this folder from `blog/public/` into `dist/` unchanged.

## Toy model: what it is not

- It is not ROS and not Gazebo. The names `stop_guard`, `/range` and `/cmd_vel` only mirror a typical
  ROS 2 set-up. There is no DDS and no message serialisation.
- Braking is a constant deceleration `a`. There is no tyre, motor or floor model.
- Physics runs in a fixed 1 ms step. The sensor takes a reading every `T = 1/rate` and each reading waits in a latency queue for `L`.
- The time of the first sensor reading comes from a seeded random generator (seed 7), so a rerun gives the same result.
- There is no sensor noise and no steering: the cart only drives straight ahead.
- The cart uses generic values: wheel radius 0.04 m, wheel base 0.20 m, body 0.24 × 0.17 m, distance sensor
  0.12 m ahead of the centre, range 0.05-2.5 m. They describe no real kit.
- The "formula" readouts use the worst case `d_stop = v·t_react + v²/(2a)` with `t_react = T + L + 5 ms`.

## Check the numbers

`sim/safety_stop_lab/check_page.js` opens the page headless, runs the cart through `window.stoplab` and prints
every number a post about the page may quote. It also checks console errors, third-party requests, 360 px
overflow and dark mode. The last output is in `sim/safety_stop_lab/check_page.out.txt`; see
`sim/README.md` for the command.

## Licence

The page code is MIT, like the rest of the code in this repository (root `LICENSE`). three.js is © 2010-2021 three.js authors,
MIT licence (`three.LICENSE.txt`); the licence header in `three.min.js` is kept as shipped.
