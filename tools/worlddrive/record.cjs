// usage: W=1080 H=1920 node rec2.cjs <outdir> <spot> <frames> <keys> [camPresses]
const { chromium } = require('playwright');
const fs = require('fs');
const [out, spot, frames, keys, cam] = process.argv.slice(2);
const ids = fs.readFileSync(__dirname + '/ids.txt', 'utf8').trim().split(',');
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: Number(process.env.W || 540), height: Number(process.env.H || 960) } });
  await p.addInitScript(ids => {
    const at = {}; ids.forEach(i => at[i] = 1700000000000);
    try { localStorage.setItem('world-drive.finds', JSON.stringify({ v: 1, at })); } catch (e) {}
    const realNow = performance.now.bind(performance), realRAF = window.requestAnimationFrame.bind(window);
    let rec = false, vt = 0, queue = [];
    performance.now = () => rec ? vt : realNow();
    window.requestAnimationFrame = cb => { if (rec) { queue.push(cb); return queue.length; } return realRAF(cb); };
    window.__startRec = () => { vt = realNow(); rec = true; };
    window.__step = ms => new Promise(res => { vt += ms; const q = queue; queue = []; realRAF(() => { q.forEach(cb => cb(vt)); realRAF(() => res(q.length)); }); });
  }, ids);
  await p.goto('http://127.0.0.1:5179/?' + (spot.includes('=') ? spot : 'spot=' + spot), { waitUntil: 'load' });
  await p.waitForTimeout(6000);
  await p.getByText('DRIVE HERE').first().click();
  await p.locator('.dhud').first().waitFor({ state: 'visible', timeout: 180000 });
  await p.waitForTimeout(8000);
  await p.evaluate(() => { const c = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0]; const walk = el => { for (const ch of el.children) { if (ch === c) continue; if (ch.contains(c)) walk(ch); else ch.style.setProperty('visibility', 'hidden', 'important'); } }; walk(document.body); });
  for (let i = 0; i < Number(cam || 0); i++) { await p.keyboard.press('KeyC'); await p.waitForTimeout(500); }
  await p.evaluate(() => window.__startRec());
  for (const k of (keys || '').split(',').filter(Boolean)) await p.keyboard.down(k);
  const t0 = Date.now();
  for (let f = 0; f < Number(frames); f++) {
    if (process.env.RELEASE && f === Number(process.env.RELEASE)) for (const k of (keys || '').split(',').filter(Boolean)) await p.keyboard.up(k);
    await p.evaluate(() => window.__step(1000 / 30));
    if (f % Number(process.env.EVERY || 1) === 0) await p.screenshot({ path: `${out}/f${String(f).padStart(4, '0')}.png` });
  }
  console.log('sec/frame', (Date.now() - t0) / 1000 / frames);
  await b.close();
})();
