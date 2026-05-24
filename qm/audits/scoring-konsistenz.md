# Audit: Readiness-Scoring & Ampel-Konsistenz (QPR-2026)

Stand: 2026-05-24 · Read-only-Analyse · Geprüfte Quellen:
`apps/backend/app/services/readiness_service.py`, `readiness_pdf.py`,
`readiness_engine.py`, `intake_service.py`, `app/repositories/readiness_repository.py`,
`app/models/readiness.py`, `app/api/readiness.py`, `app/api/intake.py`,
Frontend `apps/web/...` (dashboard, MassnahmenPlan, QbCard, QbTabs, StatusSelector),
Tests `apps/backend/tests/test_readiness_scoring.py`, `test_readiness_engine.py`.

Kernbefund vorweg: Es existieren **zwei parallele, nicht synchron definierte Bewertungs-Engines**
(`compute_scores` vs. `readiness_engine.derive`) und das Frontend rendert die QB-Farbe aus
einem **dritten** Wert (`worst` statt `ampel`). Score = reine Beantwortungsquote, nicht Qualität.
Daraus folgen mehrere innere Widersprüche.

---

## Befund 1 — Score (Quote) und Ampel (Qualität) widersprechen sich systematisch — KRITISCH

**Fundstelle:** `readiness_service.py:128` (Score) vs. `:127` (Ampel), `_ampel_from_abcd` `:39-50`.

**Sachlage:**
`score = answered / assessable` (`:128`) zählt JEDE nicht-offene, nicht-ausgeschlossene
Antwort als „beantwortet" — auch `C` und `D`. Die Ampel dagegen ist worst-case-getrieben
(`C`/`D` → rot, `:42-43`). Ein vollständig mit `C`/`D` beantworteter QB ergibt damit
**Score 1.0 + Ampel rot** gleichzeitig. Das ist exakt der aus den Persona-Runden bekannte Bug.

Verschärfend: Der Score heißt im API-Feld `score` (`schemas/readiness.py:75`) und wird als
„overall_score" / Prozent geführt. Dass er nur Bearbeitungsstand ist, steht ausschließlich im
Kommentar (`:87`, `:163`) und im UI-Hilfetext — die Datenstruktur selbst trägt die irreführende
Semantik. Wer `qb_scores[*].score` programmatisch liest (z. B. künftige Reports/Exports),
interpretiert 1.0 zwangsläufig als „erfüllt".

**Reproduktion:**
```python
compute_scores([_aspect("QB1", [_item(1), _item(2)])], {1: "C", 2: "D"})
# → qb_scores["QB1"]: score = 1.0  (2/2 beantwortet)
#                     ampel = "rot", worst = "D"
# overall_score = 1.0, overall_ampel = "rot"
```
Im Test `test_overall_progress_and_worst_ampel` (`test_readiness_scoring.py:130`) wird genau
diese Konstellation (Score 1.0 + Ampel rot) sogar als *gewünschtes* Verhalten festgeschrieben —
der Widerspruch ist also nicht nur ungetestet, sondern aktiv zementiert.

**Empfehlung:**
Score-Feld umbenennen/aufteilen: `completion` (Quote, das heutige Verhalten) und —
falls eine Qualitätszahl gewünscht ist — `quality_score`, der nur `A`/`ja` (bzw. `stark`)
als Erfüllung wertet. Mindestens: `score` aus der QB-Detail-Antwort entfernen, wenn ohnehin
nur `worst`/`ampel`/`counts` angezeigt werden, damit kein Consumer 1.0 als „grün" missdeutet.

---

## Befund 2 — Drei divergente Ampel-/Farb-Pfade (Plan ≠ Dashboard ≠ PDF) — KRITISCH

**Fundstellen:**
- Engine A: `readiness_service.compute_scores` → `qb_scores[*].ampel`/`overall_ampel`
  (`readiness_service.py:127,137,158,167-174`). Werte: `gruen/gelb/rot/n/a`.
- Engine B: `readiness_engine.derive` → `qb_ampeln`/`overall_ampel`
  (`intake_service.build_plan` `:346-348`, `readiness_engine.py:152-165,206-214`).
  Werte: `gruen/gelb/rot/grau`.
- Frontend QB-Farbe: weder A noch B, sondern `statusTone(score.worst)`
  (`dashboard/page.tsx:119`, `QbTabs.tsx:114,146`).

**Sachlage / Widersprüche:**

1. **Dashboard ignoriert das `ampel`-Feld komplett.** `QbCard` (`dashboard/page.tsx:119`) und
   `QbTabs` (`QbTabs.tsx:114,146`) färben aus `statusTone(worst)`. `statusTone` (`qb-labels.ts:92`)
   bildet `offen → rot`. `compute_scores` dagegen mappt einen QB mit nur offenen Items auf
   **`gelb`** (`_ampel_from_abcd` `:46`, `has_offen → gelb`). → **Dasselbe Assessment ist im
   Dashboard-Kachelrahmen rot, im (ungenutzten) Ampel-Feld gelb.** Das von `compute_scores`
   sorgfältig berechnete Ampel-Feld wird vom Dashboard schlicht weggeworfen.

2. **PDF nutzt `ampel`, Dashboard nutzt `worst`.** Der PDF-Report liest
   `qd.get("ampel")` direkt (`readiness_pdf.py:250-251,259`) → Engine A. Für einen reinen
   `offen`-QB zeigt das PDF „in Arbeit" (gelb), das Dashboard zeigt rot. **Gleiches Assessment,
   zwei verschiedene Ampelfarben je nach Kanal** — genau der gemeldete „QB5-Ampel Plan ≠ Dashboard"-Bug,
   nur allgemeiner: er betrifft jeden QB mit offenen Items.

3. **Plan (MassnahmenPlan) ist eine ganz andere Quelle.** `MassnahmenPlan` (`MassnahmenPlan.tsx:29,52`)
   rendert `plan.qb_ampeln`/`plan.overall_ampel` aus `readiness_engine.derive` (Intake-Signale),
   wohingegen Dashboard/PDF aus `readiness_answers` rechnen. Zwar gibt es einen write-through
   (`intake_service.save_response` `:212` → `writethrough_item_score`), aber:
   - Er greift nur für Items **mit** Intake-Fragen (`:235-238`); Legacy-Items ohne Intake gehen
     nur in Engine A ein, nie in den Plan.
   - Die Skalen sind nicht deckungsgleich: Engine B kennt `grau` (alle nz / nicht bewertbar),
     Engine A liefert dafür `n/a`. `_overall_ampel` (B, `:206`) und die overall-Logik (A, `:167`)
     sind getrennte Implementierungen derselben Regel — divergieren bei jeder künftigen Änderung.

4. **freitext-QB:** Engine A → `ampel = "n/a"` (`:158`); Frontend-`worst` ist hier `None` →
   `statusTone(None) = "grau"`; Engine B → `"grau"`. Drei Schreibweisen für „nicht bewertet"
   (`n/a` vs. `grau`), die `AmpelValue` im Frontend nur als `n/a` kennt (`Ampel.tsx`),
   während `MassnahmenPlan`/`AMPEL_UI` `grau` erwartet.

**Reproduktion (Pfad-Divergenz):**
Ein QB mit Items `{1: "A", 2: offen(unbeantwortet)}`:
- `compute_scores` → `ampel = "gelb"`, `worst = "A"`.
- Dashboard-Kachel: `statusTone("A") = gruen` → **grüner Rahmen**.
- PDF-Überblick: `ampel = "gelb"` → „in Arbeit" (gelb).
- → Kachel grün, Score-Feld gelb, PDF gelb. Drei Aussagen, ein Zustand.

(Hinweis: hier färbt das Dashboard sogar zu *optimistisch* — `worst=A` ignoriert das offene Item,
das `compute_scores` korrekt als „noch nicht fertig/gelb" wertet.)

**Empfehlung:**
Eine einzige Ampel-Quelle festlegen. Empfohlen: `readiness_engine` als kanonische Engine,
`compute_scores` darauf umstellen oder löschen. Bis dahin: Dashboard MUSS `score.ampel`
(Engine A) statt `statusTone(worst)` rendern, damit Dashboard und PDF identisch sind.
`n/a` und `grau` auf EINEN Wert vereinheitlichen (Schema + `AmpelValue`).

---

## Befund 3 — write-through hebt Lücken in den „beantwortet"-Zähler und macht Score noch irreführender — HOCH

**Fundstelle:** `intake_service.writethrough_item_score` `:254-256` +
`readiness_engine.signal_to_legacy_status` `:87-92`.

**Sachlage:**
Eine Intake-Antwort mit Signal `offen` (echte Lücke) wird über
`signal_to_legacy_status(OFFEN, "ABCD") = "C"` (`readiness_engine.py:88`) als Status `C`
in `readiness_answers` geschrieben. In `compute_scores` zählt `C` als „answered" (`:107-109`)
→ erhöht den Score, obwohl es fachlich eine Lücke ist. Die Bestandsaufnahme („ich habe eine
Lücke") treibt damit den „Bearbeitungsstand" nach oben — Quote und Realität laufen auseinander.

Zusätzlich geht beim binären Typ Information verloren: `TEIL → "nein"` und `OFFEN → "nein"`
(`:90`) sind im Score nicht unterscheidbar, und der Plan (Engine B) zeigt `teil`=gelb,
während Dashboard/PDF (Engine A) aus `nein` → rot machen. Erneute Plan-≠-Dashboard-Divergenz,
diesmal innerhalb desselben Items.

**Reproduktion:** Item mit einer Intake-Frage, gewählte Option Signal `offen` →
`readiness_answers.status = "C"` → Dashboard-Score steigt, QB-Ampel rot, Plan-Ampel rot,
aber der Score suggeriert Fortschritt.

**Empfehlung:** Score (Quote) nicht aus Status, sondern aus „hat der Nutzer geantwortet?"
ableiten (Antwortexistenz), unabhängig vom Qualitäts-Status. Oder Score wie in Befund 1
trennen. Mapping `OFFEN → C` dokumentiert die Lücke korrekt für die Ampel — der Fehler liegt
allein darin, dass derselbe Status auch die Quote speist.

---

## Befund 4 — Freitext-Antworten fallen aus dem Fortschrittszähler (zwei Zählwerke) — HOCH

**Fundstellen:** `compute_scores` freitext-Zweig `:150-161`; overall-Quote `:112-113,165`;
`build_plan.total_questions`/`answered_questions` `:314-319,366`.

**Sachlage:**
Es gibt zwei unvereinbare „Fortschritts"-Begriffe:

- **Engine A (Dashboard-Kreis, PDF-Deckblatt):** `overall_score = overall_done / overall_assessable`.
  freitext-Items sind nicht ausgeschlossen (`_EXCLUDED` `:24` enthält freitext nicht), gehen also
  über `assessable` (`:106`) in den Nenner ein und werden nur als „answered" gezählt, wenn ihr
  Status ≠ `offen` ist. Ein bearbeitetes freitext-Item mit Status `erfuellt`/`A` zählt mit;
  ein unbeantwortetes drückt die Quote. Aber: freitext-Items haben **keinen Score** auf QB-Ebene
  (`score = None`, `:157`) — d. h. sie senken den Gesamt-Bearbeitungsstand, ohne in der QB-Kachel
  als bewertbar zu erscheinen. Der Nutzer sieht „QB4 = nicht bewertet", aber QB4 zieht den
  Gesamtprozentsatz nach unten. Inkonsistent.

- **Engine B (MassnahmenPlan):** `total_questions = len(questions)` (`:366`) zählt Intake-Fragen,
  `answered_questions` nur Antworten mit ≥1 gewählter Option (`:318-319`). Freitext-Eingaben
  (`r.freetext`) ohne Optionsauswahl zählen hier NIE als beantwortet — eine reine Freitext-Frage
  ist im Plan-Zähler nie „erledigt". Das ist der gemeldete „Freitext nicht im Fortschrittszähler"-Bug,
  lokalisiert in `build_plan` (Optionspflicht für `answered_questions`).

Beide Zählwerke (`overall_score` vs. `answered_questions/total_questions`) erscheinen
nebeneinander im UI (Dashboard-Kreis vs. MassnahmenPlan-Kopf `MassnahmenPlan.tsx:30-33`) und
liefern unterschiedliche Prozentwerte für dasselbe Assessment.

**Empfehlung:** Einen Fortschrittsbegriff definieren. Für freitext: entweder konsequent aus dem
Score/Zähler ausschließen (wie es die Gap-Logik `:259-260` bereits tut), oder Freitext-Existenz
(`freetext`-Inhalt) als „beantwortet" werten — in beiden Engines gleich.

---

## Befund 5 — nz/„nicht zutreffend"-Gate ist serverseitig NICHT erzwungen — HOCH

**Fundstellen:** Backend-Validierung `api/readiness.py:38-56` (`_STATUS_BY_TYP`,
`_validate_status_for_typ`); Intake `api/intake.py:82-92`; `auftragsabhaengig`-Flag
`models/checklist.py:77`; Frontend-Gate `StatusSelector.tsx:150-176,255`.

**Sachlage:**
Das Backend validiert nur, ob ein Status zum **Bewertungstyp** passt
(`_validate_status_for_typ` `:45-56`) — d. h. dass kein `A` auf einem binären Item landet.
Es prüft **nicht**, ob für ein `auftragsabhaengig`-Item überhaupt eine reguläre Bewertung statt
`tnz`/`entfaellt` zulässig ist, und es prüft auch nicht das Gegenteil (ob `entfaellt`/`tnz` nur
gesetzt werden darf, wo es fachlich erlaubt ist). Das `auftragsabhaengig`-Flag existiert nur als
UI-Hinweis (`StatusSelector` `prominent={auftragsabhaengig}`, Tooltip `:150-152`) und beeinflusst
ausschließlich die Darstellung. Ein direkter `PUT .../answers/{item_id}` mit beliebigem
typ-konformem Status umgeht jede „nz"-Steuerung.

Konkret heißt das: `entfaellt`/`tnz` (→ aus `assessable` ausgeschlossen, `:102-105`) kann
serverseitig auf JEDEM Item gesetzt werden. Da ausgeschlossene Items Score und Ampel nicht
belasten, lässt sich ein Assessment durch flächiges `tnz`/`entfaellt` künstlich „grün/100%"
rechnen, ohne dass das Backend dies unterbindet. Das Gate lebt allein im Frontend.

**Reproduktion:** `PUT /api/readiness/assessments/{ref}/answers/{item_id}` mit
`{"status": "entfaellt"}` (ABCD) bzw. `{"status": "tnz"}` (binär) auf einem nicht-auftragsabhängigen
Item → 200, Item fällt aus `assessable`. Kein 422.

**Empfehlung:** Serverseitig erzwingen: (a) für nicht-`auftragsabhaengig`-Items `entfaellt`/`tnz`
ablehnen oder protokollpflichtig machen; (b) Anteil ausgeschlossener Items begrenzen/auditieren;
(c) Intake: `is_default_nz`-Optionen serverseitig gegen die Frage validieren (heute nur
Zugehörigkeit zur Frage geprüft, `intake.py:82-88`).

---

## Befund 6 — `vollstaendig`-Flag für freitext widerspricht der „keine Lücke"-Regel — MITTEL

**Fundstelle:** `readiness_service.py:155` (`"vollstaendig": not has_offen`) vs. Gap-Logik
`:259-260` (freitext nie Lücke) und `readiness_engine` (nicht-scorable nie Lücke).

**Sachlage:** Für freitext setzt `compute_scores` `vollstaendig = not has_offen`, d. h. ein
unbeantwortetes freitext-Item macht den QB „unvollständig" — obwohl dieselbe Codebasis an anderer
Stelle festlegt, dass freitext nie eine Lücke/kein Bewertungsbereich ist (`build_gaps` `:259`,
`ItemReadiness.is_gap` `readiness_engine.py:127-130`). Das Dashboard nutzt `vollstaendig` in
`distributionSummary` (`dashboard/page.tsx:75` → „bearbeitet" vs. „teils offen"), zeigt also für
einen rein beschreibenden QB „teils offen" an, was der Disclaimer-Logik widerspricht.

**Empfehlung:** Für freitext `vollstaendig` aus der Existenz von Inhalt ableiten oder das Flag
für freitext weglassen; konsistent zu `build_gaps`.

---

## Befund 7 — Testabdeckung zementiert den Widerspruch, prüft die Divergenz nicht — MITTEL

**Fundstelle:** `tests/test_readiness_scoring.py:130-140`, gesamte Datei.

**Sachlage:**
- `test_overall_progress_and_worst_ampel` (`:130`) erwartet explizit `overall_score == 1.0`
  zusammen mit `overall_ampel == "rot"` — der Score-vs-Ampel-Widerspruch (Befund 1) ist als
  Soll-Verhalten getestet.
- Es gibt **keinen** Test, der `compute_scores`-Ampel gegen `readiness_engine.derive`-Ampel
  (Befund 2) oder gegen das Frontend-`statusTone(worst)`-Verhalten abgleicht. Beide Engines
  werden isoliert getestet (`test_readiness_engine.py`), nie gegeneinander.
- Kein Test für den write-through (`writethrough_item_score`, Befund 3) und keiner für das
  serverseitige nz-Gate (Befund 5) — `_validate_status_for_typ` ist ungetestet.
- Freitext: `test_freitext_no_score` (`:119`) prüft `score is None`/`ampel == "n/a"`, aber nicht
  den Beitrag von freitext zum `overall_score`-Nenner (Befund 4).

**Empfehlung:** Konsistenz-Tests ergänzen: (1) für eine feste Antwortmenge müssen
`compute_scores`-Ampel und `derive`-Ampel je QB übereinstimmen; (2) Property-Test
„Ampel rot ⇒ es existiert ≥1 echter Befund"; (3) nz-Gate-422-Test; (4) write-through-Roundtrip.

---

## Durchgespielte Antwortkombinationen (Score + Ampel prognostiziert)

QB1 = ABCD, QB5 = binär, QB4 = freitext. „Score" = `compute_scores` QB-Score (Quote).
„Ampel A" = `compute_scores`. „Kachel" = Dashboard `statusTone(worst)`. „PDF" = `ampel`-Feld.

| # | Antworten | Score | Ampel A | Kachel (worst) | PDF (ampel) | Widerspruch? |
|---|-----------|-------|---------|----------------|-------------|--------------|
| 1 | QB1: A, A | 1.0 | gruen | gruen (A) | gruen | nein |
| 2 | QB1: C, D | **1.0** | rot | rot (D) | rot | **JA — Score 1.0 + rot (Befund 1)** |
| 3 | QB1: A, offen | 0.5 | **gelb** | **gruen (A)** | gelb | **JA — Kachel grün, A/PDF gelb (Befund 2.1/2.3)** |
| 4 | QB1: A, B | 1.0 | gelb | gelb (B) | gelb | nein (aber Score 1.0 bei „nur teilweise" irreführend, Befund 1) |
| 5 | QB5(binär): ja, nein | 0.5 | rot | rot (nein) | rot | nein |
| 6 | QB5(binär): ja, offen | 0.5 | **gelb** | **rot (offen→rot)** | gelb | **JA — Kachel rot, A/PDF gelb (Befund 2.1)** |
| 7 | QB4(freitext): offen, offen | None | n/a | grau (worst=None) | n/a | freitext drückt overall_score-Nenner, QB ohne Score (Befund 4) |
| 8 | QB1: alle entfaellt | None | n/a | grau | n/a | serverseitig erzwingbar → 100%-Erschleichung (Befund 5) |

Widersprüchlich markiert: **#2, #3, #6** (plus #4/#7/#8 als semantische Irreführung).
Kernmuster: (a) jeder QB mit offenen Items kollidiert zwischen `gelb` (Engine A/PDF) und der
worst-basierten Dashboard-Kachel; (b) voll mit C/D beantwortete QBs liefern Score 1.0 trotz rot.

---

## Priorisierte Zusammenfassung

| Schweregrad | Befund | Kern |
|-------------|--------|------|
| KRITISCH | 1 | Score = Quote, zählt C/D als „erledigt" → Score 1.0 + Ampel rot |
| KRITISCH | 2 | Drei Ampel-Pfade (compute_scores / engine.derive / statusTone(worst)); Dashboard ≠ PDF ≠ Plan |
| HOCH | 3 | write-through schreibt Lücke (offen) als C → erhöht Quote, verliert binär-Info |
| HOCH | 4 | Zwei Fortschrittszähler; freitext drückt Engine-A-Quote, fehlt in Engine-B-Zähler |
| HOCH | 5 | nz/„nicht zutreffend"-Gate nur im Frontend; Backend lässt beliebiges entfaellt/tnz zu |
| MITTEL | 6 | freitext `vollstaendig` widerspricht „freitext nie Lücke" |
| MITTEL | 7 | Tests zementieren Widerspruch, prüfen Engine-Divergenz/nz-Gate nicht |

**Empfohlene Reihenfolge:** Befund 2 zuerst (eine kanonische Ampel-Quelle, Dashboard auf
`ampel`-Feld umstellen, `n/a`/`grau` vereinheitlichen), dann Befund 1+3 (Score von Status
entkoppeln/umbenennen), dann Befund 5 (serverseitiges nz-Gate), dann 4/6/7.
