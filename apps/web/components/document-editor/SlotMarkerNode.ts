/**
 * SlotMarkerNode — Tiptap Custom Node fuer eigene Absatz-Slots (Issue #267).
 *
 * Im Editor erscheint pro Slot-Marker ein read-only Chip ("eigener Absatz:
 * <slot_key>"). Klick auf den Chip oeffnet einen Sub-Editor, der den
 * Slot-Inhalt per PUT /api/cockpit/document-drafts/{template_key}/slots/{slot_key}
 * speichert. Der Marker selbst bleibt im Template-HTML stehen — er wird
 * NIE ueber den Editor entfernt oder umbenannt, damit der Backend-Render
 * (single-pass, kein Recursive-Render) ihn zuverlaessig ersetzen kann.
 *
 * HINWEIS: Wie bei VariableChipNode ist `@tiptap/core` (noch) keine
 * Runtime-Dependency dieses Pakets. Die Spec wird als reines Plain-Object
 * exportiert und vom Konsumenten ueber `Node.create(buildSlotMarkerSpec())`
 * aktiviert.
 */

// Whitelist-Regex spiegelt das Backend (template_slot_render._SLOT_KEY_RE).
const SLOT_KEY_RE = /^[a-z0-9-]{1,40}$/;

export function isValidSlotKey(value: unknown): value is string {
  return typeof value === "string" && SLOT_KEY_RE.test(value);
}

export interface SlotMarkerAttrs {
  /** Whitelisted Slot-Key, z.B. "einleitung". */
  slotKey: string;
  /** Optionales Label fuer die UI ("Eigener Absatz: Einleitung"). */
  label?: string;
}

export interface SlotMarkerFactoryOptions {
  /**
   * Wird vom Konsumenten gesetzt: oeffnet den Sub-Editor fuer den geklickten
   * Slot. UI-Layer entscheidet ueber Modal/Drawer.
   */
  onOpenSubEditor?: (attrs: SlotMarkerAttrs) => void;
  /**
   * Optionaler Label-Override (Default: ``Eigener Absatz: <slot_key>``).
   */
  resolveLabel?: (attrs: SlotMarkerAttrs) => string;
}

export interface SlotMarkerNodeSpec {
  name: "slotMarker";
  group: "block";
  atom: true;
  selectable: true;
  draggable: false;
  /** Read-only: Tiptap soll den Knoten NICHT bearbeitbar machen. */
  editable: false;
  addAttributes: () => Record<keyof SlotMarkerAttrs, { default: unknown }>;
  parseHTML: () => Array<{ tag: string }>;
  renderHTML: (props: { node: { attrs: SlotMarkerAttrs } }) => unknown;
  renderText: (props: { node: { attrs: SlotMarkerAttrs } }) => string;
}

export function buildSlotMarkerSpec(
  opts: SlotMarkerFactoryOptions = {},
): SlotMarkerNodeSpec {
  const labelOf = (attrs: SlotMarkerAttrs): string => {
    if (opts.resolveLabel) return opts.resolveLabel(attrs);
    if (attrs.label) return attrs.label;
    return `Eigener Absatz: ${attrs.slotKey}`;
  };

  return {
    name: "slotMarker",
    group: "block",
    atom: true,
    selectable: true,
    draggable: false,
    // Atom + editable:false -> Inhalt kann nicht inline ueberschrieben werden.
    // Der Klick-Handler oeffnet den Sub-Editor (siehe onOpenSubEditor).
    editable: false,

    addAttributes() {
      return {
        slotKey: { default: "" },
        label: { default: "" },
      };
    },

    parseHTML() {
      // Erkennt sowohl den HTML-Kommentar-Marker (vom Backend gerendert) als
      // auch das DOM-Element, mit dem der Editor den Marker visualisiert.
      return [{ tag: "div[data-slot-marker]" }];
    },

    renderHTML({ node }) {
      const attrs = node.attrs;
      const safeKey = isValidSlotKey(attrs.slotKey) ? attrs.slotKey : "";
      // Read-only Chip — `contenteditable=false` verhindert Inline-Editing.
      // Klick triggert den Sub-Editor (Konsument bindet das im Wrapper an).
      return [
        "div",
        {
          "data-slot-marker": "true",
          "data-slot-key": safeKey,
          class: "qpr-slot-marker",
          contenteditable: "false",
          role: "button",
          tabindex: "0",
          "aria-label": labelOf(attrs),
        },
        labelOf(attrs),
      ];
    },

    renderText({ node }) {
      // Plain-Text-Pfad (Backend-Render). Marker bleibt als Kommentar
      // erhalten, damit der Server-side Slot-Render ihn ersetzen kann.
      const key = isValidSlotKey(node.attrs.slotKey)
        ? node.attrs.slotKey
        : "";
      return `<!-- slot:${key} -->`;
    },
  };
}

export const SLOT_MARKER_NODE_NAME = "slotMarker" as const;
