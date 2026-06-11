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
  // R16-Marketing-Audit: Geisterseiten stillgelegt — /qm-cockpit bewarb
  // Phantasie-Modi mit erfundenen Prüfcodes (und kollidierte mit dem neuen
  // Produktnamen), /killer-kit braucht Atlas-Dateien, die der Marketing-Build
  // nie hat (rendert dauerhaft „Atlas nicht verfügbar"), /mini-check war
  // unverlinkter Jargon-Altbestand.
  redirects: {
    '/qm-cockpit': '/so-funktionierts',
    '/killer-kit': '/so-funktionierts',
    '/mini-check': '/',
  },
  integrations: [
    sitemap({
      changefreq: 'weekly',
      priority: 0.7,
      lastmod: new Date(),
      customPages: [
        `${SITE}/`,
        `${SITE}/so-funktionierts`,
        `${SITE}/preise`,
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
