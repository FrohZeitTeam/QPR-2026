/**
 * Dynamische OG-Bild-Route für /siegel/<code> (#226).
 *
 * Liefert ein 1200×630-Banner (PNG via next/og ImageResponse), das in Social-
 * Embeds (Facebook/X/LinkedIn/WhatsApp) angezeigt wird. Hauptaussage:
 * "QM-Prüfsiegel — <OrgName>", plus Stand und Hinweis auf Selbst-Vorbereitung.
 *
 * Bewusst ohne externe Schriften/Assets, damit die Route in der Edge-Runtime
 * ohne zusätzliche Roundtrips antwortet. Backend-Fetch nutzt das öffentliche
 * /api/seal/verify/<code>-Endpoint (kein Login).
 */
import { ImageResponse } from "next/og";

export const runtime = "edge";
// Antworten ändern sich praktisch nie auf einem Code → leicht cachebar.
export const revalidate = 3600;

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface VerifyPayload {
  valid: boolean;
  org_name: string;
  pruefteil: "1a" | "1b" | null;
  stand: string | null;
}

function fmt(iso: string | null): string {
  if (!iso) return "–";
  try {
    return new Date(iso).toLocaleDateString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  } catch {
    return "–";
  }
}

async function loadVerify(code: string): Promise<VerifyPayload> {
  try {
    const res = await fetch(`${BASE_URL}/api/seal/verify/${encodeURIComponent(code)}`, {
      // 1 h Cache reicht — Siegel-Status ändert sich selten.
      next: { revalidate: 3600 },
    });
    if (!res.ok) return { valid: false, org_name: "", pruefteil: null, stand: null };
    return (await res.json()) as VerifyPayload;
  } catch {
    return { valid: false, org_name: "", pruefteil: null, stand: null };
  }
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ code: string }> }
) {
  const { code } = await params;
  const data = await loadVerify(code);

  // Markenfarben aus dem Design-Refresh.
  const petrol = "#1A5276";
  const green = "#2ECC71";
  const yellow = "#F4C20D";
  const orange = "#E67E22";
  const red = "#E74C3C";

  return new ImageResponse(
    (
      <div
        style={{
          width: "1200px",
          height: "630px",
          display: "flex",
          flexDirection: "column",
          background: `linear-gradient(135deg, ${petrol} 0%, #0f3a52 100%)`,
          color: "#ffffff",
          fontFamily:
            "system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif",
          padding: "72px",
          justifyContent: "space-between",
        }}
      >
        {/* Kopf: Marke + Status-Badge */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "20px" }}>
            {/* Inline-BrandMark (Ampel-Quadrate) */}
            <svg width="80" height="80" viewBox="0 0 40 40">
              <rect width="40" height="40" rx="9" fill="#ffffff" />
              <rect x="7" y="7" width="11" height="11" rx="3" fill={green} />
              <rect x="22" y="7" width="11" height="11" rx="3" fill={yellow} />
              <rect x="7" y="22" width="11" height="11" rx="3" fill={orange} />
              <rect x="22" y="22" width="11" height="11" rx="3" fill={red} />
            </svg>
            <div style={{ display: "flex", flexDirection: "column" }}>
              <span style={{ fontSize: 24, fontWeight: 600, opacity: 0.85 }}>QPR-2026</span>
              <span style={{ fontSize: 18, opacity: 0.7 }}>Fröhlich Dienste</span>
            </div>
          </div>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "12px",
              background: data.valid ? green : "#94a3b8",
              color: "#ffffff",
              padding: "12px 24px",
              borderRadius: "999px",
              fontSize: 24,
              fontWeight: 600,
            }}
          >
            {data.valid ? "✓ Gültiges Siegel" : "Kein gültiges Siegel"}
          </div>
        </div>

        {/* Hauptaussage */}
        <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
          <span style={{ fontSize: 32, opacity: 0.85 }}>QM-Prüfsiegel</span>
          <span
            style={{
              fontSize: 76,
              fontWeight: 700,
              lineHeight: 1.05,
              maxWidth: "1050px",
            }}
          >
            {data.valid && data.org_name ? data.org_name : "Verifikation"}
          </span>
          {data.valid ? (
            <span style={{ fontSize: 30, opacity: 0.9, marginTop: 12 }}>
              vorbereitet nach QPR-2026
              {data.pruefteil ? ` (Teil ${data.pruefteil})` : ""} · Stand {fmt(data.stand)}
            </span>
          ) : (
            <span style={{ fontSize: 28, opacity: 0.85, marginTop: 12 }}>
              Zu diesem Code liegt kein aktuell gültiges Siegel vor.
            </span>
          )}
        </div>

        {/* Fuß-Hinweis */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontSize: 20,
            opacity: 0.75,
          }}
        >
          <span>Selbst-Vorbereitung · keine amtliche MD-Bewertung</span>
          <span>qpr.froehlichdienste.de</span>
        </div>
      </div>
    ),
    {
      width: 1200,
      height: 630,
    }
  );
}
