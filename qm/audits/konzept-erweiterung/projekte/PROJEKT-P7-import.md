# PROJEKT P7 — Daten-Import aus Pflegesoftware (R4, CSV-MVP)

> Umsetzungsreife Spezifikation. Stand 2026-05-25. Owner-Teammate: `p7-import` (Team `qpr-r1r2`).
> Quelle der Richtung: [forschungsrichtungen.md §R4](../forschungsrichtungen.md), [_konzept.md Rang 5](../_konzept.md).
> Leitsatz: **Nicht gegen MEDIFOX DAN / Connext Vivendi konkurrieren — andocken.** Stammdaten,
> Mitarbeiter, Leistungen und Ereignisse aus deren Datei-Exports importieren, Doppeleingabe senken
> (Kern-Painpoint jedes QM-Tools), den `facts`-Graph (P1) füttern. MVP = **CSV/Excel-Export-Mapping,
> NICHT Voll-API/GDT/FHIR**.

---

## 1. Mappt auf

- **Forschungsrichtung R4** (Integration / Daten-Import aus den Doku-Systemen), Rang 5 „Komplement"
  der Konzept-Priorisierung.
- **Abhängig von P1** (R1-Daten-Engine): Der `facts`-Layer (`org_facts` + `facts_service`) ist das
  **Importziel**. P7 ist ein *Faktenlieferant*, kein eigenes Wahrheits-Silo.
- **Speist** P-Alltag (Fortbildungs-Wächter aus importierten `staff.training_history`) und
  P-Mappe (mehr belegte Fakten → dichteres Coverage-Deckblatt).
- **Painpoint:** „Doppeleingabe" — der Dienst pflegt Stammdaten/Personal bereits in MEDIFOX/Vivendi;
  ohne Import muss er sie für QPR-Famora ein zweites Mal erfassen. Das bremst Onboarding und Adoption.

---

## 2. Ziel & Nutzen

**Ziel:** Ein Dienst lädt einen **Datei-Export aus seiner Pflegesoftware** (CSV/Excel) hoch, ordnet
dessen Spalten per Assistent unseren Feldern zu, sieht eine **Vorschau mit Validierung + Dedup**, und
übernimmt die Daten mit einem Klick in `organizations` / `staff_members` / `events` und in den
`org_facts`-Graph.

**Nutzen:**
- **Killt die Doppeleingabe-Hürde** beim Onboarding (Bestandskunde bringt 30 Mitarbeitende in 2 Minuten
  statt 30 Einzelformularen).
- Macht uns zum **Komplement statt Konkurrent** der Incumbents — wir konsumieren ihre Daten, ersetzen
  ihre Doku nicht (deckt sich mit der Marktanalyse: „Schicht *über* der Doku").
- **Verstärkt den Moat:** mehr Fakten → dichterer Graph → höhere Wechselkosten (R1-These).

**Bewusst klein:** MVP ist *importieren*, nicht *synchronisieren*. Einmaliger/manueller Upload, kein
Live-Connector, keine Rückschreibung. Format-Heterogenität wird per **konfigurierbarem Mapping** statt
per Anbieter-API gelöst — das ist die einzige robuste MVP-Strategie (siehe §12).

### MVP-Quellsysteme (mit 1–2 konkreten beginnen)
Recherche-Befund zu realen Exporten:
- **MEDIFOX DAN ambulant:** Klienten-Stammdaten gehen als **proprietäres `.mfBrdg`** raus (kein
  offenes CSV → out-of-scope), aber **Pflegestatistik, Controlling und Lohnbuchhaltungs-/FiBu-Übergabe
  exportieren als CSV** ([Quelle](https://wissen.medifoxdan.de/display/MAKB)). Mitarbeiter-Stammdaten
  sind im „Stammdaten/Mitarbeiter"-Modul pflegbar und über die Auswertungs-/Statistik-Exporte als
  CSV/Excel ziehbar.
- **Connext Vivendi NG:** verwaltet Klienten, Mitarbeiter, Kostenträger, Leistungen zentral; bietet
  **zertifizierte DATEV-/FiBu-Schnittstellen** und **automatisches Befüllen + Export von Word-/Excel-Vorlagen**
  aus Stammdaten ([Quelle](https://www.connext.de/software/vivendi.aspx)).

→ **Kleinster gemeinsamer Nenner beider Welten = CSV/Excel.** Darum:
- **MVP-Profil A: „MEDIFOX-Mitarbeiterliste (CSV/Excel)"** — Personalstamm → `staff_members`.
- **MVP-Profil B: „Generisches CSV/Excel"** (frei mappbar) — fängt Vivendi-Excel-Exporte und alle
  übrigen Anbieter ab, ohne pro Anbieter Code zu bauen.

Beide Profile teilen dieselbe Engine; ein Profil ist nur ein **vordefiniertes Spalten-Mapping**.

---

## 3. Abhängigkeiten

| Abhängigkeit | Art | Status |
|---|---|---|
| **P1 facts** (`org_facts`, `facts_service.set_fact`, `_FACT_SOURCES` enthält bereits `stammdaten`/`staff`/`event`/`doc`) | **harte Vorbedingung** — Importziel | vorhanden (Migration 0017) |
| `StaffMember`-Modell + Create-Pfad (`app/api/staff.py:86`) | Schreibziel Personal | vorhanden |
| `Event`/`EventAction`-Modell + `event_repository.create_event` | Schreibziel Ereignisse | vorhanden |
| `Organization`-Modell + `_ORG_COLUMN_MAP` in `facts_service` | Schreibziel Stammdaten | vorhanden |
| Upload-Pipeline (`documents.py` Upload/Batch, `document_service.upload_document`, CSV in `ALLOWED_CONTENT_TYPES`) | Datei-Annahme + Speicherung | vorhanden, wiederverwenden |
| `audit_service.log` | DSGVO-Nachweis je Import | vorhanden |

**Reihenfolge:** P7 baut **nach** P1-Engine-Kern. Ohne `facts_service` müsste P7 Faktenprojektion
duplizieren. P7 darf vor vollständigem QB2–5-Rollout starten, weil es nur in die Primärtabellen +
`org_facts` schreibt, nicht in die Regelschicht.

---

## 4. Datenmodell & Migrationen

Zwei neue Tabellen (Migration **`0019_import_jobs.py`**, additiv, kein Eingriff in Bestand).
Tenant-scoped (`org_id`), Soft-Delete-fähig analog `documents`.

### 4.1 `import_jobs` — ein Upload-/Import-Vorgang
```
id                PK
org_id            FK organizations ON DELETE CASCADE, index
source_profile    String(40)   -- 'medifox_staff_csv' | 'generic_csv'
target_entity     String(20)   -- 'staff' | 'org' | 'event'  (CHECK)
status            String(20)   -- 'hochgeladen'|'gemappt'|'vorschau'|'committed'|'abgebrochen'|'fehler' (CHECK)
original_filename String(255)
storage_key       String(...)  -- wiederverwendet aus document_storage (Datei liegt verschlüsselt im Storage)
detected_columns  JSON         -- erkannte Quell-Spaltennamen [str]
column_mapping    JSON         -- {quellspalte: zielfeld} vom Assistenten/Profil
row_count         Integer      -- Zeilen in der Quelldatei
delimiter         String(4)    -- ';' | ',' | '\t'  (DE-CSV oft ';')
encoding          String(20)   -- 'utf-8' | 'cp1252' (MEDIFOX/Excel-DE oft Windows-1252)
created_count     Integer  default 0
updated_count     Integer  default 0
skipped_count     Integer  default 0   -- Dedup-Treffer ohne Änderung
error_count       Integer  default 0
created_by_user_id FK users
created_at / updated_at / committed_at / deleted_at
```

### 4.2 `import_row_results` — Zeilen-Log (Validierung/Dedup-Audit, append-only nach Commit)
```
id              PK
import_job_id   FK import_jobs ON DELETE CASCADE, index
row_index       Integer      -- 1-basiert, Zeile in der Quelldatei
outcome         String(20)   -- 'created'|'updated'|'skipped'|'error'  (CHECK)
target_table    String(40)   -- 'staff_members' | ...
target_row_id   Integer | null
dedup_match_id  Integer | null   -- getroffene Bestandszeile (bei updated/skipped)
messages        JSON         -- [{level:'warn'|'error', field, text}]
created_at
```
**DSGVO:** `messages`/`detected_columns` dürfen **keine Klardaten** persistieren, die später
unlöschbar wären — Fehlertexte referenzieren Feldname + Zeilennummer, nicht den Wert
(„Zeile 7, `email`: ungültiges Format"), analog zur bestehenden Audit-Log-Regel in
`document_service.upload_document`. Die hochgeladene Rohdatei wird nach Commit/Abbruch aus dem Storage
gelöscht (best-effort, wie `document_storage.delete`), spätestens per Retention-Job nach 30 Tagen.

### 4.3 KEIN neues Faktenmodell
Importierte Daten landen in den **bestehenden** Primärtabellen + `org_facts`. P7 ruft
`facts_service.set_fact(..., source='staff'|'stammdaten'|'event', source_ref_id=<row_id>,
confidence='explizit')` auf — der Import ist eine explizite Nutzerhandlung, gewinnt also gegen
abgeleitete Fakten, respektiert aber bestehende explizite Werte gemäß `set_fact`-Logik
(`explizit > abgeleitet`).

---

## 5. API/Endpunkte

Neuer Router `app/api/imports.py`, Prefix `/api/imports`, alle hinter `require_usable_org`
(tenant-isoliert; Cross-Tenant → 404). Vier-Schritt-Fluss **Upload → Mapping → Vorschau → Commit**:

| Methode | Pfad | Zweck |
|---|---|---|
| `POST` | `/api/imports` | Datei hochladen (`UploadFile` + `source_profile`, `target_entity`). Parst Header, erkennt `delimiter`/`encoding`, legt `import_jobs` an, liefert `detected_columns` + Profil-Mapping-Vorschlag. Rate-Limit `10/minute`. |
| `GET` | `/api/imports` | Eigene Import-Jobs auflisten (Onboarding-Historie). |
| `GET` | `/api/imports/{job_id}` | Job-Status + Mapping + Zählwerte. |
| `PUT` | `/api/imports/{job_id}/mapping` | `column_mapping` setzen/ändern (Assistent). Validiert Zielfelder gegen erlaubte Felder des `target_entity`. Status → `gemappt`. |
| `GET` | `/api/imports/{job_id}/preview?limit=50` | Trockenlauf: parst N Zeilen mit aktuellem Mapping, gibt **pro Zeile** `{values, outcome(create/update/skip/error), dedup_match, messages}` zurück. **Schreibt nichts.** Status → `vorschau`. |
| `POST` | `/api/imports/{job_id}/commit` | Übernimmt alle gültigen Zeilen in Primärtabellen + `org_facts`. Schreibt `import_row_results`, aktualisiert Zählwerte, `audit_service.log("import.commit")`, Status → `committed`. Rate-Limit `5/minute`. Idempotenz-Schutz: Commit nur aus Status `vorschau`. |
| `DELETE` | `/api/imports/{job_id}` | Job abbrechen/löschen (Soft-Delete + Rohdatei aus Storage entfernen). |

Antwort-Schemas in `app/schemas/import_job.py` (`ImportJobResponse`, `ImportPreviewResponse`,
`ImportMappingRequest`).

---

## 6. Services / Kernlogik

Neuer Service `app/services/import_service.py`. Vier klar getrennte Bausteine:

### 6.1 Parser (`_parse_table`)
- CSV (`csv`-Modul) + Excel (`openpyxl`, read-only) → einheitliche `list[dict]` (Header → Werte).
- **Encoding-/Delimiter-Erkennung** ist Pflicht, nicht Kür: deutsche Pflegesoftware/Excel liefert
  häufig **`;`-getrennt und Windows-1252-kodiert** (Umlaute!). Heuristik: BOM prüfen, `;` vs `,`
  zählen, Fallback `utf-8` → `cp1252`. Ergebnis in `import_jobs.delimiter`/`.encoding` festhalten.
- Header-Normalisierung (trim, lowercase) für Mapping-Vorschlag.

### 6.2 Spalten-Mapping-Layer (`MAPPING_PROFILES`)
- Ein Profil = Dict `{normalisierte_quellspalte → zielfeld}` + `target_entity` + Pflichtfelder.
  - `medifox_staff_csv`: z. B. `nachname→last_name`, `vorname→first_name`, `funktion→functions`,
    `qualifikation→primary_qualification`, `eintrittsdatum→employment_date`, `email→email`.
  - `generic_csv`: leeres Profil, Assistent mappt alles manuell.
- **Fuzzy-Vorschlag** für unbekannte Spalten (Levenshtein/Synonym-Liste: „nachname"/„name"/„familienname"
  → `last_name`) — nur Vorschlag, der Nutzer bestätigt.
- Zielfeld-Whitelist je Entity, leitet sich aus den Modellen ab (`StaffMember`-Spalten,
  `_ORG_COLUMN_MAP`-Keys, `Event`-Spalten) — verhindert Schreiben in nicht vorgesehene Felder.

### 6.3 Validierung (`_validate_row`)
- Pflichtfelder vorhanden (z. B. `last_name` für Staff).
- Typen/Format: Datum (`date.fromisoformat`, plus DE-Format `TT.MM.JJJJ`-Parser), E-Mail-Regex,
  `functions` gegen `STAFF_FUNCTIONS`, `event_type`/`severity`/`qb_key` gegen die Event-CHECKs.
- **DSGVO-Wächter für Events:** `sample_person_ref` muss Pseudonym sein — Import lehnt Zeilen mit
  Klarnamen-Mustern ab (Modell-Kommentar in `event.py` ist verbindlich). Sicherheitshalber werden
  **keine Klient/Patienten-Klardaten** importiert; Event-Import nur mit Pseudonym-Spalte.
- Fehler → `outcome='error'` mit feldbezogener Meldung, Zeile wird beim Commit übersprungen
  (kein Abbruch des ganzen Jobs — selbe Robustheit wie der bestehende Batch-Upload).

### 6.4 Dedup (`_find_existing`)
- **Staff:** Match auf `(org_id, lower(email))`, sonst `(org_id, lower(first_name+last_name),
  employment_date)`. Treffer → Update leerer Felder / `outcome='skipped'` wenn identisch.
- **Org-Stammdaten:** Single-Row je Org → immer Update der gemappten Felder.
- **Event:** Match auf `(org_id, event_type, occurred_at, sample_person_ref)`.
- Konflikt-Policy explizit: **„nur Lücken füllen"** als Default (kein Überschreiben bestehender
  nicht-leerer Werte ohne Nutzerbestätigung), umschaltbar pro Job (`overwrite`-Flag im Mapping).

### 6.5 Mapping nach facts (`_emit_facts`)
- Nach erfolgreichem Schreiben in die Primärtabelle ruft P7 `facts_service.set_fact` für die
  faktenrelevanten Felder mit `source` passend zum `target_entity`, `source_ref_id=<row_id>`,
  `confidence='explizit'`. Beispiel Staff-Funktionen → `staff.has_qmb`, `staff.has_hygiene` etc. werden
  **nicht** in P7 abgeleitet, sondern bleiben Sache von `facts_service.build_facts` (keine
  Logik-Duplikation — analog zur Alltag-Abgrenzung in der Konzeptsynthese).

---

## 7. Frontend / UI

Neue Seite **„Daten-Import" im Onboarding/Einstellungen-Bereich**, 4-Schritt-Assistent (Wizard):

1. **Quelle wählen + Upload:** Kacheln „MEDIFOX-Mitarbeiterliste", „Vivendi/Excel (generisch)",
   „Eigene CSV". Drag-&-Drop-Feld (gleiche Komponente wie Dokument-Upload).
2. **Mapping-Assistent:** zweispaltige Tabelle „Ihre Spalte → Famora-Feld" mit vorausgefüllten
   Dropdowns (Profil-/Fuzzy-Vorschlag), unmappbare Spalten als „ignorieren" markierbar; Pflichtfelder
   rot, bis gemappt. Live-Hinweis bei Encoding-Problemen (Umlaut-Vorschau).
3. **Vorschau-Tabelle:** erste 50 Zeilen mit Ampel je Zeile (grün=neu, blau=Update, grau=übersprungen,
   rot=Fehler + Tooltip mit Meldung). Kopfzeile: „X neu, Y aktualisiert, Z übersprungen, N Fehler".
4. **Commit + Ergebnis:** Bestätigungsdialog mit Zählwerten + Hinweis „Rohdatei wird nach Import
   gelöscht"; nach Commit Erfolgsseite mit Link zur Personalliste / Stammdaten.

UX-Prinzip: **kein Commit ohne Vorschau**. Fehlerzeilen blockieren die gültigen nicht.

---

## 8. Wiederverwendung

| Vorhanden | Wiederverwendung in P7 |
|---|---|
| `document_service.ALLOWED_CONTENT_TYPES` enthält bereits `text/csv`/`application/csv` (Kommentar nennt „Import-Mapping, Phase 4") | Upload-Annahme von CSV — Hook ist bereits gelegt |
| `document_storage.save/open_stream/delete` | Rohdatei verschlüsselt ablegen + nach Commit löschen — kein eigener Storage |
| Upload-Größen-/Quota-/MIME-Prüfung (`upload_document`) | analoge Guards für `POST /api/imports` |
| `facts_service.set_fact` / `build_facts` (P1) | **Importziel**, kein eigener Faktenspeicher |
| `audit_service.log` | Import-Audit (`import.commit`, `import.delete`) |
| Batch-Upload-Muster (`upload_documents_batch`: pro Element ok/Fehler, kein Gesamtabbruch) | exaktes Vorbild für die Zeilen-für-Zeilen-Robustheit im Commit |
| `staff.py:86` StaffMember-Create, `event_repository.create_event` | Schreibpfade — wiederverwenden statt neu schreiben |

→ P7 ist überwiegend **Verdrahtung + Mapping-Layer**, wenig neue Infrastruktur.

---

## 9. Akzeptanzkriterien

1. Ein Nutzer lädt eine `;`-getrennte, Windows-1252-kodierte CSV mit 30 Mitarbeitenden hoch; Umlaute
   erscheinen korrekt in der Vorschau.
2. Das `medifox_staff_csv`-Profil schlägt für >80 % der Standardspalten automatisch das richtige
   Zielfeld vor; der Nutzer kann jedes überschreiben.
3. Die Vorschau schreibt nichts in die DB (verifizierbar: Zeilenzahl `staff_members` unverändert).
4. Commit legt nur gültige Zeilen an; Fehlerzeilen werden mit feldbezogener Meldung übersprungen, der
   Job schlägt nicht komplett fehl.
5. Re-Import derselben Datei erzeugt 0 Duplikate (alle Zeilen `skipped` oder `updated`).
6. Jede importierte Person erzeugt die erwarteten `org_facts` (`source='staff'`,
   `confidence='explizit'`); `build_facts` liefert die neuen Werte ohne Engine-Änderung.
7. Cross-Tenant-Zugriff auf fremden `job_id` → 404.
8. Nach Commit ist die Rohdatei aus dem Storage entfernt; `import_jobs`/`import_row_results` bleiben als
   Nachweis (ohne Klardaten).
9. Audit-Log enthält je Commit einen Eintrag mit Zählwerten, ohne personenbezogene Werte.

---

## 10. Teststrategie (Beispiel-Exporte)

- **Fixtures unter `tests/fixtures/imports/`:** je ein realistischer Beispiel-Export pro Profil —
  `medifox_staff_utf8.csv`, `medifox_staff_cp1252_semicolon.csv` (Umlaut-/Encoding-Fall),
  `vivendi_staff.xlsx` (Excel/generisch), `events_pseudonym.csv`, plus ein **bewusst kaputter**
  (`broken_staff.csv`: fehlende Pflichtspalte, ungültiges Datum, Klarname statt Pseudonym).
- **Unit:** Parser (Encoding/Delimiter-Erkennung), Mapping-Fuzzy-Vorschlag, Validierung je Feldtyp,
  Dedup-Matching, DE-Datumsparser, DSGVO-Pseudonym-Wächter.
- **Integration (FastAPI-TestClient):** voller Fluss Upload→Mapping→Preview→Commit; Re-Import-Dedup;
  Cross-Tenant-404; Commit nur aus Status `vorschau`; Rohdatei-Löschung nach Commit.
- **Facts-Verifikation:** nach Commit `build_facts` aufrufen und gegen erwartete fact_keys prüfen.
- **Negativ:** kaputte Datei → gültige Zeilen committed, kaputte als `error` geloggt, kein 500.

---

## 11. Aufwand

**Schätzung: M (≈ 1,5–2,5 Personenwochen)** für den MVP (2 Profile, Staff + Org-Stammdaten als
Schreibziele; Event-Import als kleines Add-on).

| Block | Aufwand |
|---|---|
| Migration `0019` + Modelle/Schemas | S |
| `import_service` (Parser, Mapping, Validierung, Dedup, facts-Emit) | M (Kern) |
| Router `/api/imports` (4 Schritte) | S |
| Frontend-Wizard (4 Schritte) | M |
| Tests + Fixtures | S–M |

Event-Import-Schreibziel kann als Folge-Inkrement nachgezogen werden, falls Zeit knapp ist
(Staff + Org-Stammdaten liefern bereits den größten Doppeleingabe-Entlastungswert).

---

## 12. Risiken

| Risiko | Bewertung | Gegenmaßnahme |
|---|---|---|
| **Format-Heterogenität** — jeder Anbieter/jede Konfiguration exportiert anders; MEDIFOX-Klienten nur als proprietäres `.mfBrdg` | hoch | Genau deshalb **Mapping-Layer statt Anbieter-Parser**; `generic_csv` fängt den Long Tail; `.mfBrdg`/Klientendaten explizit out-of-scope. |
| **Datenqualität** — leere Pflichtfelder, falsche Datumsformate, Müllspalten | hoch | Validierung + Vorschau + zeilenweises Überspringen; nie blind committen. |
| **DSGVO / Klardaten** — Pflege-Exports enthalten echte Patientendaten | hoch | **Kein Import von Klient-/Patienten-Klardaten** (nur Org/Personal + pseudonyme Events); Pseudonym-Wächter; Rohdatei nach Commit gelöscht; Logs ohne Werte. |
| **DSGVO-AVV** — wir verarbeiten personenbezogene Mitarbeiterdaten | mittel | Import läuft innerhalb der bestehenden AVV des Dienstes mit uns (Auftragsverarbeiter); Hinweistext im Wizard; keine Weitergabe, keine Drittsysteme. |
| **Falsche Mappings → falsche Fakten** | mittel | Pflicht-Vorschau, „nur Lücken füllen"-Default, `confidence='explizit'` aber `set_fact` respektiert bestehende Werte; Audit-Trail je Zeile. |
| **Encoding-Bugs (Umlaute)** | mittel | cp1252-Fallback + Umlaut-Vorschau im Mapping-Schritt; expliziter Test. |
| **Schnittstellenpflege als Dauerlast** | mittel | MVP bewusst **statisch/manuell** (kein Live-Sync); Profile sind Daten, kein Code → ohne Deploy erweiterbar. |

---

## 13. Out-of-Scope (später)

- **Voll-API / bidirektionale Synchronisation** mit MEDIFOX DAN / Vivendi (R4-Endausbau) — erst wenn
  Nachfrage + Anbieter-Kooperation belegt.
- **GDT / FHIR / KIM**-Schnittstellen (Gesundheits-Interop-Standards) — Folge-Wette nach CSV-MVP.
- **Import von Klient-/Patienten-Klardaten** (Pflegedoku, Bewohnerstammdaten) — DSGVO-Last zu hoch,
  fachlich nicht nötig (wir sind QM-Schicht, nicht Doku).
- **`.mfBrdg`-Binärformat** und andere proprietäre Container — bewusst nicht parsen.
- **Automatische periodische Importe / Connector mit Credentials** in die Fremdsoftware.
- **Rückschreibung** unserer Daten in die Pflegesoftware.

---

### Quellen (Markt/Format)
- [MEDIFOX ambulant — Wissensdatenbank (Export/Statistik/FiBu als CSV; Klient als `.mfBrdg`)](https://wissen.medifoxdan.de/display/MAKB)
- [MediFox — Export an Finanzbuchhaltung (CSV-Übergabe)](https://wissen.medifoxdan.de/display/MAKB/Export+an+Finanzbuchhaltung)
- [Connext Vivendi — Software fürs Sozialwesen (DATEV/Word/Excel-Export aus Stammdaten)](https://www.connext.de/software/vivendi.aspx)
- [Connext Vivendi NG — Klientenmanagement (PDF)](https://connext.de/pdf/Vivendi-NG.pdf)
- [§ 109 SGB XI — Pflegestatistiken (CSV-Statistik-Kontext)](https://www.sozialgesetzbuch-sgb.de/sgbxi/109.html)
