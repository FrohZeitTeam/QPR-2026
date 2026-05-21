"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import type { Org, User, OrgUpdateRequest, UserUpdateMe } from "@/lib/types";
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

  useEffect(() => {
    if (user) {
      setFirstName(user.first_name);
      setLastName(user.last_name);
      setPhone(user.phone ?? "");
    }
  }, [user]);

  useEffect(() => {
    apiFetch<Org>("/api/org")
      .then((o) => {
        setOrg(o);
        setOrgName(o.name);
        setOrgEmail(o.contact_email ?? "");
      })
      .catch(() => null)
      .finally(() => setLoadingOrg(false));

    apiFetch<User[]>("/api/org/members")
      .then(setMembers)
      .catch(() => null);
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

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  const canManageMembers = user?.role === "inhaber" || user?.role === "qmb";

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

      {/* Members */}
      {canManageMembers && (
        <Section title="Mitglieder">
          {members.length === 0 ? (
            <p className="text-sm text-gray-500">Keine weiteren Mitglieder.</p>
          ) : (
            <div className="overflow-x-auto">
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
        </Section>
      )}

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
