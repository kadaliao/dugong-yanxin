import { defineConfig } from 'astro/config';
// 上线时用 SITE_URL=https://你的域名 pnpm build，分享图才有绝对地址
export default defineConfig({ site: process.env.SITE_URL || 'http://127.0.0.1:4400', trailingSlash: 'ignore', prefetch: true, devToolbar: { enabled: false } });
