# Verzeichnis von Verarbeitungstätigkeiten — Auftragsverarbeiter (Art. 30 Abs. 2) — ENTWURF

> ⚠️ Entwurf, keine Rechtsberatung. Durch DSB/Anwält:in finalisieren.

## 1. Verantwortlicher Auftragsverarbeiter

- **Auftragsverarbeiter:** [Betreiber QPR-2026 — Rechtsträger, Anschrift]
- **Vertreter / Ansprechpartner Datenschutz:** [Name, Kontakt] / ggf. DSB: [Name]

## 2. Kategorien von Verarbeitungen im Auftrag

| # | Verarbeitung | Auftraggeber (Verantwortliche) |
|---|---|---|
| V1 | Hosting & Speicherung von QM-/Nachweisdokumenten | angebundene Pflege-/Betreuungsdienste |
| V2 | Self-Assessment (Readiness-Check) inkl. Antworten | dito |
| V3 | Ereignis-/Risikolog (pseudonymisiert) | dito |
| V4 | Dokumentengenerierung (Vorlagen; optional KI) | dito |
| V5 | Nutzerverwaltung/Authentifizierung | dito |
| V6 | Transaktions-E-Mail (Einladung, Passwort-Reset, Hinweise) | dito |

## 3. Kategorien betroffener Personen & Daten

- **Versorgte Personen:** Gesundheits-/Sozialdaten (Art. 9) in Dokumenten/Events —
  im Ereignislog **pseudonymisiert**.
- **An-/Zugehörige:** Kontakt-/Beratungsdaten (in Dokumenten).
- **Mitarbeitende des Verantwortlichen:** Name, dienstliche E-Mail, Rolle, Logindaten (Hash).

## 4. Kategorien von Empfängern

- Unter-Auftragsverarbeiter: Hetzner (Hosting, DE/EU), Google Workspace (E-Mail,
  EU/USA-SCC), Anthropic (KI, USA-SCC, nur bei Aktivierung).
- Keine sonstige Weitergabe an Dritte.

## 5. Drittlandübermittlungen

- Google Workspace / Anthropic: USA — abgesichert über EU-Standardvertragsklauseln
  (SCC) + ergänzende Maßnahmen. Anthropic-Übermittlung **nur**, wenn KI aktiviert
  (`ANTHROPIC_API_KEY` gesetzt).

## 6. Löschfristen

- Org-Daten: Löschung auf Weisung / bei Vertragsende (physische Löschung).
- Backups: 14-Tage-Rotation.
- Refresh-Tokens / soft-deleted Daten: Aufbewahrungs-/Purge-Logik (`scripts.purge`).

## 7. TOM

Siehe [TOMs.md](TOMs.md) (Art. 32).
