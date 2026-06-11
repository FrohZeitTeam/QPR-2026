/**
 * Generic API fetch wrapper for QPR-2026 backend.
 *
 * All requests use credentials: "include" so the browser sends the HttpOnly
 * cookies qpr_access / qpr_refresh automatically.
 *
 * Base URL is read from NEXT_PUBLIC_API_URL (default: http://localhost:8000).
 */

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * Baut eine absolute API-URL für direkte Browser-Navigation
 * (z. B. window.open für inline-PDFs im Demo-Tarif).
 *
 * @param path - API-Pfad beginnend mit / (z. B. "/api/documents/1/render")
 */
export function apiUrl(path: string): string {
  return `${BASE_URL}${path}`;
}

// ─── Aktive Org (Multi-Org #19) ─────────────────────────────────────────────────
// Der Org-Wechsler legt die gewählte Mandanten-Org in localStorage ab; jeder Request
// schickt sie als X-Org-Id. Ohne Eintrag → Heim-Org (Backend-Default).
const ACTIVE_ORG_KEY = "qpr_active_org";

export function getActiveOrgId(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ACTIVE_ORG_KEY);
}

export function setActiveOrgId(orgId: number | null): void {
  if (typeof window === "undefined") return;
  if (orgId === null) window.localStorage.removeItem(ACTIVE_ORG_KEY);
  else window.localStorage.setItem(ACTIVE_ORG_KEY, String(orgId));
}

function applyActiveOrg(headers: Headers): void {
  const id = getActiveOrgId();
  if (id && !headers.has("X-Org-Id")) headers.set("X-Org-Id", id);
}

// ─── Error class ─────────────────────────────────────────────────────────────

export class ApiRequestError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail: string
  ) {
    super(`API ${status}: ${detail}`);
    this.name = "ApiRequestError";
  }
}

// ─── Silent token refresh ──────────────────────────────────────────────────────
//
// Der Access-Token-Cookie (qpr_access) lebt nur 15 Min. Läuft er bei aktiver
// Nutzung ab, antwortet das Backend mit 401. Statt den Nutzer auszuloggen, holen
// wir per Refresh-Cookie (qpr_refresh, 30 Tage) lautlos einen neuen Access-Token
// (POST /auth/refresh) und wiederholen den ursprünglichen Request EINMAL.
//
// Single-Flight: parallele 401er teilen sich denselben Refresh-Aufruf.

let refreshInFlight: Promise<boolean> | null = null;

function isAuthPath(path: string): boolean {
  // Diese Pfade dürfen NICHT refreshen (sonst Endlosschleife).
  return (
    path.startsWith("/auth/refresh") ||
    path.startsWith("/auth/login") ||
    path.startsWith("/auth/logout")
  );
}

async function tryRefresh(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch(`${BASE_URL}/auth/refresh`, {
          method: "POST",
          credentials: "include",
        });
        return res.ok;
      } catch {
        return false;
      }
    })();
    // Promise nach Abschluss zurücksetzen, damit ein späterer Ablauf erneut refreshen kann.
    refreshInFlight.finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}

/**
 * Führt einen fetch aus und behandelt einen 401 mit genau einem Silent-Refresh +
 * Retry. `makeRequest` muss bei jedem Aufruf einen frischen Request absenden
 * (z. B. FormData/Blob-Bodies sind nach dem ersten Senden u. U. verbraucht — für
 * unsere Wrapper unkritisch, da Bodies pro Aufruf neu übergeben werden).
 */
async function fetchWithRefresh(
  path: string,
  makeRequest: () => Promise<Response>
): Promise<Response> {
  let res = await makeRequest();
  if (res.status === 401 && !isAuthPath(path)) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      res = await makeRequest();
    }
  }
  return res;
}

// ─── Internal helpers ─────────────────────────────────────────────────────────

/** Deutsche Labels für Feldnamen in Validierungsfehlern. */
const FIELD_LABELS: Record<string, string> = {
  email: "E-Mail",
  password: "Passwort",
  first_name: "Vorname",
  last_name: "Nachname",
  org_name: "Name der Einrichtung",
  ik_number: "IK-Nummer",
  postal_code: "PLZ",
  street: "Straße",
  city: "Ort",
  termin: "Termin",
};

/** Übersetzt die gängigen englischen Pydantic-Meldungen ins Deutsche. */
function germanizeMsg(msg: string): string {
  const m = msg.trim();
  if (/^value is not a valid email address/i.test(m))
    return "Bitte eine gültige E-Mail-Adresse eingeben.";
  if (/^field required$/i.test(m)) return "Pflichtfeld.";
  const minLen = m.match(/^string should have at least (\d+) characters?$/i);
  if (minLen) return `Mindestens ${minLen[1]} Zeichen.`;
  const maxLen = m.match(/^string should have at most (\d+) characters?$/i);
  if (maxLen) return `Höchstens ${maxLen[1]} Zeichen.`;
  if (/^input should be a valid date/i.test(m))
    return "Bitte ein gültiges Datum eingeben.";
  if (/^input should be a valid (integer|number)/i.test(m))
    return "Bitte eine Zahl eingeben.";
  // Eigene Validatoren werfen "Value error, <deutscher Text>" — Präfix kappen.
  const valueError = m.match(/^value error,\s*(.+)$/i);
  if (valueError) return valueError[1];
  return m;
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === "string") return body.detail;
    if (Array.isArray(body?.detail)) {
      // FastAPI validation errors
      return body.detail
        .map((e: { loc?: unknown[]; msg?: string }) => {
          const field = e.loc?.slice(1).join(".");
          const label = field ? (FIELD_LABELS[field] ?? field) : undefined;
          return [label, e.msg ? germanizeMsg(e.msg) : undefined]
            .filter(Boolean)
            .join(": ");
        })
        .join("; ");
    }
    return JSON.stringify(body);
  } catch {
    return res.statusText || "Unbekannter Fehler";
  }
}

// ─── apiFetch ─────────────────────────────────────────────────────────────────

/**
 * Generic JSON fetch wrapper.
 *
 * @param path   - API path starting with / (e.g. "/auth/me")
 * @param options - Standard RequestInit, optionally with a typed body.
 *                  If options.body is a plain object it is JSON-serialised
 *                  and Content-Type: application/json is added automatically.
 * @returns Parsed JSON response typed as T.
 * @throws ApiRequestError on non-2xx responses.
 */
export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${BASE_URL}${path}`;

  const headers = new Headers(options.headers);

  // Auto-serialize plain objects as JSON
  let body = options.body;
  if (
    body !== undefined &&
    body !== null &&
    typeof body === "object" &&
    !(body instanceof FormData) &&
    !(body instanceof URLSearchParams) &&
    !(body instanceof Blob) &&
    !(body instanceof ArrayBuffer) &&
    !(body instanceof ReadableStream)
  ) {
    body = JSON.stringify(body);
  }

  // Ensure a JSON Content-Type for any string body (covers both auto-serialized
  // objects and callers that pre-stringify with JSON.stringify). Without this,
  // fetch defaults to text/plain and FastAPI rejects with 422 "valid dictionary".
  if (typeof body === "string" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  applyActiveOrg(headers);

  const res = await fetchWithRefresh(path, () =>
    fetch(url, {
      ...options,
      body: body as BodyInit | null | undefined,
      headers,
      credentials: "include",
    })
  );

  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiRequestError(res.status, detail);
  }

  // 204 No Content
  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

// ─── apiUpload ────────────────────────────────────────────────────────────────

/**
 * Multipart/form-data upload.
 *
 * @param path    - API path starting with /
 * @param form    - FormData to send (browser sets Content-Type + boundary)
 * @param options - Additional RequestInit options (method defaults to "POST")
 * @returns Parsed JSON response typed as T.
 * @throws ApiRequestError on non-2xx responses.
 */
export async function apiUpload<T = unknown>(
  path: string,
  form: FormData,
  options: Omit<RequestInit, "body"> = {}
): Promise<T> {
  const url = `${BASE_URL}${path}`;

  const headers = new Headers(options.headers);
  applyActiveOrg(headers);

  const res = await fetchWithRefresh(path, () =>
    fetch(url, {
      method: "POST",
      ...options,
      body: form,
      headers,
      credentials: "include",
      // Do NOT set Content-Type — browser sets it with the multipart boundary
    })
  );

  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiRequestError(res.status, detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

// ─── apiBlob ──────────────────────────────────────────────────────────────────

/**
 * Binary download (PDF, ZIP, …).
 *
 * @param path    - API path starting with /
 * @param options - Standard RequestInit (method defaults to "GET")
 * @returns { blob, filename } — filename is extracted from Content-Disposition
 *          if available, otherwise falls back to the last path segment.
 * @throws ApiRequestError on non-2xx responses.
 */
export async function apiBlob(
  path: string,
  options: RequestInit = {}
): Promise<{ blob: Blob; filename: string }> {
  const url = `${BASE_URL}${path}`;

  const headers = new Headers(options.headers);
  applyActiveOrg(headers);

  const res = await fetchWithRefresh(path, () =>
    fetch(url, {
      method: "GET",
      ...options,
      headers,
      credentials: "include",
    })
  );

  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiRequestError(res.status, detail);
  }

  const blob = await res.blob();

  // Try to extract filename from Content-Disposition: attachment; filename="..."
  const cd = res.headers.get("Content-Disposition") ?? "";
  const match = cd.match(/filename[^;=\n]*=(['"]?)([^'"\n]+)\1/i);
  const filename = match?.[2] ?? path.split("/").pop() ?? "download";

  return { blob, filename };
}
