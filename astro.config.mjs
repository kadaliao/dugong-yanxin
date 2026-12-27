import { defineConfig } from 'astro/config';
// SITE_URL：上线域名，分享图要用绝对地址；BASE_PATH：部署在子路径时填，例如 /dugong-yanxin
export default defineConfig({ site: process.env.SITE_URL || 'http://127.0.0.1:4400', base: process.env.BASE_PATH || '/', trailingSlash: 'ignore', prefetch: true, devToolbar: { enabled: false } });
