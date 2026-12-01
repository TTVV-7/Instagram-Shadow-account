// usage: W=720 H=1280 [EVERY=1] node rec3.cjs <shot.cjs> <outdir>
// A shot file exports { at:[E,N] (site metres from the Apollo 11 LM), heading, frames,
//   keys(f) -> array of key codes held on frame f, cam: function(S) run in the page each frame (or null) }
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const [file, name] = process.argv[2].split(':');
const shot = name ? require(path.resolve(file))[name] : require(path.resolve(file));
const pre = shot.pre || 0;
const out = process.argv[3];
const ids = fs.readFileSync(__dirname + '/ids.txt', 'utf8').trim().split(',');
const SITE = { lat: 0.67416, lon: 23.47314 }, M = 30323; // metres per degree on the Moon
const lat0 = SITE.lat + shot.at[1] / M, lon0 = SITE.lon + shot.at[0] / M;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: Number(process.env.W || 270), height: Number(process.env.H || 480) } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.addInitScript(ids => {
    const at = {}; ids.forEach(i => at[i] = 1700000000000);
    localStorage.setItem('world-drive.finds', JSON.stringify({ v: 1, at }));
    localStorage.setItem('world-drive.vehicle', 'lunar-rover');
    const realNow = performance.now.bind(performance), realRAF = window.requestAnimationFrame.bind(window);
    let rec = false, vt = 0, queue = [];
    performance.now = () => rec ? vt : realNow();
    window.requestAnimationFrame = cb => { if (rec) { queue.push(cb); return queue.length; } return realRAF(cb); };
    window.__startRec = () => { vt = realNow(); rec = true; };
    window.__step = ms => new Promise(res => { vt += ms; const q = queue; queue = []; realRAF(() => { q.forEach(cb => cb(vt)); realRAF(() => res(q.length)); }); });
  }, ids);
  await p.goto(`http://127.0.0.1:5179/?at=${lat0},${lon0}&world=moon&heading=${shot.heading || 0}&name=Tranquility%20Base&film=1&pro=1`);
  await p.waitForTimeout(6000);
  await p.getByText('DRIVE HERE').first().click();
  await p.locator('.dhud').first().waitFor({ state: 'visible', timeout: 180000 });
  await p.waitForTimeout(8000);
  await p.evaluate(() => { const c = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0]; const walk = el => { for (const ch of el.children) { if (ch === c) continue; if (ch.contains(c)) walk(ch); else ch.style.setProperty('visibility', 'hidden', 'important'); } }; walk(document.body); });
  // Camera hook: after the game places its camera, the shot's function may move it.
  await p.evaluate(({ src, siteE, siteN }) => {
    const d = window.drive.driver, cam = window.drive.camera;
    const V = cam.position.constructor;
    const S = { f: 0, t: 0, mem: {}, d, cam, V };
    // world position of a point given in site metres (east, north of the LM) and metres up from the car's ground
    S.site = (E, N, U = 0) => { const pv = d.entry.pivot, w = new V(); pv.getWorldPosition(w); return new V(w.x - ((E + siteE) - d.east), w.y + U, w.z + ((N + siteN) - d.north)); };
    S.car = (U = 0) => { const w = new V(); d.entry.pivot.getWorldPosition(w); w.y += U; return w; };
    S.carSite = () => [d.east - siteE, d.north - siteN];
    S.lerp = (a, b, k) => a + (b - a) * k;
    S.ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
    window.__S = S;
    const fn = src ? new Function('S', 'return (' + src + ')(S)') : null;
    const orig = d.placeCamera.bind(d);
    d.placeCamera = dt => { orig(dt); if (fn) fn(S); };
  }, { src: shot.cam ? shot.cam.toString() : null, siteE: -shot.at[0], siteN: -shot.at[1] });
  await p.evaluate(() => window.__startRec());
  let held = new Set();
  const t0 = Date.now();
  for (let f = 0; f < pre + shot.frames; f++) {
    const want = new Set(shot.keys(f - pre));
    for (const k of held) if (!want.has(k)) await p.keyboard.up(k);
    for (const k of want) if (!held.has(k)) await p.keyboard.down(k);
    held = want;
    await p.evaluate(([f, pre]) => { window.__S.f = f - pre; window.__S.t = (f - pre) / 30; }, [f, pre]);
    await p.evaluate(() => window.__step(1000 / 30));
    if (f >= pre && (f - pre) % Number(process.env.EVERY || 1) === 0) await p.screenshot({ path: `${out}/f${String(f - pre).padStart(4, '0')}.png` });
    if (f % 30 === 0) { const s = await p.evaluate(() => ({ c: window.__S.carSite().map(v => +v.toFixed(1)), v: +window.drive.driver.speed.toFixed(1), y: +window.drive.driver.y.toFixed(2), g: window.drive.driver.grounded })); console.log(f, JSON.stringify(s)); }
  }
  console.log('sec/frame', ((Date.now() - t0) / 1000 / shot.frames).toFixed(2));
  await b.close();
})();
