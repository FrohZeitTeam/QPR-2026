/**
 * Öffentliche Siegel-Verifikation (#18, #226) — ohne Login erreichbar.
 *
 * Server Component: Daten werden serverseitig per Backend-Fetch geladen, sodass
 * Title/Beschreibung/OG-Tags pro Code dynamisch ausgespielt werden. Damit ist
 * dies die einzige öffentlich SEO-relevante Next-Seite mit echten Meta-Daten
 * und einem dynamischen Social-Embed-Bild (siehe /api/og/seal/[code]).
 *
 * Bewusst konservativ: bestätigt nur Selbst-Vorbereitung mit QM-Cockpit + Stand,
 * keine amtliche MD-Bewertung, keine Patienten-/Detaildaten.
 *
 * Liegt außerhalb der (app)/(auth)-Gruppen, damit das App-Layout/Auth-Provider
 * nicht greift — die Seite ist absichtlich anonym.
 */

import type { Metadata } from "next";
import type { SealVerify } from "@/lib/types";
import { BrandMark } from "@/components/ui";
import { GrowthPlant } from "@/components/illustrations/GrowthPlant";
import { SealVerifyBadge } from "@/components/seal/SealVerifyBadge";

// Backend-Basis: in Server Components wird kein NEXT_PUBLIC_*-Prefix gebraucht;
// wir akzeptieren beides, damit Dev/Prod-Konfig gemeinsam funktioniert.
const BACKEND_URL =
  process.env.QPR_BACKEND_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

// Öffentliche Origin für absolute OG-Bild-URLs (Twitter/LinkedIn brauchen absolut).
const PUBLIC_URL =
  process.env.QPR_PUBLIC_URL ?? "https://qpr.froehlichdienste.de";

// Cache: Siegel-Status ändert sich selten — 5 min reichen, Stale-while-revalidate
// erledigt der Next-Cache. Falls Codes ungültig werden, ist eine kurze Verzögerung
// akzeptabel (kein sicherheitskritischer Pfad).
const SEAL_CACHE_SECONDS = 300;

function fmt(iso: string | null): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

async function loadVerify(code: string): Promise<SealVerify> {
  try {
    const res = await fetch(
      `${BACKEND_URL}/api/seal/verify/${encodeURIComponent(code)}`,
      { next: { revalidate: SEAL_CACHE_SECONDS } }
    );
    if (!res.ok) {
      return { valid: false, org_name: "", pruefteil: null, stand: null };
    }
    return (await res.json()) as SealVerify;
  } catch {
    // Backend down → wir liefern dieselbe „Kein Siegel"-Seite statt 500 zu werfen.
    return { valid: false, org_name: "", pruefteil: null, stand: null };
  }
}

// ─── Metadata (SEO + Social-Embed) ───────────────────────────────────────────
//
// generateMetadata läuft serverseitig pro Request; wir nutzen denselben Fetch
// wie die Page-Funktion, und Next dedupliziert ihn dank des fetch-Cache, sodass
// kein Doppel-Roundtrip ans Backend entsteht.
export async function generateMetadata({
  params,
}: {
  params: Promise<{ code: string }>;
}): Promise<Metadata> {
  const { code } = await params;
  const data = await loadVerify(code);

  const title = data.valid
    ? `QM-Prüfsiegel — ${data.org_name}`
    : "QM-Prüfsiegel — Verifikation";

  const description = data.valid
    ? `${data.org_name} hat sich mit QM-Cockpit auf die MD-Qualitätsprüfung 2026${
        data.pruefteil ? ` (Teil ${data.pruefteil})` : ""
      } vorbereitet. Stand: ${fmt(data.stand)}. Selbst-Vorbereitung, keine amtliche MD-Bewertung.`
    : "Zu diesem Code liegt kein aktuell gültiges QM-Prüfsiegel vor.";

  // OG-Bild via dynamische Route — absolute URL, sonst lehnen einige Crawler ab.
  const ogImage = `${PUBLIC_URL}/api/og/seal/${encodeURIComponent(code)}`;
  const canonical = `${PUBLIC_URL}/siegel/${encodeURIComponent(code)}`;

  // Indexierung: ohne explizites Opt-in pro Org bleibt die Seite zwar erreichbar,
  // wird aber nicht aggressiv beworben (noindex/nofollow für ungültige Codes,
  // index/follow für gültige — Stub bis zur Org-Konfig).
  const robots: Metadata["robots"] = data.valid
    ? { index: true, follow: true }
    : { index: false, follow: false };

  return {
    title,
    description,
    alternates: { canonical },
    robots,
    openGraph: {
      title,
      description,
      url: canonical,
      siteName: "QM-Cockpit",
      type: "website",
      locale: "de_DE",
      images: [
        {
          url: ogImage,
          width: 1200,
          height: 630,
          alt: title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [ogImage],
    },
  };
}

// ─── Page ────────────────────────────────────────────────────────────────────

export default async function SiegelVerifyPage({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const { code } = await params;
  const data = await loadVerify(code);

  return (
    <div className="min-h-screen bg-gradient-to-br from-petrol-50 via-white to-petrol-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-xl border border-gray-100 p-8 text-center">
        <div className="flex justify-center mb-4">
          <BrandMark size={56} title="QM-Cockpit" />
        </div>

        {data.valid ? (
          <>
            <div className="mx-auto mb-1 flex justify-center" aria-hidden>
              <GrowthPlant progress={100} size={96} />
            </div>
            {/* Client-Insel: kurze Verifikations-Animation; ohne JS sieht man den
                Server-Fallback weiter unten (durch <noscript> ergänzt). */}
            <SealVerifyBadge valid={true} />
            <noscript>
              <div className="mx-auto mb-3 inline-flex items-center gap-1.5 rounded-full bg-ampel-gruen px-3 py-1 text-sm font-semibold text-white">
                ✓ Geprüft
              </div>
            </noscript>
            <h1 className="text-xl font-bold text-gray-900">Gültiges QM-Prüfsiegel</h1>
            <p className="text-base font-semibold text-petrol-800 mt-2">{data.org_name}</p>
            <p className="text-sm text-gray-700 mt-1">
              hat sich mit QM-Cockpit auf die MD-Qualitätsprüfung 2026
              {data.pruefteil ? ` (Teil ${data.pruefteil})` : ""} vorbereitet.
            </p>
            <p className="text-xs text-gray-500 mt-2">Stand: {fmt(data.stand)}</p>
          </>
        ) : (
          <>
            <div
              className="mx-auto mb-3 w-12 h-12 rounded-full bg-gray-200 text-gray-500 flex items-center justify-center text-2xl"
              aria-hidden
            >
              ?
            </div>
            <h1 className="text-xl font-bold text-gray-900">Kein gültiges Siegel</h1>
            <p className="text-sm text-gray-600 mt-2">
              Zu diesem Code liegt kein aktuell gültiges QM-Prüfsiegel vor.
            </p>
          </>
        )}

        <p className="text-[11px] text-gray-400 leading-relaxed mt-6 border-t border-gray-100 pt-4">
          Dieses Siegel bestätigt die <strong>Selbst-Vorbereitung</strong> mit QM-Cockpit zum
          angegebenen Stand. Es ist <strong>keine amtliche Bewertung</strong> des Medizinischen
          Dienstes und trifft keine Aussage über das Ergebnis einer tatsächlichen Prüfung.
        </p>

        <a
          href="https://qpr.froehlichdienste.de/?ref=siegel-verify"
          className="mt-4 inline-block text-xs font-medium text-petrol-700 hover:text-petrol-800 underline underline-offset-2"
        >
          Auch Ihren Dienst auf die MD-Prüfung 2026 vorbereiten →
        </a>
        <p className="text-[11px] text-gray-400 mt-3">QM-Cockpit · von Fröhlich Dienste</p>

        {/* Maschinenlesbares JSON-LD für Suchmaschinen (Organization + WebPage). */}
        {data.valid && (
          <script
            type="application/ld+json"
            // eslint-disable-next-line react/no-danger -- statisches, serverseitig kontrolliertes JSON
            dangerouslySetInnerHTML={{
              __html: JSON.stringify({
                "@context": "https://schema.org",
                "@type": "WebPage",
                name: `QM-Prüfsiegel — ${data.org_name}`,
                description: `${data.org_name} ist mit QM-Cockpit auf die MD-Qualitätsprüfung 2026 vorbereitet.`,
                about: {
                  "@type": "Organization",
                  name: data.org_name,
                },
                isPartOf: {
                  "@type": "WebSite",
                  name: "QM-Cockpit",
                  url: PUBLIC_URL,
                },
              }),
            }}
          />
        )}
      </div>
    </div>
  );
}
