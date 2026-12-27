// 舞台：每一帧的画面只由时间 t 决定。页面放在 iframe 里，滚动、点击、镜头都按时间表来。
export const TOTAL = 93;
const SEG = { A: [0, 12.5], B: [12.5, 31.6], C: [31.6, 38.4], D: [38.4, 51.6], E: [51.6, 59.4], F: [59.4, 71.8], G: [71.8, 78.7], H: [78.7, 93] };
const PAGES = { A: [], B: ['home'], C: ['home'], D: ['themes', 'finance'], E: ['home'], F: ['scenes'], G: ['episodes'], H: ['home'] };
const URLS = { home: '/', themes: '/themes/', finance: '/themes/finance/', scenes: '/scenes/', episodes: '/episodes/' };
const $ = (q) => document.querySelector(q), W = 1280, H = 636, C = $('#cam'), root = document.documentElement;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
const io = (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2), sine = (x) => 0.5 - Math.cos(Math.PI * x) / 2, lin = (x) => x, out = (x) => 1 - (1 - x) ** 3;
/** 关键帧：[[时间, 值, 进入这一帧用的缓动], ...] */
const key = (t, ks) => { if (t <= ks[0][0]) return ks[0][1]; for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) { const [a, v] = ks[i - 1], [b, w, e = io] = ks[i]; return lerp(v, w, e((t - a) / (b - a))); } return ks.at(-1)[1]; };
const json = (u) => fetch(u).then((r) => r.json());

const seg = new URLSearchParams(location.search).get('seg'), [T0, T1] = SEG[seg];
const [{ cues }, rows, strip, boot] = await Promise.all([json('cues.json'), json('/core.json'), json('/strip.json'), fetch('/').then((r) => r.text()).then((h) => JSON.parse(new DOMParser().parseFromString(h, 'text/html').querySelector('#drill').dataset.boot))]);

// 与网站 core.ts 的分层规则一致：从最新一期往下排，停更处留空
const slots = []; { const m = new Map(rows.map((r) => [r.n, r])); let y = 0; for (let n = rows.at(-1).n; n >= 1; n--) { const g = boot.gaps.find((k) => n >= k.from && n <= k.to); if (g) { const h = Math.min(2.6, 0.32 + (g.to - g.from + 1) * 0.0155); slots.push({ gap: g, n: g.from, to: g.to, y0: y, y1: y + h }); y += h; n = g.from; continue; } const r = m.get(n); if (!r) continue; const h = 0.03 + 0.046 * Math.min(1, (r.c || 5200) / 9500); slots.push({ r, n, to: n, y0: y, y1: y + h }); y += h; } }
const LEN = slots.at(-1).y1, yOf = (n) => { const s = slots.find((k) => n >= k.n && n <= k.to); return (s.y0 + s.y1) / 2; };

const F = {}; for (const k of PAGES[seg]) { const f = document.createElement('iframe'); if (k === 'themes') f.className = 'wide'; f.src = URLS[k]; C.append(f); F[k] = f; await new Promise((r) => (f.onload = r)); }
const win = (k) => F[k].contentWindow, doc = (k) => F[k].contentDocument, only = (k) => { for (const n in F) F[n].classList.toggle('on', n === k); };
for (const k in F) { const d = doc(k); d.documentElement.style.scrollbarWidth = 'none'; for (const i of d.images) i.loading = 'eager'; await Promise.all([...d.images].map((i) => i.decode().catch(() => 0))); await d.fonts.load("40px 'Yanxin Long Fangsong'", '督工'); }
if (PAGES[seg][0]) only(PAGES[seg][0]);
await Promise.all([document.fonts.load('40px Yanxin', '督工岩芯'), document.fonts.ready]);
const scroll = (k, y) => win(k).scrollTo(0, y);

// 照片：正片第 6 段依次铺满画面，每张都标作者和授权
const PH = seg === 'F' ? [[63.72, 'finance/广州沥心沙大桥被货轮撞断', '2024 年 2 月，货船卡在断开的桥下', '#E4432B'], [66.34, 'future/西班牙和葡萄牙大停电', '停电当天，滞留在马德里火车站的旅客', '#B98CC0'], [68.4, 'industry/台积电凤凰城工厂设备进厂', '2022 年 12 月，拜登出席台积电亚利桑那工厂活动', '#6FA79C']] : [];
if (PH.length) { const P = await json('photos.json'); for (const x of PH) { const p = P[x[1]], e = document.createElement('div'); e.className = 'photo'; e.style.setProperty('--c', x[3]); e.innerHTML = `<img src="${p.src}"><div><b></b><p></p><p></p></div>`; const [b, q, r] = e.querySelectorAll('b,p'); b.textContent = x[1].split('/')[1]; q.textContent = x[2]; r.textContent = `摄影：${p.author}，${p.license === 'Public domain' ? '公有领域' : p.license}，维基共享资源`; $('#photos').append(e); x.el = e; await e.querySelector('img').decode(); } }

// —— 开场：节目标题一行行往下排，越压越扁，压成岩层 ——
const cv = $('#press'), cx = cv.getContext('2d'); cx.scale(1.5, 1.5);
const CORE = { l: 642, r: 894, y: 262, s: 85 };          // 首页岩芯在 1280×636 下的位置
const lnS = (t) => Math.exp(key(t, [[0, Math.log(2750)], [1.4, Math.log(2500), sine], [7.6, Math.log(560), sine], [10.9, Math.log(CORE.s), sine], [99, Math.log(CORE.s)]]));
function press(t) {
  const alpha = 1 - clamp((t - 12.75) / 0.6); cv.style.opacity = alpha; if (!alpha || seg > 'B') { cv.style.display = 'none'; return; }
  const s = lnS(t), k = io(clamp((t - 11.1) / 1.5)), L = lerp(64, CORE.l, k), R = lerp(1216, CORE.r, k), top = lerp(0, CORE.y, k), bg = '#ECF0EF';
  cx.fillStyle = bg; cx.fillRect(0, 0, W, H); cx.textBaseline = 'middle';
  const y0 = 26 * (1 - clamp((t - 6) / 3));
  for (const o of slots) {
    const y = top + y0 + o.y0 * s, h = (o.y1 - o.y0) * s; if (y > H) break;
    if (o.gap) { const a = clamp((h - 26) / 30) * (1 - k); if (a && h < 700) { cx.globalAlpha = a; cx.fillStyle = '#4A5C63'; cx.font = "400 19px 'PingFang SC'"; cx.fillText(`缺第 ${o.gap.from} 到 ${o.gap.to} 期：${o.gap.why.split("，")[0]}`, L + 24, y + Math.min(h / 2, 200)); cx.globalAlpha = 1; } continue; }
    const c = o.r.th >= 0 ? boot.colors[o.r.th] : '#9AA5A4', fill = io(clamp((34 - h) / 24)), bw = lerp(16, R - L, fill), sy = clamp(h / 44), fs = clamp(h * 0.3, 17, 46);
    cx.fillStyle = c; cx.fillRect(L, y, bw, h - Math.min(1, h * 0.08));
    const ta = clamp((h - 5) / 7) * (1 - fill * 0.65);
    if (ta > 0) { cx.save(); cx.globalAlpha = ta; cx.translate(L + 40, y + h / 2); cx.scale(1, sy); cx.fillStyle = '#4A5C63'; cx.font = `400 ${fs * 0.62}px 'PingFang SC'`; cx.fillText(`第 ${o.n} 期`, 0, 0); cx.fillStyle = '#14242A'; cx.font = `600 ${fs}px 'PingFang SC'`; const x = lerp(96, 170, clamp((fs - 17) / 29)); cx.fillText(o.r.t, x, 0, R - L - 70 - x); cx.restore(); }
    if (h > 12) { cx.globalAlpha = 1 - fill; cx.fillStyle = '#C3CDCC'; cx.fillRect(L, y + h - 1, R - L, 1); cx.globalAlpha = 1; }
  }
}

// —— 首页钻探 ——
const drillTo = (d) => { const w = win('home'), sec = doc('home').getElementById('drill'), span = sec.offsetHeight - w.innerHeight; return d < 0 ? 0 : (0.05 + (d / LEN) * 0.95) * span; };
const G = slots.find((s) => s.gap?.from === 687);
const depthB = [[14.7, -0.01], [16, 0.35, sine], [22.9, G.y0 - 0.3, sine], [23.9, G.y0 + 0.35, out], [26.7, G.y1 - 0.35, lin], [30.6, LEN - 0.03, sine], [32, LEN - 0.03]];

const cam = (z, fx = W / 2, fy = H / 2) => (C.style.transform = `translate(${clamp(W / 2 - fx * z, W - W * z, 0)}px, ${clamp(H / 2 - fy * z, H - H * z, 0)}px) scale(${z})`);
let camNow = [1, 640, 318];
const view = (x, y) => { const [z, fx, fy] = camNow; return [x * z + clamp(W / 2 - fx * z, W - W * z, 0), y * z + clamp(H / 2 - fy * z, H - H * z, 0)]; };
const ev = (k, el, type, x, y) => el.dispatchEvent(new (win(k).PointerEvent)(type, { bubbles: true, cancelable: true, clientX: x, clientY: y, pointerType: 'mouse' }));
const hitClick = (k, x, y) => { const el = doc(k).elementFromPoint(x, y); el.dispatchEvent(new (win(k).MouseEvent)('click', { bubbles: true, cancelable: true, clientX: x, clientY: y })); return el; };

const done = new Set(), once = (t, at, fn) => { if (t >= at && !done.has(at)) { done.add(at); fn(); } };
let mouse = [], clicks = [];
const setValue = (v) => { const i = doc('episodes').querySelector('[name=q]'); i.value = v; i.dispatchEvent(new (win('episodes').Event)('input', { bubbles: true })); };
const mid = (el) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };

const PLAY = {
  A() {},
  B(t) { scroll('home', drillTo(key(t, depthB))); },
  C(t) {
    const N = 131, canvas = doc('home').getElementById('core'); once(t, T0 - 3, () => scroll('home', drillTo(yOf(N))));
    mouse = [[31.7, 1010, 560], [32.7, 800, 398], [33.6, 772, 402], [34.0, 772, 402], [34.9, 150, 0]]; clicks = [33.5, 35.0];
    if (t > 31.9 && t < 33.5) { const [x, y] = at(t); ev('home', canvas, 'pointermove', x, y); }
    const go = doc('home').getElementById('r-go'), [gx, gy] = go.getBoundingClientRect().width ? mid(go) : [120, 500]; mouse[4] = [34.9, gx + 10, gy + 6];
    once(t, 33.5, () => hitClick('home', 772, 402)); once(t, 35.0, () => hitClick('home', gx, gy));
    camNow = [key(t, [[35.1, 1], [36.3, 1.5]]), key(t, [[35.1, 640], [36.3, 300]]), key(t, [[35.1, 318], [36.3, 440]])];
  },
  D(t) {
    if (t < 43.35) {
      only('themes'); scroll('themes', key(t, [[38.4, 0], [39.0, 0], [42.2, 900, sine], [42.9, 900]])); const c = [...doc('themes').querySelectorAll('.grid li a')].find((a) => /finance/.test(a.href)).getBoundingClientRect(), x = (c.left + c.width * 0.55) / 1.5, y = (c.top + 170) / 1.5;
      if (t < 38.6) return; if (t >= 38.6) camNow = [key(t, [[42.7, 1], [43.35, 1.25]]), x, y];
      mouse = [[41.6, 1150, 600], [42.8, x, y], [43.4, x, y]]; clicks = [43.0]; return;
    }
    only('finance'); const q = doc('finance').querySelector('blockquote'), y1 = q.getBoundingClientRect().top + win('finance').scrollY - 210;
    if (t < 48.6) scroll('finance', key(t, [[43.35, 0], [44.4, 0], [46.6, y1]]));
    const a = [...doc('finance').querySelectorAll('.cites [data-ep]')].find((e) => /124/.test(e.textContent)), [x, y] = mid(a);
    camNow = [key(t, [[43.35, 1.06], [44.4, 1, out], [46.7, 1], [47.9, 1.72]]), key(t, [[46.7, 640], [47.9, 908]]), key(t, [[46.7, 318], [47.9, 335]])];
    mouse = [[47.6, 1080, 470], [48.6, x + 6, y + 4], [60, x + 6, y + 4]]; clicks = [48.8]; once(t, 48.8, () => hitClick('finance', x, y));
  },
  E(t) { const s = doc('home').querySelector('.turns h2'), y = s.getBoundingClientRect().top + win('home').scrollY; scroll('home', y + key(t, [[51.6, -110], [53.0, -70, out], [55.0, 112], [56.6, 132, lin], [58.4, 372], [59.4, 384, lin]])); },
  F(t) { scroll('scenes', key(t, [[59.4, 0], [60.2, 60, sine], [63.9, 1950, sine]])); PH.forEach((x, i) => { const k = out(clamp((t - x[0]) / 0.5)); x.el.style.visibility = k > 0 ? 'visible' : 'hidden'; x.el.style.clipPath = `inset(${(1 - k) * 100}% 0 0 0)`; x.el.querySelector('img').style.transform = `scale(${1.01 + clamp((t - x[0]) / 4) * 0.055})`; }); },
  G(t) {
    const i = doc('episodes').querySelector('[name=q]'), [x, y] = mid(i); mouse = [[71.9, 760, 560], [72.8, x - 60, y + 6], [76.2, x - 60, y + 6], [76.9, x + 40, y + 190]]; clicks = [72.95];
    once(t, 72.95, () => i.focus({ preventScroll: true })); once(t, 73.5, () => setValue('独')); once(t, 73.85, () => setValue('独山')); once(t, 75.9, () => { setValue(''); i.blur(); });
    if (t > 76) scroll('episodes', key(t, [[76.1, 0], [78.9, 3300, sine]]));
    camNow = [key(t, [[72.9, 1], [74.2, 1.22], [75.6, 1.22], [76.4, 1]]), 300, key(t, [[72.9, 318], [74.2, 480]])];
  },
  H(t) {
    const d = doc('home'), canvas = d.getElementById('core'), l = d.getElementById('lamp'), [x, y] = mid(l), px = 900 - (t - T0) * 32;
    once(t, T0 - 3, () => { d.documentElement.removeAttribute('data-night'); ev('home', canvas, 'pointerdown', 900, 400); }); ev('home', canvas, 'pointermove', px, 400);
    mouse = [[79.4, 1010, 420], [81.0, x + 4, y + 5], [82.3, x + 4, y + 5], [83, x + 60, y + 90]]; clicks = [81.35]; once(t, 81.35, () => { l.click(); root.classList.add('night'); });
    const f = 1 - clamp((t - 83.1) / 0.5); d.getElementById('hero').style.opacity = f; d.querySelector('header').style.opacity = f; d.querySelector('.years').style.opacity = f; if (t > 83) for (const q of ['#hero', 'header', '.years']) d.querySelector(q).style.transition = 'none';
    $('#end').style.opacity = clamp((t - 83.7) / 0.6);
    camNow = [key(t, [[83.1, 1], [85.4, 1.26]]), key(t, [[83.1, 640], [85.4, 500]]), key(t, [[83.1, 318], [85.4, 345]])]; if (t > 82.6 && t < 84) mouse[3] = [83, x + 60, y + 90];
  },
};
const at = (t) => [key(t, mouse.map(([a, x]) => [a, x])), key(t, mouse.map(([a, , y]) => [a, y]))];

// 进度条就是整根岩芯：左边最早，右边最新
const pc = $('#prog').getContext('2d');
function prog(t) {
  const u = 1920 / strip.max, till = (t / TOTAL) * 1920; pc.clearRect(0, 0, 1920, 12);
  for (const [n, th] of strip.layers) { const x = (n - 1) * u; pc.globalAlpha = x < till ? 1 : 0.16; pc.fillStyle = th.length ? strip.colors[th[0]] : '#9AA5A4'; pc.fillRect(x, 0, u + 0.4, 12); }
  pc.globalAlpha = 1;
}

const seen = new Map();
const anims = (d, vt) => { for (const a of d.getAnimations()) { if (!seen.has(a)) { a.pause(); a.currentTime = 0; seen.set(a, vt); continue; } const n = vt - seen.get(a), e = a.effect.getComputedTiming().endTime; if (n >= e) { try { a.finish(); } catch { a.cancel(); } } else a.currentTime = n; } };
window.__frame = (t) => {
  mouse = []; clicks = []; camNow = [1, 640, 318];
  PLAY[seg](t); cam(...camNow);
  for (const k in F) { win(k).__tick?.(t * 1000 + 1e5); anims(doc(k), t * 1000); } anims(document, t * 1000);
  press(t); prog(t);
  const cur = $('#cur'), ring = $('#ring'), show = mouse.length ? clamp((t - mouse[0][0]) / 0.25) * (seg === 'G' ? 1 - clamp((t - 76.7) / 0.3) : seg === 'H' ? 1 - clamp((t - 82.5) / 0.4) : 1) : 0;
  if (show > 0) { const [x, y] = view(...at(t)), c = clicks.find((k) => t >= k - 0.09 && t < k + 0.5), p = c === undefined ? 1 : t < c ? lerp(1, 0.82, (t - c + 0.09) / 0.09) : lerp(0.82, 1, clamp((t - c) / 0.14)); cur.style.transform = `translate(${x - 4}px, ${y - 3}px) scale(${p})`; const r = c === undefined || t < c ? 1 : (t - c) / 0.5; ring.style.transform = `translate(${x}px, ${y}px) scale(${lerp(0.3, 1.15, out(clamp(r)))})`; ring.style.opacity = (1 - r) * 0.7; } else ring.style.opacity = 0;
  cur.style.opacity = show;
  $('#sub').textContent = cues.find((c) => t >= c.a && t < c.b)?.t ?? '';
};
window.__seg = [T0, T1]; window.__ready = true;
