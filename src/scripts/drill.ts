import { Core, type Layer } from './core';
import { epPath, url } from '../lib/url';
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const sec = $('drill'), boot = JSON.parse(sec.dataset.boot!), hero = $('hero'), read = $('read'), tip = $('tip'), canvas = $<HTMLCanvasElement>('core');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, small = () => innerWidth <= 900;
type Row = Layer & { bv?: string; yt?: string; x?: 1; g?: string };
const cn = (d: string) => { const [y, m, k] = d.split('-'); return `${y} 年 ${+m} 月 ${+k} 日`; };

(async () => {
  const rows = (await (await fetch(url('/core.json'))).json()) as Row[];
  let core: Core; try { core = new Core(canvas, rows, boot.gaps, boot.colors); } catch { sec.style.height = 'auto'; return; }
  const span = () => sec.offsetHeight - innerHeight, HEAD = 0.05;
  const depth = () => { const p = Math.min(1, Math.max(0, scrollY / span())); return Math.max(0, (p - HEAD) / (1 - HEAD)) * core.length; };
  const toN = (n: number) => scrollTo({ top: (HEAD + (core.yOf(n) / core.length) * (1 - HEAD)) * span(), behavior: 'auto' });
  const notes = [...document.querySelectorAll<HTMLElement>('#notes li')].map((el) => ({ el, y: core.yOf(+el.dataset.n!) }));
  const years = [...document.querySelectorAll<HTMLElement>('.years button')].map((el) => ({ el, y: core.yOf(+el.dataset.n!) }));
  years.forEach((b) => b.el.addEventListener('click', () => toN(+b.el.dataset.n!)));
  const size = () => core.setShift(small() ? 0 : innerWidth * 0.1); size(); addEventListener('resize', size);
  const lamp = () => core.night('night' in document.documentElement.dataset); lamp(); addEventListener('lamp', lamp);

  let shown: unknown;
  const show = (y: number) => {
    const s = core.slotAt(y); if (s === shown) return; shown = s; const go = $<HTMLAnchorElement>('r-go'), dot = $('r-dot');
    if (s.gap) {
      const k = s.gap.to - s.gap.from + 1; $('r-no').textContent = `缺 ${k} 期`; $('r-meta').textContent = s.gap.when; $('r-ti').textContent = `${s.gap.why}。`; $('r-gist').textContent = ''; dot.style.background = 'transparent'; go.style.visibility = 'hidden'; core.highlight(); return;
    }
    const l = s.layer as Row; $('r-no').textContent = `第 ${l.n} 期`; $('r-meta').textContent = `${cn(l.d)}${l.th >= 0 ? `　${boot.names[l.th]}` : ''}`; $('r-ti').textContent = l.t; dot.style.background = l.th >= 0 ? boot.colors[l.th] : 'var(--line)';
    go.style.visibility = ''; $('r-gist').textContent = l.g || ''; go.textContent = l.g ? '读这期总结' : '打开这一期'; go.href = l.g ? url(epPath(l.id)) : `https://archive.bedtime.news/zh/${l.id}`;
    if (l.g) delete go.dataset.ep; else go.dataset.ep = JSON.stringify([l.id, `第 ${l.n} 期`, l.t, cn(l.d), l.bv || '', l.yt || '', l.x ? '1' : '', '']); core.highlight(s);
  };
  let first = true;
  const tick = () => {
    if (scrollY < sec.offsetHeight) {
      const y = depth(), begun = scrollY > innerHeight * 0.22; hero.classList.toggle('gone', begun); read.hidden = !begun; if (begun) show(y); else { core.highlight(); shown = undefined; }
      core.goto(y); const at = core.frame(calm || first); first = false;
      if (at !== null) {
        const H = innerHeight, phone = small(); let best: (typeof notes)[0] | undefined; for (const n of notes) if (!best || Math.abs(n.y - at) < Math.abs(best.y - at)) best = n;
        for (const n of notes) {
          const p = core.project(n.y, 1), near = Math.abs(p.y - H * 0.5) / H, on = begun && (phone ? n === best && Math.abs(n.y - at) < 1.5 : near < 0.44); n.el.classList.toggle('near', on);
          n.el.style.opacity = on ? String(phone ? 1 : Math.min(1, (0.44 - near) * 9)) : '0';
          n.el.style.transform = phone ? `translateY(${(document.querySelector('.bar') as HTMLElement).offsetHeight + 12}px)` : `translate(${Math.min(p.x + 56, innerWidth - 370)}px, ${p.y}px)`; n.el.style.setProperty('--lead', `${Math.max(0, Math.min(56, innerWidth - 370 - p.x))}px`);
        }
        let cur = years[0]; for (const b of years) if (b.y <= at + 0.4) cur = b; for (const b of years) b.el.toggleAttribute('aria-current', b === cur);
      }
    }
    requestAnimationFrame(tick);
  };
  tick();

  let down: { x: number; moved: number } | undefined;
  canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, moved: 0 }; });
  addEventListener('pointerup', () => { setTimeout(() => (down = undefined)); });
  canvas.addEventListener('pointermove', (e) => {
    if (down) { const d = e.clientX - down.x; down.x = e.clientX; down.moved += Math.abs(d); core.turn(-d * 0.008); return; }
    const r = canvas.getBoundingClientRect(), s = e.pointerType === 'mouse' ? core.hit(e.clientX - r.left, e.clientY - r.top) : undefined; tip.hidden = !s; canvas.style.cursor = s?.layer ? 'pointer' : 'grab'; if (!s) return;
    tip.textContent = s.gap ? `缺第 ${s.gap.from} 到 ${s.gap.to} 期：${s.gap.why}` : `第 ${s.n} 期　${s.layer!.t}`; tip.style.transform = `translate(${Math.min(e.clientX - r.left + 18, innerWidth - 340)}px, ${e.clientY - r.top + 14}px)`;
  });
  canvas.addEventListener('pointerleave', () => (tip.hidden = true));
  canvas.addEventListener('click', (e) => { if (down && down.moved > 6) return; const r = canvas.getBoundingClientRect(), s = core.hit(e.clientX - r.left, e.clientY - r.top); if (!s?.layer) return; if (s === shown) $('r-go').click(); else toN(s.n); });
  addEventListener('scroll', () => (tip.hidden = true), { passive: true });
})();

// 主题列表：大图跟着当前条目换
const imgs = document.querySelectorAll('.view img'), links = [...document.querySelectorAll<HTMLElement>('.themes li a')];
const on = (i: number) => { imgs.forEach((m, k) => m.classList.toggle('on', k === i)); links.forEach((l, k) => l.classList.toggle('on', k === i)); };
links.forEach((l, i) => { l.addEventListener('pointerenter', () => on(i)); l.addEventListener('focus', () => on(i)); });
new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) on(links.indexOf(e.target as HTMLElement)); }), { rootMargin: '-45% 0px -50% 0px' }).observe(links[0]);
const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) on(links.indexOf(e.target as HTMLElement)); }), { rootMargin: '-45% 0px -50% 0px' }); links.slice(1).forEach((l) => io.observe(l));
