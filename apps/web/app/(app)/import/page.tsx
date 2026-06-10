"use client";

/**
 * Dokument-First-Import-Seite (Issue #252).
 *
 * Workflow:
 *   1. QMB zieht ZIP/PDF/DOCX in die Dropzone (Drag-and-Drop oder Datei-Auswahl).
 *   2. Upload startet — Backend klassifiziert jedes Dokument synchron.
 *   3. ``BatchProgress`` pollt alle 2s, bis Status ``fertig`` ist.
 *   4. ``ItemReviewList`` zeigt jeden KI-Vorschlag mit Override-Dropdown.
 *   5. „Alle bestaetigen" verarbeitet die verbleibenden Vorschlaege im Bulk.
 *
 * Tenant-Isolation / Role-Gate stecken im Backend. Wir bauen die UI defensiv:
 * 403 wird als rote Alert angezeigt, ohne den Rest der App zu blocken.
 */

import { useState } from "react";

import { Alert, Card, CardBody, CardHeader, CardTitle, PageHeader } from "@/components/ui";
import { BatchProgress } from "@/components/ImportBatchProgress";
import { ItemReviewList } from "@/components/ImportItemReviewList";
import { ImportDropzone } from "@/components/ImportDropzone";

export default function ImportPage() {
  const [batchId, setBatchId] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <PageHeader
        title="Dokument-Import"
        description="Bestehende QM-Dokumente per ZIP/PDF/DOCX hochladen — die KI ordnet sie automatisch den Atlas-Pflichten zu."
      />

      {uploadError ? <Alert tone="error">{uploadError}</Alert> : null}

      <Card>
        <CardHeader>
          <CardTitle>Upload</CardTitle>
        </CardHeader>
        <CardBody>
          <ImportDropzone
            onSuccess={(id) => {
              setBatchId(id);
              setUploadError(null);
            }}
            onError={(msg) => setUploadError(msg)}
          />
        </CardBody>
      </Card>

      {batchId ? (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Fortschritt</CardTitle>
            </CardHeader>
            <CardBody>
              <BatchProgress batchId={batchId} />
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>KI-Vorschläge prüfen</CardTitle>
            </CardHeader>
            <CardBody>
              <ItemReviewList batchId={batchId} />
            </CardBody>
          </Card>
        </>
      ) : null}
    </div>
  );
}
