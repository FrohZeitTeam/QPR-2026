/**
 * Self-Service-Upload-Seite (Issue #260).
 *
 * Oeffentlich, ohne Login — Auth-Anker ist der Token in der URL.
 * Bewusst ausserhalb (app)/(auth), damit kein App-Layout/Auth-Provider
 * den Pfad blockiert. Client-Component, da das Hochladen mit fetch erfolgt
 * und Live-Status (Fortschritt/Fehler) gerendert werden muss.
 */

import type { Metadata } from "next";
import { UploadForm } from "./UploadForm";

export const metadata: Metadata = {
  title: "QPR-2026 — Nachweis hochladen",
  description: "Self-Service-Upload-Link fuer Mitarbeitende.",
  robots: { index: false, follow: false },
};

export default async function UploadTokenPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  return (
    <main className="min-h-screen bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-md">
        <UploadForm token={token} />
        <p className="mt-6 text-center text-xs text-gray-400">
          Bereitgestellt durch QPR-2026 · qpr.froehlichdienste.de
        </p>
      </div>
    </main>
  );
}
