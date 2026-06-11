"use client";

/**
 * TabTemplates — Template-Karten mit Vorschau-Thumbnail + Download laut Mockup.
 *
 * Layout pro Karte: [120px-Vorschau | Inhalt (Titel, Meta, Buttons)].
 * Vorschau ist eine generierte A4-Mini-Page (Petrol-Headline + grauer Body).
 * Primary-Button "PDF herunterladen", sekundaer "HTML"-Snippet-Preview.
 */

interface TemplateShape {
  kind: string;
  format: string;
  titel: string;
  download_url: string;
  last_review: string | null;
}

interface GeneratorVorlageShape {
  template_key: string;
  titel: string;
}

interface TabTemplatesProps {
  templates: TemplateShape[];
  /** A7: kuratierte Generator-Vorlagen, die diese Pflicht (mit) belegen. */
  generatorVorlagen?: GeneratorVorlageShape[];
  /** "extern" → Upload-CTA, "nicht-sinnvoll" → kein Dokument noetig. */
  vorlagenHinweis?: "extern" | "nicht-sinnvoll" | null;
}

function PreviewThumbnail() {
  return (
    <div
      aria-hidden
      className="flex aspect-[1/1.41] flex-col gap-1 rounded border border-gray-200 bg-gray-100 p-2"
    >
      <div className="h-1.5 w-[60%] rounded bg-petrol-700" />
      <div className="h-1 w-full rounded bg-gray-300" />
      <div className="h-1 w-[80%] rounded bg-gray-300" />
      <div className="mt-1.5 h-3.5 w-[70%] rounded bg-red-500" />
      <div className="h-1 w-[90%] rounded bg-gray-300" />
      <div className="h-1 w-[70%] rounded bg-gray-300" />
    </div>
  );
}

export function TabTemplates({
  templates,
  generatorVorlagen = [],
  vorlagenHinweis = null,
}: TabTemplatesProps) {
  const gesamt = templates.length + generatorVorlagen.length;
  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-cta">
          ●
        </span>
        Templates
        {gesamt > 0 && (
          <span className="ml-1 inline-flex items-center rounded-full bg-petrol-50 px-2 py-0.5 text-[11px] font-semibold text-petrol-700">
            {gesamt} verfügbar
          </span>
        )}
      </h3>

      {generatorVorlagen.length > 0 && (
        <ul className="mb-3 space-y-2">
          {generatorVorlagen.map((gv) => (
            <li
              key={gv.template_key}
              className="flex items-center justify-between gap-3 rounded-md border border-petrol-200 bg-petrol-50/40 px-4 py-3"
            >
              <div className="min-w-0">
                <p className="text-[0.9375rem] font-semibold text-petrol-800">{gv.titel}</p>
                <p className="text-[0.8125rem] text-gray-600">
                  Öffnet mit Ihren Stammdaten befüllt — direkt anpassbar
                </p>
              </div>
              {/* Direkt in den Editor DIESER Vorlage — der frühere Link auf
                  /dokumente?tab=generated landete ohne Bezug auf einer
                  Listen-Seite (R17, Lucas-Befund). */}
              <a
                href={`/dokumente/drafts/${encodeURIComponent(gv.template_key)}`}
                className="shrink-0 rounded-md bg-petrol-700 px-3.5 py-2 text-[0.8125rem] font-medium text-white hover:bg-petrol-800"
              >
                Vorlage öffnen &amp; anpassen
              </a>
            </li>
          ))}
        </ul>
      )}

      {vorlagenHinweis === "extern" && (
        <p className="mb-3 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Dieser Nachweis wird von einer externen Stelle ausgestellt (z.&nbsp;B.
          ermächtigte Ausbildungsstelle, Behörde, Prüfdienst oder
          Vertragspartner). Laden Sie das Original unter{" "}
          <a href="/dokumente?tab=uploads" className="font-semibold underline underline-offset-2">
            Dokumente → Uploads
          </a>{" "}
          hoch — eine interne Vorlage waere hier Schein-Compliance.
        </p>
      )}
      {vorlagenHinweis === "nicht-sinnvoll" && (
        <p className="mb-3 rounded-md border border-gray-200 bg-gray-50 px-4 py-3 text-sm text-gray-700">
          Für diese Pflicht ist kein eigenes Dokument vorzuhalten — sie
          beschreibt Rechtsgrundlagen bzw. das Prüfverfahren selbst.
        </p>
      )}

      {gesamt === 0 && vorlagenHinweis === null ? (
        <p className="text-sm italic text-gray-500">
          Vorlagen werden gepflegt — derzeit keine spezifische Vorlage
          verfügbar.
        </p>
      ) : templates.length === 0 ? null : (
        <ul className="space-y-3">
          {templates.map((tpl) => (
            <li
              key={`${tpl.kind}-${tpl.format}-${tpl.titel}`}
              className="grid grid-cols-[120px_1fr] gap-4 rounded-md border border-gray-200 bg-white p-4"
            >
              <PreviewThumbnail />
              <div className="flex flex-col gap-2">
                <div className="text-[0.9375rem] font-semibold text-petrol-800">
                  {tpl.titel}
                </div>
                <div className="text-[0.8125rem] text-gray-600">
                  {tpl.kind} · {tpl.format}
                  {tpl.last_review && ` · Stand ${tpl.last_review}`}
                </div>
                <div className="mt-auto flex flex-wrap gap-2">
                  <a
                    href={tpl.download_url}
                    download
                    className="rounded-md bg-petrol-700 px-3.5 py-2 text-[0.8125rem] font-medium text-white hover:bg-petrol-800"
                  >
                    {tpl.format.toUpperCase()} herunterladen
                  </a>
                  <button
                    type="button"
                    onClick={() => {
                      window.open(tpl.download_url, "_blank", "noopener");
                    }}
                    className="rounded-md border border-petrol-300 bg-white px-3.5 py-2 text-[0.8125rem] font-medium text-petrol-700 hover:bg-petrol-50"
                  >
                    Vorschau
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
