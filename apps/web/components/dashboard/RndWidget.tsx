"use client";

/**
 * RndWidget — Admin-only R&D-Strip.
 *
 * Laedt /api/admin/research/questions und zaehlt Status-Verteilung.
 * Sichtbar nur, wenn user.is_admin === true; Parent muss das gaten.
 *
 * Fehler werden lautlos verschluckt — wir wollen kein rotes Banner auf dem
 * Dashboard, wenn der Admin-Endpunkt mal 403 wirft (z.B. nach role-Wechsel).
 */

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";

interface ResearchQuestion {
  id: string;
  status: "offen" | "in-research" | "abgeschlossen";
  prioritaet: "p0" | "p1" | "p2";
}

interface Counts {
  offen: number;
  inResearch: number;
  abgeschlossen: number;
  p0Done: number;
}

export function RndWidget() {
  const [counts, setCounts] = useState<Counts | null>(null);

  useEffect(() => {
    apiFetch<ResearchQuestion[]>("/api/admin/research/questions")
      .then((rows) => {
        const c: Counts = { offen: 0, inResearch: 0, abgeschlossen: 0, p0Done: 0 };
        for (const q of rows) {
          if (q.status === "offen") c.offen++;
          else if (q.status === "in-research") c.inResearch++;
          else if (q.status === "abgeschlossen") c.abgeschlossen++;
          if (q.prioritaet === "p0" && q.status === "abgeschlossen") c.p0Done++;
        }
        setCounts(c);
      })
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          // 401/403 = nicht admin trotz Flag — Widget bleibt einfach leer.
          return;
        }
      });
  }, []);

  return (
    <section
      className="flex items-center gap-4 p-5 rounded-xl text-white shadow-sm"
      style={{ background: "linear-gradient(135deg, #1A5276 0%, #2471A3 100%)" }}
    >
      <div className="flex-none grid place-items-center w-11 h-11 rounded-lg bg-white/15 text-2xl">
        🧪
      </div>
      <div className="flex-1 min-w-0">
        <div className="text-[0.6875rem] font-bold uppercase tracking-wider opacity-70">
          R&amp;D · nur Admin
        </div>
        <div className="text-base font-bold mb-1">Recherche-Status</div>
        <div className="text-sm opacity-90">
          <span>
            <strong>{counts?.offen ?? "—"}</strong> Fragen offen
          </span>
          <span className="mx-2 opacity-50">·</span>
          <span>
            <strong>{counts?.abgeschlossen ?? "—"}</strong> abgeschlossen
          </span>
          <span className="mx-2 opacity-50">·</span>
          <span>
            <strong>{counts?.p0Done ?? "—"}</strong> P0 freigegeben
          </span>
        </div>
      </div>
      <Link
        href="/admin/research"
        className="flex-none text-sm text-petrol-100 hover:text-white transition-colors"
      >
        Oeffnen →
      </Link>
    </section>
  );
}
