"use client";

/**
 * AcceptanceChecklist — Kreis-Icons mit Haken fuer die Akzeptanzkriterien
 * einer Research-Frage.
 *
 * Backend liefert ``akzeptanzkriterien`` aktuell als Freitext (Markdown-aehnliche
 * Liste). Wir parsen die Zeilen zu Items: Eine Zeile wird als "done" markiert,
 * wenn sie mit ``[x]``/``[X]``/``✓`` beginnt, sonst als "open". Bei Fehlen
 * jeglicher Markierung sind alle Items "open".
 */

interface ParsedItem {
  label: string;
  done: boolean;
}

interface Props {
  /** Roh-Freitext aus ``ResearchQuestionDetail.akzeptanzkriterien``. */
  text: string | null | undefined;
}

const BULLET_PREFIX = /^\s*(?:[-*+]|\d+\.)\s+/;
const DONE_PREFIX = /^\s*(?:\[\s*[xX]\s*\]|✓|✅)\s*/;
const OPEN_PREFIX = /^\s*(?:\[\s*\]|☐|\(\s*\))\s*/;

function parse(text: string): ParsedItem[] {
  const items: ParsedItem[] = [];
  for (const rawLine of text.split("\n")) {
    let line = rawLine.replace(/\r$/, "").trim();
    if (line.length === 0) continue;
    line = line.replace(BULLET_PREFIX, "");
    let done = false;
    if (DONE_PREFIX.test(line)) {
      done = true;
      line = line.replace(DONE_PREFIX, "");
    } else if (OPEN_PREFIX.test(line)) {
      line = line.replace(OPEN_PREFIX, "");
    }
    if (line.length === 0) continue;
    items.push({ label: line, done });
  }
  return items;
}

export function AcceptanceChecklist({ text }: Props) {
  if (!text || text.trim().length === 0) {
    return (
      <p className="text-xs italic text-gray-400">
        Keine Akzeptanzkriterien hinterlegt.
      </p>
    );
  }
  const items = parse(text);
  if (items.length === 0) {
    return (
      <p className="text-xs italic text-gray-400">
        Akzeptanzkriterien-Text leer nach Parsing.
      </p>
    );
  }
  return (
    <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
      {items.map((it, i) => (
        <li
          key={i}
          className={
            "flex items-start gap-2.5 text-sm leading-snug " +
            (it.done ? "text-gray-500" : "text-gray-800")
          }
        >
          <span
            aria-hidden="true"
            className={
              "mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border text-[12px] " +
              (it.done
                ? "border-green-600 bg-green-600 text-white"
                : "border-gray-400 bg-white text-transparent")
            }
          >
            {it.done ? "✓" : ""}
          </span>
          <span className={it.done ? "line-through decoration-gray-400" : undefined}>
            {it.label}
          </span>
        </li>
      ))}
    </ul>
  );
}
