"use client";

/**
 * TemplateDraftEditor — Tiptap-Foundation (Issue #263).
 *
 * Wrapt @tiptap/react mit StarterKit + Link und gibt Toolbar + Save-Status.
 * Auto-Save: debounce 1500 ms gegen ueber onSave injizierten Backend-PUT.
 *
 * Tenant-Isolation: org_id wird vom Backend NIE aus dem Body gelesen — die
 * Save-URL `/api/cockpit/document-drafts/{template_key}` ist allein ueber
 * den Session-Cookie org-gebunden. Diese Komponente kennt org_id NICHT.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Link from "@tiptap/extension-link";

export interface TemplateDraftEditorProps {
  /** Initialer HTML-Content (z. B. aus GET /document-drafts/{key}). */
  initialHtml: string;
  /**
   * Wird mit dem aktuellen HTML aufgerufen, wenn der User 1500 ms lang
   * nichts mehr getippt hat. Sollte das PUT auf das Backend ausloesen.
   */
  onSave: (html: string) => Promise<void>;
  /** Debounce-Fenster in ms (Default 1500). */
  debounceMs?: number;
  /** Optional: read-only-Modus (deaktiviert Toolbar + Editor). */
  readOnly?: boolean;
  /** Optional: Klassen fuer den Editor-Container. */
  className?: string;
}

type SaveStatus = "idle" | "dirty" | "saving" | "saved" | "error";

export function TemplateDraftEditor({
  initialHtml,
  onSave,
  debounceMs = 1500,
  readOnly = false,
  className,
}: TemplateDraftEditorProps) {
  const [status, setStatus] = useState<SaveStatus>("idle");
  const [lastSavedAt, setLastSavedAt] = useState<Date | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // onSave-Ref, damit der Debounce-Timer nicht bei jeder Parent-Render kippt.
  const onSaveRef = useRef(onSave);
  useEffect(() => {
    onSaveRef.current = onSave;
  }, [onSave]);

  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingHtmlRef = useRef<string | null>(null);
  // Letzter erfolgreich gespeicherter Inhalt — verhindert doppelte PUTs bei
  // identischem Content (z. B. Cursorbewegungen ohne echte Mutation).
  const lastSavedHtmlRef = useRef<string>(initialHtml);

  const flushSave = useCallback(async () => {
    const html = pendingHtmlRef.current;
    if (html === null) return;
    if (html === lastSavedHtmlRef.current) {
      setStatus("saved");
      return;
    }
    setStatus("saving");
    setErrorMsg(null);
    try {
      await onSaveRef.current(html);
      lastSavedHtmlRef.current = html;
      setLastSavedAt(new Date());
      setStatus("saved");
    } catch (err) {
      setStatus("error");
      setErrorMsg(err instanceof Error ? err.message : "Speichern fehlgeschlagen");
    }
  }, []);

  const scheduleSave = useCallback(
    (html: string) => {
      pendingHtmlRef.current = html;
      setStatus("dirty");
      if (timerRef.current) clearTimeout(timerRef.current);
      timerRef.current = setTimeout(() => {
        timerRef.current = null;
        void flushSave();
      }, debounceMs);
    },
    [debounceMs, flushSave],
  );

  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        // StarterKit beinhaltet bereits H1/H2/H3 via Heading-Extension —
        // wir limitieren auf die drei Level, die im UI in der Toolbar sind.
        heading: { levels: [1, 2, 3] },
      }),
      Link.configure({
        openOnClick: false,
        autolink: true,
        HTMLAttributes: { rel: "noopener noreferrer nofollow", target: "_blank" },
      }),
    ],
    content: initialHtml,
    editable: !readOnly,
    // Next.js 16 / React 19: SSR sicher ausschalten, sonst Hydration-Mismatch.
    immediatelyRender: false,
    onUpdate: ({ editor }) => {
      scheduleSave(editor.getHTML());
    },
  });

  // initialHtml ueberschreibt den Editor nur, wenn er noch nicht editiert hat.
  // (Verhindert, dass ein spaeter eintreffender Server-Snapshot die Eingaben killt.)
  useEffect(() => {
    if (!editor) return;
    if (pendingHtmlRef.current === null && editor.getHTML() !== initialHtml) {
      editor.commands.setContent(initialHtml, { emitUpdate: false });
      lastSavedHtmlRef.current = initialHtml;
    }
  }, [editor, initialHtml]);

  // Cleanup: anstehenden Timer + sofortiges Flush beim Unmount.
  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
        // Best-effort: unsaved-Inhalte beim Unmount noch wegschreiben.
        void flushSave();
      }
    };
  }, [flushSave]);

  return (
    <div className={["qpr-template-draft-editor", className ?? ""].join(" ")}>
      <Toolbar editor={editor} disabled={readOnly} />
      <EditorContent
        editor={editor}
        className="qpr-prose min-h-[16rem] rounded-md border border-slate-200 bg-white p-4 focus-within:border-slate-400"
      />
      <SaveStatusLabel status={status} lastSavedAt={lastSavedAt} errorMsg={errorMsg} />
    </div>
  );
}

// ─── Toolbar ─────────────────────────────────────────────────────────────────

interface ToolbarProps {
  editor: Editor | null;
  disabled?: boolean;
}

function Toolbar({ editor, disabled }: ToolbarProps) {
  if (!editor) {
    return <div className="h-10 animate-pulse rounded-md bg-slate-100" aria-hidden />;
  }

  const btn = (
    label: string,
    isActive: boolean,
    onClick: () => void,
    title: string,
  ) => (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-pressed={isActive}
      title={title}
      className={[
        "rounded-md border px-2 py-1 text-sm",
        isActive
          ? "border-slate-800 bg-slate-800 text-white"
          : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50",
        disabled ? "cursor-not-allowed opacity-50" : "",
      ].join(" ")}
    >
      {label}
    </button>
  );

  const askLink = () => {
    const previous = editor.getAttributes("link").href as string | undefined;
    const url = window.prompt("Link-URL", previous ?? "https://");
    if (url === null) return; // Abbrechen
    if (url === "") {
      editor.chain().focus().extendMarkRange("link").unsetLink().run();
      return;
    }
    editor
      .chain()
      .focus()
      .extendMarkRange("link")
      .setLink({ href: url })
      .run();
  };

  return (
    <div className="mb-2 flex flex-wrap items-center gap-1" role="toolbar" aria-label="Editor-Format">
      {btn(
        "H1",
        editor.isActive("heading", { level: 1 }),
        () => editor.chain().focus().toggleHeading({ level: 1 }).run(),
        "Ueberschrift 1",
      )}
      {btn(
        "H2",
        editor.isActive("heading", { level: 2 }),
        () => editor.chain().focus().toggleHeading({ level: 2 }).run(),
        "Ueberschrift 2",
      )}
      {btn(
        "H3",
        editor.isActive("heading", { level: 3 }),
        () => editor.chain().focus().toggleHeading({ level: 3 }).run(),
        "Ueberschrift 3",
      )}
      <span className="mx-1 h-5 w-px bg-slate-300" aria-hidden />
      {btn(
        "B",
        editor.isActive("bold"),
        () => editor.chain().focus().toggleBold().run(),
        "Fett",
      )}
      {btn(
        "I",
        editor.isActive("italic"),
        () => editor.chain().focus().toggleItalic().run(),
        "Kursiv",
      )}
      <span className="mx-1 h-5 w-px bg-slate-300" aria-hidden />
      {btn(
        "• Liste",
        editor.isActive("bulletList"),
        () => editor.chain().focus().toggleBulletList().run(),
        "Aufzaehlung",
      )}
      {btn(
        "1. Liste",
        editor.isActive("orderedList"),
        () => editor.chain().focus().toggleOrderedList().run(),
        "Nummerierte Liste",
      )}
      <span className="mx-1 h-5 w-px bg-slate-300" aria-hidden />
      {btn("Link", editor.isActive("link"), askLink, "Link einfuegen/entfernen")}
    </div>
  );
}

// ─── Save-Status-Label ───────────────────────────────────────────────────────

interface SaveStatusLabelProps {
  status: SaveStatus;
  lastSavedAt: Date | null;
  errorMsg: string | null;
}

function SaveStatusLabel({ status, lastSavedAt, errorMsg }: SaveStatusLabelProps) {
  const label = useMemo(() => {
    switch (status) {
      case "idle":
        return "Bereit";
      case "dirty":
        return "Aenderungen werden gespeichert ...";
      case "saving":
        return "Speichert ...";
      case "saved":
        return lastSavedAt
          ? `Gespeichert um ${lastSavedAt.toLocaleTimeString()}`
          : "Gespeichert";
      case "error":
        return `Fehler: ${errorMsg ?? "unbekannt"}`;
    }
  }, [status, lastSavedAt, errorMsg]);

  const color =
    status === "error"
      ? "text-red-600"
      : status === "saved"
      ? "text-green-700"
      : "text-slate-500";

  return (
    <div
      className={["mt-2 text-xs", color].join(" ")}
      role="status"
      aria-live="polite"
      data-testid="draft-save-status"
    >
      {label}
    </div>
  );
}
