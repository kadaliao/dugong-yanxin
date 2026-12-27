import { episodes } from '../lib/data';
export const GET = () => new Response(JSON.stringify(episodes));
