# Migrationsplan: QPR-2026 → QM-Cockpit (Atlas)

> **Stand:** 2026-05-31 · **Issue:** #281 · **Scope:** strategischer Migrationsplan.
> Keine Code-Aenderungen — nur Plan. Implementierung erfolgt in Folge-Issues.
>
> **Ausgangslage:** der QPR-2026-Readiness-Check (Selbst-Audit/A-B-C-D, geführte
> Bestandsaufnahme, Mappe + Dokumentengenerator) ist produktiv. Das **QM-Cockpit /
> Pflichten-Atlas** (`/cockpit/atlas`, 221 Pflichten, Inferenz-Engine, Calendar,
> Compliance-Score) liegt seit Issues #245–#262 daneben. Beide adressieren denselben
> Nutzer und sollen organisch zusammenwachsen — **nicht per Bigbang**.
>
> **Leitprinzipien:**
> 1. **Single Source of Truth** — Realität einmal erfassen (`org_facts`), beide
>    Sichten lesen daraus. Keine Doppel-Erfassung.
> 2. **Rückwärtskompatibilität** — bestehende User dürfen nichts verlieren
>    (Antworten, Mappen-Items, Dokumente, Override-History).
> 3. **Kein Zwangs-Umzug** — Phase-A bietet beides parallel an; Wahl liegt beim Nutzer.
> 4. **Append-Only-Audit** — Übergangs-Aktionen (Auto-Inferenz aus Altdaten,
>    Override-Migration) müssen revisionssicher nachvollziehbar sein.

---

## Sektion 1 — User-/Org-Datenbank-Migration

Ziel: bestehende QPR-2026-Org soll **ohne Daten-Re-Eingabe** das Atlas-Cockpit
nutzen können. Der Atlas filtert seine 221 Pflichten anhand des **Organisations-
Profils** (Rechtsform, Größe, Region, Leistungsspektrum, Funktionsträger). Das
meiste davon haben wir bereits — wir füllen nur die Lücken und materialisieren
es im `org_facts`-Layer.

### 1.1 Vorhandene Profil-Spalten (`organizations`-Tabelle) — KEINE Migration nötig

Stand `app/models/organization.py` (verifiziert):

| Spalte | Atlas-Profil-Fakt | Status |
|---|---|---|
| `pruefteil` (1a/1b) | `profil.einrichtungsart` (ambulant/Betreuung) | vorhanden |
| `postal_code` | `profil.region` (Bundesland via PLZ-Mapping) | **vorhanden** |
| `rechtsform` | `profil.rechtsform` | **vorhanden** |
| `legal_name`, `ust_id`, `register_no` | Stammdaten Doku-Kopf | vorhanden |
| `offers_aki`, `offers_phkp` | `profil.leistungen.aki/phkp` | vorhanden |
| `leistungsspektrum`, `versorgungsgebiet` | Leistungsspektrum | vorhanden |
| `leitung_name`, `leitung_qualifikation`, `qmb_name`, `hygiene_beauftragter`, `dsb_name`, `traeger_name`, `stellv_leitung_name`, `pflegesoftware` | Funktionsträger | vorhanden |
| `parent_org_id` | Multi-Standort-Träger | vorhanden |

**Befund:** Schema-seitig brauchen wir für die 221-Atlas-Filterung **keine neuen
Spalten**. Alle relevanten Profil-Attribute existieren bereits durch den
Profil-Wizard (Issue #251) und die Stammdaten-Erweiterungen 0004/0007.

### 1.2 Was MUSS hinzukommen — `org_facts`-Eintraege (additiv, keine Schema-Migration)

Die Atlas-Filter-Engine (`apps/backend/app/services/atlas_*`) liest aus
`org_facts`, nicht direkt aus `organizations`. Wir brauchen also eine
**Backfill-Migration** (Data-Migration, nicht DDL), die für jede bestehende Org
die folgenden `OrgFact`-Einträge erzeugt:

| `fact_key` | Quelle (heute) | `source` | `confidence` | `reason` |
|---|---|---|---|---|
| `profil.einrichtungsart` | `organizations.pruefteil` (1a→ambulant, 1b→betreuung) | `stammdaten` | `abgeleitet` | "Backfill aus pruefteil" |
| `profil.rechtsform` | `organizations.rechtsform` | `stammdaten` | `explizit` | "Backfill aus org.rechtsform" |
| `profil.bundesland` | `organizations.postal_code` → PLZ→Bundesland-Mapping | `stammdaten` | `abgeleitet` | "Backfill aus PLZ" |
| `profil.leistungen.aki` | `organizations.offers_aki` | `stammdaten` | `explizit` | "Backfill" |
| `profil.leistungen.phkp` | `organizations.offers_phkp` | `stammdaten` | `explizit` | "Backfill" |
| `profil.funktionstraeger.qmb_vorhanden` | `qmb_name IS NOT NULL` | `stammdaten` | `abgeleitet` | "Backfill aus qmb_name" |
| `profil.funktionstraeger.dsb_vorhanden` | `dsb_name IS NOT NULL` | `stammdaten` | `abgeleitet` | "Backfill aus dsb_name" |
| `profil.funktionstraeger.hygiene_vorhanden` | `hygiene_beauftragter IS NOT NULL` | `stammdaten` | `abgeleitet` | "Backfill aus hygiene_beauftragter" |
| `profil.mitarbeiter_count` | `COUNT(staff_members)` | `staff` | `abgeleitet` | "Backfill aus staff_members" |
| `profil.standort_typ` | `parent_org_id IS NULL` → "haupt/standort" | `stammdaten` | `abgeleitet` | "Backfill aus parent_org_id" |

**Wichtig — Idempotenz:** die Backfill-Migration MUSS per `UniqueConstraint("org_id","fact_key")` (existiert: `uq_org_fact_org_key`) re-runbar sein, ohne Duplikate zu erzeugen. Pattern: `INSERT … ON CONFLICT DO NOTHING` bzw. Pre-Check pro Fakt.

**Wichtig — `confidence`:** Backfill setzt `abgeleitet`, **nicht** `explizit`. So
gewinnt eine spätere manuelle Korrektur des Nutzers (Profil-Wizard) IMMER gegen
die heuristische Ableitung (Architektur §3.3, ADR 0004).

### 1.3 Implementierung

- **Neue Alembic-Migration**: `00XX_atlas_profile_backfill.py` (Data-Migration,
  keine DDL).
  > TODO (Issue #281): Platzhalter `00XX` ist noch nicht durch die finale
  > Revision-Nummer ersetzt — wird beim Mergen der Migration mit
  > `alembic revision`-Output befuellt. Bis dahin keinen produktiven Run starten.
- Wiederverwendbarer Service: `app/services/atlas_profile_backfill.py` mit
  `backfill_org(org_id: int, db: Session) -> int` (return: #facts geschrieben).
- Aufrufbar auch ad-hoc nach **neuer Onboarding-Profil-Wizard-Submission**
  (Issue #251), damit Atlas sofort gefiltert wird.
- **Tests:** `tests/test_atlas_profile_backfill.py` — Idempotenz, Pruefteil-Mapping,
  PLZ→Bundesland für je 2-3 PLZ je BL, leere staff_members.
- **Keine** Backfill-Migration für `OrgPflichtStatus` — dieser wird durch die
  Inferenz-Engine (Issue #248) erst bei Bedarf gefuellt.

---

## Sektion 2 — Begriffs-Umbenennung im UI (Glossar-Mapping)

Die Begriffslandschaft wird konsolidiert. Nicht alles wird umbenannt — z.T. bleiben
parallele Begriffe (Phase A), z.T. wird der alte Begriff Untermenge des neuen
(Phase B). Das Glossar (`apps/web/lib/glossary.ts`) und die Sidebar (`AppSidebar.tsx`)
sind die Single-Source-of-Truth für UI-Begriffe.

### 2.1 Mapping-Tabelle (alt → neu)

| # | Alt (QPR-2026-Sicht) | Neu (QM-Cockpit-Sicht) | Sichtbar in |
|---|---|---|---|
| 1 | "Readiness-Check" | "Compliance-Cockpit" (Sammelbegriff) | Sidebar, Dashboard, Hero |
| 2 | "Readiness-Check (Bestandsaufnahme)" | "Compliance-Cockpit · MD-Prüf-Sicht" | `/readiness/[id]/bestandsaufnahme` |
| 3 | "QPR-2026" (Brand-Untertitel) | "QM-Cockpit · QPR-2026 + Atlas" | Sidebar-Brand, Footer |
| 4 | "Pflichten-Cockpit" | "Compliance-Cockpit · Pflichten-Atlas" | `/cockpit/atlas`, Sidebar |
| 5 | "Prüfaspekt" / "Item" | "Pflicht" (atlas-konsolidiert) | Atlas-Detail, Cockpit-Tiles |
| 6 | "Selbst-Audit" / "ABCD-Bewertung" | "Express-Modus · Selbst-Note" | Legacy-Pfad, Hilfe-Texte |
| 7 | "Geführte Bestandsaufnahme" | "Intake-Dialog" (intern) bzw. "Geführter Profil-Check" (UI) | `/readiness/[id]/bestandsaufnahme` |
| 8 | "Mappe" (Dokumentenmappe) | "Prüf-Mappe" (Begriff bleibt, präziser) | `/dokumente` |
| 9 | "Dokumente & Mappe" | "Mappe & Nachweise" | Sidebar-Item |
| 10 | "Score" / "Note" | "Compliance-Score" (0–100, atlas-basiert) | Dashboard, Cockpit |
| 11 | "Ampel A/B/C/D" | "Bereitschafts-Signal (stark/teil/offen/n.z.)" | Intake, Atlas-Detail |
| 12 | "Lücke" | "Offene Pflicht" | Maßnahmenplan, Dashboard |
| 13 | "Pflichtenheft" (informell) | "Pflichten-Atlas" | Marketing, Hilfe |
| 14 | "Vorlage" | "Vorlage" *(unverändert — Begriff trägt)* | Dokumente |
| 15 | "Prüfteil 1a/1b" | "Einrichtungsart" (UI) — Code-intern weiter 1a/1b | Onboarding, Konto |
| 16 | "Fachgespräch üben" | "Fachgespräch-Simulator" | Sidebar |
| 17 | "Laufend aktuell halten" | "QM-Kalender" (atlas-getriggert) | Sidebar, Calendar-Widget |
| 18 | "Maßnahmenplan" | "To-Do-Plan" bzw. "Pflicht-Plan" | Report, Bestandsaufnahme |
| 19 | "Ereignislog" | "Audit-Trail · Ereignisse" | Sidebar |
| 20 | "QMB / DSB / PDL" | "QMB / DSB / PDL" *(unverändert — Fachbegriffe behalten)* | Rollen-Filter |

### 2.2 Umsetzungs-Schritte

1. **Glossar erweitern** (`apps/web/lib/glossary.ts`): neue Keys
   `ComplianceCockpit`, `PflichtenAtlas`, `IntakeDialog`, `Pflicht`,
   `ComplianceScore`, `BereitschaftsSignal` ergänzen — alte Keys (z.B.
   `Readiness`, `Ampelbewertung`) bleiben für Tooltip-Konsistenz erhalten,
   Texte werden aktualisiert ("ehemals Readiness-Check, jetzt Teil des
   Compliance-Cockpits").
2. **Sidebar** (`AppSidebar.tsx`): Labels in Phase A unverändert
   ("Readiness-Check", "Dokumente & Mappe"). In Phase B: neue Labels +
   feature-flag `cockpit_mode=atlas|readiness|hybrid` (org-scoped Setting).
3. **Brand-Untertitel** (`AppSidebar.tsx:196`): "QPR-2026 · QM-Cockpit"
   ab Phase A, danach "QM-Cockpit" als Haupt-Brand.
4. **Marketing-Site** (`apps/marketing` / Landing): Phase B koordiniert
   mitziehen, sonst widersprüchliche Außenkommunikation.
5. **Persona-Tests**: Wissensbasis (`docs/persona-tests/_wissensbasis.md`)
   um Begriffs-Mapping ergänzen, damit Test-Personas konsistent reagieren.

### 2.3 Keine Umbenennung im Code-Layer

Endpunkt-Pfade (`/api/readiness/...`, `/api/cockpit/atlas/...`), Datenbank-
Tabellen (`readiness_*`, `intake_*`, `org_pflicht_status`) und Model-Klassen
bleiben **unverändert**. Umbenennung von Code würde Tests, Migrations und
Persistenz-Verträge brechen — nur UI-Text wird angepasst.

---

## Sektion 3 — Bestands-Mappen-Übernahme

Die **Prüf-Mappe** (Dokumentenmappe, `mappe_items` / `mappe_share`) ist orthogonal
zum Atlas-Cockpit: sie sammelt **konkrete Dokumente** (Hygieneplan, Notfall-Konzept,
…) und Nachweise — der Atlas listet **abstrakte Pflichten**. Beide Sichten
können auf denselben Beleg zeigen.

### 3.1 Bestehendes Modell bleibt unverändert

- `mappe_items` bleibt **erhalten** (auch nach Phase C).
- Bestehende Mappen-Inhalte (Custom-Uploads, generierte Vorlagen, Sortierung)
  bleiben unangetastet — kein Datenverlust, keine Re-Indizierung.
- `mappe_share` / Domain-Allowlist (Issue #240) bleibt aktiv.
- `mappe_share_confirm` (Two-Step) bleibt aktiv.

### 3.2 Optional (Phase B): `pflicht_id`-Tag auf Mappen-Items

Damit ein Mappen-Item im Atlas-Cockpit als "Beleg" für eine Pflicht erscheint:

- **Schema-Erweiterung** (additiv, nullable): `mappe_items.pflicht_id NULLABLE String(120)`
  (gleicher Format-Vertrag wie `org_pflicht_status.pflicht_id`).
- **Backfill via `item_template_map`**: das bestehende Mapping
  (`app/services/item_template_map.py`) verknüpft checklist_items → Templates.
  Über eine **zweite Mapping-Tabelle** `template_to_pflicht_map.py` (oder
  YAML-Seed) wird `template_id → pflicht_id` aufgelöst. Daraus ergibt sich
  transitiv `mappe_item.template_id → pflicht_id`.
- **UI-Effekt**: im Pflicht-Detail (Issue #258) erscheint eine Sektion
  "Belege in Ihrer Mappe" mit Deeplink zum Mappen-Item.
- **Inferenz-Effekt** (Issue #248): die Anwesenheit eines Mappen-Items
  (`mappe_items.pflicht_id = X`) ist ein neuer Fakt-Quelle für
  `OrgPflichtStatus(pflicht_id=X)` mit `status_quelle="dokument-import"`.

### 3.3 Keine Migration der Mappe selbst

Es gibt **kein** "Re-Sort der Mappe nach Atlas-Pflichten" als Default. Die Mappe
bleibt MD-Prüfer-tauglich nach QPR-2026-Reihenfolge. Optional kann eine zweite
**Atlas-Sicht** der Mappe angeboten werden (Phase B), die dieselben Items nach
Pflicht-ID gruppiert (View-Layer, keine Daten-Umzug).

### 3.4 Implementierungs-Reihenfolge

1. **Phase A** — nichts ändern. Mappe wie heute.
2. **Phase B** — `pflicht_id`-Spalte (additiv, nullable) + Backfill aus
   `item_template_map`. UI-Sektion "Belege" im Atlas-Detail.
3. **Phase C** — optional zweite Mappen-Sicht "nach Atlas-Pflichten gruppiert".

---

## Sektion 4 — Roll-out-Phasen

### Phase A — Parallel-Betrieb (Q3/2026)

**Hypothese:** Bestandsuser sind vom Readiness-Check geprägt — Bigbang würde
verunsichern. Wir bieten beides an und messen Nutzung.

- **UI**: Sidebar zeigt BEIDE Einträge ("Readiness-Check" + "Pflichten-Cockpit").
- **Onboarding**: Profil-Wizard (Issue #251) wird zur **gemeinsamen Eintrittstür**
  — die erfassten Fakten füttern beide Sichten.
- **Backfill** (Sektion 1.2) läuft einmalig für alle bestehenden Orgs.
- **Glossar**: aktualisierte Tooltip-Texte; neue Begriffe noch nicht prominent.
- **Marketing**: "neu: Pflichten-Atlas als Ergänzung zum Readiness-Check".
- **Telemetrie**: Nutzung beider Sichten pro Org pro Woche; Conversion
  Onboarding → Atlas-Erstnutzung; Dropoff-Punkte. Entscheidet Phase-B-Cutover.
- **Exit-Kriterium**: 60% der aktiven Orgs nutzen Atlas in ≥1 Session/Woche.
  ODER NPS-Befragung positiv. Worst case: 6 Monate harte Beobachtung.

### Phase B — Atlas-Default, Readiness als Express-Modus

**Hypothese:** Atlas trägt den Kernworkflow. Readiness-Check bleibt als
**schnelle Express-Variante** ("Morgen-Prüfung", Issue #256) erhalten — ist aber
ein **Subset / Lens** auf dieselbe Atlas-Datenbasis, kein paralleles System.

- **UI**: Sidebar führt "Compliance-Cockpit" als Haupteinstieg, "Express-Check"
  als Unterpunkt.
- **Begriffs-Umbenennung** (Sektion 2.1) wird durchgezogen.
- **Mappen-`pflicht_id`-Tag** (Sektion 3.2) wird aktiv.
- **Compliance-Score** (Issue #249) wird zur Haupt-KPI; ABCD-Selbst-Note nur
  noch im Express-Modus als Sanity-Check.
- **Migration alter `readiness_responses`**: Antworten bleiben gespeichert,
  speisen den Atlas via Inferenz-Engine (`intake → org_facts → org_pflicht_status`).
- **Marketing-Site komplett umstellen**.
- **Exit-Kriterium**: Express-Modus < 10% aller Sessions, Atlas-Nutzung
  stabil > 80%. Support-Tickets zur Readiness-Klassik gehen gegen Null.

### Phase C — Readiness-Klassik deprecated

**Hypothese:** Atlas + Express decken alle Use-Cases ab. Die alte ABCD-Klassik-View
(`/readiness/[id]/page.tsx`-Direktanzeige) hat keinen Mehrwert mehr.

- **UI**: alte ABCD-Klassik-View wird abgeschaltet (Redirect zu Express-Modus
  oder Atlas-Detail). `readiness/[id]/page.tsx:38–39` (Konsolidierungs-Redirect
  ist bereits vorbereitet) wird zum harten Default.
- **Backend**: `readiness_*`-Tabellen bleiben (Audit-/Datenschutz-Pflicht),
  aber keine Schreibpfade mehr aus dem UI.
- **Migration finalisieren**: alle Orgs ohne explizites Opt-out werden
  endgültig auf `cockpit_mode=atlas` gesetzt.
- **Begriffs-Bereinigung im Code-Kommentar-Layer** (Schritt für Schritt,
  kein Bigbang).
- **Datenaufbewahrung**: alte Readiness-Daten bleiben für mindestens 10 Jahre
  abrufbar (MD-Prüf-Audit-Pflicht).
- **Exit-Kriterium**: keiner — Phase C ist End-Zustand.

### Roll-back-Plan

Jede Phase ist **rückwärts schaltbar** per Feature-Flag `cockpit_mode` pro Org:

- `readiness` → alte Klassik-View (Phase 0)
- `hybrid` → Phase A (beide sichtbar)
- `atlas` → Phase B/C (Atlas-Default)

`org_facts`-Backfill ist **idempotent und additiv** — kein Roll-back nötig.

---

## Anhang A — Betroffene Files (Implementierungs-Hinweise)

| Layer | Datei | Phase | Aktion |
|---|---|---|---|
| Backend | `app/services/atlas_profile_backfill.py` | A | neu, Service |
| Backend | `migrations/versions/00XX_atlas_profile_backfill.py` | A | neu, Data-Migration |
| Backend | `app/services/item_template_map.py` | B | erweitern um `template_to_pflicht_map` |
| Backend | `migrations/versions/00YY_mappe_items_pflicht_id.py` | B | additiv `pflicht_id` nullable |
| Backend | `app/models/mappe_*` | B | `pflicht_id`-Feld |
| Frontend | `lib/glossary.ts` | A→C | Begriffe erweitern/aktualisieren |
| Frontend | `components/AppSidebar.tsx` | A→B | Labels + cockpit_mode-Switch |
| Frontend | `app/(app)/cockpit/atlas/page.tsx` | B | "Belege"-Sektion einblenden |
| Frontend | `app/(app)/dokumente/page.tsx` | B | Atlas-Sicht der Mappe (optional) |
| Frontend | `app/(app)/readiness/page.tsx` | C | Redirect-Default zu Atlas |
| Docs | `docs/persona-tests/_wissensbasis.md` | A | Begriffs-Mapping ergänzen |
| Marketing | Landing-Pages | B | Begriffs-Rollout |

## Anhang B — Offene Fragen / Risiken

1. **PLZ→Bundesland-Mapping**: brauchen wir den vollen Datensatz (>8000 PLZ-Bereiche)
   oder genügt die ersten 2 Ziffern? Für Atlas-Filter (Bundesland-spezifische Pflichten)
   reicht 2-stellig.
2. **Express-Modus als Subset**: Wenn der User im Express-Modus eine Antwort gibt,
   überschreibt das die feinere Intake-Antwort? → Klare Override-Regel (manuell >
   abgeleitet) bereits vorhanden, muss aber UI-seitig kommuniziert werden.
3. **`mappe_items.pflicht_id` bei Custom-Uploads** (kein Template): manueller Tag-Dialog
   nötig. Phase-B-Designaufgabe.
4. **Datenschutz Phase C**: Aufbewahrungsfristen Klassik-Daten mit DSB abklären.
5. **Onboarding-Reihenfolge** Phase A vs. B: heute ist Readiness der Default-Einstieg;
   in Phase A müssen wir entscheiden, ob Profil-Wizard → Readiness ODER Profil-Wizard
   → Atlas-Dashboard als Default-Landing-Page dient. Empfehlung: Atlas-Dashboard ab
   Phase A für Neuregistrierungen, Bestandsuser bleiben auf Readiness-Landing.
