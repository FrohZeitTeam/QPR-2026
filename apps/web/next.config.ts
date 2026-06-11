import type { NextConfig } from "next";

// ─── Security-Header (Frontend, Issue fe-sec) ────────────────────────────────
//
// CSP: bewusst strict gehalten. Notwendige Drittanbieter sind nur:
//   • Stripe.js  – iframe + script + connect für Payment Element/Checkout
//   • Google Identity Services – script + frame + connect für „Sign in with Google“
//   • das eigene API-Backend (qpr.froehlichdienste.de) für connect-src
// 'unsafe-inline' für style-src ist Tailwind v4-bedingt (CSS-in-JS-Layer/Critical-CSS).
// Nonce-basierte script-src-CSP würde Next.js' eigenes Bootstrap-Script-Inlining
// brechen, daher 'self' + 'unsafe-inline' für script-src nur als pragmatischer
// Kompromiss bei aktuell nicht-noncified Inline-Scripts. (Optional via Middleware
// nachrüsten – separates Item.)
//
// frame-ancestors 'none' verhindert Clickjacking; X-Frame-Options: DENY ist der
// ältere Browser-Fallback.

const isProd = process.env.NODE_ENV === "production";

const csp = [
  "default-src 'self'",
  // Next.js (App Router) liefert Hydration-Bootstrap und einige Layout-Skripte
  // inline aus; daher 'unsafe-inline' für script-src. Bei dev kommt zusätzlich
  // 'unsafe-eval' für React Fast Refresh dazu.
  `script-src 'self' 'unsafe-inline' ${isProd ? "" : "'unsafe-eval'"} https://js.stripe.com https://accounts.google.com/gsi/client https://plausible.io`.trim(),
  // Tailwind v4 nutzt Inline-Style-Tags für die generierten Layer.
  "style-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/style",
  "img-src 'self' data: blob: https://*.stripe.com https://*.googleusercontent.com",
  "font-src 'self' data:",
  // API-Backend (prod-Domain), Stripe, Google Identity. Dev → zusätzlich localhost.
  `connect-src 'self' https://qpr.froehlichdienste.de https://api.stripe.com https://*.stripe.com https://accounts.google.com https://plausible.io${isProd ? "" : " http://localhost:8000 ws://localhost:* http://localhost:*"}`,
  // blob: für die Live-PDF-Vorschau (Mappe/Dokumente rendern Blob-URLs ins
  // iframe) — ohne blob: blockt die CSP die Vorschau still (R16-Design-P0).
  "frame-src 'self' blob: https://js.stripe.com https://hooks.stripe.com https://accounts.google.com",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
  "worker-src 'self' blob:",
  ...(isProd ? ["upgrade-insecure-requests"] : []),
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  // HSTS: 2 Jahre, mit Subdomains und Preload. Greift nur über HTTPS.
  {
    key: "Strict-Transport-Security",
    value: "max-age=63072000; includeSubDomains; preload",
  },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=(), payment=(self \"https://js.stripe.com\")",
  },
  // Backup für ältere Browser; modern wird das von CSP frame-ancestors abgedeckt.
  { key: "X-Frame-Options", value: "DENY" },
  // Cross-Origin-Isolation: vorsichtig, sodass Stripe-iFrames + Google-IFrames
  // weiter funktionieren. unsafe-none ist hier die kompatible Wahl.
  { key: "Cross-Origin-Opener-Policy", value: "same-origin-allow-popups" },
  { key: "X-DNS-Prefetch-Control", value: "off" },
];

const nextConfig: NextConfig = {
  // No hard API calls at build time — all data fetching is client-side.
  // standalone: schlankes, selbstständiges Bundle für das Produktions-Docker-Image.
  output: "standalone",

  async headers() {
    return [
      {
        // Alle Routen — auch _next/static (für klare Vorgaben Browser-seitig).
        source: "/:path*",
        headers: securityHeaders,
      },
    ];
  },
};

export default nextConfig;
