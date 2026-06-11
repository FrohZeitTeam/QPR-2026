"use client";

/**
 * MappenEditor — Editor fuer Mappen-Items + Custom-Sections (Issues #269/#270/#271).
 *
 * Funktionsumfang
 * ---------------
 *  1. Liste aller Mappen-Items (standard + custom) der aktiven Org.
 *  2. Drag&Drop-Reorder via @dnd-kit/sortable. Optimistic update +
 *     Rollback bei API-Fehler. Triggert nach Erfolg `window`-Event
 *     `mappe:reorder`, der den Live-PDF-Iframe rechts neu laedt.
 *  3. Custom-Sections: anlegen, inline editieren, loeschen.
 *  4. Pin/Hide pro Item (LocalStorage, Org-Prefix). Versteckte Items
 *     werden ausgefiltert; ein Banner gibt sie wieder frei.
 *
 * Backend
 * -------
 *  - GET    /api/mappe/items                       — komplette Liste
 *  - POST   /api/mappe/items/reorder               — Reorder per ID-Liste
 *  - POST   /api/mappe/custom-section              — neuer Custom-Abschnitt
 *  - PUT    /api/mappe/custom-section/{id}         — Titel + Beschreibung
 *  - DELETE /api/mappe/custom-section/{id}         — Loeschen
 *
 * Tenant-Isolation laeuft am Backend ueber `ctx.org_id`; LocalStorage-Keys
 * tragen die aktive Org-ID im Suffix (siehe `orgKey`).
 */

import { useCallback, useEffect, useMemo, useState } from "react";

import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";

import { apiFetch, ApiRequestError, getActiveOrgId } from "@/lib/api";
import { Alert, Button, Card, Input, Spinner, Textarea } from "@/components/ui";

// ─── Typen ──────────────────────────────────────────────────────────────────

type SectionTyp = "standard" | "custom-section";

interface MappeItem {
  id: number;
  title: string;
  content_html: string;
  order_index: number;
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
  return item.section_typ === "custom-section";
}

function orgKey(suffix: string): string {
  const id = getActiveOrgId() ?? "global";
  return `mappe_${suffix}_${id}`;
}

function readNumberSet(key: string): Set<number> {
  if (typeof window === "undefined") return new Set();
  const raw = window.localStorage.getItem(key);
  if (!raw) return new Set();
  try {
    const arr = JSON.parse(raw) as unknown;
    if (Array.isArray(arr)) {
      return new Set(arr.filter((x): x is number => typeof x === "number"));
    }
  } catch {
    // ignore corrupt JSON
  }
  return new Set();
}

function writeNumberSet(key: string, value: Set<number>): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(key, JSON.stringify(Array.from(value).sort((a, b) => a - b)));
}

function notifyReorder(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent("mappe:reorder"));
}

// ─── Sortable Wrapper ───────────────────────────────────────────────────────

interface SortableItemProps {
  id: number;
  children: (handleProps: {
    attributes: ReturnType<typeof useSortable>["attributes"];
    listeners: ReturnType<typeof useSortable>["listeners"];
    isDragging: boolean;
  }) => React.ReactNode;
}

function SortableItem({ id, children }: SortableItemProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id });

  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.6 : 1,
  };

  return (
    <div ref={setNodeRef} style={style}>
      {children({ attributes, listeners, isDragging })}
    </div>
  );
}

// ─── DragHandle ─────────────────────────────────────────────────────────────

function DragHandle(props: {
  attributes: ReturnType<typeof useSortable>["attributes"];
  listeners: ReturnType<typeof useSortable>["listeners"];
}) {
  return (
    <button
      type="button"
      aria-label="Ziehen zum Sortieren"
      title="Ziehen zum Sortieren"
      style={{
        cursor: "grab",
        padding: "0.25rem 0.5rem",
        background: "transparent",
        border: "1px solid transparent",
        color: "#666",
        fontSize: "1.1rem",
        lineHeight: 1,
      }}
      {...props.attributes}
      {...props.listeners}
    >
      ⠿
    </button>
  );
}

// ─── ItemHeader (Pin/Hide-Toggles + Drag-Handle) ────────────────────────────

interface ItemHeaderProps {
  item: MappeItem;
  pinned: boolean;
  onTogglePin: (id: number) => void;
  onHide: (id: number) => void;
  dragAttributes: ReturnType<typeof useSortable>["attributes"];
  dragListeners: ReturnType<typeof useSortable>["listeners"];
  rightSlot?: React.ReactNode;
}

function ItemHeader({
  item,
  pinned,
  onTogglePin,
  onHide,
  dragAttributes,
  dragListeners,
  rightSlot,
}: ItemHeaderProps) {
  const title = item.custom_titel ?? item.title;
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.5rem",
        justifyContent: "space-between",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: "0.25rem", minWidth: 0 }}>
        <DragHandle attributes={dragAttributes} listeners={dragListeners} />
        <h3 style={{ margin: 0, fontSize: "1rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
          {title}
        </h3>
        {pinned && (
          <span title="Angeheftet" style={{ fontSize: "0.75rem", color: "#b45309" }}>
            (angeheftet)
          </span>
        )}
      </div>
      <div style={{ display: "flex", gap: "0.25rem", alignItems: "center" }}>
        <button
          type="button"
          onClick={() => onTogglePin(item.id)}
          title={pinned ? "Pin entfernen" : "Anheften"}
          aria-label={pinned ? "Pin entfernen" : "Anheften"}
          style={{
            background: "transparent",
            border: "1px solid #d4d4d8",
            borderRadius: 4,
            padding: "0.15rem 0.4rem",
            fontSize: "0.85rem",
            cursor: "pointer",
          }}
        >
          {pinned ? "★" : "☆"}
        </button>
        <button
          type="button"
          onClick={() => onHide(item.id)}
          title="Ausblenden"
          aria-label="Ausblenden"
          style={{
            background: "transparent",
            border: "1px solid #d4d4d8",
            borderRadius: 4,
            padding: "0.15rem 0.4rem",
            fontSize: "0.85rem",
            cursor: "pointer",
          }}
        >
          🙈
        </button>
        {rightSlot}
      </div>
    </div>
  );
}

// ─── CustomSectionBlock — Einzelne Custom-Section mit Inline-Edit ───────────

interface CustomSectionBlockProps {
  item: MappeItem;
  pinned: boolean;
  onTogglePin: (id: number) => void;
  onHide: (id: number) => void;
  onSaved: (updated: MappeItem) => void;
  onDeleted: (id: number) => void;
  dragAttributes: ReturnType<typeof useSortable>["attributes"];
  dragListeners: ReturnType<typeof useSortable>["listeners"];
}

function CustomSectionBlock({
  item,
  pinned,
  onTogglePin,
  onHide,
  onSaved,
  onDeleted,
  dragAttributes,
  dragListeners,
}: CustomSectionBlockProps) {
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
      notifyReorder();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setSaving(false);
    }
  }, [item.id, titel, beschreibung, onSaved]);

  const remove = useCallback(async () => {
    if (!window.confirm("Diesen Abschnitt wirklich löschen?")) return;
    setSaving(true);
    setError(null);
    try {
      await apiFetch(`/api/mappe/custom-section/${item.id}`, { method: "DELETE" });
      onDeleted(item.id);
      notifyReorder();
    } catch (err) {
      setError(friendlyError(err));
      setSaving(false);
    }
  }, [item.id, onDeleted]);

  return (
    <Card>
      <div style={{ padding: "1rem" }}>
        <ItemHeader
          item={item}
          pinned={pinned}
          onTogglePin={onTogglePin}
          onHide={onHide}
          dragAttributes={dragAttributes}
          dragListeners={dragListeners}
          rightSlot={
            !editing ? (
              <>
                <Button variant="secondary" onClick={() => setEditing(true)} disabled={saving}>
                  Bearbeiten
                </Button>
                <Button variant="danger" onClick={remove} disabled={saving}>
                  Löschen
                </Button>
              </>
            ) : null
          }
        />
        {!editing ? (
          (item.custom_beschreibung ?? item.content_html) ? (
            <div
              style={{ marginTop: "0.5rem" }}
              // Beschreibung wird server-seitig durch sanitize_template_html
              // gefiltert (Allowlist) — kein zusaetzlicher Client-Sanitizer noetig.
              dangerouslySetInnerHTML={{
                __html: item.custom_beschreibung ?? item.content_html ?? "",
              }}
            />
          ) : (
            <p style={{ color: "var(--muted, #666)", marginTop: "0.5rem" }}>
              Keine Beschreibung hinterlegt.
            </p>
          )
        ) : (
          <div style={{ marginTop: "0.5rem" }}>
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
          </div>
        )}
      </div>
    </Card>
  );
}

// ─── StandardItemBlock — Readonly-Anzeige fuer atlas-gebundene Items ────────

interface StandardItemBlockProps {
  item: MappeItem;
  pinned: boolean;
  onTogglePin: (id: number) => void;
  onHide: (id: number) => void;
  dragAttributes: ReturnType<typeof useSortable>["attributes"];
  dragListeners: ReturnType<typeof useSortable>["listeners"];
}

function StandardItemBlock({
  item,
  pinned,
  onTogglePin,
  onHide,
  dragAttributes,
  dragListeners,
}: StandardItemBlockProps) {
  return (
    <Card>
      <div style={{ padding: "1rem" }}>
        <ItemHeader
          item={item}
          pinned={pinned}
          onTogglePin={onTogglePin}
          onHide={onHide}
          dragAttributes={dragAttributes}
          dragListeners={dragListeners}
        />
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
      notifyReorder();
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
          placeholder="<p>Hier können Sie Hinweise für den MD ergänzen.</p>"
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
  const [pinned, setPinned] = useState<Set<number>>(new Set());
  const [hidden, setHidden] = useState<Set<number>>(new Set());
  const [showHidden, setShowHidden] = useState(false);
  const [reorderError, setReorderError] = useState<string | null>(null);

  // LocalStorage-Hydration nach Mount (orgKey braucht localStorage).
  useEffect(() => {
    setPinned(readNumberSet(orgKey("pinned")));
    setHidden(readNumberSet(orgKey("hidden")));
  }, []);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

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
    void reload();
  }, [reload]);

  const togglePin = useCallback((id: number) => {
    setPinned((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      writeNumberSet(orgKey("pinned"), next);
      return next;
    });
  }, []);

  const hideItem = useCallback((id: number) => {
    setHidden((prev) => {
      const next = new Set(prev);
      next.add(id);
      writeNumberSet(orgKey("hidden"), next);
      return next;
    });
  }, []);

  const unhideAll = useCallback(() => {
    setHidden(() => {
      const empty = new Set<number>();
      writeNumberSet(orgKey("hidden"), empty);
      return empty;
    });
    setShowHidden(false);
  }, []);

  const onCreated = useCallback((created: MappeItem) => {
    setItems((prev) => (prev ? [...prev, created] : [created]));
  }, []);

  const onSaved = useCallback((updated: MappeItem) => {
    setItems((prev) =>
      prev ? prev.map((it) => (it.id === updated.id ? updated : it)) : prev,
    );
  }, []);

  const onDeleted = useCallback((id: number) => {
    setItems((prev) => (prev ? prev.filter((it) => it.id !== id) : prev));
  }, []);

  // Drag-End: optimistic update, dann Reorder posten. Rollback bei Fehler.
  const handleDragEnd = useCallback(
    async (event: DragEndEvent) => {
      const { active, over } = event;
      if (!over || active.id === over.id || !items) return;

      const oldIndex = items.findIndex((it) => it.id === Number(active.id));
      const newIndex = items.findIndex((it) => it.id === Number(over.id));
      if (oldIndex < 0 || newIndex < 0) return;

      const reordered = arrayMove(items, oldIndex, newIndex);
      const previous = items;
      setItems(reordered);
      setReorderError(null);

      try {
        const refreshed = await apiFetch<MappeItem[]>("/api/mappe/items/reorder", {
          method: "POST",
          body: JSON.stringify({ item_ids: reordered.map((it) => it.id) }),
        });
        setItems(refreshed);
        notifyReorder();
      } catch (err) {
        setItems(previous);
        setReorderError(friendlyError(err));
      }
    },
    [items],
  );

  // Sichtbare Items: pinned zuerst, dann der Rest. Versteckte ausgefiltert
  // (ausser showHidden).
  const visibleItems = useMemo(() => {
    if (!items) return [];
    const filtered = showHidden ? items : items.filter((it) => !hidden.has(it.id));
    const pinnedList = filtered.filter((it) => pinned.has(it.id));
    const restList = filtered.filter((it) => !pinned.has(it.id));
    return [...pinnedList, ...restList];
  }, [items, hidden, pinned, showHidden]);

  if (items === null && !error) {
    return <Spinner />;
  }
  if (error) {
    return <Alert tone="error">Konnte Mappen-Items nicht laden: {error}</Alert>;
  }

  const hiddenCount = hidden.size;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      {reorderError && (
        <Alert tone="error">Reorder fehlgeschlagen: {reorderError}</Alert>
      )}
      {hiddenCount > 0 && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "0.5rem",
            background: "#fef3c7",
            border: "1px solid #fcd34d",
            borderRadius: 4,
            padding: "0.5rem 0.75rem",
            fontSize: "0.85rem",
          }}
        >
          <span>
            {hiddenCount} {hiddenCount === 1 ? "Item ist" : "Items sind"} versteckt.
          </span>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setShowHidden((v) => !v)}
            >
              {showHidden ? "Wieder ausblenden" : "Alle anzeigen"}
            </Button>
            <Button variant="secondary" size="sm" onClick={unhideAll}>
              Alle einblenden
            </Button>
          </div>
        </div>
      )}

      {/* Ehrlicher Leer-Zustand statt weißer Fläche (R16-Design D3-1): die
          Mappe selbst folgt der QPR-Soll-Struktur — hier kuratiert man nur
          Reihenfolge + eigene Abschnitte. */}
      {visibleItems.length === 0 && hiddenCount === 0 && (
        <div
          style={{
            border: "1px dashed var(--color, #cbd5e1)",
            borderRadius: 12,
            padding: "1.5rem",
            background: "#F8FAFC",
            fontSize: "0.9rem",
            color: "#475569",
            lineHeight: 1.65,
          }}
        >
          <strong style={{ color: "#0E3A4F" }}>
            Ihre Mappe folgt automatisch der QPR-Soll-Struktur.
          </strong>{" "}
          Welche Pflicht-Slots bereits belegt sind, sehen Sie in der{" "}
          <a href="/dokumente?tab=mappe" style={{ color: "#2471A3", fontWeight: 600 }}>
            Slot-Abdeckung
          </a>
          . Hier können Sie zusätzlich eigene Abschnitte anlegen (z.&nbsp;B.
          Leitbild, Hausordnung) und die Reihenfolge der Mappe ordnen — die
          Live-Vorschau rechts zeigt immer den aktuellen Stand.
        </div>
      )}

      <DndContext
        sensors={sensors}
        collisionDetection={closestCenter}
        onDragEnd={handleDragEnd}
      >
        <SortableContext
          items={visibleItems.map((it) => it.id)}
          strategy={verticalListSortingStrategy}
        >
          {visibleItems.map((item) => (
            <SortableItem key={item.id} id={item.id}>
              {({ attributes, listeners }) =>
                isCustom(item) ? (
                  <CustomSectionBlock
                    item={item}
                    pinned={pinned.has(item.id)}
                    onTogglePin={togglePin}
                    onHide={hideItem}
                    onSaved={onSaved}
                    onDeleted={onDeleted}
                    dragAttributes={attributes}
                    dragListeners={listeners}
                  />
                ) : (
                  <StandardItemBlock
                    item={item}
                    pinned={pinned.has(item.id)}
                    onTogglePin={togglePin}
                    onHide={hideItem}
                    dragAttributes={attributes}
                    dragListeners={listeners}
                  />
                )
              }
            </SortableItem>
          ))}
        </SortableContext>
      </DndContext>

      {!readOnly && <NewCustomSectionForm onCreated={onCreated} />}
    </div>
  );
}
