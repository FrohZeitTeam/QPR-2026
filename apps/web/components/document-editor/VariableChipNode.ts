/**
 * VariableChipNode — Tiptap Custom Node fuer Variablen-Chips (Issue #265).
 *
 * Im Editor erscheinen `{{variable}}`-Tokens als inline-Chip mit aufgeloestem
 * Wert; im PDF-Render wird der finale Text emittiert (siehe `renderText`).
 *
 * HINWEIS: `@tiptap/core` ist (noch) keine Runtime-Dependency dieses Pakets.
 * Wir importieren ueber dynamisches `require`, damit `tsc --noEmit` ohne
 * installierte Tiptap-Pakete durchlaeuft. Sobald Tiptap installiert ist
 * (`pnpm add @tiptap/core @tiptap/react`), uebernimmt es die Factory.
 *
 * Konsumenten verwenden `createVariableChipNode({ resolveLabel })` — der
 * Renderer entscheidet, ob ein Chip oder Text ausgegeben wird.
 */

import { isVariableKey, type VariableKey } from "@/lib/document-variables";

export interface VariableChipAttrs {
  /** Whitelisted Variablen-Key, z.B. "org.name". */
  key: VariableKey;
  /** Aktuell aufgeloester Wert (vom Resolver gefuellt). */
  value: string;
  /** True wenn der Resolver keinen Wert liefern konnte. */
  missing: boolean;
}

export interface VariableChipFactoryOptions {
  /**
   * Optionaler Label-Override fuers Rendering. Default: `${value || key}`.
   * UI-Layer kann hier eine reiche React-View einhaengen.
   */
  resolveLabel?: (attrs: VariableChipAttrs) => string;
}

/**
 * Tiptap-Node-Konfiguration. Bewusst als reines Plain-Object exportiert,
 * damit es ohne installierte Tiptap-Pakete typgeprueft werden kann. Die
 * Konsumenten-Seite ruft `Node.create(buildVariableChipSpec(opts))` auf.
 */
export interface VariableChipNodeSpec {
  name: "variableChip";
  group: "inline";
  inline: true;
  atom: true;
  selectable: true;
  draggable: false;
  addAttributes: () => Record<keyof VariableChipAttrs, { default: unknown }>;
  parseHTML: () => Array<{ tag: string }>;
  renderHTML: (props: { node: { attrs: VariableChipAttrs } }) => unknown;
  renderText: (props: { node: { attrs: VariableChipAttrs } }) => string;
}

export function buildVariableChipSpec(
  opts: VariableChipFactoryOptions = {},
): VariableChipNodeSpec {
  const labelOf = (attrs: VariableChipAttrs): string => {
    if (opts.resolveLabel) return opts.resolveLabel(attrs);
    return attrs.value || `{{${attrs.key}}}`;
  };

  return {
    name: "variableChip",
    group: "inline",
    inline: true,
    atom: true,
    selectable: true,
    draggable: false,

    addAttributes() {
      return {
        key: { default: "" },
        value: { default: "" },
        missing: { default: true },
      };
    },

    parseHTML() {
      return [{ tag: "span[data-variable-chip]" }];
    },

    renderHTML({ node }) {
      const attrs = node.attrs;
      const safeKey = isVariableKey(attrs.key) ? attrs.key : "";
      const cls = attrs.missing
        ? "qpr-var-chip qpr-var-chip-missing"
        : "qpr-var-chip qpr-var-chip-ok";
      return [
        "span",
        {
          "data-variable-chip": "true",
          "data-key": safeKey,
          "data-missing": attrs.missing ? "true" : "false",
          class: cls,
        },
        labelOf(attrs),
      ];
    },

    renderText({ node }) {
      // PDF-Render-Pfad: kein UI-Markup, nur der finale Text.
      return node.attrs.value || `{{${node.attrs.key}}}`;
    },
  };
}

/**
 * Convenience-Factory. Sobald `@tiptap/core` installiert ist, kann der Caller
 * folgendes tun:
 *
 *   import { Node } from "@tiptap/core";
 *   import { buildVariableChipSpec } from "./VariableChipNode";
 *   export const VariableChip = Node.create(buildVariableChipSpec());
 *
 * Bis dahin laesst sich `buildVariableChipSpec` direkt im Test/Storybook
 * verwenden, ohne Tiptap-Runtime.
 */
export const VARIABLE_CHIP_NODE_NAME = "variableChip" as const;
