"use client";

/**
 * DetailTabs — Tab-Navigation mit 7 Sektionen laut Mockup.
 *
 * Tabs:
 *   1. Was zu tun
 *   2. Sanktion
 *   3. Inferenz
 *   4. Templates  (mit Count-Pill, falls > 0)
 *   5. Cross-Refs
 *   6. Recherche-Notiz
 *   7. Audit-History
 *
 * Aktiver Tab erhaelt petrol-700-Underline + petrol-800-Font;
 * passive Tabs sind grau und werden im Hover petrol getoent.
 */

export type DetailTabId =
  | "was"
  | "sanktion"
  | "inferenz"
  | "trace"
  | "templates"
  | "crossrefs"
  | "notiz"
  | "audit";

interface TabDef {
  id: DetailTabId;
  label: string;
  count?: number;
  /** Admin-only Tab — Admin-Pill rechts neben dem Label. */
  adminOnly?: boolean;
}

interface DetailTabsProps {
  active: DetailTabId;
  onChange: (id: DetailTabId) => void;
  /** Count fuer Templates-Tab — leeres Array oder 0 = keine Pill. */
  templatesCount?: number;
  /** Count fuer Cross-Refs-Tab. */
  crossRefsCount?: number;
  /** Count fuer Audit-History-Tab. */
  auditCount?: number;
  /** Admin-only Inferenz-Trace-Tab einblenden. */
  showTraceTab?: boolean;
  /** Admin-only Recherche-Notiz-Tab (interne R&D-Notizen) einblenden. */
  showNotizTab?: boolean;
}

export function DetailTabs({
  active,
  onChange,
  templatesCount = 0,
  crossRefsCount = 0,
  auditCount = 0,
  showTraceTab = false,
  showNotizTab = false,
}: DetailTabsProps) {
  // Endnutzer-Sprache statt Dev-Englisch (R17: „Templates/Cross-Refs/
  // Audit-History" verwirrten die Zielgruppe 45–60). Recherche-Notiz ist
  // interne R&D-Info → nur Admin.
  const tabs: TabDef[] = [
    { id: "was", label: "Was zu tun" },
    { id: "sanktion", label: "Sanktion" },
    { id: "inferenz", label: "Warum gilt das?" },
    ...(showTraceTab
      ? [{ id: "trace" as const, label: "Inferenz-Trace", adminOnly: true }]
      : []),
    { id: "templates", label: "Vorlagen", count: templatesCount },
    { id: "crossrefs", label: "Verwandte Pflichten", count: crossRefsCount },
    ...(showNotizTab
      ? [{ id: "notiz" as const, label: "Recherche-Notiz", adminOnly: true }]
      : []),
    { id: "audit", label: "Verlauf", count: auditCount },
  ];

  return (
    <nav
      aria-label="Pflicht-Sektionen"
      className="-mx-1 mb-6 flex gap-1 overflow-x-auto border-b border-gray-200"
    >
      {tabs.map((t) => {
        const isActive = t.id === active;
        return (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(t.id)}
            className={
              "whitespace-nowrap border-b-2 px-4 py-3 text-sm transition-colors " +
              (isActive
                ? "border-petrol-700 font-semibold text-petrol-800"
                : "border-transparent font-medium text-gray-600 hover:text-petrol-700")
            }
          >
            {t.label}
            {t.adminOnly && (
              <span
                className={
                  "ml-1.5 inline-flex items-center rounded-full px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider " +
                  (isActive
                    ? "bg-petrol-700 text-white"
                    : "bg-petrol-100 text-petrol-700")
                }
              >
                Admin
              </span>
            )}
            {t.count != null && t.count > 0 && (
              <span
                className={
                  "ml-1.5 inline-flex items-center rounded-full px-1.5 py-0.5 text-[10px] font-semibold " +
                  (isActive
                    ? "bg-petrol-100 text-petrol-700"
                    : "bg-gray-200 text-gray-700")
                }
              >
                {t.count}
              </span>
            )}
          </button>
        );
      })}
    </nav>
  );
}
