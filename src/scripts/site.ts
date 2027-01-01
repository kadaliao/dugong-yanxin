import { epPath, url } from '../lib/url';
const root = document.documentElement;
document.getElementById('lamp')!.addEventListener('click', () => {
  const off = !('night' in root.dataset);
  if (off) root.dataset.night = ''; else delete root.dataset.night;
  try { localStorage.setItem('lamp', off ? 'off' : 'on'); } catch {}
  dispatchEvent(new CustomEvent('lamp'));
});

// 点期号，弹出这一期的信息和观看链接
const pop = document.getElementById('ep-pop')!;
const el = (tag: string, text: string, cls = '') => { const n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; };
document.addEventListener('click', (ev) => {
  const a = (ev.target as HTMLElement).closest<HTMLElement>('[data-ep]'); if (!a || ev.metaKey || ev.ctrlKey) return;
  ev.preventDefault();
  const [id, label, title, date, bv, yt, gone, gist] = JSON.parse(a.dataset.ep!) as string[];
  const links = el('div', '', 'links');
  const add = (href: string, t: string, out = true) => { const l = el('a', t) as HTMLAnchorElement; l.href = href; if (out) { l.target = '_blank'; l.rel = 'noopener'; } links.append(l); };
  if (gist) add(url(epPath(id)), '读这期总结', false);
  if (bv) add(`https://www.bilibili.com/video/${bv}`, '在 B 站看');
  if (yt) add(`https://www.youtube.com/watch?v=${yt}`, '在 YouTube 看');
  add(`https://archive.bedtime.news/zh/${id}`, '读文稿存档');
  pop.replaceChildren(el('span', `${label}　${date}`, 'meta'), el('b', title), ...(gist ? [el('p', gist)] : []), ...(gone ? [el('span', '这一期已在 B 站下架，B 站链接可能打不开。', 'meta')] : []), links);
  const r = a.getBoundingClientRect(); pop.showPopover();
  const w = pop.offsetWidth, h = pop.offsetHeight;
  pop.style.left = `${Math.max(16, Math.min(r.left, innerWidth - w - 16))}px`;
  pop.style.top = `${r.bottom + h + 12 > innerHeight ? Math.max(16, r.top - h - 8) : r.bottom + 8}px`;
});
addEventListener('scroll', () => { if (pop.matches(':popover-open')) pop.hidePopover(); }, { passive: true });

// 岩芯条：横向展示整根岩芯，左边最早、右边最新
type StripData = { max: number; colors: string[]; layers: [number, number[]][]; gaps: [number, number][] };
let cache: Promise<StripData> | undefined;
const load = () => (cache ??= fetch(url('/strip.json')).then((r) => r.json()));
export async function drawStrips(scope: ParentNode = document) {
  const list = [...scope.querySelectorAll<HTMLCanvasElement>('canvas.strip')]; if (!list.length) return;
  const d = await load(), css = getComputedStyle(root), idle = css.getPropertyValue('--line').trim();
  for (const c of list) {
    const w = c.clientWidth, h = c.clientHeight, dpr = Math.min(devicePixelRatio, 2); if (!w) continue;
    c.width = w * dpr; c.height = h * dpr; const x = c.getContext('2d')!; x.scale(dpr, dpr);
    const only = c.dataset.theme === undefined ? -1 : +c.dataset.theme, u = w / d.max;
    for (const [n, th] of d.layers) {
      const hit = c.dataset.at ? false : only < 0 ? th.length > 0 : th.includes(only);
      x.fillStyle = hit ? d.colors[only < 0 ? th[0] : only] : idle; x.globalAlpha = hit ? 1 : 0.5;
      const k = hit ? 0 : h * 0.24; x.fillRect((n - 1) * u, k, Math.max(u, hit ? 1.6 : 1), h - k * 2);
    }
    x.globalAlpha = 1; if (c.dataset.at) { x.fillStyle = css.getPropertyValue('--ink').trim(); x.fillRect((+c.dataset.at - 0.5) * u - 1.5, 0, 3, h); }
    for (const [a, b] of d.gaps) x.clearRect((a - 1) * u, 0, (b - a + 1) * u, h);   // 停更留白
  }
}
drawStrips(); addEventListener('lamp', () => drawStrips()); let t = 0; addEventListener('resize', () => { clearTimeout(t); t = window.setTimeout(drawStrips, 150); });
