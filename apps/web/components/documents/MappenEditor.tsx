"use client";

/**
 * MappenEditor — Editor fuer eigene Mappen-Abschnitte / Trennblaetter (Issue #270).
 *
 * Hintergrund
 * -----------
 * Die Pruefungsmappe besteht aus zwei Item-Typen:
 *   1. `standard` — atlas-gebundene Items (kommen aus der Pflichten-Sammlung,
 *      werden hier nur readonly angezeigt; nicht loeschbar, nicht inline editierbar).
 *   2. `custom-section` — eigene Trennblaetter mit Titel + Beschreibung, vom
 *      Trager frei anlegbar/editierbar/loeschbar.
 *
 * Dieser Editor zeigt die Liste der Items der aktiven Org, erlaubt am Ende der
 * Liste das Anlegen einer neuen Custom-Section (Inline-Formular) und bietet
 * fuer jedes Custom-Item ein Inline-Edit (Titel + Beschreibung) plus Loeschen.
 *
 * Backend
 * -------
 * - GET    /api/mappe/items                       — komplette Liste (standard + custom)
 * - POST   /api/mappe/custom-section              — neuer Custom-Abschnitt
 * - PUT    /api/mappe/custom-section/{id}         — Titel + Beschreibung aendern
 * - DELETE /api/mappe/custom-section/{id}         — Loeschen
 *
 * Tenant-Isolation laeuft am Backend ueber `ctx.org_id` (Cookie-Session);
 * Frontend muss keine org_id mitschicken.
 */

import { useCallback, useEffect, useState } from "react";

import { apiFetch, ApiRequestError } from "@/lib/api";
import { Alert, Button, Card, Input, Spinner, Textarea } from "@/components/ui";

// ─── Typen ──────────────────────────────────────────────────────────────────

type SectionTyp = "standard" | "custom-section";

interface MappeItem {
  id: number;
  // Generische Felder (atlas-gebundene Items nutzen title/content_html;
  // custom-section spiegelt zusaetzlich custom_titel/custom_beschreibung).
  title: string;
  content_html: string;
  order_index: number;
  // Felder die nur fuer custom-section gesetzt sind.
  section_typ?: SectionTyp;
  custom_titel?: string | null;
  custom_beschreibung?: string | null;
}

interface MappenEditorProps {
  /** Optional: erlaubt, das Mounten von oben zu blockieren (z.B. fuer Demo-Tarif). */
  readOnly?: boolean;
}

// ─── Helpers ────────────────────────────────────────────────────────────────

function friendlyError(err: unknown): string {
  if (err instanceof ApiRequestError) {
    return err.message || `Fehler ${err.status}`;
  }
  return err instanceof Error ? err.message : "Unbekannter Fehler";
}

function isCustom(item: MappeItem): boolean {
  // Items aus dem mappe_items-Pool ohne explizites section_typ-Feld (alte
  // Liste-Endpoints liefern es ggf. nicht zurueck) gelten konservativ als
  // standard — Edit/Delete bleiben dann aus.
  return item.section_typ === "custom-section";
}

// ─── CustomSectionBlock — Einzelne Custom-Section mit Inline-Edit ───────────

interface CustomSectionBlockProps {
  item: MappeItem;
  onSaved: (updated: MappeItem) => void;
  onDeleted: (id: number) => void;
}

function CustomSectionBlock({ item, onSaved, onDeleted }: CustomSectionBlockProps) {
  const [editing, setEditing] = useState(false);
  const [titel, setTitel] = useState(item.custom_titel ?? item.title);
  const [beschreibung, setBeschreibung] = useState(
    item.custom_beschreibung ?? item.content_html ?? "",
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reset = useCallback(() => {
    setTitel(item.custom_titel ?? item.title);
    setBeschreibung(item.custom_beschreibung ?? item.content_html ?? "");
    setError(null);
    setEditing(false);
  }, [item]);

  const save = useCallback(async () => {
    if (!titel.trim()) {
      setError("Titel darf nicht leer sein.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await apiFetch<MappeItem>(
        `/api/mappe/custom-section/${item.id}`,
        {
          method: "PUT",
          body: JSON.stringify({
            custom_titel: titel.trim(),
            custom_beschreibung: beschreibung,
          }),
        },
      );
      onSaved(updated);
      setEditing(false);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setSaving(false);
    }
  }, [item.id, titel, beschreibung, onSaved]);

  const remove = useCallback(async () => {
    if (!window.confirm("Diesen Abschnitt wirklich loeschen?")) return;
    setSaving(true);
    setError(null);
    try {
      await apiFetch(`/api/mappe/custom-section/${item.id}`, { method: "DELETE" });
      onDeleted(item.id);
    } catch (err) {
      setError(friendlyError(err));
      setSaving(false);
    }
  }, [item.id, onDeleted]);

  return (
    <Card>
      <div style={{ padding: "1rem" }}>
        {!editing ? (
          <>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
              <h3 style={{ margin: 0 }}>{item.custom_titel ?? item.title}</h3>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <Button variant="secondary" onClick={() => setEditing(true)} disabled={saving}>
                  Bearbeiten
                </Button>
                <Button variant="danger" onClick={remove} disabled={saving}>
                  Loeschen
                </Button>
              </div>
            </div>
            {(item.custom_beschreibung ?? item.content_html) ? (
              <div
                style={{ marginTop: "0.5rem" }}
                // Beschreibung wird server-seitig durch sanitize_template_html
                // gefiltert (Allowlist) — kein zusaetzlicher Client-Sanitizer
                // noetig.
                dangerouslySetInnerHTML={{
                  __html: item.custom_beschreibung ?? item.content_html ?? "",
                }}
              />
            ) : (
              <p style={{ color: "var(--muted, #666)", marginTop: "0.5rem" }}>
                Keine Beschreibung hinterlegt.
              </p>
            )}
          </>
        ) : (
          <>
            <Input
              label="Titel"
              value={titel}
              onChange={(e) => setTitel(e.target.value)}
              maxLength={200}
              disabled={saving}
            />
            <Textarea
              label="Beschreibung (HTML)"
              value={beschreibung}
              onChange={(e) => setBeschreibung(e.target.value)}
              rows={6}
              disabled={saving}
            />
            {error && <Alert tone="error">{error}</Alert>}
            <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem" }}>
              <Button variant="primary" onClick={save} disabled={saving}>
                {saving ? "Speichere…" : "Speichern"}
              </Button>
              <Button variant="secondary" onClick={reset} disabled={saving}>
                Abbrechen
              </Button>
            </div>
          </>
        )}
      </div>
    </Card>
  );
}

// ─── StandardItemBlock — Readonly-Anzeige fuer atlas-gebundene Items ────────

function StandardItemBlock({ item }: { item: MappeItem }) {
  return (
    <Card>
      <div style={{ padding: "1rem" }}>
        <h3 style={{ margin: 0 }}>{item.title}</h3>
        <p style={{ color: "var(--muted, #666)", marginTop: "0.5rem", fontSize: "0.85rem" }}>
          Atlas-gebunden — Bearbeitung erfolgt im Atlas-Modul.
        </p>
      </div>
    </Card>
  );
}

// ─── NewCustomSectionForm — Inline-Form am Listenende ───────────────────────

function NewCustomSectionForm({ onCreated }: { onCreated: (created: MappeItem) => void }) {
  const [open, setOpen] = useState(false);
  const [titel, setTitel] = useState("");
  const [beschreibung, setBeschreibung] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reset = useCallback(() => {
    setTitel("");
    setBeschreibung("");
    setError(null);
    setOpen(false);
  }, []);

  const submit = useCallback(async () => {
    if (!titel.trim()) {
      setError("Titel darf nicht leer sein.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const created = await apiFetch<MappeItem>("/api/mappe/custom-section", {
        method: "POST",
        body: JSON.stringify({ titel: titel.trim(), beschreibung }),
      });
      onCreated(created);
      reset();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setSaving(false);
    }
  }, [titel, beschreibung, onCreated, reset]);

  if (!open) {
    return (
      <div style={{ marginTop: "1rem" }}>
        <Button variant="primary" onClick={() => setOpen(true)}>
          + Eigenen Abschnitt anlegen
        </Button>
      </div>
    );
  }

  return (
    <Card>
      <div style={{ padding: "1rem" }}>
        <h3 style={{ margin: 0 }}>Neuer Abschnitt</h3>
        <Input
          label="Titel"
          value={titel}
          onChange={(e) => setTitel(e.target.value)}
          maxLength={200}
          disabled={saving}
          placeholder="z.B. Eigene Hausordnung"
          autoFocus
        />
        <Textarea
          label="Beschreibung (HTML, optional)"
          value={beschreibung}
          onChange={(e) => setBeschreibung(e.target.value)}
          rows={6}
          disabled={saving}
          placeholder="<p>Hier koennen Sie Hinweise fuer den MD ergaenzen.</p>"
        />
        {error && <Alert tone="error">{error}</Alert>}
        <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem" }}>
          <Button variant="primary" onClick={submit} disabled={saving}>
            {saving ? "Lege an…" : "Anlegen"}
          </Button>
          <Button variant="secondary" onClick={reset} disabled={saving}>
            Abbrechen
          </Button>
        </div>
      </div>
    </Card>
  );
}

// ─── Haupt-Komponente ───────────────────────────────────────────────────────

export function MappenEditor({ readOnly = false }: MappenEditorProps) {
  const [items, setItems] = useState<MappeItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setError(null);
    try {
      const list = await apiFetch<MappeItem[]>("/api/mappe/items");
      setItems(list);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  if (items === null && !error) {
    return <Spinner />;
  }
  if (error) {
    return <Alert tone="error">Konnte Mappen-Items nicht laden: {error}</Alert>;
  }

  const onCreated = (created: MappeItem) => {
    setItems((prev) => (prev ? [...prev, created] : [created]));
  };
  const onSaved = (updated: MappeItem) => {
    setItems((prev) =>
      prev ? prev.map((it) => (it.id === updated.id ? updated : it)) : prev,
    );
  };
  const onDeleted = (id: number) => {
    setItems((prev) => (prev ? prev.filter((it) => it.id !== id) : prev));
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      {(items ?? []).map((item) =>
        isCustom(item) ? (
          <CustomSectionBlock
            key={item.id}
            item={item}
            onSaved={onSaved}
            onDeleted={onDeleted}
          />
        ) : (
          <StandardItemBlock key={item.id} item={item} />
        ),
      )}
      {!readOnly && <NewCustomSectionForm onCreated={onCreated} />}
    </div>
  );
}

export default MappenEditor;
