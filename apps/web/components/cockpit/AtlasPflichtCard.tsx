"use client";

/**
 * AtlasPflichtCard — kompakte Variante der PflichtCard fuer die Atlas-Sicht.
 *
 * Unterschiede zur bestehenden PflichtCard:
 *  - linker Tier-Stripe (4 px breit, Farbe je nach Tier A/B/C)
 *  - Reifegrad-Badge oben rechts (FREIGEGEBEN / IN REVIEW / ENTWURF) —
 *    "IN REVIEW" pulst, damit User es nicht ueberlesen
 *  - Footer-Zeile mit Status-Ampel, Templates-Counter und Rollen-Pills
 *  - Reifegrad="entwurf" rendert die Karte mit Opacity 0.65 + Overlay-Pill
 *    "Wird geprueft" (Hinweis: Entwurf, nicht juristisch geprueft)
 *
 * Die bestehende PflichtCard bleibt unangetastet — andere Sichten (Drip,
 * Express-Wizard) benutzen sie weiter.
 */

import type { PflichtMitStatus, PflichtStatusRead } from "@/hooks/useAtlasPflichten";
import { ROLLE_LABELS, isKnownRolle } from "@/lib/rollen";
import { TemplatesIconCounter } from "./TemplatesIconCounter";

export type Reifegrad = "freigegeben" | "review" | "entwurf";

interface AtlasPflichtCardProps {
  pflicht: PflichtMitStatus;
  /**
   * Reifegrad der Pflicht-Definition (kommt vom Atlas-YAML bzw. Backend).
   * Frontend-Fallback: wenn das Backend (noch) keinen Reifegrad in
   * PflichtMitStatus liefert, MUSS der Aufrufer "freigegeben" hineingeben.
   */
  reifegrad: Reifegrad;
  /** Anzahl Templates (TemplateRead). Nur Counter, kein Open-Action hier. */
  templatesCount: number;
  /** Kurze Quelle-Zeile (z.B. "ASR A2.2 § 4 · geprueft 22.5.2026"). */
  quelle?: string | null;
  /** Atlas-Code (z.B. "P-051"). Optional — Pflichten ohne Code zeigen die ID kurz. */
  code?: string | null;
  pinned?: boolean;
  /**
   * Redaktions-Ansicht (Admin): zeigt Reifegrad-Badge „FREIGEGEBEN" und
   * Slug-/Code-Zeile. Endnutzer sehen beides nicht (ADR-0005 / R16-UX:
   * Redaktionszustände gehören nicht ins Live-Cockpit) — der
   * „IN REVIEW"-Disclaimer bleibt für ALLE sichtbar.
   */
  adminView?: boolean;
  onOpen: () => void;
}

const TIER_STRIPE: Record<"A" | "B" | "C", string> = {
  A: "border-l-red-700",
  B: "border-l-orange-500",
  C: "border-l-gray-300",
};

const TIER_PILL: Record<"A" | "B" | "C", string> = {
  A: "bg-red-100 text-red-800",
  B: "bg-orange-100 text-orange-800",
  C: "bg-gray-100 text-gray-600",
};

const REIFEGRAD_STYLE: Record<Reifegrad, { bg: string; fg: string; label: string }> = {
  freigegeben: { bg: "bg-petrol-50", fg: "text-petrol-800", label: "FREIGEGEBEN" },
  review: { bg: "bg-orange-50", fg: "text-orange-800", label: "IN REVIEW" },
  entwurf: { bg: "bg-gray-100", fg: "text-gray-600", label: "ENTWURF" },
};

const STATUS_AMPEL: Record<string, { dot: string; label: string; pulse?: boolean }> = {
  erfuellt: { dot: "bg-green-600", label: "erfüllt" },
  erforderlich: { dot: "bg-red-600", label: "erforderlich" },
  "in-arbeit": { dot: "bg-orange-500", label: "in Arbeit" },
  "klaerung-noetig": { dot: "bg-orange-500", label: "klärung-nötig", pulse: true },
  anlassbezogen: { dot: "bg-yellow-500", label: "anlassbezogen" },
  "nicht-erforderlich": { dot: "bg-gray-400", label: "nicht erforderlich" },
  // Inferenz-Vorschläge (kommen read-only aus der API, kein Override-Wert):
  "vermutlich-erforderlich": { dot: "bg-yellow-500", label: "vermutlich erforderlich" },
  "anlassbezogen-spaeter": { dot: "bg-yellow-500", label: "anlassbezogen (später)" },
};

function rollenKurz(rollen: string[]): string[] {
  return rollen.map((r) => (isKnownRolle(r) ? ROLLE_LABELS[r] : r));
}

function StatusAmpel({ status }: { status: PflichtStatusRead | null }) {
  if (status === null) {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs text-gray-500">
        <span className="h-2 w-2 rounded-full bg-gray-300" />
        <span>unbestimmt</span>
      </span>
    );
  }
  // Unbekannte (künftige) Backend-Werte neutral rendern statt crashen.
  const s = STATUS_AMPEL[status] ?? { dot: "bg-gray-300", label: status };
  return (
    <span className="inline-flex items-center gap-1.5 text-xs text-gray-700" title={s.label}>
      <span
        className={`h-2 w-2 rounded-full ${s.dot} ${s.pulse ? "animate-pulse" : ""}`}
      />
      <span>{s.label}</span>
    </span>
  );
}

export function AtlasPflichtCard({
  pflicht,
  reifegrad,
  templatesCount,
  quelle,
  code,
  pinned = false,
  adminView = false,
  onOpen,
}: AtlasPflichtCardProps) {
  const tier = pflicht.tier;
  const stripe = tier ? TIER_STRIPE[tier] : "border-l-gray-200";
  const tierPill = tier ? TIER_PILL[tier] : "bg-gray-100 text-gray-500";
  const r = REIFEGRAD_STYLE[reifegrad];
  const rollen = rollenKurz(pflicht.verantwortlich);
  const isDraft = reifegrad === "entwurf";

  return (
    <article
      onClick={onOpen}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onOpen();
        }
      }}
      tabIndex={0}
      role="button"
      className={`group relative flex min-h-[11rem] cursor-pointer flex-col gap-2 rounded-xl border border-gray-200 ${stripe} border-l-4 bg-white p-4 transition-shadow hover:-translate-y-px hover:border-petrol-300 hover:shadow-md ${
        isDraft ? "opacity-65" : ""
      }`}
    >
      {/* Reifegrad-Badge oben rechts — „FREIGEGEBEN" ist Redaktions-Info und
          nur für Admins; der „IN REVIEW"-Disclaimer bleibt für alle. */}
      {(adminView || reifegrad !== "freigegeben") && (
        <span
          className={`absolute right-3 top-3 rounded-full px-2 py-0.5 text-[10px] font-semibold tracking-wider ${r.bg} ${r.fg} ${
            reifegrad === "review" ? "animate-pulse" : ""
          }`}
        >
          {r.label}
        </span>
      )}

      {/* Head: Pin · Code (Admin) · Tier-Pill */}
      <div className="flex items-center gap-1.5 text-[11px] text-gray-500">
        {pinned && (
          <span className="text-amber-500" title="Angepinnt" aria-label="Angepinnt">
            ★
          </span>
        )}
        {adminView && (
          <span className="font-mono">{code ?? pflicht.id.slice(0, 10)}</span>
        )}
        <span
          className={`rounded px-1.5 py-0.5 text-[10px] font-semibold tracking-wide ${tierPill}`}
          title={tier ? `Tier-${tier}` : "Ohne Tier"}
        >
          {tier ? `Tier-${tier}` : "—"}
        </span>
      </div>

      {/* Titel (max 2 Zeilen) */}
      <h3 className="line-clamp-2 pr-20 text-[15px] font-semibold leading-snug text-petrol-800">
        {pflicht.titel}
      </h3>

      {/* Quelle (kursiv, klein) */}
      {quelle && (
        <p className="text-xs italic leading-snug text-gray-500" title={quelle}>
          {quelle}
        </p>
      )}

      {/* Disclaimer fuer Entwurfs-Pflichten (nur wenn nicht ohnehin Overlay) */}
      {reifegrad === "review" && pflicht.profil_unvollstaendig && (
        <div className="inline-flex items-center gap-1.5 self-start rounded-md border border-orange-300 bg-orange-50 px-2 py-1 text-[11px] text-orange-800">
          <span className="grid h-3.5 w-3.5 place-items-center rounded-full bg-orange-500 text-[10px] font-bold text-white">
            !
          </span>
          <span>Profil-Lücke — Status setzen</span>
        </div>
      )}

      {/* Footer: Ampel + Templates + Rollen */}
      <footer className="mt-auto flex flex-wrap items-center gap-2 border-t border-dashed border-gray-200 pt-2">
        <StatusAmpel status={pflicht.status} />
        <TemplatesIconCounter count={templatesCount} />
        <div className="ml-auto flex flex-wrap gap-1">
          {rollen.slice(0, 3).map((r, i) => (
            <span
              key={`${r}-${i}`}
              className="rounded border border-petrol-100 bg-petrol-50/60 px-1.5 py-0.5 text-[10px] font-medium text-petrol-700"
            >
              {r}
            </span>
          ))}
          {rollen.length > 3 && (
            <span className="text-[10px] text-gray-400" title={rollen.join(" · ")}>
              +{rollen.length - 3}
            </span>
          )}
        </div>
      </footer>

      {/* Entwurfs-Overlay */}
      {isDraft && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center rounded-xl bg-gray-200/40">
          <span className="rounded-full bg-gray-500 px-3 py-1 text-xs font-semibold tracking-wider text-white">
            Wird geprüft
          </span>
        </div>
      )}
    </article>
  );
}
