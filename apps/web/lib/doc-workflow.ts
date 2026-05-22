/**
 * API-Helfer für den Dokument-Lebenszyklus (Phase 2).
 *
 * Kapselt die Workflow-Endpunkte des Backends:
 *   submit / release / reject / archive / new-version / versions
 *
 * Alle Mutationen liefern die (neue) DocumentResponse zurück, sodass der
 * Aufrufer den lokalen State aktualisieren UND anschließend Coverage/Slots/
 * Dokumentliste neu laden kann.
 */

import { apiFetch } from "@/lib/api";
import type {
  Document,
  DocStatus,
  DocumentReleaseRequest,
  DocumentNewVersionRequest,
  UserRole,
} from "@/lib/types";

// ─── Rollen ─────────────────────────────────────────────────────────────────

/** Rollen, die freigeben / zurückweisen / archivieren dürfen. */
export function canApprove(role: UserRole | null | undefined): boolean {
  return role === "inhaber" || role === "qmb";
}

// ─── Endpunkte ────────────────────────────────────────────────────────────────

/** entwurf → in_pruefung (alle Rollen). */
export function submitDocument(id: number): Promise<Document> {
  return apiFetch<Document>(`/api/documents/${id}/submit`, { method: "POST" });
}

/** in_pruefung → freigegeben (inhaber/qmb). */
export function releaseDocument(
  id: number,
  body: DocumentReleaseRequest = {}
): Promise<Document> {
  return apiFetch<Document>(`/api/documents/${id}/release`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

/** in_pruefung → entwurf (inhaber/qmb), reason Pflicht. */
export function rejectDocument(id: number, reason: string): Promise<Document> {
  return apiFetch<Document>(`/api/documents/${id}/reject`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

/** freigegeben/abgelaufen → archiviert (inhaber/qmb). */
export function archiveDocument(id: number): Promise<Document> {
  return apiFetch<Document>(`/api/documents/${id}/archive`, { method: "POST" });
}

/** Neue Version (version+1, entwurf) aus freigegeben/abgelaufen. */
export function newDocumentVersion(
  id: number,
  body: DocumentNewVersionRequest = {}
): Promise<Document> {
  return apiFetch<Document>(`/api/documents/${id}/new-version`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

/** Ganze Versionskette (neueste zuerst). */
export function getDocumentVersions(id: number): Promise<Document[]> {
  return apiFetch<Document[]>(`/api/documents/${id}/versions`);
}

// ─── Status-Helfer ──────────────────────────────────────────────────────────

/** Status, die eine neue Version / Archivierung erlauben. */
export function isReleasedLike(status: string | DocStatus): boolean {
  return status === "freigegeben" || status === "abgelaufen";
}
