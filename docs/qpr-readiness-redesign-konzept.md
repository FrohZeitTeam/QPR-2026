# QPR-2026 — Readiness-Redesign: vom Selbst-Audit zur Bestandsaufnahme

> Strategisches Konzept (Stand 2026-05-24). Ausgelöst durch Inhaber-Feedback:
> „Niemand würde jemals ‚nein' ankreuzen, vieles ist subjektiv. Die Fragen müssen
> objektiv sein, die Antwortmöglichkeiten fragenbezogen. Das System soll durch die
> Antworten Informationen gewinnen und dadurch Prozesse und Dokumente verbessern."

## 1. Problem: drei Geburtsfehler des heutigen Modells

Der Readiness-Check fragt heute pro Prüfpunkt: „Erfüllen Sie X?" → **A/B/C/D** bzw. **ja/nein**.

1. **Selbst-belastend.** „C/D/nein" heißt sinngemäß „wir arbeiten mangelhaft". Das kreuzt niemand freiwillig an → **systematische Antwortverzerrung** (alle wählen A/ja), der Report wird wertlos und vermittelt falsche Sicherheit.
2. **Subjektiv.** „teilweise erfüllt" ist reine Auslegung — zwei Personen bewerten dieselbe Praxis unterschiedlich.
3. **Generische Antworten.** A/B/C/D ist für jede Frage gleich und trägt keine Information darüber, *was konkret* der Dienst tut.

Folge: Das Tool misst eine **Selbst-Note**, keine **Realität** — und hilft nicht aktiv, besser zu werden.

## 2. Zielbild: objektive Bestandsaufnahme, die hilft

Statt „bewerte dich selbst" fragt das System: **„Wie machen Sie das konkret?"** — mit
**fragenspezifischen, faktischen Antwortoptionen**. Aus der Antwort

- **leitet das System die Bereitschaft ab** (nicht der Nutzer benotet sich), und
- **löst konkrete Hilfe aus**: das passende Dokument generieren/verbessern, einen Verfahrensstandard vorschlagen, einen Nachweis in die Mappe legen.

Aus „Nein, mangelhaft" wird: **„Noch kein festes Vorgehen → hier ist Ihre Vorlage + Kurzanleitung."** Der Nutzer beschreibt nur seine Realität; jede nicht-ideale Realität wird in einen **ermutigenden nächsten Schritt** übersetzt. Keine Frage hat eine „Versager"-Option.

### Leitprinzipien
- **Objektiv & faktenbasiert** — gefragt wird, *was getan wird*, nicht *wie gut*.
- **Nicht selbst-belastend** — jede Option ist eine neutrale Tatsachenaussage; die „Lücke" berechnet das System und rahmt sie als Chance.
- **Fragenspezifisch** — Optionen sind auf die konkrete Frage zugeschnitten.
- **Informationsgewinn → Verbesserung** — jede Antwort erzeugt verwertbare Daten für Scoring, Dokumentgenerierung und Prozessempfehlung.

## 3. Das neue Frage-Modell

Jeder Prüfpunkt wird zu einer kleinen **strukturierten Bestandsaufnahme**: 1–3 objektive Fragen mit fragenspezifischen Optionen. Jede Option trägt intern:
- ein **Bereitschaftssignal** `stark | teil | offen | n.z.` (für die Ampel — vom System, nicht vom Nutzer),
- **Folge-Aktionen**: `dokument:<template_id>` (Vorlage anbieten/erzeugen), `prozess:<hinweis>`, `nachweis_anfordern`.

### Vorher / Nachher

**A) QB1 – Risiken (heute ABCD, alle wählen A)**
- *Vorher:* „Werden offenkundige Risiken erfasst und bedient? [A/B/C/D]"
- *Nachher (objektiv):* „Wie halten Sie Risiken (Sturz, Dekubitus, Ernährung …) fest?"
  - ☐ Mit standardisiertem Risiko-Assessment-Formular → `stark` · Aktion: Nachweis in Mappe
  - ☐ Formlos im Pflegebericht notiert → `teil` · Aktion: `dokument:risikoassessment_bogen`
  - ☐ Nur mündlich im Team → `offen` · Aktion: `dokument:risikoassessment_bogen` + `prozess:Verfahrensregel`
  - ☐ Noch kein festes Vorgehen → `offen` · Aktion: Vorlage + Kurzanleitung
  - *Folgefrage:* „In welchen Abständen wiederholen Sie die Einschätzung?" [bei Veränderung · feste Intervalle · anlasslos · nicht festgelegt]

**B) QB5 – QM/Hygiene (heute binär ja/nein)**
- *Vorher:* „Gibt es einen Hygieneplan? [ja/nein]"
- *Nachher:* „Welchen Stand hat Ihr Hygieneplan?"
  - ☐ Aktuell & unterschrieben, alle kennen ihn → `stark`
  - ☐ Vorhanden, aber älter als 1 Jahr / nicht alle kennen ihn → `teil` · `dokument:hygieneplan` (aktualisieren) + `prozess:Schulungsnachweis`
  - ☐ In Arbeit / nur Fragmente → `offen` · `dokument:hygieneplan`
  - ☐ Noch keiner → `offen` · `dokument:hygieneplan` + Kurzanleitung

**C) QB4/QB2 – beratungsnahe Freitext-Aspekte**
- Bleiben Freitext, aber als **Informations-Frage** („Beschreiben Sie, wie Sie Angehörige einbinden") + optionale Struktur-Häkchen, die Vorlagen auslösen. Kein „erfüllt/offen"-Status mehr nötig — der Inhalt *ist* die Information.

## 4. Architektur-Implikationen

| Bereich | Heute | Neu |
|---|---|---|
| Item-Modell | `bewertungstyp` (ABCD/binaer/freitext) + Text | + `intake`-Schema: Fragen mit Optionen, je Option `signal` + `aktionen[]` |
| Scoring | aus Selbst-Status (A/B/C/D) | aus **Options-Signalen** abgeleitet (objektiv, transparent) |
| Dokument-Kopplung | per-Item-Template-Mapping existiert (`item_template_map.py`) | Antwort **triggert** die Vorlage direkt („Antwort offenbart Bedarf → Vorlage") |
| Output | „Ihre Note: C" | **„Das haben Sie schon" (Stärken) + „Das richten wir gemeinsam ein" (To-dos mit Vorlagen)** |
| Framing | „Selbsteinschätzung / Bewertung" | „Bestandsaufnahme / Praxis-Check" |

Rückwärtskompatibel machbar: Items ohne `intake`-Schema rendern weiter im heutigen Modus; Migration QB für QB.

## 5. Phasenplan

- **Phase 0 — Konzept & Alignment** *(jetzt)*: Modell + Framing + Umbau-Tiefe entscheiden.
- **Phase 1 — Engine/Schema**: Item-Modell um `intake`-Fragen/Optionen/Signale/Aktionen erweitern (Backend + Migration); Scoring aus Signalen; Frontend rendert fragenspezifische Optionen; Fallback für nicht-migrierte Items.
- **Phase 2 — Inhalts-Pilot**: QB1 (1a) vollständig in objektive Bestandsaufnahme-Fragen + Optionen + Aktionen überführen; mit Test-Personas validieren (neues Querschnitt-Kriterium läuft bereits).
- **Phase 3 — Rollout**: restliche QB (1a + 1b) migrieren; jede Option an Vorlagen/Prozess-Hinweise koppeln.
- **Phase 4 — Output-Redesign**: Report + Dashboard von „Note" auf „Stärken + To-dos mit Vorlagen" umstellen.

## 6. Offene Entscheidungen (für den Inhaber)
1. **Umbau-Tiefe/Tempo** — Großer Wurf (alles) · Pilot zuerst (Engine + QB1) · Sanft (nur Antwortoptionen + Aktionen, kein Schema-Umbau).
2. **Framing-Begriff** — „Bestandsaufnahme" · „Praxis-Check" · „Einrichtungs-Profil".
3. **Ampel behalten?** — intern fürs MD-Prep ja, aber nach außen als „Bereitschaft", nicht als „Note".

## 7. Bezug zu bestehender Arbeit
Baut auf dem „Jede Frage lösbar"-Konzept (per-Item-Template-Mapping, nicht-selbst-belastende Optionen) auf und führt es konsequent zu Ende: **die Frage selbst sammelt die Information, die nötig ist, um sie zu lösen.** Das kontinuierliche Persona-Testkonzept bewertet ab sofort in jeder Runde genau dieses Fragen-/Antwort-Design (Querschnitt-Kriterium).
