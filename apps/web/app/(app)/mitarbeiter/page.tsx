"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import type { Org } from "@/lib/types";
import { StaffSection } from "@/components/StaffSection";
import { QualificationRequirements } from "@/components/QualificationRequirements";
import { PageHeader, Card, CardHeader, CardTitle, CardBody } from "@/components/ui";

export default function MitarbeiterPage() {
  const { user } = useAuth();
  const [org, setOrg] = useState<Org | null>(null);

  useEffect(() => {
    apiFetch<Org>("/api/org").then(setOrg).catch(() => null);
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

        <QualificationRequirements pruefteil={org?.pruefteil} />
      </div>
    </div>
  );
}
