// Rekam satu adegan geo3d menjadi MP4 (atau frame contoh).
//   node geo3d/record.mjs prototype/u2_1960/map_scene.json out.mp4 [--size 1920x1080] [--workers 3] [--crf 17]
//   node geo3d/record.mjs scene.json folder/ --stills 0,5,12.5
//   node geo3d/record.mjs film.json out.mp4 --page film.html --files renders/u2/src     (film dokumenter, film.js)
import { spawn, execFile } from 'node:child_process';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const { chromium } = createRequire(import.meta.url)('playwright');
const HERE = path.dirname(fileURLToPath(import.meta.url)), CACHE = path.join(HERE, 'cache');
const [scenePath, out, ...rest] = process.argv.slice(2);
const opt = (n, d) => { const i = rest.indexOf('--' + n); return i < 0 ? d : rest[i + 1]; };
const [W, H] = opt('size', '1920x1080').split('x').map(Number), workers = +opt('workers', 3), stills = opt('stills'), page0 = opt('page', 'scene.html'), crf = opt('crf', '17'), files = path.resolve(opt('files', '.'));
const scene = JSON.parse(fs.readFileSync(scenePath, 'utf8'));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.ttf': 'font/ttf' };
const run = promisify(execFile), pending = new Map();

// Terrain Tiles (AWS Open Data) diunduh sekali lalu disimpan di cache. curl dipakai agar proxy dan CA sistem ikut terbaca.
async function dem(rel) {
  const f = path.join(CACHE, 'dem', rel);
  if (fs.existsSync(f)) return f;
  if (!pending.has(rel)) pending.set(rel, (async () => {
    fs.mkdirSync(path.dirname(f), { recursive: true });
    const tmp = `${f}.${process.pid}.tmp`;
    await run('curl', ['-sSf', '--retry', '4', '-o', tmp, `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${rel}`]);
    fs.renameSync(tmp, f);
    return f;
  })().finally(() => pending.delete(rel)));
  return pending.get(rel);
}
const server = createServer(async (req, res) => {
  try {
    const u = decodeURIComponent(req.url.split('?')[0]);
    let f;
    if (u === '/') f = path.join(HERE, page0);
    else if (u === '/scene.json') f = path.resolve(scenePath);
    else if (/^\/dem\/\d+\/\d+\/\d+\.png$/.test(u)) f = await dem(u.slice(5));
    else if (u.startsWith('/base/') || u.startsWith('/data/')) f = path.join(CACHE, u.replace('/data/', '/'));
    else if (u.startsWith('/files/')) f = path.join(files, u.slice(6));
    else if (u.startsWith('/fonts/')) f = path.join(HERE, '../assets', u);
    else f = path.join(HERE, u);
    const body = await fs.promises.readFile(f);
    res.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }).end(body);
  } catch (e) { if (!/favicon/.test(req.url)) console.error('404', req.url, e.message); res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/?w=${W}&h=${H}`;

async function open() {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.setDefaultTimeout(0);
  page.on('pageerror', e => console.error('PAGE', e.message));
  page.on('console', m => { if (!/GPU stall|GL Driver/.test(m.text())) console.error('LOG', m.text()); });
  await page.goto(url);
  await page.waitForFunction(() => window.ready);
  await page.evaluate(() => window.ready.then(() => 0));
  return { browser, timing: () => page.evaluate(() => window.timing), shot: async t => Buffer.from((await page.evaluate(x => window.frame(x), t)).split(',')[1], 'base64') };
}

const t0 = Date.now();
if (stills) {
  fs.mkdirSync(out, { recursive: true });
  const b = await open();
  for (const t of stills.split(',').map(Number)) {
    const s = Date.now();
    fs.writeFileSync(path.join(out, `t${t.toFixed(1).padStart(4, '0')}.jpg`), await b.shot(t));
    console.log(`t=${t} ${Date.now() - s} ms (peta/komposit ${await b.timing()})`);
  }
  await b.browser.close();
} else {
  const total = Math.round(scene.duration * scene.fps), dir = `${out}.frames`;
  fs.mkdirSync(dir, { recursive: true });
  const [from, to] = opt('range', `0:${total}`).split(':').map(Number);     // --range a:b hanya merender frame a..b-1, tanpa MP4
  let next = from, done = 0;
  const name = i => path.join(dir, `${String(i).padStart(5, '0')}.jpg`);
  await Promise.all(Array.from({ length: workers }, async () => {       // frame yang sudah ada dilewati: render bisa dilanjutkan
    const b = await open();
    while (next < to) {
      const i = next++;
      if (!fs.existsSync(name(i))) { const d = await b.shot(i / scene.fps); fs.writeFileSync(name(i) + '.tmp', d); fs.renameSync(name(i) + '.tmp', name(i)); }
      if (++done % 60 === 0) console.log(`${done}/${to - from} frame, ${((Date.now() - t0) / 1000).toFixed(0)} dtk`);
    }
    await b.browser.close();
  }));
  if (!rest.includes('--range')) await new Promise((ok, no) => spawn('ffmpeg', ['-y', '-v', 'error', '-framerate', scene.fps, '-i', path.join(dir, '%05d.jpg'), '-c:v', 'libx264', '-preset', crf === '17' ? 'slow' : 'medium', '-crf', crf, '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: 'inherit' })
    .on('exit', c => c ? no(Error('ffmpeg gagal')) : ok()));
  console.log(`${to - from} frame -> ${out}, ${((Date.now() - t0) / 1000).toFixed(0)} dtk`);
}
server.close();
process.exit(0);
