/**
 * Öffentlicher Landeseiten-Stub für MD-Mappen-Downloads (Issue #231).
 *
 * Der Empfänger (MD-Prüfer) klickt in der E-Mail auf
 * `…/mappe-share/{token}`. Diese Seite liegt bewusst außerhalb (app)/(auth),
 * d. h. kein App-Layout, kein Auth-Provider — der MD soll ohne Login
 * downloaden können.
 *
 * Verhalten: eine sehr schlanke Server Component, die den Token in die
 * Backend-Download-URL einbettet. Der eigentliche Download passiert beim
 * Klick auf den Button (Browser folgt dem Streaming-Response, Backend
 * validiert Token + erhöht Counter). Bewusst KEIN Auto-Redirect: ein
 * direkter 302 würde Mail-Scanner (Outlook Safe Links etc.) den Counter
 * hochzählen lassen — der Nutzer muss explizit klicken.
 */

import type { Metadata } from "next";

const BACKEND_URL =
  process.env.QPR_BACKEND_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

export const metadata: Metadata = {
  title: "QM-Cockpit — Prüfungsmappe",
  description: "Signierter Download-Link zur Prüfungsmappe.",
  robots: { index: false, follow: false },
};

export default async function MappeSharePage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  const downloadUrl = `${BACKEND_URL}/api/mappe/share/${encodeURIComponent(token)}/download`;

  return (
    <main className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-6">
      <div className="bg-white rounded-2xl shadow-lg max-w-md w-full p-8 space-y-5">
        <div className="text-center">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-full bg-petrol-50 mb-3">
            <svg
              className="w-7 h-7 text-petrol-700"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.5}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M19 9V6a2 2 0 00-2-2H7a2 2 0 00-2 2v3m14 0H5m14 0v9a2 2 0 01-2 2H7a2 2 0 01-2-2V9"
              />
            </svg>
          </div>
          <h1 className="text-xl font-semibold text-petrol-800">
            Prüfungsmappe QPR 2026
          </h1>
          <p className="text-sm text-gray-600 mt-1">
            Sie wurden zur Einsicht der Prüfungsmappe eingeladen.
          </p>
        </div>

        <div className="border-t border-gray-200 pt-5 space-y-3">
          <p className="text-sm text-gray-700">
            Der Link ist 7 Tage gültig und kann mehrfach genutzt werden.
            Jeder Aufruf wird im Audit-Protokoll der Einrichtung vermerkt.
          </p>
          <a
            href={downloadUrl}
            className="block w-full text-center bg-petrol-700 hover:bg-petrol-800 text-white font-semibold py-3 px-5 rounded-lg transition-colors"
            download="pruefungsmappe.zip"
          >
            Mappe als ZIP herunterladen
          </a>
          <p className="text-xs text-gray-400 text-center">
            Falls der Download nicht startet, ist der Link evtl. abgelaufen
            oder widerrufen. Bitte wenden Sie sich an die Einrichtung.
          </p>
        </div>

        <div className="border-t border-gray-100 pt-4 text-center">
          <p className="text-xs text-gray-400">
            Bereitgestellt durch QM-Cockpit · qpr.froehlichdienste.de
          </p>
        </div>
      </div>
    </main>
  );
}
