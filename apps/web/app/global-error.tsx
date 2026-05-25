"use client";

/**
 * Root-Fehler-Boundary — greift, wenn das Root-Layout selbst crasht. Muss eigenes
 * <html>/<body> rendern (ersetzt das Layout). Bewusst minimal & dependency-arm
 * (kein Import aus @/components, damit es auch bei kaputtem Build noch rendert).
 */
export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="de">
      <body style={{ fontFamily: "Inter, system-ui, -apple-system, sans-serif", margin: 0 }}>
        <div
          style={{
            minHeight: "100vh",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: 16,
            background: "linear-gradient(135deg, #eaf0f6 0%, #ffffff 60%)",
          }}
        >
          <div style={{ maxWidth: 420, textAlign: "center" }}>
            <div
              aria-hidden
              style={{
                width: 44, height: 44, borderRadius: 10, background: "#1A5276",
                display: "inline-grid", gridTemplateColumns: "1fr 1fr", gap: 4, padding: 8, boxSizing: "border-box",
              }}
            >
              <span style={{ background: "#2ECC71", borderRadius: "50%" }} />
              <span style={{ background: "#F4C20D", borderRadius: "50%" }} />
              <span style={{ background: "#E67E22", borderRadius: "50%" }} />
              <span style={{ background: "#E74C3C", borderRadius: "50%" }} />
            </div>
            <h1 style={{ marginTop: 16, fontSize: 20, fontWeight: 700, color: "#0e2e48" }}>
              Es ist ein Fehler aufgetreten
            </h1>
            <p style={{ marginTop: 8, fontSize: 14, color: "#4a4a52" }}>
              Bitte laden Sie die Seite neu. Ihre Daten sind sicher gespeichert.
            </p>
            <div style={{ marginTop: 24, display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
              <button
                type="button"
                onClick={() => reset()}
                style={{ background: "#2471A3", color: "#fff", border: "none", borderRadius: 6, padding: "10px 18px", fontSize: 14, fontWeight: 600, cursor: "pointer" }}
              >
                Erneut versuchen
              </button>
              <a
                href="/dashboard"
                style={{ border: "1px solid #c7c7cc", color: "#3a3a40", borderRadius: 6, padding: "10px 18px", fontSize: 14, fontWeight: 600, textDecoration: "none" }}
              >
                Zur Übersicht
              </a>
            </div>
            {error?.digest && (
              <p style={{ marginTop: 24, fontSize: 11, color: "#8e8e93" }}>Fehler-Kennung: {error.digest}</p>
            )}
          </div>
        </div>
      </body>
    </html>
  );
}
