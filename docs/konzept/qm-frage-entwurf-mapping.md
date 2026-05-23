# QM-Konzept: „Jede Frage ist durch uns lösbar"

> Strategische Leitlinie für die Weiterentwicklung des Readiness-Checks und der
> Dokumentenerzeugung. Grundlage für die QM-Agenten (Bot-Armee), die den
> Katalog frage-für-frage auditieren.

## Leitidee

Der Readiness-Check darf **keine Sackgasse** sein. Für **jede** Frage muss
QPR-2026 dem Dienst einen konkreten, sofort nutzbaren Lösungsweg anbieten — in
der Regel einen passenden, generierbaren **Entwurf**, der direkt in die
Prüfungsmappe wandert. Der Check *diagnostiziert nicht nur, er liefert die
Lösung gleich mit.* Das ist der eigentliche USP gegenüber jedem statischen
Vorlagenpaket und jeder generischen QM-Software.

## Ist-Zustand (Problem)

- **Mapping nur pro Qualitätsbereich, nicht pro Frage:** `ItemTemplateActions`
  filtert Generator-Vorlagen nur nach `qbKey`. An einer konkreten Frage (z. B.
  QB5.1.4 „Werden die Maßnahmen evaluiert?") erscheinen alle QB5-Vorlagen — aber
  nicht gezielt der passende **Maßnahmenevaluierungsbogen** (der teils gar nicht
  existiert). `checklist_item` trägt kein Mapping-Feld (nur `evidence_hint`).
- **Antwortoptionen erzwingen Selbstbelastung:** Fragen wie QB5.1.2 „Werden
  Expertenstandards/Leitlinien genutzt?" beantwortet niemand ehrlich mit „nein"
  — die Ja/Nein/Teilweise-Logik treibt den Nutzer in eine unangenehme Ecke,
  statt ihm einen Weg zur Verbesserung zu zeigen.
- **Keine Ressourcen-Bibliothek:** Wo Fragen auf Expertenstandards/Leitlinien
  verweisen, fehlt eine Möglichkeit, die **aktuelle Fassung** auszuwählen,
  herunterzuladen und direkt in die Mappe zu legen.
- **Keine Verknüpfung mit Mitarbeiterdaten:** Qualifikationsfragen (z. B.
  QB5.3.1 Leitungsqualifikation) lassen sich nicht gegen den realen
  Mitarbeiterstamm prüfen.

## Fünf Prinzipien (Soll-Zustand)

### 1. Kontextsensitives Entwurfs-Mapping (pro Frage)
Jede Frage (`item_code`) trägt eine **explizite Zuordnung** zu genau den
Entwürfen/Ressourcen, die sie lösen. An der Frage erscheinen **nur diese** —
nicht der gesamte QB-Vorrat.

### 2. Lückenlose Lösbarkeit
Jede Frage muss **mindestens einen** Lösungsweg haben:
- **(a)** generierbarer Entwurf (Vorlage existiert),
- **(b)** Verweis auf **Mitarbeiterdaten** (Qualifikations-/Personalfragen),
- **(c)** Ressource aus der **Leitlinien-/Expertenstandard-Bibliothek**,
- **(d)** Verweis auf **laufende Nachweise / Ereignislog** (Tagesgeschäft).

Fragen ohne Lösungsweg sind eine **Produktlücke** → neue Vorlage spezifizieren
und bauen (z. B. Maßnahmenevaluierungsbogen, Leitlinien-Nutzungsnachweis).

### 3. Antwortlogik ohne Selbstbelastung
Antwortoptionen werden so gestaltet, dass eine ehrliche Antwort **nicht** als
Schlechtarbeit erscheint, sondern **zu einer konkreten Handlung** führt.
Muster statt nacktem Ja/Nein:
- „Ja — und schriftlich hinterlegt" → erfüllt
- „Im Alltag ja, aber nicht dokumentiert" → **Entwurf erzeugen** (Hinweis-Status, kein roter Stempel)
- „Noch nicht — jetzt einrichten" → **Entwurf/Ressource bereitstellen**

Jede nicht-ideale Antwort endet in einem Button, der das Problem löst.
Die MD-Bewertungslogik (A/B/C/D bzw. binär/freitext) bleibt fachlich korrekt
abgebildet — aber die **Formulierung** ist lösungs- statt urteilsorientiert.

### 4. Ressourcen-Bibliothek (Leitlinien & Expertenstandards)
Für Fragen mit Bezug auf externe Grundlagen (DNQP-Expertenstandards, fachliche
Leitlinien) bietet QPR-2026 eine kuratierte, **aktuelle** Auswahl zum
Ansehen / Herunterladen / **direkt in die Mappe übernehmen**. Aus „nutzen Sie X?"
wird „hier ist die aktuelle Fassung von X — in Mappe übernehmen". (Lizenz-/
Urheberrechtsfragen je Quelle beachten: ggf. Verweis/Zusammenfassung statt
Volltext.)

### 5. Verknüpfung mit Mitarbeiterdaten
Qualifikations-/Personalfragen verweisen auf den **Mitarbeiterstamm** und prüfen
automatisch, ob die hinterlegten Funktionen/Qualifikationen die Anforderung
erfüllen — mit **Warnung**, wenn z. B. keine Leitung mit der nötigen
Weiterbildung hinterlegt ist.

## Querschnitt: Logo-Fallback
Generierte PDFs nutzen das in Konto hinterlegte **Logo**; fehlt es, wird die
**QPR-2026-Wortmarke** im Layout verwendet (nie ein leerer Platzhalter).

## Datenmodell-Konsequenzen (Umsetzung nach Audit)
- `checklist_item`: Mapping-Feld(er) — `resolution_type` ∈
  {template, mitarbeiter, leitlinie, laufend} + `suggested_template_keys[]`
  (Seed-YAML je Item; idempotenter Re-Seed).
- Antwortoptionen-Schema: nicht-belastende Optionen, jede mit hinterlegter
  Handlung (Entwurf/Ressource/Link).
- Ressourcen-Bibliothek: kuratierte Asset-Sammlung (Leitlinien/Expertenstandards)
  + „in Mappe übernehmen".
- Mitarbeiter-Qualifikations-Check: Service, der Anforderung gegen StaffMember
  prüft.
- Generator-Registry: neue Vorlagen aus der Lückenliste ergänzen.

## Bot-Armee: Auftrag & Output

Die QM-Agenten auditieren beide aktiven Kataloge
(`seed/checklists/qpr_2026_teil_1a_2026_2.yaml`, `…_1b_2026_2.yaml`)
**frage-für-frage** gegen die vorhandene Generator-Registry
(`app/services/document_generator.py`), die Slots (`mappe_slots.py`) und die
Anforderungen (`doc_requirements.py`).

**Output je Frage (Tabelle):**

| item_code | Frage (Ist) | Frage (verbessert: einfach + Pflege-Fachsprache, KEINE Doppelfrage) | Antwortoptionen (nicht-belastend, je mit Handlung) | Lösungsweg: bestehendes Template / NEUES Template (Spec) / Mitarbeiter-Link / Leitlinie / laufender Nachweis | Bemerkung |

**Zusätzlich je Agent:**
- **Lückenliste**: Fragen ohne lösenden Entwurf → Spezifikation der **neu zu
  bauenden Vorlagen** (Name, Zweck, Felder, QB-/Aspekt-Bezug, Norm).
- **Doppelfragen-Report**: Fragen, die zwei Dinge gleichzeitig abfragen → in
  Einzelfragen aufteilen.
- **Sonderpfade**: Fragen, die Mitarbeiter-Link oder Leitlinien-Ressource
  brauchen.

Ergebnis = strukturierte Umsetzungsvorlage, die der Orchestrator (ich) in
Seed-YAML, Generator-Registry, Antwort-UI und neue Services überführt.
