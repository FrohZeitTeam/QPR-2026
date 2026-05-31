// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import tailwindcss from '@tailwindcss/vite';

// Kanonische Domain für QPR-2026 — siehe apps/marketing/SEO.md
// Wichtig: site, sitemap.customPages, BaseLayout.canonical und JSON-LD müssen
// alle auf dieselbe Domain zeigen, sonst entstehen widersprüchliche Signale
// für Google (Canonical-Konflikt, fehlerhafte OG-URLs, gemischte Sitemap-URLs).
const SITE = 'https://qpr.froehlichdienste.de';

export default defineConfig({
  site: SITE,
  trailingSlash: 'never',
  build: {
    format: 'file',
    inlineStylesheets: 'auto',
  },
  integrations: [
    sitemap({
      changefreq: 'weekly',
      priority: 0.7,
      lastmod: new Date(),
      customPages: [
        `${SITE}/`,
        `${SITE}/so-funktionierts`,
        `${SITE}/qm-cockpit`,
        `${SITE}/preise`,
        `${SITE}/killer-kit`,
        `${SITE}/warteliste`,
        `${SITE}/faq`,
        `${SITE}/fuer/einzeldienst`,
        `${SITE}/fuer/traeger`,
        `${SITE}/fuer/berater`,
      ],
    }),
  ],
  vite: {
    plugins: [tailwindcss()],
  },
  compressHTML: true,
});
