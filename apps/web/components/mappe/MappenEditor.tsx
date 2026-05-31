"use client";

/**
 * MappenEditor — Drag-and-Drop-Reorder fuer Mappen-Items (Issue #269).
 *
 * Verwendet @dnd-kit/core + @dnd-kit/sortable. Pro Reorder wird die Liste
 * SOFORT lokal aktualisiert (optimistic update) und parallel ein
 * POST /api/mappe/items/reorder ausgeloest. Bei Fehler rollen wir auf die
 * letzte vom Server bekannte Reihenfolge zurueck und zeigen eine Fehler-
 * Meldung.
 *
 * Tenant-Isolation
 * ----------------
 * Diese Komponente kennt die org_id NICHT. Sie ist allein ueber die
 * Cookie-Session an die Backend-API gebunden, die ``ctx.org_id`` aus der
 * Server-Session liest. So kann der Client weder durch URL-Manipulation
 * noch durch Body-Override eine fremde Org adressieren.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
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

export interface MappeItem {
  id: number;
  title: string;
  content_html: string;
  order_index: number;
}

export interface MappenEditorProps {
  /**
   * Optionaler initialer Datenbestand (z. B. SSR-prefetched). Wenn nicht
   * gesetzt, laedt die Komponente die Liste selbst per GET.
   */
  initialItems?: MappeItem[];
  /**
   * Optionaler Fetcher (Test-Injection). Default: ``fetch`` mit credentials.
   */
  apiFetch?: typeof fetch;
}

type LoadState = "idle" | "loading" | "ready" | "error";

const ITEMS_URL = "/api/mappe/items";
const REORDER_URL = "/api/mappe/items/reorder";


function SortableRow({ item }: { item: MappeItem }) {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: item.id });

  // CSS-Transform fuer das Drag-Visuelle. Tailwind nicht zwingend; wir
  // setzen Minimal-Styles inline, damit die Komponente in jeder Seite
  // ohne weitere Konfiguration funktioniert.
  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.6 : 1,
    cursor: "grab",
    border: "1px solid #e5e7eb",
    borderRadius: 6,
    padding: "0.75rem 1rem",
    background: "white",
    display: "flex",
    alignItems: "center",
    gap: "0.75rem",
    marginBottom: "0.5rem",
  };

  return (
    <li
      ref={setNodeRef}
      style={style}
      // data-testid macht die Reihenfolge im E2E pruefbar.
      data-testid="mappe-item"
      data-item-id={item.id}
      {...attributes}
      {...listeners}
    >
      <span aria-hidden style={{ color: "#9ca3af", fontSize: "1.25rem" }}>
        ⋮⋮
      </span>
      <span style={{ flex: 1 }}>{item.title}</span>
    </li>
  );
}


export function MappenEditor({ initialItems, apiFetch }: MappenEditorProps) {
  const fetcher = apiFetch ?? fetch;

  const [items, setItems] = useState<MappeItem[]>(initialItems ?? []);
  const [state, setState] = useState<LoadState>(
    initialItems ? "ready" : "idle",
  );
  const [error, setError] = useState<string | null>(null);

  // Letzter vom Server bestaetigter Stand — Quelle fuer Rollback bei
  // Reorder-Fehlern. Wir koennen das nicht aus dem React-State ableiten,
  // weil ``setItems`` fuer das Optimistic Update bereits den neuen Stand
  // halten muss, bevor der Server geantwortet hat.
  const lastConfirmedRef = useRef<MappeItem[]>(initialItems ?? []);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      // 5px Bewegungs-Schwelle, damit normales Klicken nicht versehentlich
      // einen Drag startet (Accessibility/UX).
      activationConstraint: { distance: 5 },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    }),
  );

  const loadItems = useCallback(async () => {
    setState("loading");
    setError(null);
    try {
      const r = await fetcher(ITEMS_URL, { credentials: "include" });
      if (!r.ok) throw new Error(`GET ${r.status}`);
      const data: MappeItem[] = await r.json();
      setItems(data);
      lastConfirmedRef.current = data;
      setState("ready");
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Mappen-Items konnten nicht geladen werden.",
      );
      setState("error");
    }
  }, [fetcher]);

  useEffect(() => {
    if (initialItems === undefined) {
      void loadItems();
    }
  }, [initialItems, loadItems]);

  const handleDragEnd = useCallback(
    async (event: DragEndEvent) => {
      const { active, over } = event;
      if (!over || active.id === over.id) return;

      const oldIndex = items.findIndex((it) => it.id === active.id);
      const newIndex = items.findIndex((it) => it.id === over.id);
      if (oldIndex < 0 || newIndex < 0) return;

      const optimistic = arrayMove(items, oldIndex, newIndex).map(
        (it, idx) => ({ ...it, order_index: idx }),
      );

      // 1) Optimistic update — UI reagiert SOFORT.
      setItems(optimistic);

      // 2) Server-Roundtrip.
      try {
        const r = await fetcher(REORDER_URL, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            item_ids: optimistic.map((it) => it.id),
          }),
        });
        if (!r.ok) {
          throw new Error(
            r.status === 422
              ? "Reorder vom Server abgelehnt (Datenstand veraltet)."
              : `Reorder fehlgeschlagen (${r.status}).`,
          );
        }
        const confirmed: MappeItem[] = await r.json();
        setItems(confirmed);
        lastConfirmedRef.current = confirmed;
        setError(null);
      } catch (e) {
        // 3) Rollback auf den letzten bestaetigten Stand.
        setItems(lastConfirmedRef.current);
        setError(
          e instanceof Error
            ? e.message
            : "Reorder fehlgeschlagen — bitte erneut versuchen.",
        );
      }
    },
    [items, fetcher],
  );

  if (state === "loading" || state === "idle") {
    return <p>Lade Mappen-Items…</p>;
  }

  if (state === "error" && items.length === 0) {
    return (
      <div role="alert" style={{ color: "#b91c1c" }}>
        {error}
        <button
          type="button"
          onClick={() => void loadItems()}
          style={{ marginLeft: "0.75rem" }}
        >
          Erneut laden
        </button>
      </div>
    );
  }

  return (
    <div>
      {error ? (
        <div
          role="alert"
          style={{
            color: "#b91c1c",
            background: "#fef2f2",
            padding: "0.5rem 0.75rem",
            borderRadius: 6,
            marginBottom: "0.75rem",
          }}
        >
          {error}
        </div>
      ) : null}

      <DndContext
        sensors={sensors}
        collisionDetection={closestCenter}
        onDragEnd={handleDragEnd}
      >
        <SortableContext
          items={items.map((it) => it.id)}
          strategy={verticalListSortingStrategy}
        >
          <ul
            data-testid="mappe-items-list"
            style={{ listStyle: "none", padding: 0, margin: 0 }}
          >
            {items.map((it) => (
              <SortableRow key={it.id} item={it} />
            ))}
          </ul>
        </SortableContext>
      </DndContext>

      {items.length === 0 ? (
        <p style={{ color: "#6b7280" }}>
          Noch keine Mappen-Items angelegt.
        </p>
      ) : null}
    </div>
  );
}

export default MappenEditor;
