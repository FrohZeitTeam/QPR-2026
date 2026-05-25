"use client";

/**
 * OrgSwitcher — Mandanten-Wechsler für Multi-Org/Berater (#19).
 * Zeigt nur etwas an, wenn der/die Nutzer:in mehr als eine Org betreut. Die Wahl
 * landet in localStorage (X-Org-Id) und ein Reload lädt alle Daten im neuen Kontext.
 */

import { useEffect, useState } from "react";
import { apiFetch, getActiveOrgId, setActiveOrgId } from "@/lib/api";

interface MyOrg {
  org_id: number;
  name: string;
  pruefteil: string | null;
  role: string;
  is_primary: boolean;
}

export function OrgSwitcher() {
  const [orgs, setOrgs] = useState<MyOrg[]>([]);
  const [active, setActive] = useState<number | null>(null);

  useEffect(() => {
    apiFetch<MyOrg[]>("/api/me/orgs")
      .then((list) => {
        setOrgs(list);
        const stored = getActiveOrgId();
        const storedId = stored ? Number(stored) : null;
        const valid = storedId && list.some((o) => o.org_id === storedId);
        const primary = list.find((o) => o.is_primary) ?? list[0];
        setActive(valid ? storedId : primary?.org_id ?? null);
      })
      .catch(() => setOrgs([]));
  }, []);

  // Nur relevant ab 2 Mandanten.
  if (orgs.length < 2) return null;

  function onChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const val = e.target.value;
    if (val === "__portfolio__") {
      window.location.href = "/portfolio";
      return;
    }
    const id = Number(val);
    const primary = orgs.find((o) => o.is_primary);
    // Heim-Org → kein Header nötig (null), sonst die gewählte Org setzen.
    setActiveOrgId(primary && id === primary.org_id ? null : id);
    window.location.reload();
  }

  return (
    <label className="hidden md:inline-flex items-center gap-1.5 text-xs">
      <span className="text-gray-400">Ansicht:</span>
      <select
        value={active ?? ""}
        onChange={onChange}
        className="max-w-[200px] truncate rounded border border-gray-200 bg-white px-2 py-1 text-xs font-medium text-gray-800 focus:outline-none focus:ring-2 focus:ring-cta"
        aria-label="Mandant wechseln oder Portfolio öffnen"
      >
        <option value="__portfolio__">📊 Portfolio (alle)</option>
        {orgs.map((o) => (
          <option key={o.org_id} value={o.org_id}>
            {o.name}
            {o.role === "berater" ? " (Berater)" : ""}
          </option>
        ))}
      </select>
    </label>
  );
}
