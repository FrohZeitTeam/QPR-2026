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

interface TabTemplatesProps {
  templates: TemplateShape[];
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

export function TabTemplates({ templates }: TabTemplatesProps) {
  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-cta">
          ●
        </span>
        Templates
        {templates.length > 0 && (
          <span className="ml-1 inline-flex items-center rounded-full bg-petrol-50 px-2 py-0.5 text-[11px] font-semibold text-petrol-700">
            {templates.length} verfuegbar
          </span>
        )}
      </h3>

      {templates.length === 0 ? (
        <p className="text-sm italic text-gray-500">
          Vorlagen werden gepflegt — derzeit keine spezifische Vorlage
          verfuegbar.
        </p>
      ) : (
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
