# Technisch-organisatorische Maßnahmen (TOM) — QPR-2026

> Beschreibt den **Ist-Stand** der im System umgesetzten Maßnahmen nach Art. 32
> DSGVO. Faktisch (aus Architektur/Code abgeleitet); **offene Punkte** sind markiert.
> Vor Echtbetrieb anwaltlich/DSB-seitig gegenprüfen.

**Auftragsverarbeiter:** [Betreiber QPR-2026 — Rechtsträger eintragen]
**Hosting-Standort:** Hetzner Online GmbH, Rechenzentrum Deutschland (EU).
**Stand:** {{Datum eintragen}} · Software-Stand: feat/qpr-mvp.

## 1. Vertraulichkeit (Art. 32 Abs. 1 lit. b)

**Zutrittskontrolle (physisch):** Auslagerung an Hetzner (zertifiziertes RZ,
ISO 27001) — durch Hetzner-AVV abgedeckt.

**Zugangskontrolle (System):**
- Authentifizierung über JWT in **HttpOnly-Cookies**; Passwörter nur als Hash
  gespeichert (`hash_password`, Passwort-Policy mit Mindestlänge ≥ 10).
- **Account-Lockout** nach mehreren Fehlversuchen + IP-basiertes Rate-Limiting
  (global 240/min, Login 5/min) gegen Brute-Force.
- Produktions-TLS (Let's Encrypt) erzwungen; `cookie_secure=true`, `SameSite`.
- Reverse-Proxy mit eingeschränktem `--forwarded-allow-ips` (kein IP-Spoofing im
  Audit-Log).

**Zugriffskontrolle (Berechtigungen):**
- **Mandantentrennung (Tenant-Isolation):** jede Domänen-Entität ist `org_id`-
  gebunden; Repository-Schicht filtert hart; Cross-Tenant-Zugriffe → 404
  (existenzverbergend).
- **Rollen** (`inhaber`, `qmb`, `pflegekraft`) mit serverseitigen Guards.

**Verschlüsselung:**
- **Transport:** TLS 1.2+ (HTTPS).
- **At-Rest:** hochgeladene Dokumente werden mit **Fernet** (AES-128-CBC + HMAC)
  verschlüsselt abgelegt, sofern `STORAGE_ENCRYPTION_KEY` gesetzt ist.
  → **Pflicht vor Echtdaten:** Key setzen + sicheres Key-Management.
- Postgres ist nur netzintern erreichbar (kein öffentlicher Port).

## 2. Integrität (Art. 32 Abs. 1 lit. b)

- **Append-Only-Audit-Log** über sicherheitsrelevante Mutationen; **keine
  Klartext-PII** im Audit (keine Dokumenttitel/Klarnamen).
- **Pseudonymisierung** im Ereignislog: `sample_person_ref` wird validiert
  (Pseudonyme wie „Person 3"; Klarnamen werden serverseitig mit 422 abgelehnt).
- Eingabevalidierung (Pydantic), Größen-/Upload-Limits, Content-Type-Whitelist.
- Dokumentenlenkung mit Versionierung/Freigabe-Workflow.

## 3. Verfügbarkeit & Belastbarkeit (Art. 32 Abs. 1 lit. c)

- **Backups:** täglicher `pg_dump` + Dokument-Volume-Sicherung, 14-Tage-Rotation
  (Cron); Restore-Verfahren dokumentiert (infra/prod/README).
- Container mit `restart=unless-stopped` (Neustart-Resilienz).
- Per-Org-Quoten (max. 500 Dokumente / 500 MB) gegen Ressourcenerschöpfung.
- Fehler-Monitoring optional über Sentry (DSN konfigurierbar).

## 4. Verfahren zur regelmäßigen Überprüfung (Art. 32 Abs. 1 lit. d)

- Automatisierte Testsuite (Backend, > 430 Tests inkl. Tenant-Isolation,
  Auth, Append-Only-Audit).
- **Offen:** turnusmäßiges externes Pentest/Audit-Verfahren etablieren.

## 5. Betroffenenrechte & Löschung (Art. 17 / 15 / 20)

- **Löschung (Art. 17):** Org-Lösch-Workflow (`POST /api/org/delete`,
  Bestätigung „LÖSCHEN") — physisches Löschen der Dateien + Events/Readiness,
  Anonymisierung der Nutzer, Token-Widerruf, Deaktivierung der Org.
- Einzeldokument-Löschung entfernt die Datei physisch.
- **Aufbewahrung/Purge:** Skript für abgelaufene Tokens/soft-deleted Daten
  (`scripts.purge`); **offen:** als Cron einplanen.
- **Auskunft/Portabilität (Art. 15/20):** `GET /api/org/export` (JSON ohne Secrets).

## 6. Unter-Auftragsverarbeiter

| Dienstleister | Zweck | Standort | Vertrag |
|---|---|---|---|
| Hetzner Online GmbH | Hosting/Infrastruktur | DE (EU) | AVV erforderlich |
| Google Ireland Ltd. (Workspace) | Transaktions-E-Mail (SMTP) | EU/USA (DPA/SCC) | DPA erforderlich |
| Anthropic | KI-Dokumentgenerierung (nur falls aktiviert) | USA (SCC) | DPA erforderlich; ohne `ANTHROPIC_API_KEY` keine Übermittlung |

## Offene TOM-Punkte (zusammengefasst)

- [ ] `STORAGE_ENCRYPTION_KEY` produktiv gesetzt + Key-Management dokumentiert.
- [ ] Unter-Auftragsverarbeiter-Verträge (Hetzner/Google/Anthropic) abgelegt.
- [ ] Purge-Cron aktiviert; externes Sicherheits-Review terminiert.
- [ ] Sentry-DSN gesetzt (Monitoring) — optional, empfohlen.
