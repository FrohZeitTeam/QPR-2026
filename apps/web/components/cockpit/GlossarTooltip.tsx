"use client";

/**
 * GlossarTooltip — Tooltip-Wrapper fuer Atlas-Fachbegriffe (Issue #69).
 *
 * Quelle der Begriffe: GET /api/atlas/glossar (siehe app/services/atlas_glossar.py).
 * Das Glossar wird einmal pro Cockpit-Mount geladen und im Memory gecached.
 *
 * Zwei Verwendungs-Pattern:
 *
 *   1) Direkte Komponente — fuer einzelne Begriffe im Markup:
 *
 *      <GlossarTooltip term="KRINKO">KRINKO</GlossarTooltip>
 *
 *   2) Auto-Detection ueber `data-glossar-term`-Attribut — fuer ganze Bereiche:
 *
 *      <GlossarRegion>
 *        <p>Der <span data-glossar-term="MDK">MDK</span>-Bericht ...</p>
 *      </GlossarRegion>
 *
 * Die Komponente verwendet bewusst nativen `title`-Tooltip + CSS-dotted-underline,
 * damit keine externe Tooltip-Lib (Radix/etc.) noetig ist und Screenreader die
 * Definition als accessible-description ausgeben (aria-describedby).
 */

import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type PropsWithChildren,
  type ReactNode,
} from "react";

export type GlossarEntry = {
  term: string;
  definition: string;
  source_pflicht_id: string | null;
};

const GLOSSAR_ENDPOINT = "/api/atlas/glossar";

let _cache: GlossarEntry[] | null = null;
let _inFlight: Promise<GlossarEntry[]> | null = null;

async function fetchGlossar(): Promise<GlossarEntry[]> {
  if (_cache) return _cache;
  if (_inFlight) return _inFlight;
  _inFlight = fetch(GLOSSAR_ENDPOINT, { credentials: "include" })
    .then((r) => (r.ok ? r.json() : []))
    .then((data: GlossarEntry[]) => {
      _cache = Array.isArray(data) ? data : [];
      _inFlight = null;
      return _cache;
    })
    .catch(() => {
      _inFlight = null;
      return [];
    });
  return _inFlight;
}

/** Hook fuer den Glossar-Index (Map term->definition). */
export function useGlossar(): Map<string, GlossarEntry> {
  const [entries, setEntries] = useState<GlossarEntry[]>(_cache ?? []);

  useEffect(() => {
    let active = true;
    fetchGlossar().then((data) => {
      if (active) setEntries(data);
    });
    return () => {
      active = false;
    };
  }, []);

  return useMemo(() => {
    const m = new Map<string, GlossarEntry>();
    for (const e of entries) {
      m.set(e.term.toLowerCase(), e);
    }
    return m;
  }, [entries]);
}

type GlossarTooltipProps = PropsWithChildren<{
  /**
   * Begriff, der im Glossar nachgeschlagen werden soll.
   * Wenn nicht gesetzt, wird `children` als String genutzt.
   */
  term?: string;
  /** Manuelle Definition (ueberschreibt Glossar-Lookup). */
  definition?: string;
  className?: string;
}>;

/**
 * Rendert children mit dotted-underline und nativem Tooltip aus dem Atlas-Glossar.
 * Wenn der Begriff nicht im Glossar steht, rendert die Komponente die children
 * unveraendert ohne visuelle Anzeichen (graceful fallback).
 */
export function GlossarTooltip({
  term,
  definition,
  className,
  children,
}: GlossarTooltipProps) {
  const glossar = useGlossar();
  const lookupKey = (
    term ??
    (typeof children === "string" ? children : "")
  )
    .trim()
    .toLowerCase();

  const entry = definition
    ? { term: term ?? "", definition, source_pflicht_id: null }
    : glossar.get(lookupKey);

  if (!entry) {
    return <>{children}</>;
  }

  return (
    <span
      title={entry.definition}
      data-glossar-term={entry.term}
      aria-label={`${entry.term}: ${entry.definition}`}
      className={
        className ??
        "underline decoration-dotted decoration-slate-400 underline-offset-2 cursor-help"
      }
    >
      {children}
    </span>
  );
}

/**
 * Container, der innerhalb seines Subtree alle Elemente mit
 * `data-glossar-term="..."` automatisch mit Tooltip-Text aus dem Atlas
 * versorgt. Bestehende `title`-Attribute werden NICHT ueberschrieben.
 */
export function GlossarRegion({ children }: { children: ReactNode }) {
  const glossar = useGlossar();
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const root = ref.current;
    if (!root || glossar.size === 0) return;
    const nodes = root.querySelectorAll<HTMLElement>("[data-glossar-term]");
    nodes.forEach((node) => {
      const t = (node.getAttribute("data-glossar-term") || "").trim().toLowerCase();
      const entry = glossar.get(t);
      if (!entry) return;
      if (!node.getAttribute("title")) {
        node.setAttribute("title", entry.definition);
      }
      if (!node.getAttribute("aria-label")) {
        node.setAttribute("aria-label", `${entry.term}: ${entry.definition}`);
      }
      if (!node.classList.contains("glossar-term")) {
        node.classList.add(
          "glossar-term",
          "underline",
          "decoration-dotted",
          "decoration-slate-400",
          "underline-offset-2",
          "cursor-help",
        );
      }
    });
  }, [glossar, children]);

  return <div ref={ref}>{children}</div>;
}

export default GlossarTooltip;
