import { main, sums } from '../lib/data'; import { THEMES } from '../lib/themes';
export const GET = () => new Response(JSON.stringify(main.map((e) => ({ n: e.n, th: e.th ? THEMES.findIndex((t) => t.slug === e.th![0]) : -1, c: e.c || 0, t: e.t, d: e.d, id: e.id, ...(e.bv && { bv: e.bv }), ...(e.yt && { yt: e.yt }), ...(e.x && { x: 1 }), ...(sums[e.id] && { g: sums[e.id].g }) }))));
