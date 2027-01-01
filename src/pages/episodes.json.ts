import { episodes, sums } from '../lib/data';
export const GET = () => new Response(JSON.stringify(episodes.map((e) => (sums[e.id] ? { ...e, g: sums[e.id].g } : e))));
