"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { apiFetch, ApiRequestError } from "@/lib/api";
import type { Org, User, OrgUpdateRequest, UserUpdateMe, MemberInviteRequest, UserRole } from "@/lib/types";
import { roleLabel } from "@/lib/qb-labels";

// ─── Section wrapper ──────────────────────────────────────────────────────────

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-100">
        <h2 className="font-semibold text-gray-800 text-base">{title}</h2>
      </div>
      <div className="px-6 py-5">{children}</div>
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function KontoPage() {
  const { user, logout, refresh } = useAuth();
  const router = useRouter();

  const [org, setOrg] = useState<Org | null>(null);
  const [members, setMembers] = useState<User[]>([]);
  const [loadingOrg, setLoadingOrg] = useState(true);

  // Profile form
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [phone, setPhone] = useState("");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);

  // Org form
  const [orgName, setOrgName] = useState("");
  const [orgEmail, setOrgEmail] = useState("");
  const [orgSaving, setOrgSaving] = useState(false);
  const [orgMsg, setOrgMsg] = useState<string | null>(null);

  // Invite form
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteFirstName, setInviteFirstName] = useState("");
  const [inviteLastName, setInviteLastName] = useState("");
  const [invitePassword, setInvitePassword] = useState("");
  const [inviteRole, setInviteRole] = useState<UserRole>("pflegekraft");
  const [inviteSaving, setInviteSaving] = useState(false);
  const [inviteMsg, setInviteMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // DSGVO
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [deleteExpanded, setDeleteExpanded] = useState(false);
  const [deleteConfirmInput, setDeleteConfirmInput] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setFirstName(user.first_name);
      setLastName(user.last_name);
      setPhone(user.phone ?? "");
    }
  }, [user]);

  function loadMembers() {
    apiFetch<User[]>("/api/org/members")
      .then(setMembers)
      .catch(() => null);
  }

  useEffect(() => {
    apiFetch<Org>("/api/org")
      .then((o) => {
        setOrg(o);
        setOrgName(o.name);
        setOrgEmail(o.contact_email ?? "");
      })
      .catch(() => null)
      .finally(() => setLoadingOrg(false));

    loadMembers();
  }, []);

  async function handleProfileSave(e: React.FormEvent) {
    e.preventDefault();
    setProfileSaving(true);
    setProfileMsg(null);
    try {
      const payload: UserUpdateMe = {
        first_name: firstName,
        last_name: lastName,
        phone: phone || null,
      };
      await apiFetch("/api/me", { method: "PATCH", body: JSON.stringify(payload) });
      await refresh();
      setProfileMsg("Profil gespeichert.");
    } catch (e) {
      setProfileMsg(e instanceof Error ? e.message : "Fehler beim Speichern.");
    } finally {
      setProfileSaving(false);
    }
  }

  async function handleOrgSave(e: React.FormEvent) {
    e.preventDefault();
    setOrgSaving(true);
    setOrgMsg(null);
    try {
      const payload: OrgUpdateRequest = {
        name: orgName || undefined,
        contact_email: orgEmail || undefined,
      };
      const updated = await apiFetch<Org>("/api/org", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setOrg(updated);
      setOrgMsg("Orgdaten gespeichert.");
    } catch (e) {
      setOrgMsg(e instanceof Error ? e.message : "Fehler beim Speichern.");
    } finally {
      setOrgSaving(false);
    }
  }

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    setInviteSaving(true);
    setInviteMsg(null);
    try {
      const payload: MemberInviteRequest = {
        email: inviteEmail,
        password: invitePassword,
        first_name: inviteFirstName,
        last_name: inviteLastName,
        role: inviteRole,
      };
      await apiFetch("/api/org/members/invite", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setInviteMsg({ type: "success", text: `${inviteFirstName} ${inviteLastName} wurde erfolgreich eingeladen.` });
      // Reset form
      setInviteEmail("");
      setInviteFirstName("");
      setInviteLastName("");
      setInvitePassword("");
      setInviteRole("pflegekraft");
      // Refresh member list
      loadMembers();
    } catch (e) {
      let text = "Fehler beim Einladen.";
      if (e instanceof ApiRequestError) {
        if (e.status === 403) {
          text = "Sie haben keine Berechtigung, Mitglieder einzuladen.";
        } else if (e.status === 409) {
          text = "Ein Benutzer mit dieser E-Mail-Adresse existiert bereits.";
        } else {
          text = e.detail;
        }
      } else if (e instanceof Error) {
        text = e.message;
      }
      setInviteMsg({ type: "error", text });
    } finally {
      setInviteSaving(false);
    }
  }

  async function handleExport() {
    setExporting(true);
    setExportError(null);
    try {
      const data = await apiFetch<unknown>("/api/org/export");
      const json = JSON.stringify(data, null, 2);
      const blob = new Blob([json], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "qpr-daten-export.json";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) {
      setExportError(e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler beim Export.");
    } finally {
      setExporting(false);
    }
  }

  async function handleDeleteOrg(e: React.FormEvent) {
    e.preventDefault();
    if (deleteConfirmInput !== "LÖSCHEN") return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await apiFetch("/api/org/delete", {
        method: "POST",
        body: JSON.stringify({ confirmation: "LÖSCHEN" }),
      });
      await logout();
      router.push("/login");
    } catch (e) {
      setDeleteError(e instanceof ApiRequestError ? e.detail : e instanceof Error ? e.message : "Fehler beim Löschen.");
      setDeleting(false);
    }
  }

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  const canManageMembers = user?.role === "inhaber" || user?.role === "qmb";
  const isInhaber = user?.role === "inhaber";

  // Roles available for invitation depends on inviting user's role
  const invitableRoles: UserRole[] = isInhaber
    ? ["inhaber", "qmb", "pflegekraft"]
    : ["qmb", "pflegekraft"];

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Konto</h1>
        <p className="text-sm text-gray-500 mt-1">
          Profil, Organisation und Mitglieder verwalten
        </p>
      </div>

      {/* Profile */}
      <Section title="Mein Profil">
        <form onSubmit={handleProfileSave} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Vorname
              </label>
              <input
                type="text"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Nachname
              </label>
              <input
                type="text"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Telefon (optional)
            </label>
            <input
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
            />
          </div>
          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={profileSaving}
              className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
            >
              {profileSaving ? "Wird gespeichert …" : "Speichern"}
            </button>
            {profileMsg && (
              <span className="text-sm text-gray-600">{profileMsg}</span>
            )}
          </div>
        </form>
      </Section>

      {/* Org */}
      {!loadingOrg && org && (
        <Section title="Organisation">
          <form onSubmit={handleOrgSave} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Name der Organisation
              </label>
              <input
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                required
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Prüfteil
                </label>
                <span className="inline-flex items-center px-3 py-2 bg-gray-100 rounded-md text-sm text-gray-700 font-medium">
                  {org.pruefteil}
                </span>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Kontakt-E-Mail
                </label>
                <input
                  type="email"
                  value={orgEmail}
                  onChange={(e) => setOrgEmail(e.target.value)}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                />
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button
                type="submit"
                disabled={orgSaving}
                className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
              >
                {orgSaving ? "Wird gespeichert …" : "Speichern"}
              </button>
              {orgMsg && (
                <span className="text-sm text-gray-600">{orgMsg}</span>
              )}
            </div>
          </form>
        </Section>
      )}

      {/* Members list + Invite */}
      {canManageMembers && (
        <Section title="Mitglieder">
          {members.length === 0 ? (
            <p className="text-sm text-gray-500 mb-5">Keine weiteren Mitglieder.</p>
          ) : (
            <div className="overflow-x-auto mb-6">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-100">
                    <th className="text-left py-2 pr-4 font-medium text-gray-600">Name</th>
                    <th className="text-left py-2 pr-4 font-medium text-gray-600">E-Mail</th>
                    <th className="text-left py-2 font-medium text-gray-600">Rolle</th>
                  </tr>
                </thead>
                <tbody>
                  {members.map((m) => (
                    <tr key={m.id} className="border-b border-gray-50 last:border-0">
                      <td className="py-2 pr-4 text-gray-800">
                        {m.first_name} {m.last_name}
                      </td>
                      <td className="py-2 pr-4 text-gray-600">{m.email}</td>
                      <td className="py-2">
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-600">
                          {roleLabel(m.role)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Invite form */}
          <div className="border-t border-gray-100 pt-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">Mitglied einladen</h3>
            <form onSubmit={handleInvite} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Vorname
                  </label>
                  <input
                    type="text"
                    value={inviteFirstName}
                    onChange={(e) => setInviteFirstName(e.target.value)}
                    className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Nachname
                  </label>
                  <input
                    type="text"
                    value={inviteLastName}
                    onChange={(e) => setInviteLastName(e.target.value)}
                    className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  E-Mail-Adresse
                </label>
                <input
                  type="email"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Passwort
                </label>
                <input
                  type="password"
                  value={invitePassword}
                  onChange={(e) => setInvitePassword(e.target.value)}
                  autoComplete="new-password"
                  className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent"
                  required
                  minLength={8}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Rolle
                </label>
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value as UserRole)}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2E86C1] focus:border-transparent bg-white"
                  required
                >
                  {invitableRoles.map((r) => (
                    <option key={r} value={r}>
                      {roleLabel(r)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex items-center gap-3">
                <button
                  type="submit"
                  disabled={inviteSaving}
                  className="px-4 py-2 bg-[#2E86C1] text-white text-sm font-medium rounded-md hover:bg-[#236898] disabled:opacity-50 transition-colors"
                >
                  {inviteSaving ? "Wird eingeladen …" : "Mitglied einladen"}
                </button>
                {inviteMsg && (
                  <span className={`text-sm ${inviteMsg.type === "success" ? "text-green-700" : "text-red-600"}`}>
                    {inviteMsg.text}
                  </span>
                )}
              </div>
            </form>
          </div>
        </Section>
      )}

      {/* Datenschutz */}
      <Section title="Datenschutz">
        <div className="space-y-5">
          {/* Daten exportieren */}
          <div>
            <p className="text-sm text-gray-700 font-medium mb-1">Meine Daten exportieren</p>
            <p className="text-xs text-gray-500 mb-3">
              Laden Sie alle Daten Ihrer Organisation als JSON-Datei herunter (DSGVO Art. 20).
            </p>
            <button
              type="button"
              onClick={handleExport}
              disabled={exporting}
              className="inline-flex items-center gap-2 px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50 hover:border-gray-400 transition-colors disabled:opacity-50"
            >
              {exporting ? (
                <span className="w-4 h-4 border-2 border-gray-400 border-t-transparent rounded-full animate-spin" />
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              )}
              Daten herunterladen
            </button>
            {exportError && (
              <p className="mt-2 text-xs text-red-600">{exportError}</p>
            )}
          </div>

          {/* Organisation löschen — nur Inhaber */}
          {isInhaber && (
            <div className="border-t border-gray-100 pt-5">
              <button
                type="button"
                onClick={() => setDeleteExpanded((v) => !v)}
                className="flex items-center gap-2 text-sm font-medium text-red-700 hover:text-red-800 transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
                Organisation unwiderruflich löschen
                <svg
                  className={`w-4 h-4 ml-auto transition-transform ${deleteExpanded ? "rotate-180" : ""}`}
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth={2}
                >
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {deleteExpanded && (
                <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg space-y-3">
                  <p className="text-sm text-red-800 font-semibold">
                    Achtung: Diese Aktion ist unwiderruflich.
                  </p>
                  <p className="text-xs text-red-700">
                    Alle Daten Ihrer Organisation — Assessments, Dokumente, Ereignisse und
                    Mitglieder — werden dauerhaft gelöscht. Dieser Vorgang kann nicht rückgängig
                    gemacht werden.
                  </p>
                  <form onSubmit={handleDeleteOrg} className="space-y-3">
                    <div>
                      <label className="block text-xs font-medium text-red-800 mb-1">
                        Geben Sie <span className="font-mono font-bold">LÖSCHEN</span> ein, um zu bestätigen:
                      </label>
                      <input
                        type="text"
                        value={deleteConfirmInput}
                        onChange={(e) => setDeleteConfirmInput(e.target.value)}
                        placeholder="LÖSCHEN"
                        className="w-full border border-red-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-400 focus:border-transparent bg-white"
                      />
                    </div>
                    {deleteError && (
                      <p className="text-xs text-red-700">{deleteError}</p>
                    )}
                    <button
                      type="submit"
                      disabled={deleteConfirmInput !== "LÖSCHEN" || deleting}
                      className="px-4 py-2 bg-red-700 text-white text-sm font-medium rounded-md hover:bg-red-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                    >
                      {deleting ? "Wird gelöscht …" : "Organisation endgültig löschen"}
                    </button>
                  </form>
                </div>
              )}
            </div>
          )}
        </div>
      </Section>

      {/* Logout */}
      <div className="flex justify-end">
        <button
          onClick={handleLogout}
          className="px-4 py-2 bg-white border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50 hover:border-gray-400 transition-colors"
        >
          Abmelden
        </button>
      </div>
    </div>
  );
}
