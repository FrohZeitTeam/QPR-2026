"use client";

/**
 * /admin/research — R&D Research-Page (Admin-only).
 *
 * Listet alle Research-Fragen aus ``/api/admin/research/questions`` mit
 * - Status-Counter im Header („8 offen / 3 in-research / 2 abgeschlossen"),
 * - Filter-Bar (Status, Kategorie, Prioritaet),
 * - Karten-Liste mit Upload-Komponenten je Frage.
 *
 * Zugriff: Backend prueft Rolle (inhaber/qmb) — Frontend zeigt zusaetzlich
 * eine ehrliche Fehlerseite, wenn ein Nutzer mit anderer Rolle die URL
 * direkt aufruft, statt einen leeren Hintergrund.
 */

import { useEffect, useMemo, useState } from "react";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { PageHeader, Card, CardBody, Select } from "@/components/ui";
import { ResearchQuestionList } from "@/components/admin/ResearchQuestionList";
import type {
  ResearchQuestionListItem,
  ResearchKategorie,
  ResearchPrioritaet,
  ResearchStatus,
} from "@/lib/types";

const STATUS_VALUES: ResearchStatus[] = ["offen", "in-research", "abgeschlossen"];
const PRIO_VALUES: ResearchPrioritaet[] = ["p0", "p1", "p2"];
const KATEGORIE_VALUES: ResearchKategorie[] = [
  "klinisch",
  "regulatorisch",
  "technisch",
  "atlas-coverage",
  "fachlich",
];

interface StaffLite {
  id: number;
  first_name: string;
  last_name: string;
}

function shortName(s: StaffLite): string {
  const last = s.last_name?.charAt(0) ?? "";
  return `${s.first_name} ${last ? last + "." : ""}`.trim();
}

export default function ResearchAdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<ResearchQuestionListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [filterKategorie, setFilterKategorie] = useState<string>("all");
  const [filterPrio, setFilterPrio] = useState<string>("all");

  // Uploader-Auflösung — Backend liefert nur ``uploaded_by_user_id``.
  // Wir holen die Staff-Liste der aktuellen Org (Inhaber-Sicht); fremde User
  // (z. B. QMB einer anderen Org) fallen auf „User #ID" zurueck.
  const [userLookup, setUserLookup] = useState<Record<number, string>>({});

  useEffect(() => {
    if (authLoading || !user) return;
    if (!user.is_admin) return;
    setLoading(true);
    setError(null);
    apiFetch<ResearchQuestionListItem[]>("/api/admin/research/questions")
      .then((rows) => setItems(rows))
      .catch((e) => {
        if (e instanceof ApiRequestError) {
          setError(`Fragen konnten nicht geladen werden (${e.status}): ${e.detail}`);
        } else {
          setError("Fragen konnten nicht geladen werden — Netzwerkfehler.");
        }
        setItems([]);
      })
      .finally(() => setLoading(false));
  }, [authLoading, user]);

  // Staff fuer Uploader-Anzeige; rein optional — der aktuelle User wird
  // zumindest selbst aufgeloest, damit die Footer-Zeile „… von Daniel R."
  // ohne extra Roundtrip funktioniert.
  useEffect(() => {
    if (!user) return;
    const initial: Record<number, string> = {};
    initial[user.id] = `${user.first_name} ${user.last_name?.charAt(0) ?? ""}.`.trim();
    setUserLookup(initial);

    apiFetch<StaffLite[]>("/api/staff")
      .then((rows) => {
        setUserLookup((prev) => {
          const next = { ...prev };
          for (const s of rows) next[s.id] = shortName(s);
          return next;
        });
      })
      .catch(() => null);
  }, [user]);

  const counters = useMemo(() => {
    if (!items) return { offen: 0, inResearch: 0, abgeschlossen: 0 };
    let offen = 0;
    let inResearch = 0;
    let abgeschlossen = 0;
    for (const i of items) {
      if (i.status === "offen") offen += 1;
      else if (i.status === "in-research") inResearch += 1;
      else if (i.status === "abgeschlossen") abgeschlossen += 1;
    }
    return { offen, inResearch, abgeschlossen };
  }, [items]);

  const filtered = useMemo(() => {
    if (!items) return [];
    return items.filter((i) => {
      if (filterStatus !== "all" && i.status !== filterStatus) return false;
      if (filterKategorie !== "all" && i.kategorie !== filterKategorie) return false;
      if (filterPrio !== "all" && i.prioritaet !== filterPrio) return false;
      return true;
    });
  }, [items, filterStatus, filterKategorie, filterPrio]);

  function handleStatusChange(id: string, newStatus: string) {
    setItems((prev) =>
      prev === null
        ? prev
        : prev.map((i) => (i.id === id ? { ...i, status: newStatus } : i)),
    );
  }

  // ── Auth/Role-Gating ───────────────────────────────────────────────────
  if (authLoading) {
    return <p className="text-sm text-gray-500">Wird geladen …</p>;
  }
  if (!user) {
    return null;
  }
  if (!user.is_admin) {
    return (
      <div className="max-w-2xl">
        <PageHeader
          title="R&D Research"
          description="Interner Bereich — nur fuer das R&D-Team."
        />
        <Card>
          <CardBody>
            <p className="text-sm text-gray-700">
              Sie haben aktuell keine Berechtigung fuer den R&D-Bereich.
              Falls das ein Fehler ist, kontaktieren Sie das R&D-Team.
            </p>
          </CardBody>
        </Card>
      </div>
    );
  }

  // ── Reguläre Anzeige ──────────────────────────────────────────────────
  return (
    <div className="max-w-5xl mx-auto">
      <PageHeader
        title="R&D Research-Fragen"
        description={
          <span>
            <span className="font-medium text-petrol-700">{counters.offen}</span> offen
            {" / "}
            <span className="font-medium text-petrol-700">{counters.inResearch}</span> in-research
            {" / "}
            <span className="font-medium text-petrol-700">{counters.abgeschlossen}</span> abgeschlossen
            <span className="ml-2 text-xs text-gray-500">
              — pro Frage: Karte anklicken zum Aufklappen, dann PDF/DOCX hochladen.
            </span>
          </span>
        }
      />

      <Card className="mb-4">
        <CardBody>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <Select
              label="Status"
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
            >
              <option value="all">Alle</option>
              {STATUS_VALUES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </Select>
            <Select
              label="Kategorie"
              value={filterKategorie}
              onChange={(e) => setFilterKategorie(e.target.value)}
            >
              <option value="all">Alle</option>
              {KATEGORIE_VALUES.map((k) => (
                <option key={k} value={k}>
                  {k}
                </option>
              ))}
            </Select>
            <Select
              label="Prioritaet"
              value={filterPrio}
              onChange={(e) => setFilterPrio(e.target.value)}
            >
              <option value="all">Alle</option>
              {PRIO_VALUES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </Select>
          </div>
        </CardBody>
      </Card>

      {error && (
        <p className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-sm text-gray-500">Fragen werden geladen …</p>
      ) : items === null || items.length === 0 ? (
        <Card>
          <CardBody>
            <p className="text-sm text-gray-500">
              Noch keine Research-Fragen im System. Sobald das Atlas-Pivot
              Wissensluecken meldet, erscheinen sie hier.
            </p>
          </CardBody>
        </Card>
      ) : (
        <ResearchQuestionList
          items={filtered}
          userLookup={userLookup}
          onStatusChange={handleStatusChange}
        />
      )}
    </div>
  );
}
