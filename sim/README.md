# Sim

Small simulations for the Simulation and Physical AI series. Everything here is a toy example
unless a file says otherwise; no plant data, no proprietary models.

| File | What |
| --- | --- |
| `tank.py` | a draining tank (Torricelli outflow, RK4) and a one-parameter calibration against simulated sensor data |
| `01-tank-digital-twin.ipynb` | the same, as a notebook with plots: model, sensor, calibrate, compare |
| `safety_stop_lab/check_page.js` | headless check of the Stopping-distance lab page (`blog/public/safety-stop-lab/`): prints the stopping gaps, the braking share and the slow-sensor case a post quotes; last output in `check_page.out.txt` |

```bash
uv run --with numpy python sim/tank.py
```

```bash
uv run --with numpy --with matplotlib --with jupyterlab jupyter lab sim/
```

The Stopping-distance lab check runs in the Playwright image, CPU only, with the repo mounted read-only. `NODE_PATH`
points to a folder that holds the `playwright` 1.64.1 npm package (for example one made with
`npm i --prefix /some/dir playwright@1.64.1`).

```bash
docker run --rm --name l2p-pw -v "$PWD":/repo:ro -v /some/dir:/pw:ro -e NODE_PATH=/pw/node_modules mcr.microsoft.com/playwright:v1.64.1-noble node /repo/sim/safety_stop_lab/check_page.js > sim/safety_stop_lab/check_page.out.txt
```
