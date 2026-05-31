"use client";

/**
 * BrandingForm — Cockpit-Branding pro Org (Issue #264).
 *
 * Konfiguriert:
 *  - Logo (Upload + Preview, max. 500 KB, PNG/JPG/SVG)
 *  - Primär-/Sekundärfarbe (Hex, native <input type="color"> + Hex-Textfeld)
 *  - Header-Text (kurze Headline im Cockpit-Header)
 *  - Footer-Text (Impressum/Footer-Zeile)
 *
 * Live-Preview zeigt Header + Footer mit den gewählten Farben.
 *
 * Nur Inhaber:innen dürfen schreiben — das wird zusätzlich im Backend
 * erzwungen; die UI deaktiviert die Felder, wenn `canEdit=false`.
 */

import { useEffect, useRef, useState } from "react";
import { apiFetch, apiUpload, apiUrl, ApiRequestError } from "@/lib/api";
import {
  Alert,
  Button,
  Card,
  CardBody,
  CardHeader,
  CardTitle,
  Field,
  controlClass,
} from "@/components/ui";
import { friendlyError } from "@/lib/errors";

type Branding = {
  logo_url: string | null;
  primary_color: string | null;
  secondary_color: string | null;
  header_text: string | null;
  footer_text: string | null;
};

const HEX_RE = /^#[0-9A-Fa-f]{6}$/;

function normalizeHex(v: string): string {
  return v.trim().toUpperCase();
}

function isValidHex(v: string): boolean {
  return HEX_RE.test(v.trim());
}

function resolveAssetUrl(path: string | null): string | null {
  if (!path) return null;
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  // Backend liefert "/static/branding/..." — wir hängen das an die API-Base.
  return apiUrl(path);
}

export function BrandingForm({ canEdit }: { canEdit: boolean }) {
  const [data, setData] = useState<Branding | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Lokale Form-State — wir spiegeln Backend-Antworten initial, lassen den
  // User aber freie Hand zwischen Save-Vorgängen.
  const [primaryColor, setPrimaryColor] = useState("#0F62FE");
  const [secondaryColor, setSecondaryColor] = useState("#FF6B35");
  const [headerText, setHeaderText] = useState("");
  const [footerText, setFooterText] = useState("");
  const [primaryError, setPrimaryError] = useState<string | null>(null);
  const [secondaryError, setSecondaryError] = useState<string | null>(null);

  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let cancelled = false;
    apiFetch<Branding>("/api/cockpit/branding")
      .then((r) => {
        if (cancelled) return;
        setData(r);
        if (r.primary_color) setPrimaryColor(r.primary_color);
        if (r.secondary_color) setSecondaryColor(r.secondary_color);
        if (r.header_text) setHeaderText(r.header_text);
        if (r.footer_text) setFooterText(r.footer_text);
      })
      .catch((err) =>
        setError(friendlyError(err, "Branding konnte nicht geladen werden."))
      )
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function flashSuccess(msg: string) {
    setSuccess(msg);
    setTimeout(() => setSuccess(null), 2500);
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setPrimaryError(null);
    setSecondaryError(null);

    let ok = true;
    if (primaryColor && !isValidHex(primaryColor)) {
      setPrimaryError("Bitte als '#RRGGBB' angeben.");
      ok = false;
    }
    if (secondaryColor && !isValidHex(secondaryColor)) {
      setSecondaryError("Bitte als '#RRGGBB' angeben.");
      ok = false;
    }
    if (!ok) return;

    setBusy(true);
    setError(null);
    try {
      const updated = await apiFetch<Branding>("/api/cockpit/branding", {
        method: "PUT",
        body: JSON.stringify({
          primary_color: primaryColor || null,
          secondary_color: secondaryColor || null,
          header_text: headerText || null,
          footer_text: footerText || null,
        }),
      });
      setData(updated);
      flashSuccess("Branding gespeichert.");
    } catch (err) {
      setError(friendlyError(err, "Speichern fehlgeschlagen."));
    } finally {
      setBusy(false);
    }
  }

  async function handleLogoUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const updated = await apiUpload<Branding>(
        "/api/cockpit/branding/logo",
        form
      );
      setData(updated);
      flashSuccess("Logo hochgeladen.");
    } catch (err) {
      const msg =
        err instanceof ApiRequestError && err.status === 413
          ? "Logo zu groß (max. 500 KB)."
          : friendlyError(err, "Logo konnte nicht hochgeladen werden.");
      setError(msg);
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function handleLogoDelete() {
    setBusy(true);
    setError(null);
    try {
      const updated = await apiFetch<Branding>(
        "/api/cockpit/branding/logo",
        { method: "DELETE" }
      );
      setData(updated);
      flashSuccess("Logo entfernt.");
    } catch (err) {
      setError(friendlyError(err, "Entfernen fehlgeschlagen."));
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <Card>
        <CardBody>Lade Branding…</CardBody>
      </Card>
    );
  }

  const logoSrc = resolveAssetUrl(data?.logo_url ?? null);
  const previewPrimary = isValidHex(primaryColor) ? primaryColor : "#0F62FE";
  const previewSecondary = isValidHex(secondaryColor) ? secondaryColor : "#FF6B35";

  return (
    <div className="space-y-6">
      {error && <Alert tone="error">{error}</Alert>}
      {success && <Alert tone="success">{success}</Alert>}

      {/* ── Logo ─────────────────────────────────────────────────────────── */}
      <Card>
        <CardHeader>
          <CardTitle>Logo</CardTitle>
          <p className="mt-1 text-sm text-gray-500">
            PNG, JPEG oder SVG, max. 500&nbsp;KB. Wird im Cockpit-Header
            angezeigt.
          </p>
        </CardHeader>
        <CardBody>
          <div className="flex items-center gap-4">
            <div className="flex h-20 w-40 items-center justify-center overflow-hidden rounded-md border border-gray-200 bg-gray-50">
              {logoSrc ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={logoSrc}
                  alt="Logo"
                  className="max-h-full max-w-full object-contain"
                />
              ) : (
                <span className="text-xs text-gray-400">Kein Logo</span>
              )}
            </div>

            {canEdit && (
              <div className="flex flex-col gap-2">
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/png,image/jpeg,image/svg+xml"
                  onChange={handleLogoUpload}
                  disabled={busy}
                  className="block w-full text-sm text-gray-600 file:mr-3 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-cta file:text-white hover:file:bg-cta-hover file:cursor-pointer"
                />
                {data?.logo_url && (
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={handleLogoDelete}
                    loading={busy}
                  >
                    Logo entfernen
                  </Button>
                )}
              </div>
            )}
          </div>
        </CardBody>
      </Card>

      {/* ── Farben + Texte ───────────────────────────────────────────────── */}
      <form onSubmit={handleSave}>
        <Card>
          <CardHeader>
            <CardTitle>Farben &amp; Texte</CardTitle>
            <p className="mt-1 text-sm text-gray-500">
              Hex-Format <code>#RRGGBB</code>. Live-Preview unten.
            </p>
          </CardHeader>
          <CardBody className="space-y-5">
            <div className="grid gap-4 md:grid-cols-2">
              <Field label="Primärfarbe" error={primaryError}>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={isValidHex(primaryColor) ? primaryColor : "#0F62FE"}
                    onChange={(e) => setPrimaryColor(normalizeHex(e.target.value))}
                    disabled={!canEdit || busy}
                    className="h-10 w-12 cursor-pointer rounded border border-gray-300"
                    aria-label="Primärfarbe (Color-Picker)"
                  />
                  <input
                    type="text"
                    value={primaryColor}
                    onChange={(e) => setPrimaryColor(e.target.value)}
                    placeholder="#0F62FE"
                    disabled={!canEdit || busy}
                    maxLength={7}
                    className={controlClass}
                    aria-label="Primärfarbe (Hex)"
                  />
                </div>
              </Field>

              <Field label="Sekundärfarbe" error={secondaryError}>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={isValidHex(secondaryColor) ? secondaryColor : "#FF6B35"}
                    onChange={(e) => setSecondaryColor(normalizeHex(e.target.value))}
                    disabled={!canEdit || busy}
                    className="h-10 w-12 cursor-pointer rounded border border-gray-300"
                    aria-label="Sekundärfarbe (Color-Picker)"
                  />
                  <input
                    type="text"
                    value={secondaryColor}
                    onChange={(e) => setSecondaryColor(e.target.value)}
                    placeholder="#FF6B35"
                    disabled={!canEdit || busy}
                    maxLength={7}
                    className={controlClass}
                    aria-label="Sekundärfarbe (Hex)"
                  />
                </div>
              </Field>
            </div>

            <Field label="Header-Text" hint="Erscheint oben im Cockpit-Header.">
              <input
                type="text"
                value={headerText}
                onChange={(e) => setHeaderText(e.target.value)}
                placeholder="z. B. Pflegedienst Muster GmbH"
                disabled={!canEdit || busy}
                maxLength={200}
                className={controlClass}
              />
            </Field>

            <Field
              label="Footer-Text"
              hint="Impressum-Zeile oder Hinweis am Cockpit-Footer."
            >
              <textarea
                value={footerText}
                onChange={(e) => setFooterText(e.target.value)}
                placeholder="z. B. Pflegedienst Muster GmbH · Musterstr. 1 · 12345 Musterstadt"
                disabled={!canEdit || busy}
                rows={2}
                maxLength={500}
                className={`${controlClass} resize-y`}
              />
            </Field>

            {canEdit && (
              <div>
                <Button type="submit" loading={busy}>
                  Speichern
                </Button>
              </div>
            )}
          </CardBody>
        </Card>
      </form>

      {/* ── Live-Preview ─────────────────────────────────────────────────── */}
      <Card>
        <CardHeader>
          <CardTitle>Live-Vorschau</CardTitle>
          <p className="mt-1 text-sm text-gray-500">
            So erscheint der Cockpit-Rahmen mit Ihrer Konfiguration.
          </p>
        </CardHeader>
        <CardBody>
          <div className="overflow-hidden rounded-md border border-gray-200">
            <div
              className="flex items-center gap-3 px-4 py-3 text-white"
              style={{ backgroundColor: previewPrimary }}
            >
              {logoSrc && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={logoSrc}
                  alt=""
                  className="h-8 max-w-[140px] object-contain"
                />
              )}
              <span className="font-semibold">
                {headerText || "QM-Cockpit"}
              </span>
            </div>
            <div className="bg-white px-4 py-6 text-gray-600">
              <p className="text-sm">Inhaltsbereich (Beispiel)</p>
              <div
                className="mt-2 inline-block rounded px-3 py-1 text-xs font-semibold text-white"
                style={{ backgroundColor: previewSecondary }}
              >
                Akzent-Badge
              </div>
            </div>
            <div className="border-t border-gray-100 bg-gray-50 px-4 py-2 text-xs text-gray-500">
              {footerText || "Footer-Text Ihrer Organisation"}
            </div>
          </div>
        </CardBody>
      </Card>
    </div>
  );
}
