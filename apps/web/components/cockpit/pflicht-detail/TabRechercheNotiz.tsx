"use client";

/**
 * TabRechercheNotiz — Petrol-grauer Block kursiv mit Disclaimer laut Mockup.
 *
 * Layout: petrol-50 Box mit petrol-500 Left-Border, R&D-Eintrag-Caption
 * (Mono-Uppercase) + kursiver Block-Text. Quellen-Audit-Footer trennt sich
 * mit Top-Border. Disclaimer-Pill macht klar, dass es eine R&D-interne
 * Notiz ist und KEINE rechtsverbindliche Auskunft.
 */

interface TabRechercheNotizProps {
  notiz: string | null;
}

export function TabRechercheNotiz({ notiz }: TabRechercheNotizProps) {
  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-petrol-500">
          ●
        </span>
        Recherche-Notiz
        <span className="ml-2 inline-flex items-center rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-amber-700">
          R&amp;D-intern · keine Rechtsberatung
        </span>
      </h3>
      {notiz ? (
        <div className="rounded-sm border-l-[3px] border-petrol-500 bg-petrol-50 px-5 py-4">
          <div className="mb-2 text-[11px] font-bold uppercase tracking-wider text-petrol-700">
            R&amp;D-Eintrag
          </div>
          <p className="mb-3 whitespace-pre-line text-[0.9375rem] italic leading-relaxed text-gray-700">
            {notiz}
          </p>
          <div className="border-t border-petrol-100 pt-2 text-xs text-gray-600">
            Quellen-Audit: siehe Primaerquelle oben &middot; weitere Belege im
            internen Atlas-Repo.
          </div>
        </div>
      ) : (
        <p className="text-sm italic text-gray-500">
          Keine Recherche-Notiz hinterlegt.
        </p>
      )}
    </section>
  );
}
