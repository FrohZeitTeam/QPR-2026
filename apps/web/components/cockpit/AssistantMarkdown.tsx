"use client";

/**
 * AssistantMarkdown — Markdown-Renderer fuer Assistant-Antworten im Chat.
 *
 * Backend liefert Antworten (auch waehrend des SSE-Streamings als
 * `text_delta`) im Markdown-Format: Listen, Tabellen, fett/kursiv, Code,
 * Links zu Atlas-Pflichten. Wir rendern sie via `react-markdown` mit dem
 * `remark-gfm`-Plugin (GitHub-Flavored-Markdown: Tabellen, Strikethrough,
 * Aufgabenlisten, Autolinks).
 *
 * Sicherheit
 * ----------
 * - `react-markdown` rendert **kein HTML aus dem Markdown-Quelltext** (kein
 *   `rehype-raw`!), d.h. rohes `<script>`-Tag im Modelltext wird als Text
 *   ausgegeben, nicht ausgefuehrt. XSS-Risiko ist damit minimal.
 * - Zusaetzlich blocken wir bewusst `html`, `image`, `iframe` etc. via
 *   `disallowedElements` und benutzen `unwrapDisallowed=true`, damit
 *   nichts aus dem Modell heimlich Bilder oder Iframes nachlaedt.
 * - Links bekommen `rel="noopener noreferrer"` + `target="_blank"`.
 *
 * Styling
 * -------
 * Wir nutzen explizite TailwindCSS-Klassen pro Element statt eines globalen
 * `prose`-Plugins — das Projekt verwendet Tailwind v4 ohne Typography-Plugin,
 * und die Chat-Bubble hat ohnehin eine eigene Border + Avatar drumherum.
 */

import ReactMarkdown from "react-markdown";
import type { Components } from "react-markdown";
import remarkGfm from "remark-gfm";

import { cn } from "@/lib/cn";

interface AssistantMarkdownProps {
  /** Markdown-Quelltext, evtl. partial waehrend des Streamings */
  text: string;
  className?: string;
}

// ─── Komponenten-Overrides ────────────────────────────────────────────────

const MD_COMPONENTS: Components = {
  // Absaetze: leading-relaxed, kein zu grosser Gap
  p: ({ children, ...rest }) => (
    <p className="mb-2 leading-relaxed last:mb-0" {...rest}>
      {children}
    </p>
  ),

  // Ueberschriften — bewusst zurueckhaltend, da innerhalb einer Bubble
  h1: ({ children, ...rest }) => (
    <h1
      className="mt-3 mb-1.5 text-base font-semibold text-petrol-900 first:mt-0"
      {...rest}
    >
      {children}
    </h1>
  ),
  h2: ({ children, ...rest }) => (
    <h2
      className="mt-3 mb-1.5 text-sm font-semibold text-petrol-900 first:mt-0"
      {...rest}
    >
      {children}
    </h2>
  ),
  h3: ({ children, ...rest }) => (
    <h3
      className="mt-2 mb-1 text-sm font-semibold text-gray-800 first:mt-0"
      {...rest}
    >
      {children}
    </h3>
  ),
  h4: ({ children, ...rest }) => (
    <h4
      className="mt-2 mb-1 text-sm font-semibold text-gray-800 first:mt-0"
      {...rest}
    >
      {children}
    </h4>
  ),

  // Listen
  ul: ({ children, ...rest }) => (
    <ul className="mb-2 list-disc space-y-1 pl-5 last:mb-0" {...rest}>
      {children}
    </ul>
  ),
  ol: ({ children, ...rest }) => (
    <ol className="mb-2 list-decimal space-y-1 pl-5 last:mb-0" {...rest}>
      {children}
    </ol>
  ),
  li: ({ children, ...rest }) => (
    <li className="leading-relaxed" {...rest}>
      {children}
    </li>
  ),

  // Hervorhebungen
  strong: ({ children, ...rest }) => (
    <strong className="font-semibold text-gray-900" {...rest}>
      {children}
    </strong>
  ),
  em: ({ children, ...rest }) => (
    <em className="italic" {...rest}>
      {children}
    </em>
  ),
  del: ({ children, ...rest }) => (
    <del className="text-gray-500 line-through" {...rest}>
      {children}
    </del>
  ),

  // Code
  code: ({ children, className, ...rest }) => {
    // Inline-Code: kein `className`-Marker `language-*`
    const isBlock =
      typeof className === "string" && className.includes("language-");
    if (isBlock) {
      return (
        <code
          className={cn(
            "block whitespace-pre overflow-x-auto rounded-md bg-gray-900 px-3 py-2 font-mono text-[12px] text-gray-100",
            className,
          )}
          {...rest}
        >
          {children}
        </code>
      );
    }
    return (
      <code
        className="rounded bg-gray-100 px-1 py-0.5 font-mono text-[12px] text-petrol-800"
        {...rest}
      >
        {children}
      </code>
    );
  },
  pre: ({ children, ...rest }) => (
    <pre className="mb-2 last:mb-0" {...rest}>
      {children}
    </pre>
  ),

  // Links — Atlas-konform mit externem-Tab-Hinweis
  a: ({ children, href, ...rest }) => {
    const isExternal =
      typeof href === "string" && /^https?:\/\//i.test(href);
    return (
      <a
        href={href}
        className="font-medium text-petrol-700 underline decoration-petrol-300 underline-offset-2 hover:text-petrol-900 hover:decoration-petrol-700"
        target={isExternal ? "_blank" : undefined}
        rel={isExternal ? "noopener noreferrer" : undefined}
        {...rest}
      >
        {children}
      </a>
    );
  },

  // Tabellen (GFM)
  table: ({ children, ...rest }) => (
    <div className="mb-2 overflow-x-auto last:mb-0">
      <table
        className="w-full border-collapse text-left text-[12px]"
        {...rest}
      >
        {children}
      </table>
    </div>
  ),
  thead: ({ children, ...rest }) => (
    <thead className="bg-gray-50" {...rest}>
      {children}
    </thead>
  ),
  th: ({ children, ...rest }) => (
    <th
      className="border border-gray-200 px-2 py-1 font-semibold text-gray-700"
      {...rest}
    >
      {children}
    </th>
  ),
  td: ({ children, ...rest }) => (
    <td
      className="border border-gray-200 px-2 py-1 align-top text-gray-800"
      {...rest}
    >
      {children}
    </td>
  ),

  // Blockquote
  blockquote: ({ children, ...rest }) => (
    <blockquote
      className="mb-2 border-l-2 border-petrol-300 bg-petrol-50/40 px-3 py-1 text-gray-700 italic last:mb-0"
      {...rest}
    >
      {children}
    </blockquote>
  ),

  // Horizontale Linie
  hr: (props) => (
    <hr className="my-3 border-t border-gray-200" {...props} />
  ),
};

/**
 * Safelist via `disallowedElements`: alles, was zu HTML-Injection oder
 * unerwuenschten Network-Roundtrips fuehren koennte, wird ausgeblendet.
 * `unwrapDisallowed=true` belaesst den Text-Inhalt, entfernt aber das Tag.
 */
const DISALLOWED = [
  "html",
  "iframe",
  "object",
  "embed",
  "script",
  "style",
  "img",
];

export function AssistantMarkdown({ text, className }: AssistantMarkdownProps) {
  return (
    <div
      className={cn(
        "text-sm text-gray-900 break-words [&>*:first-child]:mt-0",
        className,
      )}
    >
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={MD_COMPONENTS}
        disallowedElements={DISALLOWED}
        unwrapDisallowed
        skipHtml
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
