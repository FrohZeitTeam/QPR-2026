/**
 * AuthSplitLayout — geteiltes Split-Screen-Layout für alle Auth-Seiten
 * (Login, Onboarding, Passwort vergessen/zurücksetzen, E-Mail bestätigen).
 *
 * Links: freundliche, animierte Landschaft (Sonne, ziehende Wolken, Hügel,
 * wiegende Fortschritts-Pflanze) mit Marke, Claim und Trust-Badges.
 * Rechts: weißes Panel mit „Zurück zur Startseite" + dem jeweiligen Formular.
 *
 * Design 1:1 aus qm/audits/mockups/login-landschaft.html, als produktive,
 * responsive Komponente (Szene < lg ausgeblendet, Formular bleibt zentriert).
 */

import { GrowthPlant } from "@/components/illustrations/GrowthPlant";

function BrandTiles() {
  return (
    <div className="flex items-center gap-3">
      <div className="relative h-[42px] w-[42px] rounded-[11px] border border-white/35 bg-white/15">
        <span className="absolute left-[6px] top-[6px] h-3.5 w-3.5 rounded-[4px] bg-[#2ECC71]" />
        <span className="absolute right-[6px] top-[6px] h-3.5 w-3.5 rounded-[4px] bg-[#F4C20D]" />
        <span className="absolute bottom-[6px] left-[6px] h-3.5 w-3.5 rounded-[4px] bg-[#E67E22]" />
        <span className="absolute bottom-[6px] right-[6px] h-3.5 w-3.5 rounded-[4px] bg-white/55" />
      </div>
      <b className="text-[1.15rem] font-bold tracking-tight text-white">
        QM<i className="not-italic text-[#FCD34D]">-Cockpit</i>
      </b>
    </div>
  );
}

const DEFAULT_TRUST = [
  "DSGVO-konform · Server in Deutschland",
  "MD-konform nach QPR-Richtlinie 2026",
  "Ihr Bearbeitungsstand bleibt gespeichert",
];

interface AuthSplitLayoutProps {
  children: React.ReactNode;
  headline?: string;
  subline?: string;
  trustItems?: string[];
  /** Fortschritt der Szene-Pflanze (Default 72 = kräftig/buschig). */
  plantProgress?: number;
  /** Tailwind-max-width des Formular-Panels (Default max-w-[400px]). */
  maxWidthClass?: string;
}

export function AuthSplitLayout({
  children,
  headline = "Willkommen zurück.",
  subline = "Ihre Vorbereitung auf die MD-Qualitätsprüfung wartet — Schritt für Schritt, in Ihrem Tempo.",
  trustItems = DEFAULT_TRUST,
  plantProgress = 72,
  maxWidthClass = "max-w-[400px]",
}: AuthSplitLayoutProps) {
  return (
    <div className="flex min-h-screen">
      {/* LINKS: animierte Landschaft (ab lg) */}
      <div
        className="relative hidden flex-[1.05] overflow-hidden text-white lg:block"
        style={{ background: "linear-gradient(180deg,#2C7BB6 0%,#3E92C9 38%,#6FB6DA 70%,#BFE3F0 100%)" }}
        aria-hidden="true"
      >
        {/* Sonne */}
        <div
          className="qpr-sun-glow absolute right-16 top-[60px] z-[1] h-[84px] w-[84px] rounded-full"
          style={{ background: "radial-gradient(circle at 50% 50%,#FFF6D6 0%,#FFE08A 55%,#FCD34D 100%)" }}
        />
        {/* Wolken — mit Puff-Kreisen statt nackter Kapseln (R16-Design) */}
        <div className="qpr-drift-1 absolute left-[-140px] top-[120px] z-[2] h-[34px] w-[120px] rounded-full bg-white/90">
          <span className="absolute -top-6 left-5 h-12 w-12 rounded-full bg-inherit" />
          <span className="absolute -top-4 left-14 h-9 w-9 rounded-full bg-inherit" />
        </div>
        <div className="qpr-drift-2 absolute left-[-120px] top-[210px] z-[2] h-[26px] w-[90px] rounded-full bg-white/70">
          <span className="absolute -top-4 left-4 h-9 w-9 rounded-full bg-inherit" />
          <span className="absolute -top-3 left-11 h-7 w-7 rounded-full bg-inherit" />
        </div>

        {/* Copy */}
        <div className="relative z-[6] max-w-[520px] px-14 pt-14">
          <div className="mb-10">
            <BrandTiles />
          </div>
          <h2 className="mb-3.5 text-[2rem] font-extrabold leading-[1.2] tracking-tight" style={{ textShadow: "0 1px 14px rgba(14,58,79,.25)" }}>
            {headline}
          </h2>
          <p className="mb-7 max-w-[40ch] text-[1.02rem] leading-[1.6] text-white/90" style={{ textShadow: "0 1px 10px rgba(14,58,79,.25)" }}>
            {subline}
          </p>
          <div className="flex flex-col gap-2.5">
            {trustItems.map((t) => (
              <div key={t} className="flex items-center gap-2.5 text-[0.92rem] text-white/95">
                <span className="flex h-5 w-5 flex-none items-center justify-center rounded-full bg-white/20 text-xs">✓</span>
                {t}
              </div>
            ))}
          </div>
        </div>

        {/* Hügel */}
        <div className="absolute inset-x-0 bottom-0 z-[3] leading-[0]">
          <svg viewBox="0 0 600 180" preserveAspectRatio="none" className="block h-auto w-full">
            <path d="M0,120 C120,80 220,150 340,110 C440,78 520,130 600,100 L600,180 L0,180Z" fill="#1A7A4F" opacity=".55" />
            <path d="M0,150 C140,110 260,170 380,140 C480,116 540,160 600,140 L600,180 L0,180Z" fill="#16613F" />
          </svg>
        </div>
        {/* Wiegende Pflanze */}
        <div className="absolute bottom-[14px] left-16 z-[5]">
          <GrowthPlant progress={plantProgress} size={104} sway />
        </div>
      </div>

      {/* RECHTS: Panel mit Formular */}
      <div className="relative flex flex-1 items-center justify-center bg-white px-4 py-10">
        <a
          href="/"
          className="absolute left-6 top-6 inline-flex items-center gap-1.5 rounded-full border border-gray-200 bg-white px-3.5 py-2 text-sm font-semibold text-petrol-700 transition-colors hover:border-slate-300 hover:bg-petrol-50"
        >
          ← Zurück zur Startseite
        </a>
        <div className={`w-full ${maxWidthClass}`}>{children}</div>
      </div>
    </div>
  );
}
