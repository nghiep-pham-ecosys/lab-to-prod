# Safety-stop lab 3D

An interactive page that the blog serves as a static file at `/lab-to-prod/safety-stop-lab/`.
A small two-wheel cart drives at a wall in a 5.0 × 3.4 m room. A distance sensor feeds a
`safety_stop` rule that stops the cart when the reading drops below `stop_distance`. Six labs: sensor rate
and data age, a watchdog in the cart firmware, QoS mismatch, stopping distance, odometry drift from wheel
slip, and sensor noise. Change a setting, run the cart and read the gap that is left.

| File | What |
| --- | --- |
| `index.html` | the page: one file, plain JavaScript, no build step |
| `three.min.js` | three.js r128 (npm `three@0.128.0`, `build/three.min.js`), loaded locally, so the page makes no third-party request |
| `three.LICENSE.txt` | the three.js MIT licence |

Astro copies this folder from `blog/public/` into `dist/` unchanged.

## Toy model: what it is not

- It is not ROS and not Gazebo. The names `safety_stop`, `/range` and `/cmd_vel` only mirror a typical
  ROS 2 set-up. There is no DDS, no real QoS negotiation and no message serialisation.
- Braking is a constant deceleration `a`. There is no tyre, motor or floor model.
- Physics runs in a fixed 1 ms step. The sensor is sampled at its rate and each reading waits in a latency queue.
- Sensor noise comes from a seeded random generator (seed 7), so a rerun gives the same result.
- The cart uses generic values: wheel radius 0.04 m, wheel base 0.20 m, body 0.24 × 0.17 m, distance sensor
  0.12 m ahead of the centre, range 0.03-2.0 m. They describe no real kit.
- The "formula" readouts use the worst case `d_stop = v·t_react + v²/(2a)` with `t_react = T + L + 5 ms`.

## Check the numbers

`sim/safety_stop_lab/check_page.js` opens the page headless, runs the labs through `window.stoplab` and prints
every number a post about the page may quote. It also checks console errors, third-party requests, 360 px
overflow and dark mode. The last output is in `sim/safety_stop_lab/check_page.out.txt`; see
`sim/README.md` for the command.

## Licence

The page code is MIT, like the rest of the code in this repository (root `LICENSE`). three.js is © 2010-2021 three.js authors,
MIT licence (`three.LICENSE.txt`); the licence header in `three.min.js` is kept as shipped.
