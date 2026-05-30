"use client";

/**
 * MappeShareCard — Mappe direkt an den MD versenden (Issue #231).
 *
 * Sichtbar nur für Inhaber. Öffnet einen Dialog (E-Mail-Adresse + Bestätigung),
 * legt einen signierten 7-Tage-Share an, das Backend versendet die Mail im
 * Hintergrund. Darunter Liste aller bisherigen Shares mit Status:
 *   - active           → wartet auf MD-Öffnung
 *   - downloaded       → wurde n× heruntergeladen (Trust-Signal!)
 *   - pending_confirm  → Empfänger ohne MD-Domain → Two-Step-Confirm (Issue #240)
 *   - expired          → 7 Tage abgelaufen
 *   - revoked          → vom Inhaber widerrufen
 *
 * Issue #240 (Hansen R13-4): zusätzlich wird der **Versand-Status** je Zeile
 * angezeigt — „Mail versendet ✓" / „Mail fehlgeschlagen — erneut" /
 * „Wartet auf Bestätigung" / „Bestätigt am …" statt nur Zähler. So sieht
 * der Inhaber sofort, ob die Mail wirklich rausging oder SMTP gestorben ist,
 * und ob ein nicht-trusted Empfänger den Confirm-Klick schon erledigt hat.
 *
 * Designentscheidung: Liste lädt nach jedem Erfolg neu (kein optimistic update),
 * damit Download-Counter auch Veränderungen durch Public-Zugriffe spiegelt.
 */

import { useCallback, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { apiFetch, ApiRequestError } from "@/lib/api";
import { friendlyError } from "@/lib/errors";
import { Alert, Badge, Button, Card, Input, Spinner } from "@/components/ui";

interface MappeShare {
  id: number;
  recipient_email: string;
  expires_at: string;
  created_at: string;
  download_count: number;
  downloaded_at_first: string | null;
  downloaded_at_last: string | null;
  revoked_at: string | null;
  recipient_confirmed_at: string | null;
  status: "active" | "downloaded" | "expired" | "revoked" | "pending_confirm";
  is_trusted_domain: boolean;
  share_url: string | null;
  email_sent_at: string | null;
  email_failed_at: string | null;
  email_error: string | null;
}

function fmtDateTime(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("de-DE", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function statusTone(s: MappeShare["status"]): "petrol" | "green" | "yellow" | "red" {
  switch (s) {
    case "downloaded":
      return "green";
    case "active":
      return "petrol";
    case "pending_confirm":
      return "yellow";
    case "expired":
      return "yellow";
    case "revoked":
      return "red";
  }
}

function statusLabel(s: MappeShare["status"]): string {
  switch (s) {
    case "downloaded":
      return "Heruntergeladen";
    case "active":
      return "Aktiv";
    case "pending_confirm":
      return "Wartet auf Bestätigung";
    case "expired":
      return "Abgelaufen";
    case "revoked":
      return "Widerrufen";
  }
}

/**
 * Versand-Status (Issue #240) — neben dem fachlichen Status. Zeigt dem Inhaber,
 * ob die Mail wirklich rausging oder nur an der falschen SMTP-Konfiguration
 * gescheitert ist, und gibt bei nicht-trusted Empfängern Auskunft, ob der
 * Confirm-Klick schon erledigt ist.
 */
function dispatchLine(s: MappeShare): { text: string; tone: "green" | "red" | "petrol" | "gray" } {
  if (s.email_failed_at) {
    return { text: "Mail fehlgeschlagen — erneut", tone: "red" };
  }
  if (!s.is_trusted_domain && s.recipient_confirmed_at) {
    return {
      text: `Bestätigt am ${fmtDateTime(s.recipient_confirmed_at)}`,
      tone: "green",
    };
  }
  if (!s.is_trusted_domain && !s.recipient_confirmed_at) {
    return { text: "Wartet auf Bestätigung", tone: "petrol" };
  }
  if (s.email_sent_at) {
    return { text: "Mail versendet ✓", tone: "green" };
  }
  return { text: "Versand läuft …", tone: "gray" };
}

export function MappeShareCard() {
  const [shares, setShares] = useState<MappeShare[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  const reload = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const data = await apiFetch<MappeShare[]>("/api/mappe/share");
      setShares(data);
    } catch (err) {
      if (err instanceof ApiRequestError && err.status === 403) {
        // Nicht-Inhaber → still ausblenden, indem leer bleibt
        setShares([]);
        setLoadError(null);
      } else {
        setLoadError(friendlyError(err, "Shares konnten nicht geladen werden."));
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function handleRevoke(id: number) {
    if (!window.confirm("Diesen Link widerrufen? Der MD kann ihn dann nicht mehr nutzen.")) return;
    try {
      await apiFetch(`/api/mappe/share/${id}/revoke`, { method: "POST" });
      await reload();
    } catch (err) {
      window.alert(friendlyError(err, "Widerruf fehlgeschlagen."));
    }
  }

  function handleCopy(url: string) {
    try {
      navigator.clipboard.writeText(url);
    } catch {
      // Fallback: prompt
      window.prompt("Link kopieren:", url);
    }
  }

  return (
    <Card className="p-5" data-coach="md-versand">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-base font-semibold text-petrol-800">
            Mappe an MD versenden
          </h2>
          <p className="text-sm text-gray-500">
            Erzeugt einen signierten 7-Tage-Download-Link und sendet ihn per E-Mail an die
            Prüfstelle. Sie sehen hier, wann der MD geöffnet hat.
          </p>
        </div>
        <Button onClick={() => setDialogOpen(true)} size="md">
          Mappe an MD versenden
        </Button>
      </div>

      {loadError ? (
        <Alert tone="error">{loadError}</Alert>
      ) : loading ? (
        <div className="flex items-center justify-center h-20 text-cta">
          <Spinner size={24} />
        </div>
      ) : shares.length === 0 ? (
        <p className="text-sm text-gray-400 italic">
          Noch kein Mappen-Link verschickt.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-wider text-gray-500">
              <tr className="border-b border-gray-200">
                <th className="py-2 pr-4">Empfänger</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Versand</th>
                <th className="py-2 pr-4">Downloads</th>
                <th className="py-2 pr-4">Erste Öffnung</th>
                <th className="py-2 pr-4">Gültig bis</th>
                <th className="py-2 pr-4">Aktion</th>
              </tr>
            </thead>
            <tbody>
              {shares.map((s) => {
                const dispatch = dispatchLine(s);
                return (
                  <tr key={s.id} className="border-b border-gray-100">
                    <td className="py-2 pr-4 break-all">
                      <div>{s.recipient_email}</div>
                      {!s.is_trusted_domain && (
                        <div className="text-[11px] text-yellow-700">
                          Domain nicht auf MD-/IKK-Allowlist — Two-Step-Bestätigung
                        </div>
                      )}
                    </td>
                    <td className="py-2 pr-4">
                      <Badge tone={statusTone(s.status)}>{statusLabel(s.status)}</Badge>
                    </td>
                    <td className="py-2 pr-4 text-xs">
                      <span
                        className={
                          dispatch.tone === "green"
                            ? "text-green-700"
                            : dispatch.tone === "red"
                            ? "text-red-700"
                            : dispatch.tone === "petrol"
                            ? "text-petrol-700"
                            : "text-gray-500"
                        }
                        title={s.email_error || undefined}
                      >
                        {dispatch.text}
                      </span>
                    </td>
                    <td className="py-2 pr-4 tabular-nums">{s.download_count}</td>
                    <td className="py-2 pr-4 text-xs text-gray-600">
                      {fmtDateTime(s.downloaded_at_first)}
                    </td>
                    <td className="py-2 pr-4 text-xs text-gray-600">
                      {fmtDateTime(s.expires_at)}
                    </td>
                    <td className="py-2 pr-4">
                      <div className="flex gap-2">
                        {s.share_url ? (
                          <button
                            type="button"
                            onClick={() => handleCopy(s.share_url!)}
                            className="text-xs text-petrol-700 underline hover:no-underline"
                            title="Link kopieren"
                          >
                            Link
                          </button>
                        ) : null}
                        {s.status === "active" ||
                        s.status === "downloaded" ||
                        s.status === "pending_confirm" ? (
                          <button
                            type="button"
                            onClick={() => handleRevoke(s.id)}
                            className="text-xs text-red-700 underline hover:no-underline"
                          >
                            Widerrufen
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {dialogOpen && (
        <SendDialog
          onClose={() => setDialogOpen(false)}
          onSent={async () => {
            setDialogOpen(false);
            await reload();
          }}
        />
      )}
    </Card>
  );
}

// ─── Dialog: Empfänger + Bestätigung ──────────────────────────────────────────

function SendDialog({ onClose, onSent }: { onClose: () => void; onSent: () => void }) {
  const [email, setEmail] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim()) {
      setError("Bitte E-Mail-Adresse des MD-Prüfers eintragen.");
      return;
    }
    if (!confirmed) {
      setError("Bitte bestätigen Sie, dass Sie diesen Empfänger autorisieren.");
      return;
    }
    setSending(true);
    setError(null);
    try {
      await apiFetch("/api/mappe/share", {
        method: "POST",
        body: JSON.stringify({ recipient_email: email.trim() }),
      });
      onSent();
    } catch (err) {
      setError(friendlyError(err, "Versand fehlgeschlagen."));
      setSending(false);
    }
  }

  if (!mounted) return null;

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="mappe-share-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <h2 id="mappe-share-dialog-title" className="text-base font-semibold text-petrol-800">
            Mappe an MD versenden
          </h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600"
            aria-label="Schließen"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="px-6 py-5 space-y-4">
          <p className="text-sm text-gray-600">
            Der Empfänger erhält per E-Mail einen Download-Link zur aktuellen Prüfungsmappe.
            Der Link ist <strong>7 Tage</strong> gültig und kann mehrfach geöffnet werden.
          </p>

          {error && <Alert tone="error">{error}</Alert>}

          <Input
            label="E-Mail-Adresse des MD-Prüfers"
            type="email"
            required
            autoFocus
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="md.pruefer@example.de"
          />

          <label className="flex items-start gap-2 text-sm text-gray-700">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
              className="mt-0.5 rounded border-gray-300 text-petrol-700 focus:ring-cta"
            />
            <span>
              Ich bestätige, dass <strong>{email || "diese Adresse"}</strong> berechtigt ist,
              die Prüfungsmappe (inkl. Patientendaten) zu erhalten.
            </span>
          </label>

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              Abbrechen
            </Button>
            <Button type="submit" loading={sending} disabled={!email || !confirmed}>
              {sending ? "Versende …" : "Link versenden"}
            </Button>
          </div>
        </form>
      </div>
    </div>,
    document.body
  );
}
