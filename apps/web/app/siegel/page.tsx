/**
 * Öffentliches QM-Siegel-Verzeichnis /siegel (Issue #230).
 *
 * Server Component, KEIN Auth — wird vom Crawler indexiert und als
 * Backlink-/Trust-Asset von der Marketing-Site verlinkt. Jeder Eintrag
 * stammt aus einer Org mit explizitem Opt-In + aktuell gültigem Siegel
 * (Backend filtert beides).
 *
 * SEO:
 * - generateMetadata(): pro Filter-Kombination Title/Beschreibung + canonical.
 * - structured-data: Schema.org ItemList → Suchmaschinen-Snippets als Liste.
 *
 * Liegt außerhalb der (app)/(auth)-Gruppen, damit App-Layout/Auth-Provider
 * nicht greifen — die Seite ist absichtlich anonym.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { BrandMark } from "@/components/ui";

// In Server Components kein NEXT_PUBLIC_*-Prefix nötig; wir akzeptieren beides,
// damit Dev/Prod-Konfig gemeinsam funktioniert (analog /siegel/[code]).
const BACKEND_URL =
  process.env.QPR_BACKEND_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

const PUBLIC_URL =
  process.env.QPR_PUBLIC_URL ?? "https://qpr.froehlichdienste.de";

// Cache: das Verzeichnis ändert sich selten; 5 min sind ein guter Trade-off
// zwischen Aktualität (nach Opt-In/Abschalten) und Last auf dem Backend.
const DIRECTORY_CACHE_SECONDS = 300;

const BUNDESLAENDER = [
  "Baden-Württemberg",
  "Bayern",
  "Berlin",
  "Brandenburg",
  "Bremen",
  "Hamburg",
  "Hessen",
  "Mecklenburg-Vorpommern",
  "Niedersachsen",
  "Nordrhein-Westfalen",
  "Rheinland-Pfalz",
  "Saarland",
  "Sachsen",
  "Sachsen-Anhalt",
  "Schleswig-Holstein",
  "Thüringen",
] as const;

// ─── API-Vertrag (gespiegelt aus apps/backend/app/schemas/seal.py) ───────────

interface SealDirectoryItem {
  org_id: number;
  name: string;
  slug: string;
  pruefteil: "1a" | "1b" | null;
  ampel: "gruen" | "gelb";
  bundesland: string | null;
  city: string | null;
  last_updated: string | null;
  seal_code: string;
}

interface SealDirectoryResponse {
  items: SealDirectoryItem[];
  total: number;
  page: number;
  page_size: number;
}

interface DirectoryFilters {
  bundesland?: string;
  pruefteil?: "1a" | "1b";
  ampel?: "gruen" | "gelb";
  page?: number;
}

const PAGE_SIZE = 24;

function parseFilters(
  searchParams: Record<string, string | string[] | undefined>
): DirectoryFilters {
  const get = (k: string) => {
    const v = searchParams[k];
    return Array.isArray(v) ? v[0] : v;
  };

  const bundesland = get("bundesland");
  const pruefteil = get("pruefteil");
  const ampel = get("ampel");
  const pageRaw = get("page");

  return {
    bundesland: BUNDESLAENDER.includes(bundesland as typeof BUNDESLAENDER[number]) ? bundesland : undefined,
    pruefteil: pruefteil === "1a" || pruefteil === "1b" ? pruefteil : undefined,
    ampel: ampel === "gruen" || ampel === "gelb" ? ampel : undefined,
    page: pageRaw && /^\d+$/.test(pageRaw) ? Math.max(1, parseInt(pageRaw, 10)) : 1,
  };
}

function buildQuery(filters: DirectoryFilters): string {
  const sp = new URLSearchParams();
  if (filters.bundesland) sp.set("bundesland", filters.bundesland);
  if (filters.pruefteil) sp.set("pruefteil", filters.pruefteil);
  if (filters.ampel) sp.set("ampel", filters.ampel);
  if (filters.page && filters.page > 1) sp.set("page", String(filters.page));
  const s = sp.toString();
  return s ? `?${s}` : "";
}

async function loadDirectory(
  filters: DirectoryFilters
): Promise<SealDirectoryResponse> {
  const sp = new URLSearchParams();
  if (filters.bundesland) sp.set("bundesland", filters.bundesland);
  if (filters.pruefteil) sp.set("pruefteil", filters.pruefteil);
  if (filters.ampel) sp.set("ampel", filters.ampel);
  sp.set("page", String(filters.page ?? 1));
  sp.set("page_size", String(PAGE_SIZE));

  try {
    const res = await fetch(
      `${BACKEND_URL}/api/seal/directory?${sp.toString()}`,
      { next: { revalidate: DIRECTORY_CACHE_SECONDS } }
    );
    if (!res.ok) {
      return { items: [], total: 0, page: 1, page_size: PAGE_SIZE };
    }
    return (await res.json()) as SealDirectoryResponse;
  } catch {
    // Backend nicht erreichbar → leere Liste statt 500 (SEO-Seite bleibt online).
    return { items: [], total: 0, page: 1, page_size: PAGE_SIZE };
  }
}

function fmt(iso: string | null): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

// ─── Metadata (SEO) ──────────────────────────────────────────────────────────

export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}): Promise<Metadata> {
  const sp = await searchParams;
  const filters = parseFilters(sp);

  // Title je nach Filter — sonst würde Google alle Filter-Kombinationen mit
  // identischem Title indexieren (Duplicate-Content-Risiko).
  const parts = ["QM-Prüfsiegel-Verzeichnis"];
  if (filters.bundesland) parts.push(filters.bundesland);
  if (filters.pruefteil) parts.push(`Teil ${filters.pruefteil}`);
  const title = parts.join(" — ");

  const description =
    "Pflegedienste und stationäre Einrichtungen, die sich mit QM-Cockpit auf die" +
    " MD-Qualitätsprüfung 2026 vorbereitet haben. Verifizierbares" +
    " Selbst-Vorbereitungs-Siegel, freiwillige öffentliche Listung.";

  const canonical = `${PUBLIC_URL}/siegel${buildQuery(filters)}`;

  return {
    title,
    description,
    alternates: { canonical },
    robots: { index: true, follow: true },
    openGraph: {
      title,
      description,
      url: canonical,
      siteName: "QM-Cockpit",
      type: "website",
      locale: "de_DE",
    },
  };
}

// ─── Filter-Form (Server Component, keine Client-JS-Inseln) ──────────────────

function FilterForm({ active }: { active: DirectoryFilters }) {
  // GET-Form → der Browser baut die Query selbst, kein useState/useRouter nötig.
  return (
    <form
      method="get"
      action="/siegel"
      className="mb-6 grid grid-cols-1 gap-3 rounded-xl border border-gray-200 bg-white p-4 sm:grid-cols-4"
    >
      <label className="text-sm">
        <span className="mb-1 block text-xs font-medium text-gray-600">Bundesland</span>
        <select
          name="bundesland"
          defaultValue={active.bundesland ?? ""}
          className="w-full rounded-md border border-gray-300 bg-white px-2.5 py-1.5 text-sm"
        >
          <option value="">Alle Bundesländer</option>
          {BUNDESLAENDER.map((b) => (
            <option key={b} value={b}>
              {b}
            </option>
          ))}
        </select>
      </label>
      <label className="text-sm">
        <span className="mb-1 block text-xs font-medium text-gray-600">Prüfteil</span>
        <select
          name="pruefteil"
          defaultValue={active.pruefteil ?? ""}
          className="w-full rounded-md border border-gray-300 bg-white px-2.5 py-1.5 text-sm"
        >
          <option value="">1a (ambulant) + 1b (stationär)</option>
          <option value="1a">Teil 1a — ambulant</option>
          <option value="1b">Teil 1b — stationär</option>
        </select>
      </label>
      <label className="text-sm">
        <span className="mb-1 block text-xs font-medium text-gray-600">Ampel</span>
        <select
          name="ampel"
          defaultValue={active.ampel ?? ""}
          className="w-full rounded-md border border-gray-300 bg-white px-2.5 py-1.5 text-sm"
        >
          <option value="">Grün + Gelb</option>
          <option value="gruen">Nur Grün (alles erfüllt)</option>
          <option value="gelb">Gelb (kleine Lücken)</option>
        </select>
      </label>
      <div className="flex items-end gap-2">
        <button
          type="submit"
          className="rounded-md bg-cta px-4 py-1.5 text-sm font-medium text-white hover:bg-cta-hover"
        >
          Filtern
        </button>
        <Link
          href="/siegel"
          className="rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50"
        >
          Zurücksetzen
        </Link>
      </div>
    </form>
  );
}

// ─── Ampel-Badge ─────────────────────────────────────────────────────────────

function AmpelBadge({ ampel }: { ampel: "gruen" | "gelb" }) {
  const label = ampel === "gruen" ? "Alles grün" : "Kleine Lücken";
  const cls =
    ampel === "gruen"
      ? "bg-ampel-gruen text-white"
      : "bg-ampel-gelb text-gray-900";
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${cls}`}>
      ✓ {label}
    </span>
  );
}

// ─── Page ────────────────────────────────────────────────────────────────────

export default async function SiegelDirectoryPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;
  const filters = parseFilters(sp);
  const data = await loadDirectory(filters);

  const totalPages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));
  const currentPage = data.page;

  // Schema.org ItemList — die Suchmaschine bekommt eine maschinenlesbare Liste
  // (jede Position = eigene WebPage unter /siegel/[code]).
  const itemListJsonLd = {
    "@context": "https://schema.org",
    "@type": "ItemList",
    name: "QM-Prüfsiegel-Verzeichnis",
    numberOfItems: data.total,
    itemListElement: data.items.map((item, idx) => ({
      "@type": "ListItem",
      position: (currentPage - 1) * PAGE_SIZE + idx + 1,
      url: `${PUBLIC_URL}/siegel/${encodeURIComponent(item.seal_code)}`,
      name: item.name,
    })),
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-petrol-50 via-white to-petrol-50">
      <div className="mx-auto max-w-5xl px-4 py-10">
        <header className="mb-8 text-center">
          <div className="mb-3 flex justify-center">
            <BrandMark size={48} title="QM-Cockpit" />
          </div>
          <h1 className="text-3xl font-bold text-gray-900">
            QM-Prüfsiegel-Verzeichnis
          </h1>
          <p className="mx-auto mt-2 max-w-2xl text-sm text-gray-600">
            Pflegedienste und stationäre Einrichtungen, die sich mit QM-Cockpit auf die
            MD-Qualitätsprüfung 2026 vorbereitet haben und ihr Siegel hier freiwillig zeigen.
          </p>
          <p className="mx-auto mt-1 max-w-2xl text-xs text-gray-400">
            Selbst-Vorbereitung mit QM-Cockpit — keine amtliche MD-Bewertung. Jeder Eintrag ist
            verifizierbar (Link zum Siegel-Code).
          </p>
        </header>

        <FilterForm active={filters} />

        <div className="mb-3 text-sm text-gray-600">
          {data.total === 0
            ? "Aktuell keine öffentlich gelisteten Siegel — Pflegedienste können die Listung im Konto-Tab „Siegel“ freigeben."
            : `${data.total} ${data.total === 1 ? "Eintrag" : "Einträge"}`}
        </div>

        {data.items.length > 0 && (
          <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((item) => (
              <li key={item.org_id}>
                <Link
                  href={`/siegel/${encodeURIComponent(item.seal_code)}`}
                  className="block h-full rounded-xl border border-gray-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md"
                >
                  <div className="mb-2 flex items-start justify-between gap-2">
                    <h2 className="line-clamp-2 text-base font-semibold text-petrol-800">
                      {item.name}
                    </h2>
                    <AmpelBadge ampel={item.ampel} />
                  </div>
                  <p className="text-xs text-gray-500">
                    {[
                      item.pruefteil ? `Teil ${item.pruefteil}` : null,
                      item.bundesland,
                      item.city,
                    ]
                      .filter(Boolean)
                      .join(" · ")}
                  </p>
                  <p className="mt-3 text-[11px] text-gray-400">
                    Stand: {fmt(item.last_updated)}
                  </p>
                </Link>
              </li>
            ))}
          </ul>
        )}

        {totalPages > 1 && (
          <nav
            className="mt-8 flex items-center justify-center gap-2 text-sm"
            aria-label="Paginierung"
          >
            {currentPage > 1 && (
              <Link
                href={`/siegel${buildQuery({ ...filters, page: currentPage - 1 })}`}
                className="rounded-md border border-gray-300 px-3 py-1.5 text-gray-700 hover:bg-gray-50"
              >
                ← Zurück
              </Link>
            )}
            <span className="text-gray-500">
              Seite {currentPage} von {totalPages}
            </span>
            {currentPage < totalPages && (
              <Link
                href={`/siegel${buildQuery({ ...filters, page: currentPage + 1 })}`}
                className="rounded-md border border-gray-300 px-3 py-1.5 text-gray-700 hover:bg-gray-50"
              >
                Weiter →
              </Link>
            )}
          </nav>
        )}

        <footer className="mt-12 border-t border-gray-100 pt-6 text-center text-xs text-gray-400">
          <p>
            Auch Ihren Dienst auf die MD-Prüfung 2026 vorbereiten?{" "}
            <a
              href="https://qpr.froehlichdienste.de/?ref=siegel-directory"
              className="text-petrol-700 underline underline-offset-2 hover:text-petrol-800"
            >
              Jetzt mit QM-Cockpit starten →
            </a>
          </p>
          <p className="mt-2">QM-Cockpit · von Fröhlich Dienste</p>
        </footer>

        <script
          type="application/ld+json"
          // eslint-disable-next-line react/no-danger -- statisches, serverseitig kontrolliertes JSON
          dangerouslySetInnerHTML={{ __html: JSON.stringify(itemListJsonLd) }}
        />
      </div>
    </div>
  );
}
