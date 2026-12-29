// node render.js [frame,frame,...]  (no list: the whole 24.4 s)
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2' };
(async () => {
  const srv = http.createServer((q, r) => {
    const p = path.join(__dirname, decodeURIComponent(q.url.split('?')[0]));
    if (!p.startsWith(__dirname) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
  }).listen(5288, '127.0.0.1');
  const b = await chromium.launch(), pg = await b.newPage();
  pg.on('pageerror', e => console.log('pageerror', e.message));
  pg.on('console', m => console.log(m.text()));
  await pg.goto('http://127.0.0.1:5288/scene.html');
  await pg.waitForFunction(() => window.ready, null, { timeout: 120000 });
  fs.mkdirSync(path.join(__dirname, 'out'), { recursive: true });
  const list = process.argv[2] ? process.argv[2].split(',').map(Number) : [...Array(732).keys()];
  for (const i of list) {
    const url = await pg.evaluate(i => window.draw(i), i);
    fs.writeFileSync(path.join(__dirname, 'out', String(i).padStart(5, '0') + '.jpg'), Buffer.from(url.split(',')[1], 'base64'));
  }
  console.log('done', list.length);
  await b.close(); srv.close();
})();
