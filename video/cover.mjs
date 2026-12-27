// 视频封面：node cover.mjs <网站地址>，输出 out/cover.jpg（1920×1080，主体都在中间 4:3 范围内）
import p from 'puppeteer-core'; import fs from 'node:fs';
const b = await p.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--no-proxy-server'] });
const g = await b.newPage(); await g.setViewport({ width: 1280, height: 720, deviceScaleFactor: 1.5 }); await g.goto(process.argv[2], { waitUntil: 'networkidle0' });
await g.evaluate(async () => {
  document.head.insertAdjacentHTML('beforeend', `<style>header, .years, #hero, footer { visibility: hidden !important; } #cv { position: fixed; left: 176px; top: 96px; z-index: 99; color: var(--ink); } #cv b { display: block; font: 400 112px/1.12 var(--draft); } #cv i { display: block; font: 600 34px/1.4 var(--text); margin-top: 26px; }
    #drill canvas { transform-origin: 768px 60%; transform: translate(150px, -26px) scale(1.34); }</style>`);
  document.body.insertAdjacentHTML('beforeend', '<div id="cv"><b>七年讲过的话<br>压成一根岩芯</b><i>《睡前消息》思想资料站</i></div>'); await document.fonts.load('40px "Yanxin Long Fangsong"', '七年讲过的话压成一根岩芯');
}); await new Promise((r) => setTimeout(r, 1200));
const c = await g.createCDPSession(); fs.writeFileSync(new URL('out/cover.jpg', import.meta.url), Buffer.from((await c.send('Page.captureScreenshot', { format: 'jpeg', quality: 93, captureBeyondViewport: false, clip: { x: 0, y: 0, width: 1280, height: 720, scale: 1.5 } })).data, 'base64')); await b.close();
