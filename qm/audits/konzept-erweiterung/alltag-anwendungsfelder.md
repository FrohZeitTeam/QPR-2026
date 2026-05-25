# Alltags-Anwendungsfelder — vom Prüfungs-Werkzeug zum täglich genutzten Tool

> Forschungsrichtung „alltag" · Team qpr-konzept · Stand 2026-05-25
> Frage: Welche täglichen/wöchentlichen Aufgaben eines ambulanten Dienstes kann
> QPR-2026 zusätzlich übernehmen, WEIL es die QM-Daten (Org, Personal, Klienten,
> Dokumente, Ereignisse, Fristen) ohnehin schon kennt?

## Leitgedanke

Heute ist QPR-2026 ein **Einmal-/Stoßbetrieb-Werkzeug**: vor der Prüfung wird die
Mappe gefüllt, der Readiness-Check gemacht, das Siegel gezogen — danach liegt das
Tool brach, bis die nächste Prüfung droht. Das ist der Bindungs-Killer: ein
Werkzeug, das man dreimal im Jahr öffnet, kündigt man leicht.

Der Hebel liegt darin, dass das System bereits die teuersten Daten eines QM-Alltags
besitzt — strukturiert, org-scoped, mit Fristen und Audit-Trail. Fast jede dieser
Daten hat einen **wiederkehrenden Pflicht-Rhythmus** (jährliche Hygienebelehrung,
16 UE/Jahr Betreuungskräfte, 3-Jahres-Wiedervorlage Dokumente, monatliche
Auswertung der Ereignisse). Das Tool kennt die Daten, kennt die Fristen — es muss
sie nur **proaktiv und routinemäßig** zurückgeben, statt passiv zu warten.

## Vorhandene Bausteine (Bestandsaufnahme Backend)

Bereits da und tragend für alle Felder unten:

- `expiry_reminder_service.run_expiry()` — Cron-fähig (`python -m scripts.expiry_reminder`),
  Auto-Ablauf + Reminder-Sammelmail an Inhaber/QMB, idempotent über Audit-Aktion
  `document.reminder_sent`, Fenster 30/14/7 Tage. **E-Mail-Versand-Pfad existiert**
  (`email_service.send_expiry_digest`, `settings.email_enabled`).
- `cockpit_service.today_overview()` — „Heute"-Aggregat: fällige/abgelaufene
  Dokumente + offene/überfällige Maßnahmen, rein lesend, org-scoped. **Schon die Keimzelle eines Alltags-Dashboards.**
- `document_lifecycle` — Status-Maschine entwurf→in_pruefung→freigegeben→abgelaufen→archiviert,
  Versionsketten (`new_version`/supersede), Rollenprüfung, `review_date`/`valid_until`.
- `staff_qualification_check` — prüft Personal-Items live gegen `StaffMember`
  (Leitung 460 UE/2 J., Betreuungskräfte 160 UE, Fachkraftquote, Stellvertretung).
- `StaffMember` — `training_history` `[{theme,date,hours}]`, `additional_qualifications`
  `[{title,year,expiry}]`, `weiterbildung_ue`, `functions`, `employment_date`. **Die Fortbildungs-/Quali-Uhr lebt schon im Datenmodell.**
- `Event`/`EventAction` — Ereignistypen (Sturz, Beschwerde, Gewalt, Medikationsfehler,
  Dekubitus, Infektion, Beinahe-Ereignis), Severity, Status, `due_date`/`done_at`,
  Audit-Trail. Pseudonymisiert (DSGVO-by-design).
- `mappe_slots` — Soll-Slot-Katalog mit `expiry_relevant`, `compute_coverage()`,
  Status je Slot, prüfteilabhängige QB-Anzeige.
- `document_generator` — ~40 Vorlagen mit Org-Kontext-Prefill (`_build_context`),
  inkl. `fortbildungsnachweis_register`, `cirs_meldebogen`, `massnahmen_evaluierungsbogen`,
  `dienst_tourenplan`, `beschwerdeformular`.
- `seal_service` — Siegel an Substanz gekoppelt (gültig nur bei abgeschl. Assessment + Ampel nicht rot), verifizierbar.
- `org_facts` / Intake-Modell (Redesign) — key/value-Profil-Wahrheit, Quelle für eine Regelschicht.
- `audit_service` — Append-only Audit-Log (DB-Trigger) — Idempotenz-Anker für alle wiederkehrenden Jobs.

Fazit: Die **Daten und die Frist-/Job-Infrastruktur sind zu ~70 % vorhanden**.
Was fehlt, sind überwiegend (a) zusätzliche Cron-Trigger, (b) Aggregations-Sichten
über schon vorhandene Daten, (c) ein wöchentlicher/monatlicher Versand-Rhythmus.
Das macht die meisten Felder unten **S/M, nicht L**.

---

## Die Anwendungsfelder

### 1. Fortbildungs-/Pflicht-Schulungs-Wächter (Personal-Compliance-Uhr)

- **Was/Nutzen:** Das System weiß je Mitarbeiter aus `training_history` und
  `weiterbildung_ue`, wann die letzte Fortbildung war und ob Pflicht-Jahresstunden
  erfüllt sind (§ 53b-Betreuungskräfte: **16 UE/Jahr**; Leitung 460 UE in
  8-J.-Rahmenfrist — laut Master-Synthese fachlich noch zu schärfen). Es meldet
  proaktiv: „Frau X braucht dieses Jahr noch 8 UE", „Hygienebelehrung für 3
  Mitarbeiter überfällig", „Erste-Hilfe-Schein von Y läuft in 6 Wochen ab"
  (`additional_qualifications[].expiry`). Das ist der laufende QB5-Job, den heute
  jeder Dienst mit Excel-Listen schlecht macht.
- **Trigger:** wöchentlicher Cron (analog `expiry_reminder`), Sammelmail an QMB/Leitung;
  zusätzlich anlassbezogen beim Bearbeiten eines Mitarbeiterprofils.
- **Daten/Bausteine:** `StaffMember.training_history`/`additional_qualifications`/`weiterbildung_ue`,
  `staff_qualification_check` (Schwellwerte schon kodiert), `expiry_reminder_service`-Muster,
  `email_service`-Digest, `audit_service` (Idempotenz).
- **Aufwand:** **M** — neue Aggregationslogik über `training_history`-JSON + zweiter Cron; Versand-Infra existiert.
- **Bindung:** Sehr hoch. Personal-Fortbildung ist ein **kontinuierlicher gesetzlicher Pflicht-Rhythmus** mit echter Bußgeld-/Prüfungsrelevanz. Wer hier einmal seine Mitarbeiter eingepflegt hat, wechselt nicht — und sieht jede Woche Nutzen.

### 2. Wiedervorlage-/Dokumenten-Revisions-Planer (über die reine Ablaufwarnung hinaus)

- **Was/Nutzen:** Heute warnt `expiry_reminder` 30/14/7 Tage vorher. Im Alltag
  braucht ein QMB aber eine **planbare Jahres-Roadmap**: „Diese 6 Konzepte stehen
  in Q3 zur Revision an" (3-Jahres-`review_date`), als Kalender/ICS-Export oder
  Quartals-Vorschau. Statt Panik kurz vor Frist wird die Dokumentenpflege ein
  planbarer Arbeitsvorrat. Beim Erreichen der Frist bietet das Tool direkt
  `document_lifecycle.new_version()` als Ein-Klick-Aktion an (Vorlage ist schon da).
- **Trigger:** täglicher Cron (Auto-Ablauf läuft schon); monatliche Quartals-Vorschau-Mail;
  anlassbezogen ICS-Abo.
- **Daten/Bausteine:** `Document.review_date`/`valid_until`/`status`, `document_lifecycle.new_version`,
  `mappe_slots.expiry_relevant`, `cockpit_service`-Aggregat, `expiry_reminder`-Cron.
- **Aufwand:** **S** — Erweiterung des bestehenden Service um eine Vorausschau-Sicht + ICS-Export; Datenbasis vollständig vorhanden.
- **Bindung:** Hoch. Verwandelt das Tool von „Brandmelder" in „Jahresplaner" — ein Grund, es **monatlich** zu öffnen.

### 3. Ereignis-/Risiko-Routine: Maßnahmen-Nachverfolgung + monatliche Auswertung

- **Was/Nutzen:** Der Ereignislog ist heute Eingabe-orientiert. Im Alltag entsteht
  Wert durch zwei Routinen: (a) **Maßnahmen-Nachhalten** — `EventAction.due_date`/
  `done_at` existieren bereits; das Tool erinnert an überfällige Maßnahmen und
  fragt nach dem `result_text` (Wirksamkeitsprüfung — direkt QB-relevant). (b)
  **Monatliche/quartalsweise Auswertung** — Sturzhäufungen, wiederkehrende
  Beschwerdethemen, Beinahe-Ereignisse → das ist genau die im QM-Handbuch
  geforderte regelmäßige Risikoauswertung (CIRS-Auswertung, QB5.6.3), die sonst
  niemand macht. Output speist `cirs_meldebogen`/`massnahmen_evaluierungsbogen` (Vorlagen da).
- **Trigger:** wöchentlich (offene/überfällige Maßnahmen, schon in `cockpit_service`);
  monatlich/quartalsweise (Auswertungs-Report); anlassbezogen bei neuem Ereignis (Schweregrad „kritisch" → sofortige Eskalations-Mail).
- **Daten/Bausteine:** `Event`/`EventAction`, `cockpit_service.today_overview` (Maßnahmenteil existiert),
  `document_generator` (`cirs_meldebogen`, `massnahmen_evaluierungsbogen`), `audit_service`.
- **Aufwand:** **M** — Aggregations-/Trend-Sicht über `Event` + Report-Rendering; Maßnahmen-Reminder ist S (Cockpit liefert die Liste schon).
- **Bindung:** Sehr hoch. Ereignisse passieren **laufend** — jeder Sturz, jede Beschwerde ist ein Anlass, das Tool zu öffnen. Die Auswertung erzeugt einen Pflicht-Bericht, der sonst Handarbeit ist.

### 4. Living-Mappe: kontinuierliche Praxisnachweis-Pflege statt Prüfungs-Endspurt

- **Was/Nutzen:** Die `praxisnachweis`-Slots (Leistungsnachweise, Risikoassessments,
  Pflegeplanung, Sturzprotokolle …) sind **laufende Echtbetrieb-Dokumente**, nicht
  Einmal-Konzepte. Das Tool erkennt über `mappe_slots`/`compute_coverage`, welche
  laufenden Nachweise zuletzt aktualisiert wurden, und stupst monatlich an: „Für
  QB2 liegt seit 4 Monaten kein aktueller Leistungsnachweis in der Mappe". So
  bleibt die Mappe **immer prüfungsfähig** — die MD-Prüfung kommt unangekündigt,
  also ist „immer bereit" der eigentliche Daueralltagswert.
- **Wichtig — Frische ≠ Ablauf (Abgrenzung mit „mappe" geklärt):** Das vorhandene
  `slot_status()` liefert „abgelaufen/läuft_ab/freigegeben" NUR für Slots mit
  `expiry_relevant=True` + gesetztem `valid_until` (Schwelle `_EXPIRY_WARN_DAYS=90`).
  Die meisten praxisnachweis-Slots (Leistungsnachweis, Sturzprotokoll,
  Medikamentenplan …) haben `expiry_relevant=False` → dort gibt es heute **kein
  Alter und keine Frische**. Genau diese Lücke ist dieses Feld: eine eigene
  **„Frische-Alter"-Kennzahl** auf Basis des jüngsten zugeordneten Belegs je Slot
  (`created_at`/`valid_from` des neuesten Dokuments), **unabhängig von
  `expiry_relevant`** und damit kollisionsfrei zur Ablauf-Logik. Natürlicher Ort:
  additiv in `compute_coverage()` als `warnings.stale` (analog zu `expiring_soon`/`expired`).
- **Trigger:** monatlicher Frische-Check der praxisnachweis-Slots; anlassbezogen beim Mappen-Aufruf.
- **Daten/Bausteine:** `mappe_slots` (kind=praxisnachweis, `compute_coverage` → neues `warnings.stale`),
  `Document.created_at`/`valid_from`/`status`, `cockpit_service`-Muster.
- **Aufwand:** **S–M** — „Frische-Alter" je Slot (Alter jüngster Beleg vs. Soll-Frequenz) + monatlicher Nudge; Coverage-Engine ist da, nur additive Kennzahl.
- **Bindung:** Hoch. Adressiert die Kern-Angst der Branche (unangekündigte Prüfung) und macht aus dem Mappen-Modul ein **Dauer-Cockpit** statt eines Endspurt-Werkzeugs.

### 5. Onboarding-/Einarbeitungs-Begleiter für neue Mitarbeiter

- **Was/Nutzen:** Beim Anlegen eines neuen `StaffMember` (mit `employment_date`)
  weiß das System genau, was QPR-konform fällig wird: Einarbeitung nach
  `einarbeitungskonzept`, Pflichtbelehrungen (Hygiene, Datenschutz,
  Gewaltprävention), Erste-Hilfe, Aufnahme in Qualifikationsmatrix/Organigramm.
  Das Tool generiert eine **personalisierte Onboarding-Checkliste mit Fristen** und
  verfolgt sie nach. Einarbeitung ist QB5.2.4 — prüfungsrelevant und im Alltag
  notorisch schlecht dokumentiert.
- **Trigger:** anlassbezogen (neuer Mitarbeiter angelegt) + Fristen-Nachverfolgung im wöchentlichen Job.
- **Daten/Bausteine:** `StaffMember.employment_date`/`functions`, `document_generator`
  (`einarbeitungskonzept`, `qualifikationsmatrix`, `organigramm`), `staff_qualification_check`, Reminder-Infra.
- **Aufwand:** **M** — Onboarding-Aufgaben-Template je Funktion + Verknüpfung mit Reminder-Job.
- **Bindung:** Mittel-hoch. Personalwechsel ist in der ambulanten Pflege **häufig** — jeder neue Mitarbeiter ist ein natürlicher Anlass, das Tool zu nutzen, und bindet die Personalverwaltung ans System.

### 6. Wöchentlicher QM-Tagesüberblick als Push (das „Cockpit" wird aktiv)

- **Was/Nutzen:** `cockpit_service.today_overview()` existiert bereits als
  rein-lesende „Heute"-Sicht. Im Alltag entfaltet sie Wert erst, wenn sie
  **proaktiv** kommt: eine wöchentliche Montag-Mail an Leitung/QMB mit „Diese Woche
  3 Dinge: 1 Dokument läuft ab, 1 Maßnahme überfällig, 2 Fortbildungen fällig" +
  einem ruhigen „alles grün", wenn nichts ansteht. Das ist der niedrigschwelligste
  Bindungs-Anker: ein verlässlicher wöchentlicher Touchpoint, der Vertrauen schafft.
- **Trigger:** wöchentlicher Cron (Montag früh).
- **Daten/Bausteine:** `cockpit_service.today_overview` (1:1 wiederverwendbar),
  `email_service`-Digest-Muster, `expiry_reminder`-Cron-Gerüst, `lifecycle_opt_out`-Flag (Opt-out vorhanden).
- **Aufwand:** **S** — Service liefert das Aggregat schon; nur Cron + E-Mail-Template + ggf. Felder 1–3 einsammeln.
- **Bindung:** Hoch (pro Aufwand sehr hoch). Etabliert die wöchentliche Gewohnheit, ohne dass der Nutzer das Tool aktiv öffnen muss — der Push holt ihn rein.

### 7. Beschwerde- & Angehörigenkommunikations-Routine

- **Was/Nutzen:** Beschwerden (`Event.event_type="beschwerde"`) und
  Angehörigengespräche haben einen Pflicht-Bearbeitungs-Workflow: Eingang →
  Bearbeitung → Rückmeldung → Auswertung (QB5.6 Beschwerdemanagement, QB4.1
  Angehörige). Das Tool führt durch diesen Workflow, mahnt Fristen an und
  generiert das Beschwerde-Register (`beschwerdeformular`) sowie das
  `angehoerigen_kommunikationsprotokoll` aus den erfassten Daten.
- **Trigger:** anlassbezogen (Beschwerde erfasst) + wöchentliche Frist-Erinnerung; quartalsweise Beschwerde-Auswertung.
- **Daten/Bausteine:** `Event`/`EventAction` (Typ beschwerde), `document_generator`
  (`beschwerdeformular`, `angehoerigen_kommunikationsprotokoll`), Maßnahmen-Tracking.
- **Aufwand:** **M** — Workflow-Sicht auf bestehende Event-Daten + Register-Aggregation.
- **Bindung:** Mittel. Stark, wenn der Dienst Beschwerden konsequent erfasst — sonst seltener Anlass. Teilmenge von Feld 3, lohnt aber eigene Workflow-Führung.

### 8. Tour-/Dienstplan-Plausibilitäts- und Vertretungs-Check

- **Was/Nutzen:** Aus `StaffMember.functions`/`is_active` + Slot
  `qb5.dienst_tourenplan` kann das System wiederkehrend prüfen: Ist die
  Vertretungsregelung der Leitung aktuell (QB5.5.2)? Gibt es für die geplante
  Versorgung genügend Fachkräfte (Fachkraftquote prüft `staff_qualification_check`
  schon)? Es ist **kein** vollwertiges Tourenplanungs-System (das macht die
  Pflegesoftware), aber ein **QM-Plausibilitäts-Wächter** auf dem Personalstamm.
- **Trigger:** wöchentlich + anlassbezogen bei Personaländerung.
- **Daten/Bausteine:** `StaffMember`, `staff_qualification_check` (Quote/Vertretung kodiert),
  Slot `qb5.dienst_tourenplan`, `org.stellv_leitung_name`.
- **Aufwand:** **S–M** — meist Wiederverwendung von `staff_qualification_check` in wiederkehrendem Job.
- **Bindung:** Mittel. Eher Ergänzung als eigenständiger Tagesanker; Abgrenzung zur Pflegesoftware wichtig (nicht Konkurrenz, sondern QM-Sicht).

---

## Priorisierung — Top 3

Kriterien: **Bindungskraft × Frequenz × geringer Aufwand** (vorhandene Bausteine maximal nutzen).

**1. Wöchentlicher QM-Tagesüberblick als Push (Feld 6) — Aufwand S.**
Höchster Hebel pro Aufwand. `today_overview` liefert das Aggregat bereits, die
Versand-Infrastruktur steht. Etabliert sofort einen wöchentlichen Touchpoint und
ist der natürliche **Träger/Container** für die Felder 1–3 (Fortbildungen,
Wiedervorlagen, Maßnahmen wandern als Zeilen in dieselbe Mail). Schneller Weg vom
Einmal-Tool zur Gewohnheit.

**2. Fortbildungs-/Pflicht-Schulungs-Wächter (Feld 1) — Aufwand M.**
Der stärkste eigenständige Daueralltagswert: gesetzlicher Pflicht-Rhythmus, echte
Prüfungs-/Haftungsrelevanz, hoher Wechsel-Widerstand sobald Personal eingepflegt
ist. `staff_qualification_check` liefert die Schwellwerte bereits; es fehlt im
Wesentlichen die Aggregation über `training_history` + ein zweiter Cron.

**3. Ereignis-Routine mit Maßnahmen-Tracking + Auswertung (Feld 3) — Aufwand M.**
Höchste natürliche Nutzungsfrequenz (Ereignisse passieren laufend) und erzeugt
einen sonst manuell erstellten Pflicht-Bericht (CIRS-/Risikoauswertung, QB5.6.3).
Das Maßnahmen-Tracking ist dank `cockpit_service` + `EventAction`-Feldern fast
geschenkt; die Auswertung ist der eigentliche Mehrwert.

> **Gemeinsamer Nenner der Top 3:** Alle drei nutzen denselben neuen Baustein —
> einen **wiederkehrenden Job + E-Mail-Digest-Rhythmus** auf Basis des bereits
> vorhandenen `expiry_reminder`-Cron-Gerüsts und `cockpit_service`. Ein einziges
> „Routine-/Digest"-Fundament trägt damit die drei wichtigsten Alltagsfelder —
> das ist die effizienteste erste Ausbaustufe.

## Abgrenzungs-Hinweise an Nachbar-Teams

- An **„mappe"** (abgestimmt): Feld 4 (Living-Mappe / Frische-Check) und das
  Mappen-Konzept sind sauber getrennt. **Mein Teil = Verhalten/Trigger über die
  Zeit:** das „Frische-Alter" je praxisnachweis-Slot + monatlicher Nudge. **Mappes
  Teil = Struktur/Statik:** was ein Slot ist, wann er erfüllt gilt, Prüftag-Snapshot
  (Vollständigkeits-Deckblatt, Item→Beleg-Index, MD-Übergabe). Mappe baut KEIN
  eigenes Frische-Konzept; aus Mappes Idee J („Aktualitäts-Garantie vor Export" /
  lebendes Cockpit) wird auf dieses Feld als laufendes Gegenstück verwiesen.
  Konzeptionelles Zusammenführen ja, aber je eigenes Dokument — überschneidungsfrei.
- An **„forschung"**: Felder 1/8 stützen sich auf `staff_qualification_check` und
  die im Master-Synthese genannte „Regelschicht"/`org_facts`. Falls dort eine
  generalisierte Regel-Engine entsteht, sollten die hier beschriebenen
  wiederkehrenden Checks als deren *Trigger-Konsumenten* gedacht werden, nicht als
  parallele Logik.
