"use client";

/**
 * TiptapEditor — Container, der Variablen-Chip-Node + Slash-Selector
 * verbindet (Issue #265).
 *
 * Aktueller Status: Tiptap-Runtime ist noch nicht im Bundle. Diese Komponente
 * liefert die UX-Skelette (Slash-Trigger, Selector, Resolver-Wiring) und
 * fungiert als Integrations-Schnittpunkt. Sobald `@tiptap/react` installiert
 * ist, wird das `<textarea>` durch `<EditorContent />` und die Insertion durch
 * `editor.chain().focus().insertContent({ type: "variableChip", attrs })` ersetzt.
 *
 * Tenant-Isolation: `ctx.org_id` muss vom Aufrufer aus dem Auth-Kontext
 * stammen (NIE body/path) — konsistent zum Backend-Pattern.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  buildVariableChipSpec,
  type VariableChipAttrs,
} from "./VariableChipNode";
import { VariableSelector } from "./VariableSelector";
import {
  isMissing,
  resolve,
  type ResolveContext,
  type VariableKey,
} from "@/lib/document-variables";
import { logger } from "@/lib/logger";

export interface TiptapEditorProps {
  value: string;
  onChange: (next: string) => void;
  ctx: ResolveContext;
  placeholder?: string;
}

interface SelectorState {
  open: boolean;
  query: string;
  anchor?: { top: number; left: number };
  /** Position des `/` im aktuellen Textarea-Value, damit wir es ersetzen koennen. */
  triggerPos: number;
}

const INITIAL: SelectorState = { open: false, query: "", triggerPos: -1 };

export function TiptapEditor({
  value,
  onChange,
  ctx,
  placeholder,
}: TiptapEditorProps) {
  const taRef = useRef<HTMLTextAreaElement>(null);
  const [selector, setSelector] = useState<SelectorState>(INITIAL);

  // Spec einmalig instanziieren — kostenlos, ohne Tiptap-Runtime.
  const chipSpec = useMemo(() => buildVariableChipSpec(), []);

  const buildAttrs = useCallback(
    (key: VariableKey): VariableChipAttrs => ({
      key,
      value: resolve(key, ctx),
      missing: isMissing(key, ctx),
    }),
    [ctx],
  );

  const onTextareaChange = useCallback(
    (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      const next = e.target.value;
      onChange(next);

      // Slash-Trigger: zuletzt eingetippter Block `/<woerter>` ohne Whitespace.
      const caret = e.target.selectionStart ?? next.length;
      const before = next.slice(0, caret);
      const match = /(^|\s)\/([\w.\-]*)$/.exec(before);
      if (match) {
        const triggerPos = caret - match[2].length - 1; // index des '/'
        setSelector({
          open: true,
          query: match[2],
          triggerPos,
          anchor: anchorFromTextarea(e.target),
        });
      } else if (selector.open) {
        setSelector(INITIAL);
      }
    },
    [onChange, selector.open],
  );

  const insertChip = useCallback(
    (key: VariableKey) => {
      const attrs = buildAttrs(key);
      // Token-Form, die der Backend-Render auch im Plaintext-Modus parsen kann.
      const token = `{{${attrs.key}}}`;
      const ta = taRef.current;
      if (!ta) return;
      const cur = ta.value;
      const start =
        selector.triggerPos >= 0 ? selector.triggerPos : ta.selectionStart ?? cur.length;
      // Ende: aktuelle Caret-Position (nach dem getippten Query-Text).
      const end = ta.selectionStart ?? start;
      const next = cur.slice(0, start) + token + cur.slice(end);
      onChange(next);
      setSelector(INITIAL);
      // Caret hinter den eingefuegten Token setzen (best-effort).
      requestAnimationFrame(() => {
        if (!taRef.current) return;
        const pos = start + token.length;
        taRef.current.focus();
        taRef.current.setSelectionRange(pos, pos);
      });
    },
    [buildAttrs, onChange, selector.triggerPos],
  );

  // Sicherstellen, dass der Spec-Name stabil bleibt (Regressions-Sentinel).
  useEffect(() => {
    if (chipSpec.name !== "variableChip") {
      // istanbul ignore next
      logger.warn("VariableChipNode name drift:", chipSpec.name);
    }
  }, [chipSpec]);

  return (
    <div className="qpr-tiptap-editor">
      <textarea
        ref={taRef}
        value={value}
        onChange={onTextareaChange}
        placeholder={placeholder ?? "Text eingeben — '/' fuer Variablen"}
        className="min-h-[12rem] w-full rounded-md border border-slate-200 p-3 font-mono text-sm"
      />
      <VariableSelector
        open={selector.open}
        anchor={selector.anchor}
        query={selector.query}
        onInsert={insertChip}
        onClose={() => setSelector(INITIAL)}
      />
    </div>
  );
}

function anchorFromTextarea(
  ta: HTMLTextAreaElement,
): { top: number; left: number } {
  const r = ta.getBoundingClientRect();
  // Heuristik bis Tiptap eingebunden ist: unter dem Textarea-Anfang ankern.
  return { top: r.top + 24, left: r.left + 12 };
}
