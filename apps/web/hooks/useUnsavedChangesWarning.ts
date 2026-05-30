"use client";

/**
 * useUnsavedChangesWarning — Schutz vor versehentlichem Verlust ungespeicherter
 * Eingaben in Formularseiten (Issue #234).
 *
 * Zwei Schutzebenen:
 *  1) `beforeunload`-Listener:
 *     Browser zeigt nativen Dialog bei Tab-Close/Reload/externer Navigation,
 *     sobald `isDirty === true`. Der Dialog-Text ist im modernen Browser fix,
 *     `message` dient nur als Fallback.
 *  2) Globaler Click-Capture-Handler auf interne `<a href>`-Links + ein
 *     `confirmNavigation`-Wrapper für programmatische Router-Pushes:
 *     Bei ungespeicherten Änderungen erscheint ein Confirm-Modal. Bestätigt
 *     der Nutzer „Verlassen", wird die Navigation freigegeben.
 *
 * Bewusst pragmatisch: Next.js App Router kennt kein offizielles
 * `routeChangeStart`-Event. Wir fangen die häufigen Auslöser ab, in dem wir
 * Anchor-Klicks abfangen und programmatische Navigation über
 * `guard.confirmNavigation(() => router.push(...))` kapseln.
 *
 * API:
 *   const guard = useUnsavedChangesWarning(isDirty, message?);
 *   guard.confirmNavigation(() => router.push("/woanders"));
 *   return (<>{guard.modal}{restOfPage}</>);
 *
 * WICHTIG: Vor erfolgreichem Save den dirty-Zustand zurücksetzen (Parent),
 * sonst feuert der Warner unnötig.
 */

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  createElement,
  Fragment,
  type ReactNode,
  type MouseEvent as ReactMouseEvent,
} from "react";

export interface UnsavedChangesGuard {
  /**
   * Programmatische Navigation kapseln. Wenn dirty → Modal; sonst sofort.
   */
  confirmNavigation: (run: () => void) => void;
  /**
   * Modal-Element. Muss vom aufrufenden Component gerendert werden, z. B.
   * `return (<>{guard.modal}...</>)`.
   */
  modal: ReactNode;
  /**
   * Manuell die Bestätigung abbrechen (z. B. nach erfolgreichem externem Reset).
   */
  cancel: () => void;
}

const DEFAULT_MESSAGE =
  "Es gibt ungespeicherte Änderungen. Wenn Sie die Seite verlassen, gehen diese verloren.";

export function useUnsavedChangesWarning(
  isDirty: boolean,
  message: string = DEFAULT_MESSAGE,
): UnsavedChangesGuard {
  // Ref hält den jeweils aktuellsten `isDirty`-Wert für die Event-Listener,
  // damit wir nicht bei jedem Render registrieren/abmelden müssen.
  const dirtyRef = useRef(isDirty);
  useEffect(() => {
    dirtyRef.current = isDirty;
  }, [isDirty]);

  const messageRef = useRef(message);
  useEffect(() => {
    messageRef.current = message;
  }, [message]);

  // Pending-Action für das Modal (z. B. router.push, oder ein Link-Klick).
  const [pendingAction, setPendingAction] = useState<(() => void) | null>(null);

  // ── (1) beforeunload: Tab-Close / Reload / externe Navigation ─────────────
  useEffect(() => {
    function onBeforeUnload(e: BeforeUnloadEvent) {
      if (!dirtyRef.current) return;
      // Spezifikation: `preventDefault` + `returnValue` setzen → Browser zeigt
      // den nativen Bestätigungsdialog. Der konkrete Text ist browserseitig fix.
      e.preventDefault();
      e.returnValue = messageRef.current;
      return messageRef.current;
    }
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, []);

  // ── (2) Anchor-Klick-Intercept (Next.js Link rendert <a>) ─────────────────
  useEffect(() => {
    function onDocClick(e: MouseEvent) {
      if (!dirtyRef.current) return;
      // Modifier-Tasten (neue Tabs/Fenster) NICHT abfangen — neuer Tab
      // verliert nichts auf aktueller Seite.
      if (e.defaultPrevented) return;
      if (e.button !== 0) return;
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;

      const target = e.target as Element | null;
      if (!target) return;
      const anchor = target.closest("a") as HTMLAnchorElement | null;
      if (!anchor) return;
      // Nur in-page navigations abfangen, keine Downloads, kein target=_blank,
      // kein externer Host, kein mailto/tel.
      if (anchor.target && anchor.target !== "_self") return;
      if (anchor.hasAttribute("download")) return;
      const href = anchor.getAttribute("href");
      if (!href) return;
      if (
        href.startsWith("#") ||
        href.startsWith("mailto:") ||
        href.startsWith("tel:") ||
        href.startsWith("javascript:")
      )
        return;
      // Cross-Origin → Browser zeigt ohnehin den beforeunload-Dialog.
      try {
        const url = new URL(anchor.href, window.location.href);
        if (url.origin !== window.location.origin) return;
        // Reiner Hash-Wechsel auf gleicher Seite → kein Datenverlust.
        if (
          url.pathname === window.location.pathname &&
          url.search === window.location.search &&
          url.hash !== window.location.hash
        )
          return;
      } catch {
        return;
      }

      // Navigation pausieren und Modal anzeigen.
      e.preventDefault();
      e.stopPropagation();
      const targetHref = anchor.href;
      setPendingAction(() => () => {
        // Volles Navigieren via location.assign — funktioniert in App Router
        // unabhängig davon, ob der Link Next-Link oder native <a> war.
        window.location.href = targetHref;
      });
    }
    // Capture-Phase: bevor React/Next-Link den Klick abfangen kann.
    document.addEventListener("click", onDocClick, true);
    return () => document.removeEventListener("click", onDocClick, true);
  }, []);

  const confirmNavigation = useCallback((run: () => void) => {
    if (!dirtyRef.current) {
      run();
      return;
    }
    setPendingAction(() => run);
  }, []);

  const cancel = useCallback(() => setPendingAction(null), []);

  const onConfirm = useCallback(() => {
    const fn = pendingAction;
    setPendingAction(null);
    // dirty-Flag wird vom Aufrufer zurückgesetzt (z. B. nach Save) — hier
    // ignorieren wir es bewusst: der Nutzer hat „Verlassen" gewählt.
    dirtyRef.current = false;
    if (fn) fn();
  }, [pendingAction]);

  const open = pendingAction !== null;

  // Modal als ReactNode (kein eigenes Modul, kein Portal — bewusst minimal).
  // Tailwind-Klassen analog zu sonstigen UI-Primitives.
  const modal: ReactNode = open
    ? createElement(
        "div",
        {
          role: "dialog",
          "aria-modal": "true",
          "aria-labelledby": "unsaved-title",
          className:
            "fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4",
          onClick: (e: ReactMouseEvent) => {
            if (e.target === e.currentTarget) cancel();
          },
        },
        createElement(
          "div",
          {
            className:
              "w-full max-w-md rounded-xl bg-white shadow-xl border border-gray-200 p-5 space-y-3",
          },
          createElement(
            "h2",
            {
              id: "unsaved-title",
              className: "text-base font-bold text-gray-900",
            },
            "Ungespeicherte Änderungen",
          ),
          createElement(
            "p",
            { className: "text-sm text-gray-600 leading-relaxed" },
            messageRef.current,
          ),
          createElement(
            "div",
            { className: "flex justify-end gap-2 pt-1" },
            createElement(
              "button",
              {
                type: "button",
                onClick: cancel,
                className:
                  "px-3 py-1.5 text-sm rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta",
              },
              "Auf Seite bleiben",
            ),
            createElement(
              "button",
              {
                type: "button",
                onClick: onConfirm,
                className:
                  "px-3 py-1.5 text-sm rounded-lg bg-red-600 text-white hover:bg-red-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-cta",
              },
              "Verlassen",
            ),
          ),
        ),
      )
    : createElement(Fragment, null);

  return { confirmNavigation, modal, cancel };
}

export default useUnsavedChangesWarning;
