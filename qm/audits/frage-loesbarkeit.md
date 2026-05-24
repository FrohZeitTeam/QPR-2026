# Audit: Frage-Lösbarkeit — „Jede Readiness-Lücke ist lösbar"

**Datum:** 2026-05-24
**Prüfgegenstand:** QPR-2026 Kernversprechen — hat jeder Prüfpunkt einen konkreten
Schließ-Pfad (Dokumentvorlage/Maßnahme)?
**Quellen (READ-ONLY):**
`seed/checklists/qpr_2026_teil_1a_2026_2.yaml`, `..._1b_2026_2.yaml`,
`app/services/item_template_map.py`, `app/services/document_generator.py`,
`app/services/readiness_service.py`.

---

## 1. Abdeckungs-Kennzahlen

„Gedeckt" = der `item_code` hat im `item_template_map` (richtiger Prüfteil) mindestens
eine zugeordnete Vorlage.

### Teil 1a (Pflegedienste) — 84 Prüfpunkte

| QB  | Bereich                              | gedeckt | gesamt | Abdeckung |
|-----|--------------------------------------|---------|--------|-----------|
| QB1 | Unabhängig von Leistungen            | 9       | 9      | **100 %** |
| QB2 | Vereinbarte Leistungen               | 33      | 35     | **94 %**  |
| QB3 | Ärztl. verordnete Leistungen (HKP)   | 19      | 19     | **100 %** |
| QB4 | Sonstige Aspekte (Freitext)          | 6       | 6      | **100 %\*** |
| QB5 | Einrichtungsbezogen (QM/Hygiene)     | 15      | 15     | **100 %** |
| **Σ** | **Teil 1a gesamt**                 | **82**  | **84** | **97,6 %** |

### Teil 1b (Betreuungsdienste) — 29 Prüfpunkte

| QB  | Bereich                              | gedeckt | gesamt | Abdeckung |
|-----|--------------------------------------|---------|--------|-----------|
| QB1 | Personen-/leistungsbezogen           | 10      | 10     | **100 %** |
| QB2 | Sonstige Aspekte (Freitext)          | 6       | 6      | **100 %\*** |
| QB3 | Einrichtungsbezogen (binär)          | 13      | 13     | **100 %** |
| **Σ** | **Teil 1b gesamt**                 | **29**  | **29** | **100 %** |

\* Formal im Mapping gedeckt — die Vorlage wird im gap-getriebenen Flow aber **nie
ausgespielt**, siehe Befund #5 unter Abschnitt 2.

**Gesamt-Abdeckung (Mapping-Ebene): 111 / 113 = 98,2 %.**
Es gibt **keine** kaputten Verweise: jede im Mapping genannte Template-ID existiert
in der `REGISTRY` (0 Broken Refs).

---

## 2. Ungedeckte Punkte (Wert-Löcher)

### 2a. Echte Mapping-Lücken — Punkt ohne jeglichen Schließ-Pfad

| item_code | QB     | Prüfteil | Frage-Kurz                                                                | Was fehlt |
|-----------|--------|----------|---------------------------------------------------------------------------|-----------|
| QB2.9.5   | QB2.9  | 1a       | Erfolgt die Beratung Angehöriger durch eine Pflegefachperson (≥ 3 J. Ausb.)? | Kein Mapping. Naheliegend: `qualifikationsmatrix` (Qualifikationsnachweis). |
| QB2.10.5  | QB2.10 | 1a       | Erfolgt die Beratung der versorgten Person durch eine Fachkraft (≥ 3 J. Ausb.)? | Kein Mapping. Naheliegend: `qualifikationsmatrix`. |

Beide Punkte fordern einen **Qualifikationsnachweis** der beratenden Fachkraft. Die
Vorlage `qualifikationsmatrix` existiert bereits, ist aber diesen beiden item_codes
nicht zugeordnet. Da QB2.9.5/2.10.5 ABCD-bewertet sind, erzeugen sie sehr wohl eine
**sichtbare Lücke** (bei C/D/offen) — nur ohne Schließ-Pfad. Das sind die einzigen
beiden „harten" Wert-Löcher.

### 2b. Befund #5 — Freitext-/Konzept-Punkte fallen durchs Raster

Betrifft **1a QB4** (6 Punkte) und **1b QB2** (6 Punkte), alle `bewertungstyp:
freitext`.

- Im `item_template_map` sind diese Punkte **vollständig gemappt** (z. B. QB4.2.1 →
  `gewaltschutzkonzept`/`meldeprotokoll_gewalt`/`fortbildungsnachweis_register`).
- Aber `readiness_service.build_gaps()` setzt für `typ == freitext` **hart
  `is_gap = False`** (Z. 259–260): „freitext → NIE eine Lücke". Auch `compute_scores`
  vergibt keinen Score (`ampel: n/a`).
- **Konsequenz:** Für diese 12 Punkte entsteht *nie* ein Gap-Objekt → die zugeordnete
  Vorlage wird über den lücken-getriebenen Flow **nie angeboten**. Der Schließ-Pfad
  existiert im Code, ist für den Nutzer aber unsichtbar. Genau der bekannte Befund #5.
- Besonders heikel inhaltlich: QB4.2 / QB2.2 (Gewalt/Vernachlässigung) — fachlich
  hoch relevante Themen mit fertigem `gewaltschutzkonzept`, die der Readiness-Check
  trotzdem nie als Handlungsbedarf zeigt.

---

## 3. Verwaiste Vorlagen (umgekehrte Lücke)

8 von 53 REGISTRY-Vorlagen sind **keinem** `item_code` zugeordnet — sie sind über die
Frage-Lösbarkeit nicht erreichbar (nur über den QB-Fallback-Filter):

| Template-ID                | Klassifikation | Bemerkung |
|----------------------------|----------------|-----------|
| `medikamentenplan`         | TEMPLATE       | QB3.1.1 (Medikamentengabe) mappt auf `behandlungspflege_leistungsnachweis`, nicht hierauf — naheliegender Kandidat. |
| `wunddokumentation`        | TEMPLATE       | QB3.1.x / QB3.2.x (Wundversorgung) — kein item zeigt darauf. |
| `schmerzprotokoll`         | TEMPLATE       | Kein Schmerz-spezifischer item_code im 2026.2-Katalog. |
| `fem_dokumentation`        | TEMPLATE       | FEM (§ 1831 BGB) — im 2026.2-Katalog kein eigener item_code (QB4.2 ist Gewalt/Freitext). |
| `cirs_meldebogen`          | TEMPLATE       | CIRS — QB5.1.x mappt auf `massnahmen_evaluierungsbogen`/`qm_handbuch`, nicht hierauf. |
| `risikomanagement_konzept` | KI             | Kein item_code zeigt darauf (QB5 mappt auf `qm_handbuch`). |
| `datenschutzkonzept`       | HYBRID         | Kein QPR-item_code (QPR prüft Datenschutz nicht direkt). |
| `einwilligungsdokument`    | TEMPLATE       | Kein item_code (Aufnahme-Mapping nutzt `aufnahmebogen`/`stammblatt`). |

Diese Vorlagen sind nicht „falsch" — sie sind fachlich sinnvoll und über den
QB-Filter weiter auffindbar. Sie untergraben aber das Versprechen „an der Frage
erscheinen nur die Vorlagen, die genau diese Frage lösen", weil sie an keiner Frage
hängen.

---

## 4. Empfehlungen (Priorität absteigend)

1. **2 echte Lücken schließen (5 Min., hoher Hebel):** In `_MAP_1A` ergänzen:
   `"QB2.9.5": ["qualifikationsmatrix"]` und `"QB2.10.5": ["qualifikationsmatrix"]`.
   Danach ist Teil 1a auf 100 % Mapping-Abdeckung.

2. **Befund #5 entschärfen (höchster fachlicher Hebel):** Freitext-Punkte erzeugen
   aktuell keinen Gap → mappte Vorlagen unsichtbar. Optionen:
   (a) Für Freitext einen „Hinweis-/Empfehlungs-Slot" einführen, der die zugeordnete
   Vorlage proaktiv anbietet (ohne Score/Ampel), oder
   (b) im UI an Freitext-Aspekten die `template_ids_for_item`-Vorlagen direkt
   verlinken. Mindestens für **QB4.2 / QB2.2 (Gewalt)** zwingend, da hier ein fertiges
   `gewaltschutzkonzept` brachliegt.

3. **Verwaiste Pflegevorlagen anbinden:** `medikamentenplan` → QB3.1.1,
   `wunddokumentation` → QB3.1.1/QB3.1.4 (Wundversorgung), `cirs_meldebogen` →
   QB5.1.1/QB5.1.3. Das hebt die fachliche Passgenauigkeit ohne neue Vorlagen.

4. **Bewusste Nicht-Anbindung dokumentieren:** `datenschutzkonzept`,
   `risikomanagement_konzept`, `einwilligungsdokument`, `fem_dokumentation` haben im
   QPR-2026-Katalog 2026.2 keinen direkten item_code. Entweder akzeptieren (nur via
   QB-Filter) und im Mapping-Kommentar als „bewusst verwaist" markieren, oder prüfen,
   ob der Katalog einen FEM-/Risikomanagement-Prüfpunkt nachträgt.

**Fazit Kernversprechen:** Hält auf Mapping-Ebene mit 98,2 % nahezu vollständig; die
einzige strukturelle Bruchstelle ist nicht ein fehlendes Mapping, sondern dass
Freitext-Punkte (12 Stück) systematisch keinen sichtbaren Gap erzeugen — der
Schließ-Pfad existiert, wird aber nie ausgespielt.
