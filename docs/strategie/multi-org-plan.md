# Multi-Org / Berater-als-Kanal — Architektur-Plan (#19)

> Spike-Ergebnis, Stand 2026-05-25. Ziel: ein Berater (und später Träger/Verbund) kann
> mehrere Mandanten-Orgs unter einem Login betreuen — als **Distributionskanal** (B2B2B),
> nicht als zweiseitiger Marktplatz (vgl. Issue #19). Dies ist eine **Fundament-Entscheidung**;
> bewusst als Plan vorgelegt, nicht blind umgesetzt.

## Ausgangslage (verifiziert)
- `User.org_id` ist ein **harter FK (NOT NULL)** → 1 Nutzer ↔ genau 1 Org, kein Org-Switch.
- JWT trägt `org_id` + `role`; `get_current_context()` liefert `(user, org_id, role)`.
- **Gute Nachricht:** Jede Repository-Funktion nimmt `org_id` bereits als Pflichtparameter,
  und die API leitet ihn aus `ctx.org_id` ab. Cross-Tenant-Zugriff → 404 (existenz-verbergend).
  → Der Wechsel betrifft **fast nur, WIE `ctx.org_id` aufgelöst wird**, nicht jede Query.

## Zielmodell
Eine **Membership-Tabelle** als Quelle der Wahrheit für „wer darf in welcher Org was":

```
user_org_membership(
  id, user_id FK, org_id FK, role,            # role pro Org (inhaber/qmb/pflegekraft/berater)
  is_primary bool,                            # „Heim-Org" (= bisheriges user.org_id)
  created_at, uq(user_id, org_id)
)
```
`user.org_id` bleibt zunächst als **Heim-Org** erhalten (nicht löschen) → rückwärtskompatibel.

## Sequenz (jede Stufe einzeln deploybar, additiv)
1. **Membership-Modell + Backfill-Migration** (additiv, nichts liest es): je bestehender User
   → `membership(user, user.org_id, user.role, is_primary=True)`. Risiko ~0.
2. **Aktive Org auflösen in `get_current_context()`:** optionaler `X-Org-Id`-Header (oder Pfad-
   Präfix). Ist gesetzt → gegen Memberships des Users prüfen (kein Member → **404**, existenz-
   verbergend, wie der bestehende Tenant-Schutz). Nicht gesetzt → Heim-Org. Rolle kommt aus der
   Membership der aktiven Org, nicht mehr aus `user.role`. **Hier liegt der ganze Hebel** — der
   Rest des Codes bleibt unverändert, weil er `ctx.org_id`/`ctx.role` nutzt.
3. **Org-Switcher-UI + Berater-Cockpit:** Topbar-Dropdown „Mandant wählen"; API `GET /api/me/orgs`
   liefert die Memberships. Frontend setzt `X-Org-Id` bei jedem Request (api-Client-Layer).
4. **Berater einladen / Mandant verknüpfen:** Flow, der einem Berater-User eine Membership
   (role=berater) zu einer bestehenden Org gibt — mit Zustimmung des Inhabers (Einladung/Annahme),
   nie einseitig. Berater bringt so sein Mandanten-Buch mit.

## Querschnitt / Fallstricke
- **Tenant-Isolation bleibt das oberste Gebot:** aktive Org IMMER gegen Membership validieren
  (jede Anfrage), sonst Daten-Leak über Orgs. Bestehende 404-Disziplin beibehalten.
- **`audit_log.org_id`** = aktive Org (nicht Heim-Org) → wer-was-in-welcher-Org bleibt nachvollziehbar.
- **„Letzter Inhaber"-Schutz** muss **pro Org** gelten (nicht global).
- **Rollen-Guards** (`require_role`) auf die Membership-Rolle der aktiven Org umstellen.
- **JWT:** Org NICHT fest ins Token brennen (sonst Re-Login bei jedem Switch). Token = Identität;
  aktive Org = Request-Kontext (Header) + serverseitige Membership-Prüfung.
- **Onboarding/„letzter Inhaber"/Invite** (org_service) entsprechend auf Memberships heben.

## Aufwand & Empfehlung
- Stufe 1 (Modell+Backfill): **S** · Stufe 2 (Context-Auflösung): **M, kritisch** (Sicherheits-Tests!)
  · Stufe 3 (UI-Switcher): **M** · Stufe 4 (Berater-Invite): **M**.
- **Empfehlung:** Erst Stufe 1+2 mit harten Tenant-Isolations-Tests (Member darf, Nicht-Member → 404,
  Rolle pro Org korrekt), dann UI. Gleiches Fundament erschließt später Träger/Verbund (#19) und
  die Verband-Mengenlizenz — ohne erneuten Umbau.
- **Nicht** als Marktplatz bauen (Liquiditäts-/Vetting-/Take-Rate-Risiko); der Wert ist der Kanal.

## Offene Entscheidungen (für den Inhaber)
1. Org-Kontext per **Header** (`X-Org-Id`) oder per **URL-Präfix** (`/o/{slug}/…`)? (Header = kleinerer Eingriff.)
2. Darf ein Berater **schreiben** oder nur lesen/vorbereiten? (Vorschlag: role=berater = schreiben in
   zugewiesenen Mandanten, aber kein Mitglieder-/Abo-Management.)
3. Abrechnung bei Berater-Mandanten: zahlt der Dienst oder der Berater (Mengenlizenz)?
