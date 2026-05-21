# QPR-2026 — Dokumenten-Generierung: Master-Konzept

Konsolidierung der Analyse, welche Formulare/Dokumente die QPR-Prüfung je Frage
erfordert und **wie** wir sie erzeugen (Algorithmus / KI / Hybrid / Praxisnachweis).
Grundlage: die QPR-Kataloge ([Teil 1a](../../apps/backend/seed/checklists/qpr_2026_teil_1a.yaml),
[Teil 1b](../../apps/backend/seed/checklists/qpr_2026_teil_1b.yaml)) und
[qpr-fachgrundlagen.md](../qpr-fachgrundlagen.md).

**Detail-Analysen:** [QB1+QB2](01_qb1-2.md) · [QB3+QB4](02_qb3-4.md) · [QB5](03_qb5.md) ·
**Einheitliches Design:** [Design-Template](04_design-template.md) + Prototyp unter [templates/](templates/).

---

## Klassifikation — die vier Build-Wege

| Klasse | Bedeutung | Bauaufwand | Beispiel |
|---|---|---|---|
| **TEMPLATE** | Deterministisch aus Vorlage + eingesetzten Org-/Stammdaten | gering | Hygieneplan, Fortbildungsplan, Organigramm |
| **HYBRID** | Template-Gerüst + KI-Fließtext an definierten Stellen | mittel | QM-Handbuch, Datenschutzkonzept+VVT |
| **KI** | Individueller Fließtext aus Org-Kontext (Prompt) | hoch | Gewaltschutzkonzept, Verfahrensanweisungen |
| **PRAXISNACHWEIS** (nicht generierbar) | Echtes Betriebsdokument mit Patienten-Primärdaten | — | Pflegeplan, Wunddoku, Medikamentenplan |

> Für **PRAXISNACHWEIS**-Dokumente liefern wir **leere Vorlagen + Ausfüllanleitung/SOP + To-Do** — sie schließen die Lücke NICHT automatisch (der Dienst muss sie aus dem echten Betrieb führen). Das ist die wichtigste Erwartungssteuerung: „Wir liefern die Vorlage, das Befüllen mit echten Versorgungsdaten bleibt bei Ihnen."

---

## Gesamtübersicht (≈ 42 Dokumenttypen, QB-übergreifend; geringe Überlappungen)

| QB | TEMPLATE | HYBRID | KI | PRAXISNACHWEIS | Σ |
|---|---:|---:|---:|---:|---:|
| QB1+QB2 | 4 | 3 | 0 | 4 | ~11 |
| QB3+QB4 | 3 | 3 | 1 | 9 | 16 |
| QB5 | 7 | 3 | 3 | 2 | 16 |
| **Summe** | **~14** | **~9** | **~4** | **~15** | **~42** |

Überschneidungen (einmal bauen, mehrfach nutzen): Notfall-/Eskalationsplan (QB1+QB5), Einwilligung/Datenschutz (QB1+QB5), Angehörigenprotokoll (QB4). `pruefteil` (1a/1b) steuert Varianten (PDL vs. Betreuungsleitung §71 vs. §53b, Hygieneplan ohne Behandlungspflege bei 1b, betreuungsorientierte QB2-Inhalte).

---

## Build-Roadmap (priorisiert nach Aufwand/Hebel)

### Phase 1 — TEMPLATE (sofort, ohne KI, größter Quick-Win)
Hygieneplan · Desinfektions-/Reinigungsplan · Fortbildungsplan · Qualifikationsmatrix ·
Stellenbeschreibungen · Organigramm · Beschwerdeformular/-register · Notfall-/Eskalationsplan ·
Aufnahme-/Stammdatenbogen · Stammblatt/Notfalldatenblatt · Behandlungspflege-Leistungsnachweis ·
Arzt-Kommunikations-/Verordnungsblatt · Angehörigen-Kommunikationsprotokoll ·
Einwilligungs-/Datenschutzdokument¹ · Leistungsvertrag¹ (¹ = Vorlage juristisch prüfen lassen).
→ reine String-Einsetzung in die einheitliche Vorlage; deckt viele QB5-Lücken direkt.

### Phase 2 — HYBRID (Template-Gerüst + KI-Bausteine)
QM-Handbuch (Standardkapitel Template, Leitbild/Prozesse KI) · Datenschutzkonzept+VVT ·
Pflege-/Betreuungsanamnese + Biographiebogen · Einarbeitungskonzept · Tagesstruktur-/Aktivierungsplan (1b) ·
VA Meldekette Gewalt/Vernachlässigung · FEM-Dokumentation + Alternativprüfung · VA Autonomieschutz.

### Phase 3 — KI (individueller Fließtext, Human-Review-Pflicht)
**Gewaltschutzkonzept** (häufig fehlend bei MD-Prüfungen → hoher Wert) · Verfahrensanweisungen/SOPs ·
Beschwerdeverfahren (Ablauftext) · Risikomanagement-/CIRS-Konzept.

### Begleitend — PRAXISNACHWEIS → Blanko-Vorlage + To-Do
Pflege-/Betreuungsplan (PESR) · Risiko-Assessments (Sturz/Dekubitus STRATIFY/Braden, Ernährung MNA, Schmerz NRS/BESD) ·
Wunddoku · Medikamentenplan · Schmerz-/Vital-/Injektions-/Katheter-Protokolle · Sturz-/Ereignisbericht ·
Leistungsnachweis (Abzeichnung) · Meldeprotokoll Verdachtsfall · FEM-Beschluss/Einwilligung ·
Fortbildungsnachweis-Register · Dienst-/Tourenplan (entsteht in der Pflegesoftware).

---

## Einheitliches Design-Template (verbindlich für ALLE generierten Dokumente)

Festgelegt in [04_design-template.md](04_design-template.md), Prototyp in [templates/](templates/)
(`basis-dokument.html` + `basis-dokument.css`, A4-Print).

- **Technik:** HTML/CSS → **WeasyPrint** als Primärweg (Vorlagen in Git versionierbar, Jinja2-Variablen `{{dienst_name}}`/`{{ik_nummer}}`/`{{leitung}}`/`{{datum}}`/`{{version}}`, KI-HTML-Fragmente einfach einhängbar, ENTWURF-Wasserzeichen + `@page`-Fußzeile per CSS). **Optional** DOCX-Export (`docxtpl`) als „Arbeitsversion — nicht prüfungsgültig", maßgeblich bleibt das freigegebene PDF. (ReportLab bleibt für die bestehenden Report-/Mappe-PDFs.)
- **Aufbau jedes Dokuments:** Kopf (Dienstname, Logo-Platz, IK, Titel) · Dokumentenlenkungs-Block (Dok-ID/-Typ, Version, Erstellt am/von, Geprüft/Freigegeben, Gültig ab, Geltungsbereich, mitgeltende Unterlagen) · **ENTWURF-Kennzeichnung + Disclaimer** · Standardabschnitte (Zweck, Geltungsbereich, Verantwortlichkeiten, Inhalt/Vorgehen, mitgeltende Dokumente, Änderungshistorie) · Fußzeile (Dienstname, „Seite x von y", Vertraulichkeit, Version).

---

## Integration in QPR-2026 (der Produkt-Loop)

1. Readiness-Check meldet eine Lücke (Item „offen/teilweise").
2. Ist das Item **TEMPLATE/HYBRID/KI** → Button „Entwurf erstellen" → Dokument wird aus der einheitlichen Vorlage (+ Org-Daten, ggf. KI-Bausteine) generiert.
3. Entwurf landet automatisch in der **Prüfungsmappe** (Dokument-Modul, passender `doc_type`/`qb_key`) und wird als **Nachweis am Item verknüpft** (`readiness_answer_evidence`).
4. Ist das Item **PRAXISNACHWEIS** → kein generiertes „Schein-Dokument", sondern **Blanko-Vorlage + Ausfüllanleitung + To-Do** in die Lückenliste.

Jedes generierte Dokument trägt „**ENTWURF – fachlich/rechtlich zu prüfen**". Rechtlich heikle Vorlagen (Einwilligung, Leistungsvertrag, Datenschutzkonzept, Gewaltschutzkonzept) sind vor Auslieferung juristisch/fachlich zu prüfen.

---

*Erstellt 2026-05-22 via Agentenorchester (4 parallele Analysen). Noch nicht implementiert — dies ist das Bau-Konzept.*
