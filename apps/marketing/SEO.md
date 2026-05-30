# SEO-Konventionen QPR-2026 Marketing (Astro)

Dieses Dokument hält fest, welche Domain kanonisch ist und welche Stellen im
Code konsistent gehalten werden müssen. Wer hier etwas ändert, muss alle
aufgezählten Stellen mitziehen, sonst entstehen widersprüchliche Signale
(Canonical-Konflikt, falsche `og:url`, gemischte Sitemap-Domains).

## Kanonische Domain

`https://qpr.froehlichdienste.de`

Begründung: `qpr-2026.de` ist (noch) nicht live, alle Suchmaschinen-,
Social- und Backend-CORS-Pfade laufen bereits auf der
`qpr.froehlichdienste.de`-Domain. Wenn `qpr-2026.de` später aktiviert wird,
sollte sie per 301 auf die kanonische Domain umgeleitet werden, nicht
umgekehrt.

## Stellen, die zusammen passen müssen

- `apps/marketing/astro.config.mjs` — `site` und alle `sitemap.customPages`
  (Konstante `SITE`).
- `apps/marketing/src/layouts/BaseLayout.astro` — Fallback in `siteUrl` und
  JSON-LD `Organization.url` / `Organization.logo`.
- `apps/backend` — CORS- / Allowed-Origins, falls die Marketing-Domain dort
  erwartet wird.

## Open-Graph-Default-Bild

- Pfad: `/og/og-default.png` (Quelle: `public/og/og-default.svg`, daneben
  `og-default.jpg` als JPEG-Fallback).
- Maße: 1200x630 (Facebook/LinkedIn/Twitter empfohlen).
- Marken-Petrol-Hintergrund (`#0E3A4F` → `#1A5276`), Wortmarke „QPR-2026“,
  Subline „Readiness-Check für die MD-Qualitätsprüfung ab 1. Juli 2026“,
  Ampel-Mark (grün/gelb/rot).
- Wird in `BaseLayout.astro` als Default für `og:image` und
  `twitter:image` referenziert und kann per Page-Prop überschrieben werden.

Neu-Generieren (lokal, Pillow):

```bash
uv tool run --from pillow python apps/marketing/scripts/render_og.py
```

(Existiert nur, wenn ein neues Marketing-Asset gebaut werden soll — Skript
unter `/tmp/og_render.py` im Repo-Stand des Issue #214.)

## Produkt-Screenshots

- Liegen unter `apps/marketing/src/assets/screens/*.png` (NICHT mehr
  in `public/screens/`!).
- Werden über `astro:assets` `<Image />` verarbeitet — Astro erzeugt beim
  Build AVIF/WebP-Varianten plus `srcset`.
- Re-Use über `apps/marketing/src/assets/screens/index.ts` (einmal
  importieren, überall konsistent referenzieren).
- Komponenten:
  - `src/components/Screenshot.astro` — generischer Frame, akzeptiert ein
    `ImageMetadata`.
  - `src/components/ProductGallery.astro` — Default-Items zeigen
    dashboard / luecken / bestand.

## Twitter / Open Graph — Quick-Checklist beim PR-Review

- [ ] `<link rel="canonical">` und `<meta property="og:url">` zeigen auf
      dieselbe Domain.
- [ ] `og:image` ist absolut (`https://…`).
- [ ] JSON-LD `Organization.url` matcht `Astro.site`.
- [ ] `apps/marketing/dist/og/og-default.png` ist nach `npm run build`
      vorhanden (nicht 404).
- [ ] `apps/marketing/dist/sitemap-0.xml` / `sitemap-index.xml` listen
      ausschließlich Einträge auf der kanonischen Domain.
