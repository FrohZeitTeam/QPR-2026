"use client";

/**
 * LogoUpload — Logo der Organisation für generierte PDFs hochladen/entfernen.
 * Ohne Logo nutzt das PDF-Layout die QPR-2026-Wortmarke.
 */

import { useEffect, useRef, useState } from "react";
import { apiFetch, apiUpload } from "@/lib/api";
import { Button, Alert } from "@/components/ui";
import { friendlyError } from "@/lib/errors";

export function LogoUpload({ hasLogo, disabled }: { hasLogo: boolean; disabled?: boolean }) {
  const [dataUrl, setDataUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (hasLogo) {
      apiFetch<{ logo_data_url: string | null }>("/api/org/logo")
        .then((r) => setDataUrl(r.logo_data_url))
        .catch(() => null);
    }
  }, [hasLogo]);

  async function handleFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      await apiUpload("/api/org/logo", form);
      const r = await apiFetch<{ logo_data_url: string | null }>("/api/org/logo");
      setDataUrl(r.logo_data_url);
    } catch (err) {
      setError(friendlyError(err, "Logo konnte nicht hochgeladen werden."));
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function handleRemove() {
    setBusy(true);
    setError(null);
    try {
      await apiFetch("/api/org/logo", { method: "DELETE" });
      setDataUrl(null);
    } catch (err) {
      setError(friendlyError(err, "Logo konnte nicht entfernt werden."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-gray-500">
        Ihr Logo erscheint im Kopf aller generierten Dokumente. Ohne Logo wird die
        QM-Cockpit-Wortmarke verwendet. PNG, JPEG oder SVG, max. 1,5 MB.
      </p>

      <div className="flex items-center gap-4">
        <div className="flex h-20 w-40 items-center justify-center rounded-md border border-gray-200 bg-gray-50 overflow-hidden">
          {dataUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={dataUrl} alt="Logo" className="max-h-full max-w-full object-contain" />
          ) : (
            <span className="text-xs text-gray-400">Kein Logo</span>
          )}
        </div>

        {!disabled && (
          <div className="flex flex-col gap-2">
            <input
              ref={fileRef}
              type="file"
              accept="image/png,image/jpeg,image/svg+xml"
              onChange={handleFile}
              disabled={busy}
              className="block w-full text-sm text-gray-600 file:mr-3 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-cta file:text-white hover:file:bg-cta-hover file:cursor-pointer"
            />
            {dataUrl && (
              <Button type="button" variant="secondary" size="sm" onClick={handleRemove} loading={busy}>
                Logo entfernen
              </Button>
            )}
          </div>
        )}
      </div>

      {error && <Alert tone="error">{error}</Alert>}
    </div>
  );
}
