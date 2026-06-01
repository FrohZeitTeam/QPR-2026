"use client";

/**
 * SlotSubEditor — Sub-Editor fuer einen einzelnen Slot (Issue #267).
 *
 * Wird vom SlotMarker-Node per Klick geoeffnet. Laedt den aktuellen
 * Slot-Inhalt via GET /api/cockpit/document-drafts/{templateKey}/slots/{slotKey}
 * und speichert ihn per PUT. Die Tenant-Isolation laeuft ueber den
 * Cookie-Auth (ctx.org_id im Backend) — der Client schickt nur
 * template_key / slot_key im Pfad.
 *
 * Bewusst minimaler UI-Wrapper: das eigentliche Rich-Text-Editing kann
 * spaeter durch TiptapEditor ersetzt werden. Aktuell ein Textarea, damit
 * die Komponente ohne Tiptap-Runtime testbar bleibt (vgl. TiptapEditor).
 */

import { useCallback, useEffect, useState } from "react";

import { isValidSlotKey } from "./SlotMarkerNode";

export interface SlotSubEditorProps {
  templateKey: string;
  slotKey: string;
  /** Ruft die API auf — extrahiert, damit Tests einen Mock einhaengen koennen. */
  api?: SlotApi;
  /** Wird nach erfolgreichem PUT aufgerufen (z.B. um das Modal zu schliessen). */
  onSaved?: (content: string) => void;
  onClose?: () => void;
}

export interface SlotApi {
  get: (templateKey: string, slotKey: string) => Promise<{ content_html: string }>;
  put: (
    templateKey: string,
    slotKey: string,
    content_html: string,
  ) => Promise<{ content_html: string }>;
}

/** Default-API: nutzt fetch + Cookie-Session (credentials: include). */
export const defaultSlotApi: SlotApi = {
  async get(templateKey, slotKey) {
    const r = await fetch(
      `/api/cockpit/document-drafts/${encodeURIComponent(templateKey)}/slots/${encodeURIComponent(slotKey)}`,
      { credentials: "include" },
    );
    if (!r.ok) throw new Error(`GET slot failed: ${r.status}`);
    return r.json();
  },
  async put(templateKey, slotKey, content_html) {
    const r = await fetch(
      `/api/cockpit/document-drafts/${encodeURIComponent(templateKey)}/slots/${encodeURIComponent(slotKey)}`,
      {
        method: "PUT",
        credentials: "include",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ content_html }),
      },
    );
    if (!r.ok) throw new Error(`PUT slot failed: ${r.status}`);
    return r.json();
  },
};

export function SlotSubEditor({
  templateKey,
  slotKey,
  api = defaultSlotApi,
  onSaved,
  onClose,
}: SlotSubEditorProps) {
  const [value, setValue] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [saving, setSaving] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const keyOk = isValidSlotKey(slotKey);

  useEffect(() => {
    if (!keyOk) {
      setError("Ungueltiger Slot-Key.");
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    api
      .get(templateKey, slotKey)
      .then((body) => {
        if (cancelled) return;
        setValue(body.content_html ?? "");
        setError(null);
      })
      .catch((e: Error) => {
        if (cancelled) return;
        setError(e.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [api, templateKey, slotKey, keyOk]);

  const onSave = useCallback(async () => {
    if (!keyOk) return;
    setSaving(true);
    try {
      const body = await api.put(templateKey, slotKey, value);
      onSaved?.(body.content_html);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }, [api, keyOk, templateKey, slotKey, value, onSaved]);

  return (
    <div className="qpr-slot-sub-editor" role="dialog" aria-label="Slot bearbeiten">
      <header className="mb-2 flex items-center justify-between">
        <h3 className="text-sm font-semibold">Eigener Absatz: {slotKey}</h3>
        {onClose ? (
          <button
            type="button"
            onClick={onClose}
            className="text-xs text-slate-500 hover:text-slate-800"
          >
            Schliessen
          </button>
        ) : null}
      </header>
      {error ? <p className="mb-2 text-xs text-red-600">{error}</p> : null}
      <textarea
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={loading || !keyOk}
        placeholder="Inhalt fuer diesen Absatz eingeben"
        className="min-h-[8rem] w-full rounded-md border border-slate-200 p-3 font-mono text-sm"
      />
      <div className="mt-2 flex justify-end gap-2">
        <button
          type="button"
          disabled={saving || loading || !keyOk}
          onClick={onSave}
          className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
        >
          {saving ? "Speichern..." : "Speichern"}
        </button>
      </div>
    </div>
  );
}
