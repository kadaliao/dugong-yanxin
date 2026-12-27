import { main } from '../lib/data'; import { THEMES, GAPS } from '../lib/themes';
const idx = (s: string) => THEMES.findIndex((t) => t.slug === s);
export const GET = () => new Response(JSON.stringify({ max: main.at(-1)!.n, colors: THEMES.map((t) => t.color), layers: main.map((e) => [e.n, (e.th || []).map(idx)]), gaps: GAPS.map((g) => [g.from, g.to]) }));
