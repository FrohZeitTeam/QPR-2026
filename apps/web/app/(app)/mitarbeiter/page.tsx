"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import type { Org } from "@/lib/types";
import { StaffSection } from "@/components/StaffSection";
import { ProtokollSection } from "@/components/ProtokollSection";
import { QualificationRequirements } from "@/components/QualificationRequirements";
import { WeiterbildungsTracker } from "@/components/WeiterbildungsTracker";
import { PageHeader, Card, CardHeader, CardTitle, CardBody } from "@/components/ui";
import type { StaffMember } from "@/lib/types";

export default function MitarbeiterPage() {
  const { user } = useAuth();
  const [org, setOrg] = useState<Org | null>(null);
  const [staffList, setStaffList] = useState<StaffMember[]>([]);
  const [selectedStaffId, setSelectedStaffId] = useState<number | null>(null);

  useEffect(() => {
    apiFetch<Org>("/api/org").then(setOrg).catch(() => null);
    apiFetch<StaffMember[]>("/api/staff")
      .then((rows) => {
        setStaffList(rows);
        if (rows.length > 0) setSelectedStaffId(rows[0].id);
      })
      .catch(() => setStaffList([]));
  }, []);

  const canManage = user?.role === "inhaber" || user?.role === "qmb";

  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Mitarbeiter & Qualifikationen"
        description="Personal mit Funktionen und Qualifikationen verwalten — diese Angaben fließen in generierte Dokumente (Qualifikationsmatrix, Organigramm, Fortbildungsnachweise) ein."
      />

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Mitarbeiterstamm</CardTitle>
          </CardHeader>
          <CardBody className="px-6 py-5">
            <StaffSection canManage={canManage} />
          </CardBody>
        </Card>

        {/* ── Protokolle: Teambesprechungen + interne Schulungen ─────────── */}
        {canManage && (
          <Card>
            <CardHeader>
              <CardTitle>Protokolle &amp; interne Schulungen</CardTitle>
            </CardHeader>
            <CardBody className="px-6 py-5">
              <ProtokollSection staff={staffList} />
            </CardBody>
          </Card>
        )}

        {/* ── Weiterbildungs-Tracker (Issue #275) ───────────────────────── */}
        <Card>
          <CardHeader>
            <CardTitle>Pflicht-Weiterbildungen</CardTitle>
          </CardHeader>
          <CardBody className="px-6 py-5">
            {staffList.length === 0 ? (
              <p className="text-sm text-gray-500">
                Bitte zuerst Mitarbeiter:innen anlegen — dann koennen Sie
                jaehrliche Pflicht-Schulungen (Erste-Hilfe, Hygiene,
                Brandschutz, Datenschutz) hier tracken.
              </p>
            ) : (
              <div className="space-y-3">
                <label className="block text-sm font-medium text-gray-700">
                  Mitarbeiter:in waehlen
                  <select
                    value={selectedStaffId ?? ""}
                    onChange={(e) =>
                      setSelectedStaffId(
                        e.target.value ? Number(e.target.value) : null,
                      )
                    }
                    className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                  >
                    {staffList.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.first_name} {m.last_name}
                      </option>
                    ))}
                  </select>
                </label>
                {selectedStaffId != null && (
                  <WeiterbildungsTracker
                    mitarbeiterId={selectedStaffId}
                    canManage={canManage}
                  />
                )}
              </div>
            )}
          </CardBody>
        </Card>

        <QualificationRequirements pruefteil={org?.pruefteil} />
      </div>
    </div>
  );
}
