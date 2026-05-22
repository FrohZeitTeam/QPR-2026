# QPR-2026 — Ausbaukonzept: Bestandsdokumente, Lenkung, Dual-Use, Integration

> Stand: 2026-05-22 · Status: **Konzept (noch nicht umgesetzt)** · Quelle: 9 read-only Konzept-/Detail-Agenten (2 Runden), gegen den echten Code verifiziert.

## 0. Ausgangsfrage (Nutzer)

Bestandsdienste wollen **eigene Dokumente** intuitiv hochladen und verknüpfen, um später eine **vollständige Mappe** zu generieren. Diese Dokumente brauchen — wie generierte — **Versionierung/Dokumentenlenkung**. Von uns bereitgestellte Dokumente sollen **dual-use** sein (Mappe **und** realer Einsatz: Patientenkontakt, Aushang/Hinweisplakat). Und es soll **Anbindung an Bestandssysteme** (Pflegesoftware) geben.

## 1. Kern-Erkenntnis: ein Schichtmodell, ein Rückgrat

Die vier Ideen sind kein Feature-Bündel, sondern Schichten auf einem gemeinsamen Datenrückgrat:

```
EINGABE      Integration / Bündel-Upload      ── eigene Docs reinholen
   ▼
RÜCKGRAT     Mappen-Soll-Slots + Lebenszyklus ── System of Record
   ▼
AUSGABE      Dual-Use-Formate                 ── Mappe + realer Einsatz
```

**Strategischer Befund (USP):** Der Generator ist der sichtbare *Hook*, aber **die Dokumentenlenkung ist der Burggraben** — KI-Texte sind kommoditisiert (329-€-Vorlagenpakete, generische KI), unkopierbar wird die *gepflegte, versionierte, freigegebene, mit dem Readiness-Check verknüpfte, lebende* Mappe. Empfohlene Reihenfolge: (a) eigene Docs einbinden → (b) Lenkung → (c) Dual-Use → (d) Integration.

**Bestätigter Bug (heute):** Die Mappe-Checkliste (`pruefungsmappe_service._build_checklist_pdf`) wertet jedes Dokument mit `generator_template_id` als „Entwurf" und hochgeladene, **nicht freigegebene** Dokumente als „fertig" — prüfungsrelevant falsch. Fix in Phase 2 (Kriterium `status != 'freigegeben'`).

---

## 2. Phase 1 — Mappen-Soll-Slot-Modell + Coverage + intuitiver Upload

**Ziel:** Generator (35 Templates) und Upload konvergieren auf EIN Slot-Modell; „Mappe zu X % vollständig" wird messbar; eigene Docs werden gezielt in Lücken eingebunden.

### Datenmodell
- Neue Felder am `Document`: **`slot_key`** (String(64), nullable, Index `(org_id, slot_key)`), **`released_at`** (DateTime, nullable).
- **Slot-Katalog** zunächst als In-Code-Konstante (`MAPPE_SLOTS: list[SlotDef]`), aufgebaut aus REGISTRY + `_PRAXISNACHWEISE` + QPR-Items. Pro Slot: `slot_key, qb_key, title, kind (dokument|praxisnachweis), required_for ([1a]/[1b]), generator_template_id?, accepts_doc_types[], item_codes[], expiry_relevant`.
- `slot_key` ist **Pflicht-Anker** (nicht optional): `doc_type` ist zu grob (22/35 Templates = `sonstiges`) und `doc_type=hygieneplan` ist doppelt (hygieneplan + desinfektionsplan) → Fallback `qb_key+doc_type` ist nicht eindeutig.

### Slot-Katalog (Auszug — vollständig in Agent-Bericht „Slot-Datenmodell")
- **QB5 (1a+1b):** qm_handbuch, audit_protokolle*, fortbildungsplan, fortbildungsnachweise, personalakten_quali*, einarbeitungskonzept, qualifikationsmatrix, stellenbeschreibung, organigramm, bestellung_leitung*, vertretungsregelung*, hygieneplan, desinfektionsplan, hygiene_begehung*, dienst_tourenplan, beschwerdemanagement, risikomanagement_konzept, cirs, datenschutzkonzept, notfallplan, verfahrensanweisung_sop
- **QB1 (1a+1b):** aufnahmebogen, stammblatt, einwilligung, anamnese, risikoassessment, versorgungsplanung, sturzprotokoll, arztkommunikation
- **QB2:** leistungsvertrag, leistungsnachweis, pflegeplanung
- **QB3 (nur 1a):** medikamentenplan, wunddokumentation, schmerzprotokoll, vitalwertprotokoll, behandlungspflege_nachweis, aerztl_verordnungen*, medikamenten_sop
- **QB4 (1a+1b):** gewaltschutzkonzept, fem_dokumentation, meldeprotokoll_gewalt, schulung_gewaltpraevention, angehoerigen_protokoll
- `*` = reine Upload-Slots ohne Generator-Template (echte Lücken — vom Dienst beizubringen).

### Status-Algorithmus je Slot (testbar, rein)
Status-Rang (bester gewinnt): `freigegeben(5) > laeuft_ab(4) > eigendokument(3) > entwurf(2) > abgelaufen(1) > leer(0)`; zusätzlich `nicht_erforderlich` wenn `org.pruefteil ∉ required_for`.
- Pro Slot: zugeordnete Docs via `slot_key` (Fallback `qb_key+doc_type+generator_template_id`); je Doc Teilstatus aus `released_at`/`generator_template_id`/`valid_until` (bei `expiry_relevant`).
- **Erfüllt** = `status ∈ {freigegeben, laeuft_ab}`.
- **Coverage** = erfüllte Slots / erforderliche Slots (Slots mit `pruefteil ∈ required_for`), je QB und gesamt. Zweitkennzahl `draft_coverage` inkl. entwurf/eigendokument.

### API (additiv, bricht nichts)
- `GET /api/mappe/coverage` → `{pruefteil, overall:{slots_required, slots_fulfilled, coverage_percent, draft_coverage_percent}, by_qb:[…], warnings:{expiring_soon, expired}}`
- `GET /api/mappe/slots` → je Slot `{slot_key, qb_key, title, kind, status, required, can_generate, generator_template_id?, accepts_doc_types, item_codes, documents:[…], hint}`
- `POST /api/documents` um optionales `slot_key` (+ `answer_id`/`assessment_id` → Evidence-Link) erweitern.
- `POST /api/documents/batch` (Bündel-/ZIP-/Mehrfach-Upload) + Dateiname-Heuristik (Vorschlag slot_key/doc_type), optional LLM-Klassifikation (Anthropic-SDK liegt im Stack).

### UX
- Dokumente-Seite wird **Slot-Matrix** (nach QB gruppiert, Status-Ampel je Slot) mit „**Lücke schließen**": Upload mit vorbelegtem Slot **oder** „Entwurf erzeugen".
- **Coverage-Header** (Fortschrittsring „Mappe zu X %") + Listen „Fehlt noch / Läuft ab / Noch freizugeben".
- Drag&Drop + Mehrfach-Upload mit Heuristik-Vorbelegung.

### Migration/Backfill
- Generierte Entwürfe: `slot_key` aus `generator_template_id` (Reverse-Map). Uploads: Heuristik `qb_key+doc_type` (bei Mehrdeutigkeit `slot_key=NULL` → „zuzuordnen"). `released_at` für Bestands-Uploads = `created_at`, für Entwürfe NULL. ZIP/Liste lesen heute kein `slot_key` → keine Brüche.

### Empfehlung Item-Mapping
`item_codes` **explizit im Slot-Katalog** pflegen (nicht aus `evidence_hint`-String matchen — fragil, Tippfehler im YAML). `checklist_items` optional um `suggested_slot_keys` (Liste) erweitern; Vor-Ort-Items (`evidence_kind: vor_ort`) aus dokumentbasierter Coverage ausnehmen.

---

## 3. Phase 2 — Einheitlicher Dokument-Lebenszyklus & Lenkung (der Burggraben)

**Ziel:** Versionierung/Lenkung für generierte UND hochgeladene Dokumente; Lenkungsblock aus DB statt statisch.

### Status-Maschine
`entwurf → in_pruefung → freigegeben → abgelaufen | archiviert`
- Übergänge als dedizierte Endpunkte (NICHT via PATCH): `POST /{id}/submit|release|reject|archive|new-version`.
- Rollen: submit = alle; release/reject/archive = inhaber/qmb (Vier-Augen `released_by != reviewed_by` als Warnung).
- `release` setzt `released_by/at`, `valid_from ||= today`, `review_date ||= valid_from + 3 J`, entfernt `[ENTWURF]`-Präfix, supersedet ggf. Vorgänger in derselben Transaktion.
- PATCH-Inhalt nur im Status `entwurf`; sonst 409.

### Neue Document-Felder
`version (int=1)`, `status (=entwurf)`, `reviewed_by/at`, `released_by/at`, `review_date (Date)`, `responsible_user_id`, `document_group_id (=id)`, `supersedes_id`, `change_note`, `bound_template_id`.
- `generator_template_id` = weiterhin „von QPR gerendert" (steuert Re-Render/Preview/DOCX).
- **`bound_template_id`** = Slot-Bindung eines **Uploads** an einen Vorlagen-Slot — strikt getrennt von `generator_template_id`, sonst brechen Preview/DOCX/Watermark. Slot-Erfüllung prüft `generator_template_id == slot OR bound_template_id == slot`.

### Versionskette / Supersede
- `document_group_id` stabil über alle Versionen (Vergabe: zweiter UPDATE nach Flush, da `id` erst dann bekannt). `new-version` erbt group, `version+1`, `supersedes_id=parent`, Evidence wird auf neue Version umgehängt (atomar — Repo-Funktionen ohne internes `commit` nötig).
- `release` der Nachfolge → Vorgänger `archiviert` (eine Transaktion).
- `list_docs(latest_only=True)` zeigt nur die höchste nicht-archivierte Version je Group; PDF-Änderungshistorie aus der echten Kette.

### Lenkungs-Deckblatt für Uploads
Eigenes WeasyPrint-Deckblatt (`lenkung_deckblatt.html.j2`, gleicher CSS-Stamm) aus DB-Lenkungsfeldern, via pypdf vor das Upload-PDF gemergt (im Mappe-Build `_get_doc_bytes_for_mappe`). Bilder → A4-Seite einbetten; DOCX/XLSX/TXT → Deckblatt als separate `…_Lenkung.pdf` daneben. Generierte Docs tragen den Lenkungsblock bereits in Seite 1 → kein Zusatz-Deckblatt.

### Ablauf-Reminder-Cron (`expiry_reminder_service`, Muster `purge_service`)
- `_auto_expire`: `freigegeben` + (`review_date<today` OR `valid_until<today`) → `abgelaufen` (idempotent).
- Reminder-Fenster 30/14/7 Tage; Dedupe über Audit-Aktion `document.reminder_sent {doc_id, window}`. Adressat = `responsible_user_id`/inhaber. **MVP ohne SMTP** (In-App/Audit), echter Versand später.
- Purge auf archivierte Altversionen ausweiten (`archive_retention_days`, z. B. 3 J).

### Migration 0008 + Bugfix
- `0008_document_lifecycle` (Felder + CheckConstraint `status IN (...)` + Indizes + Backfill `document_group_id=id`; Bestands-Uploads → `freigegeben`, Entwürfe → `entwurf`). SQLite: `batch_alter_table` für Constraint/nullable.
- **Checklist-Bugfix:** `offene = [d for d in docs if d.status != 'freigegeben']` (statt `generator_template_id is not None`); Status auch im Inhaltsverzeichnis anzeigen.

---

## 4. Phase 3 — Dual-Use-Ausgabeformate (Retention)

**Ziel:** Derselbe Inhalt in mehreren Einsatzformaten; A4-Mappe bleibt unverändert (additiv).

### Engine-Modell
- `VariantDef(key, label, page_css, body_class, sections|None, drop_chrome, fillable, docx)` an `TemplateDef`. `variant`-Param in `_build_context`/API, Default `mappe` (abwärtskompatibel), in `generator_context` persistiert.
- `base.css` → `base.css` (formatunabhängig) + `variants/page_*.css` (`@page` + Overrides). `_base.html.j2`: `{% include variant.page_css %}` + `<body class="{{ variant.body_class }}">`; `.bare` blendet Header/Lenkung/Historie/Badge aus.
- Benannte `<section id=…>` + Guard `{% if variant.shows(key) %}` **nur** in den 7 Kandidaten; übrige ~28 Templates unangetastet.

### Formate
| Variante | @page | Chrome | Beispiel |
|---|---|---|---|
| mappe (Default) | A4 portrait | voll | alle 35 |
| aushang | A3 portrait, große Typo | bare | Hygiene-5-Momente, Notfallplan |
| karte | A6 landscape | bare | Stammblatt→Notfallkarte |
| formular | A4, enge Ränder, Schreibflächen | voll | Leistungsnachweis, Risikoassessment |
| tasche | A7 | bare | (zurückgestellt) |

### Wichtige Randbedingung (verifiziert)
**WeasyPrint 68.1 kann KEINE interaktiven AcroForm-Felder.** → ausfüllbare PDFs nur als **CSS-Schreibflächen** (`.fill-box`, Stufe 1). Echte AcroForms bräuchten pypdf-Postprocessing (Koordinaten) und kollidieren mit dem Demo-`FILL_FORM_FIELDS`-Kopierschutz → zurückgestellt.

### Demo/Wasserzeichen
`_WATERMARK_CSS` ist A4-px-fixiert → läuft auf A6 über / zu klein auf A3. **Pro Format skalieren** (`wm_scale` in VariantDef). Aushänge/Karten im Demo als **PNG-Preview mit großem WZ erzeugbar** (bestes Verkaufsargument), Download bleibt im Demo gesperrt. Dateiname variant-suffixieren (`_{variant.key}_Entwurf.pdf`; `mappe` ohne Suffix). DOCX nur für `mappe`/`formular`.

### Priorisierung
1) Engine-Grundgerüst (M) → 2) Hygiene-5-Momente-Aushang A3 (S) → 3) Notfallplan-Aushang A3 (S) → 4) Stammblatt-Notfallkarte A6 (M) → 5) Leistungsnachweis/Risikoassessment-Formular fillable (M).

---

## 5. Phase 4 — Integration zu Bestandssystemen (Lock-in, später)

- **Stufe a (sofort, ohne Partner):** PDF/ZIP-**Bündel-Upload** + Mapping-Assistent (Dateiname-Heuristik, optional LLM) + **`text/csv`** zur Content-Type-Whitelist. Größter Onboarding-Hebel, kein Art.-9-Risiko.
- **Stufe b (mittel):** **Vendor-CSV-Mapping-Profile** je `organization.pflegesoftware` (snap, MEDIFOX DAN zuerst) + **eLearning/Fortbildungsimport** (direkter QPR-Nachweisbezug). E-Mail-Inbound nur mit AVV.
- **Stufe c (später):** MD-Orbit-Partnerschaft (echte API), **KIM-Inbound** (TI/KIM-Pflicht ab Dez. 2026 als Rückenwind), ePA bewusst außen vor.
- **DSGVO-Leitplanke:** bewusst nur QM-/Nachweisdokumente importieren, **keine rohen Patientenakten** (Art. 9) — gleichzeitig Verkaufsargument. Jeder Import läuft durch `document_service.upload_document`/`document_storage.save` (Tenant-Scope, Quota, Verschlüsselung, PII-freier Audit).
- Markt: ~17.900 ambulante Dienste, Ø ~29 MA; keine offene Branchen-Standard-API, Exporte proprietär (PDF/CSV/XML).

---

## 6. Pricing & Packaging (flat pro Dienst, Jahresabo als Default)

| Tier | Preis | Inhalt |
|---|---|---|
| **Free / Diagnose** | 0 € dauerhaft | Readiness-Check, Ampel, Lückenliste (Hook/Lead-Gen) |
| **Basis** | **39 €/Mon · 390 €/Jahr** | eigene Docs einbinden + Slot-Coverage + Prüfungsmappe + Ereignislog |
| **Pro** | **89 €/Mon · 890 €/Jahr** | + Generator (35 Vorlagen) + Word-Export + **Versionierung/Lenkung** + Dual-Use |
| **Integration/Enterprise** | **ab 149 €/Mon** | + Pflegesoftware-Integration (Add-on) + Multi-Standort + AVV-Premium |

- Markt-Anker: Vorlagenpakete 20–80 €/Mon. bzw. 329–989 € einmalig; QM-SaaS 50 €/User; Beratung 75–1.000 €. **Nicht pro-Kopf** abrechnen (kleinteiliger, preissensibler Markt).
- Trial: dauerhafter Freemium-Diagnose-Check **+ 14 Tage** (oder kontingentbasiert „1 Mappe / 3 Generierungen") statt nur 7 Tage. Wasserzeichen behalten, **Kopierschutz im aktiven Trial lockern**.
- Größtes Risiko = **Churn nach dem 1.7.2026-Peak** → Gegenmittel: Lenkung/Log als Dauer-Compliance, Jahresabo-Default, Reaktivierung vor Folgeprüfungen.

---

## 7. Offene Entscheidungen (vor Bau zu klären)

1. **`laeuft_ab` zählt als erfüllt?** (Empfehlung: ja.)
2. **Mehrfach-Slot-Templates** (`pflegeplanung` QB1+QB2, `verfahrensanweisung_sop`): ein Default-Slot oder echte n:m-Zuordnung in Phase 1? (Empfehlung: Default-Slot, n:m später.)
3. **`suggested_slot_keys` ins `checklist_items`-Schema** jetzt (Migration+Seed) oder Phase 2?
4. **Backfill-Status Bestands-Uploads** = `freigegeben` (Empfehlung, da heute als „fertig" behandelt) vs. `entwurf` (strenger).
5. **Pricing**: Preispunkte 39/89/149 € bestätigen; Trial 7 vs. 14 Tage vs. kontingentbasiert.

---

## 8. Empfohlene Reihenfolge

**Phase 1 (Rückgrat)** → **Phase 2 (Lenkung = Burggraben)** → **Phase 3 (Dual-Use = Retention)** → **Phase 4 (Integration = Lock-in)**.
Quer dazu vorab als billiger Quick-Win: **Bündel-Upload** (Phase 4 Stufe a, Onboarding) und **Checklist-Bugfix** (Phase 2, prüfungsrelevant).

*Detailberichte (Slot-Katalog vollständig, Endpoint-Kontrakte, Format-Specs, Preisbenchmark mit Quellen) liegen im Agent-Transcript dieser Session vor und sind die jeweilige Bauvorlage.*
