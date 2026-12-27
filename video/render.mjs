// 用法：node render.mjs still 1.5 20 33 …   抽查静帧到 out/still-*.jpg
//      node render.mjs seg A B …           渲染分段到 out/seg-A.mp4 …（各段互不依赖，可并行）
import p from 'puppeteer-core'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process';
const HERE = import.meta.dirname, DIST = path.join(HERE, '../dist'), FPS = +(process.env.FPS || 60), [mode, ...args] = process.argv.slice(2);
const MIME = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', woff2: 'font/woff2', webp: 'image/webp', svg: 'image/svg+xml', jpg: 'image/jpeg' };
const srv = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]), f = u === '/__video/photos.json' ? path.join(HERE, '../src/data/photos.json') : u.startsWith('/__video/') ? path.join(HERE, u.slice(9)) : path.join(DIST, u); if (u.endsWith('/')) f = path.join(f, 'index.html');
  fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': MIME[path.extname(f).slice(1)] || 'application/octet-stream' }); r.end(b); });
}).listen(0, '127.0.0.1'); await new Promise((r) => srv.on('listening', r)); const U = `http://127.0.0.1:${srv.address().port}/__video/stage.html?seg=`;
const SEG = { A: [0, 12.5], B: [12.5, 31.6], C: [31.6, 38.4], D: [38.4, 51.6], E: [51.6, 59.4], F: [59.4, 71.8], G: [71.8, 78.7], H: [78.7, 93] };
// 截图要写明 scale: 1.5，否则接口按 1280 宽输出
// 页面里的时钟改成手动推进，动画才能一帧不差
const CLOCK = `(() => { let vt = 1e5, q = [], id = 0; const d0 = Date.now(); if (location.pathname.startsWith('/__video')) return;
  window.requestAnimationFrame = (f) => (q.push([++id, f]), id); window.cancelAnimationFrame = (i) => { q = q.filter((x) => x[0] !== i); }; performance.now = () => vt; Date.now = () => d0 + vt;
  window.__tick = (t) => { vt = t; const r = q; q = []; for (const [, f] of r) f(t); }; })()`;
const b = await p.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, protocolTimeout: 60000, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--no-proxy-server', '--hide-scrollbars', '--force-color-profile=srgb'] });
async function open(s) {
  const g = await (await b.createBrowserContext()).newPage(); await g.setViewport({ width: 1280, height: 720, deviceScaleFactor: 1.5 }); await g.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: 'light' }]);
  g.on('pageerror', (e) => console.log(s, '页面错误', e.message.slice(0, 200))); await g.evaluateOnNewDocument(CLOCK); await g.goto(U + s); await g.waitForFunction('window.__ready', { timeout: 30000, polling: 100 });
  const c = await g.createCDPSession(), shot = async (q = 95) => Buffer.from((await c.send('Page.captureScreenshot', { format: 'jpeg', quality: q, optimizeForSpeed: true, captureBeyondViewport: false, clip: { x: 0, y: 0, width: 1280, height: 720, scale: 1.5 } })).data, 'base64'), frame = (t) => g.evaluate((t) => window.__frame(t), t);
  for (let i = 100; i > 0; i--) { await frame(SEG[s][0] - i / FPS - 1e-6 - (i > 60 ? 2 : 0)); if (i % 25 === 0) await shot(30); }
  return { g, shot, frame };
}
if (mode === 'still') {
  const by = {}; for (const a of args.map(Number)) (by[Object.keys(SEG).find((k) => a >= SEG[k][0] && a < SEG[k][1])] ??= []).push(a);
  await Promise.all(Object.entries(by).map(async ([s, ts]) => { const { g, shot, frame } = await open(s); let i = 0; for (const t of ts.sort((x, y) => x - y)) { for (; SEG[s][0] + i / FPS <= t; i++) await frame(SEG[s][0] + i / FPS); await shot(30); fs.writeFileSync(path.join(HERE, `out/still-${t.toFixed(1).padStart(4, '0')}.jpg`), await shot(88)); } await g.close(); }));
} else for (const s of args) {
  const t0 = Date.now(), { g, shot, frame } = await open(s), n = Math.round((SEG[s][1] - SEG[s][0]) * FPS);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', FPS, '-i', '-', '-vf', 'scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-r', FPS, path.join(HERE, `out/seg-${s}.mp4`)], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < n; i++) { await frame(SEG[s][0] + i / FPS); if (!ff.stdin.write(await shot())) await new Promise((r) => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r)); await g.close(); console.log(s, n, '帧', ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
await b.close(); srv.close();
