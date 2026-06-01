import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Script from "next/script";
import "./globals.css";
import { AuthProvider } from "@/lib/auth-context";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

export const metadata: Metadata = {
  title: "QPR-2026 — Qualitätsprüfungs-Vorbereitung",
  description:
    "Vorbereitung ambulanter Pflege- und Betreuungsdienste auf die MD-Qualitätsprüfung ab 1.7.2026",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="de" className={inter.variable}>
      <head>
        {/*
          Plausible Analytics (DSGVO-konform, cookielos, kein Banner-Trigger).
          Self-Host-Alternative: data-domain bleibt, src auf
          "https://stats.froehlichdienste.de/js/script.js" zeigen
          (siehe https://plausible.io/docs/self-hosting). track() in
          lib/track.ts ist defensiv: fehlt das Script (Adblocker, Dev), wird
          das Custom-Event still verworfen.
        */}
        <Script
          id="plausible-queue"
          strategy="beforeInteractive"
        >{`window.plausible = window.plausible || function () { (window.plausible.q = window.plausible.q || []).push(arguments); };`}</Script>
        <Script
          defer
          data-domain="qpr.froehlichdienste.de"
          src="https://plausible.io/js/script.js"
          strategy="afterInteractive"
        />
      </head>
      <body>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
