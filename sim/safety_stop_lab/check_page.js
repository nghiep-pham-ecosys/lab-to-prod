// Headless check of the Stopping-distance lab page (blog/public/safety-stop-lab/index.html).
// It prints the numbers a post about the page may quote, plus console errors, 360 px overflow and dark mode.
// Every number comes from the page's own simulation (window.stoplab), seed 7, fixed 1 ms physics step.
//
// Run it in the Playwright image, CPU only (SwiftShader), with the repo mounted read-only:
//   docker run --rm --name l2p-pw -v "$PWD":/repo:ro -v <dir with node_modules/playwright 1.64.1>:/pw:ro \
//     -e NODE_PATH=/pw/node_modules mcr.microsoft.com/playwright:v1.64.1-noble \
//     node /repo/sim/safety_stop_lab/check_page.js > sim/safety_stop_lab/check_page.out.txt
// Set OUT=<dir> to also write three screenshots there (light, 360 px, dark mode).
const { chromium } = require('playwright');
const path = require('path');

const PAGE = process.env.PAGE || path.resolve(__dirname, '../../blog/public/safety-stop-lab/index.html');
const OUT = process.env.OUT || null;

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = [];
  const requests = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  page.on('request', (r) => { if (!r.url().startsWith('file://')) requests.push(r.url()); });
  await page.goto('file://' + PAGE);
  await page.waitForFunction(() => window.stoplab && window.stoplab.state);
  const res = await page.evaluate(() => {
    const L = window.stoplab, out = {};
    const run = (p, secs) => { L.set(p); for (let i = 0; i < secs * 10; i++) { L.step(0.1); if (L.state().done) break; } return L.state(); };
    const res = (s) => s.crashed ? `CRASH at ${s.crashV.toFixed(2)} m/s` : `stop, gap ${(s.stopGap * 100).toFixed(1)} cm`;
    const base = { rate: 25, latency: 15, twoWay: false };

    // 1. The post's main case: 0.9 m/s, min_gap 0.60 m, 25 Hz, 15 ms; only the braking a changes.
    out.mainCase = [1.0, 0.8, 0.7].map((a) => {
      const q = { v: 0.9, sd: 0.60, ...base, a }, s = run(q, 20), f = L.formula(q);
      return { a, sim: res(s), formulaGapCm: +(f.gap * 100).toFixed(1), reactCm: +(f.react * 100).toFixed(1), brakeCm: +(f.brake * 100).toFixed(1) };
    });
    // 2. Share of the stopping distance that is braking, v^2/(2a) over v*t_react + v^2/(2a) (25 Hz, 15 ms, a = 1.0).
    out.brakeShare = [0.3, 0.9].map((v) => {
      const f = L.formula({ v, sd: 1, ...base, a: 1.0 });
      return { v, tReactMs: +(f.tr * 1000).toFixed(1), reactCm: +(f.react * 100).toFixed(1), brakeCm: +(f.brake * 100).toFixed(1), brakeSharePct: +(f.brake / f.d * 100).toFixed(0) };
    });
    // 3. A slow sensor: 0.9 m/s, min_gap 0.60 m, a = 1.0, 10 Hz + 100 ms (one way, then the stop command also delayed).
    out.slowSensor = [false, true].map((twoWay) => {
      const q = { v: 0.9, sd: 0.60, rate: 10, latency: 100, a: 1.0, twoWay }, s = run(q, 20), f = L.formula(q);
      return { twoWay, sim: res(s), tReactMs: +(f.tr * 1000).toFixed(1), formulaGapCm: +(f.gap * 100).toFixed(1) };
    });

    // Background numbers (the five example buttons on the page, sweeps of v and a).
    const examples = [
      { v: 0.3, sd: 0.25, rate: 25, latency: 15 }, { v: 0.6, sd: 0.25, rate: 25, latency: 15 },
      { v: 0.6, sd: 0.40, rate: 25, latency: 15 }, { v: 0.9, sd: 0.60, rate: 25, latency: 15 },
      { v: 0.9, sd: 0.60, rate: 10, latency: 100 }];
    out.examples = examples.map((p) => {
      const q = { ...p, a: 1.0, twoWay: false }, s = run(q, 20), f = L.formula(q);
      return { p, sim: res(s), trigCm: s.stopTrigger && +(s.stopTrigger.gap * 100).toFixed(1),
        reactCm: +(f.react * 100).toFixed(1), brakeCm: +(f.brake * 100).toFixed(1), formulaGapCm: +(f.gap * 100).toFixed(1), trMs: +(f.tr * 1000).toFixed(1) };
    });
    out.terms = [0.3, 0.6, 0.9, 1.2].map((v) => { const f = L.formula({ v, sd: 1, ...base, a: 1.0 }); return { v, reactCm: +(f.react * 100).toFixed(1), brakeCm: +(f.brake * 100).toFixed(1), brakeShare: +(f.brake / f.d * 100).toFixed(0) }; });
    out.aSweep = [{ v: 0.6, sd: 0.25 }, { v: 0.9, sd: 0.60 }].map((b) => ({
      ...b, rows: [1.2, 1.0, 0.8, 0.7, 0.6, 0.5].map((a) => ({ a, sim: res(run({ ...b, ...base, a }, 20)) })),
    }));
    // largest braking a (0.01 m/s2 steps, from 1.50 down) at which the cart still hits the wall
    out.aCrash = [{ v: 0.6, sd: 0.25 }, { v: 0.9, sd: 0.60 }].map((b) => { for (let k = 150; k >= 30; k--) { const a = k / 100, s = run({ ...b, ...base, a }, 20); if (s.crashed) return { ...b, largestCrashingA: a }; } return { ...b, largestCrashingA: null }; });
    L.set({ v: 0.7, sd: 0.45, rate: 25, latency: 15, a: 1.0, twoWay: false }); L.step(1.6); L.render();
    return out;
  });

  console.log('# Stopping-distance lab: numbers from sim/safety_stop_lab/check_page.js (seed 7, 1 ms step)');
  console.log('## main case: v 0.9 m/s, min_gap 0.60 m, 25 Hz, 15 ms');
  for (const r of res.mainCase) console.log(`a ${r.a.toFixed(1)} m/s2: ${r.sim} | formula worst-case gap ${r.formulaGapCm} cm (reaction ${r.reactCm} cm + braking ${r.brakeCm} cm)`);
  console.log(`largest braking a that still hits the wall: ${res.aCrash[1].largestCrashingA} m/s2 (0.01 m/s2 steps)`);
  console.log('## braking share of the stopping distance (25 Hz, 15 ms, a 1.0 m/s2)');
  for (const r of res.brakeShare) console.log(`v ${r.v.toFixed(1)} m/s: t_react ${r.tReactMs} ms, reaction ${r.reactCm} cm, braking ${r.brakeCm} cm, braking share ${r.brakeSharePct} %`);
  console.log('## slow sensor: v 0.9 m/s, min_gap 0.60 m, a 1.0 m/s2, 10 Hz + 100 ms');
  for (const r of res.slowSensor) console.log(`${r.twoWay ? 'stop command also delayed' : 'sensor delay only'}: ${r.sim} | t_react ${r.tReactMs} ms, formula worst-case gap ${r.formulaGapCm} cm`);
  console.log('## all results (JSON)');
  console.log(JSON.stringify(res, null, 1));

  if (OUT) await page.screenshot({ path: path.join(OUT, 'check_light.png') });
  await page.setViewportSize({ width: 360, height: 760 });
  await page.evaluate(() => window.stoplab.render());
  await page.waitForTimeout(200);
  const sw = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
  console.log('360px scrollWidth/clientWidth', JSON.stringify(sw), sw[0] <= sw[1] ? 'OK' : 'OVERFLOW');
  if (OUT) await page.screenshot({ path: path.join(OUT, 'check_360.png'), fullPage: true });
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.waitForTimeout(200);
  await page.evaluate(() => { window.stoplab.set({ v: 0.9, sd: 0.60, rate: 10, latency: 100, a: 1.0, twoWay: true }); window.stoplab.step(5); window.stoplab.render(); });
  const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  console.log('dark body background', bg);
  if (OUT) await page.screenshot({ path: path.join(OUT, 'check_dark.png') });
  console.log('webgl', await page.evaluate(() => !!document.querySelector('#scene canvas')));
  console.log('network requests (non-file)', JSON.stringify(requests));
  console.log('console errors', JSON.stringify(errors));
  await browser.close();
  if (errors.length || requests.length || sw[0] > sw[1]) process.exitCode = 1;
})();
