/**
 * Dashboard-Seite (Issue #226 – Server-Components-SEO, Phase 2).
 *
 * Diese Page-Datei ist eine **Server Component**: sie exportiert statische
 * SEO-Metadaten und rendert nur die interaktive Hülle (`DashboardClient`,
 * 'use client'). Vorteile:
 *   - SEO-Title/Description landen schon im initialen HTML.
 *   - Das React-Server-Render bekommt die Page-Struktur, ohne den gesamten
 *     Hook-/State-Baum auf den Client zu zwingen.
 *   - Datenfetches (Assessment, Gaps, Org) bleiben vorerst im Client, weil
 *     sie auf das HttpOnly-Auth-Cookie (`qpr_access`) und den
 *     `AuthContext` angewiesen sind. Migration auf serverseitigen Fetch
 *     via `cookies()` ist möglich, sobald wir den Refresh-Flow auch im RSC
 *     abbilden – dann lassen sich `assessment`/`gaps`/`org` per Props an
 *     den Client durchreichen und die `useEffect`-Ladephase entfällt.
 *
 * **Folge-Pages (analog umzustellen, siehe Issue #226):**
 *   - `app/(app)/readiness/page.tsx`
 *   - `app/(app)/dokumente/page.tsx`
 * Jeweils nach dem Muster „Page = Server Component (Metadata) +
 * `*Client.tsx` für Hooks/Forms/Charts".
 */

import type { Metadata } from "next";
import { DashboardClient } from "@/components/dashboard/DashboardClient";

export const metadata: Metadata = {
  title: "Dashboard – Readiness-Check",
  description:
    "Überblick über Ihren Vorbereitungsstand auf die MD-Qualitätsprüfung: Bearbeitungsstand, Qualitätsbereiche und dringendste Lücken auf einen Blick.",
};

export default function DashboardPage() {
  return <DashboardClient />;
}
