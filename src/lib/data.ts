import raw from '../data/episodes.json';
import photoRaw from '../data/photos.json';
import { THEMES } from './themes';
import { url } from './url';
export interface Ep { id: string; s: string; n?: number; t: string; l?: string; d?: string; e?: 1; bv?: string; yt?: string; c?: number; th?: string[]; x?: 1; v?: number; m?: number }
export interface Theme {
  slug: string; name: string; oneLine: string; summary: string;
  arguments: { claim: string; reasoning: string; cites: string[]; quote: { text: string; id: string } | null }[];
  evolution: { date: string; id: string; text: string }[];
  disputes: { objection: string; response: string; cites: string[] }[];
  events: { name: string; date: string; place: string; facts: string; take: string; cites: string[]; photo?: Photo }[];
  essential: string[]; essentialWhy: string[];
}
export interface Photo { src: string; w: number; h: number; alt: string; author: string; license: string; licenseUrl?: string; page: string }
export const episodes = raw as Ep[];
export const byId = new Map(episodes.map((e) => [e.id, e]));
export const main = episodes.filter((e) => e.n).sort((a, b) => a.n! - b.n!);
const files = import.meta.glob<Theme>('../data/themes/*.json', { eager: true, import: 'default' });
export const photos = photoRaw as Record<string, Photo>;
const photo = (k: string) => photos[k] && { ...photos[k], src: url(photos[k].src) };
export const themes = THEMES.map((t) => ({ ...t, data: Object.values(files).find((f) => f.slug === t.slug)! })).filter((t) => t.data)
  .map((t) => ({ ...t, data: { ...t.data, events: t.data.events.map((e) => ({ ...e, photo: photo(`${t.slug}/${e.name}`) })) } }));
export const epLabel = (e?: Ep) => (e ? (e.n ? `第 ${e.n} 期` : e.l || e.s) : '');
export const transcriptUrl = (id: string) => `https://archive.bedtime.news/zh/${id}`;
export const cnDate = (d?: string) => { if (!d) return '日期不详'; const [y, m, day] = d.split('-'); return `${y} 年 ${+m} 月${day ? ` ${+day} 日` : ''}`; };
