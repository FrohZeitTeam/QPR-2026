# PROJEKT P8 — KI-Fachgespräch-Simulator v1 (R5)

> Umsetzungsreife Spezifikation. Owner-Teammate `p8-fachgespraech`, Team `qpr-r1r2`.
> Stand 2026-05-25. Sprache der Implementierung: Deutsch (UI + Prompts).
>
> **Kurzfassung:** Ein KI-„Prüfer", der Leitung/Fachkraft echte QB-Fragen stellt (passend
> zur Gesprächs-Prüfung der QPR ab 1.7.2026), die Antwort gegen den fachlichen
> Soll-Zustand spiegelt („Ihre Antwort zu QB4.2 würde ein C auslösen, weil …") und auf
> die Prüfung vorbereitet. Grounding strikt per RAG auf die `facts` (P1) +
> Fall-/Plausibilitäts-Daten (P3). **Mensch-im-Loop, keine ungeprüften „grün"-Signale.**

---

## 1. Mappt auf

- **Forschungsrichtung R5** („Generative KI-Schicht — Konzept-Generator + Fachgespräch-Simulator")
  aus `qm/audits/konzept-erweiterung/forschungsrichtungen.md` §1/R5 und der Roadmap §3
  Q4 („KI-Schicht v1 — Fachgespräch-Simulator **zuerst**, weil er exakt zur
  Gesprächs-Prüfung der QPR-2026 passt; RAG auf R1-Fakten, Mensch-im-Loop").
- **Fachgrundlage:** `docs/qpr-fachgrundlagen.md` §3 (drei gleichgewichtige Prüfmethoden —
  **Fachgespräch** mit Pflege-/Betreuungspersonen ist formal gleichrangig zur
  Dokumentenprüfung), §3 Stichprobe (**~9 versorgte Personen**), §4 Bewertung **A/B/C/D**,
  §5 „Allein lückenlose Dokumentation ohne Fachkompetenz führt nicht zu guten Bewertungen".
- **Voraussetzung laut R5:** „R1 (Faktenbasis als Grounding/RAG-Kontext), R2 (Fachlogik);
  klare Mensch-im-Loop-Freigabe; nutzt die latest Claude-Modelle mit Prompt-Caching."
- **Strategische Einordnung (`_konzept.md`):** KI ist *Ausgabekanal* der Engine, nicht das
  Fundament. P8 ist daher bewusst v1/Sparring — kein Ersatz für die Vor-Prüfung durch
  Menschen, sondern ein Trainings- und Lückenfinder-Werkzeug, das die R1/R2-Wahrheit nutzt.

> Hinweis: Die im Auftrag genannte `ai-nativ.md` existiert im Repo nicht (geprüft).
> Diese Spezifikation stützt sich daher auf R5 in `forschungsrichtungen.md`, `_konzept.md`
> und `docs/qpr-fachgrundlagen.md` als Primärquellen.

---

## 2. Ziel & Nutzen

**Ziel:** Ein dialogbasierter Simulator, der eine reale MD-Gesprächsprüfung nachstellt.
Pro Session wählt der/die Nutzer:in einen Qualitätsbereich (QB1–QB5 für 1a; QB1–QB3 für 1b)
und einen Schwierigkeitsgrad. Die KI stellt nacheinander **prüfungstypische Fachfragen**,
bewertet jede Antwort fachlich, gibt **konkretes, begründetes Feedback** mit Bezug auf das
A/B/C/D-Schema und schließt mit einer Gesamt-Auswertung + Übungsempfehlungen.

**Nutzen:**
- **Direkte Antwort auf den Paradigmenwechsel:** Die QPR-2026 prüft mündliche Fachkompetenz
  gleichrangig zur Doku. P8 trainiert genau diese Kompetenz — etwas, das weder Incumbents
  (reine Doku) noch eine statische Mappe leisten.
- **Lückenfinder vor dem Prüftag:** „Sie konnten die Meldekette bei Gewaltverdacht nicht
  vollständig benennen" ist ein konkreter, behebbarer Vorbefund — der nervöseste Punkt der
  Dienste („D-Befund = K.O.") wird vor der echten Prüfung adressiert.
- **Selbstbefähigung statt Abhängigkeit:** Die Fachkraft *übt* und *versteht* den Soll-Zustand,
  statt nur ein fertiges Dokument zu erhalten.
- **Marketing-Narrativ + Differenzierung** gegen statische Vorlagenanbieter (R5).

**Was P8 NICHT ist:** Keine echte Prüfungs-Vorhersage, keine Garantie, kein Ersatz für
Experten-Abnahme. Jede Aussage ist als *Übungs-/Vorbereitungshilfe* gekennzeichnet.

---

## 3. Abhängigkeiten

### P1 — `facts` / Grounding (harte Abhängigkeit, vorhanden)
- `app/services/facts_service.py` ist bereits implementiert (`build_facts(db, org_id) → Facts`,
  flache `fact_key`s aus Org-Stammdaten, Staff, Intake-Antworten, `org_facts`). P8 konsumiert
  `Facts` **read-only** als RAG-Kontext: Personalbesetzung/Funktionsträger (`staff.functions`,
  `staff.count`), Leistungsspektrum (`leistung.aki`/`leistung.phkp`), Prüfteil (`org.pruefteil`),
  Versorgungsprofil. Dadurch ist das Gespräch *einrichtungsspezifisch* statt generisch
  („Sie haben keine FEM-Schulung dokumentiert — wie würden Sie im Gespräch eine FEM begründen?").
- **Risiko ohne P1:** Laut R5 produziert KI ohne Faktenbasis „generischen Text statt
  einrichtungsspezifischer Wahrheit". Grounding ist daher Pflicht, nicht optional.

### P3 — Fall-/Plausibilitäts-Daten (weiche Abhängigkeit, teilweise vorhanden)
- Fragen werden aus dem **Prüfkatalog** abgeleitet (`checklist_aspects.qb_key/aspect_title/
  bewertungstyp`, `checklist_items.text/help_text/item_code/evidence_hint` — alle vorhanden).
  Das ist die fachliche Frage-Quelle und der Soll-Maßstab je QB.
- Sobald P3 eine **Personen-/Fall-Ebene** liefert (Wirksamkeits-Kette
  Bedarf→Planung→Maßnahme→Ergebnis), kann P8 *fallbezogene* Fragen stellen
  („Zur versorgten Person X: Sturzrisiko erfasst, aber keine Maßnahme dokumentiert — wie
  begründen Sie das im Gespräch?"). **v1 baut diesen Hook als optionalen Kontext** und
  funktioniert auch ohne P3 (dann katalog-/org-basiert).
- Heute nutzbarer P3-Vorläufer: `ReadinessAssessment`/`ReadinessAnswer` + `intake_responses`
  (über `facts_service` projiziert) liefern bereits den Selbsteinschätzungs-Stand je Item.
- **Abgestimmte P3-Schnittstelle (2026-05-25, mit Teammate `p3-plausibilitaet`):** P3 liefert
  ein read-only Read-Model `get_fall_plausibilitaet(db, org_id, qb_key=None) → list[FallBefund]`
  (org-scoped, Cross-Tenant-404), analog `build_facts`. Ein `FallBefund` trägt:
  `fall_id` (Pseudonym, **kein Klarname**), `qb_key`, `aspekt_code`, `item_code` (load-bearing
  als `quelle_item_code`; optional/null wenn nur aspektgebunden), `kettenglied`
  ∈ {`bedarf`,`planung`,`massnahme`,`ergebnis`}, `signal` ∈ {`stark`,`teil`,`offen`,`nz`}
  (deckungsgleich mit `intake._SIGNALS`), `plausibilitaets_befund` (stabiler Code, z. B.
  `massnahme_ohne_wirkung`/`bedarf_ohne_plan` — kein Freitext, damit P8 je Befund-Typ einen
  Frage-/Bewertungs-Hint mappen kann), `begruendung` (PII-freier Prüfer-Klartext für den
  RAG-Kontext), optional `bewertungstyp`. **P8 v1 baut den Konsum als optionalen Hook** (s. o.) —
  steht das Read-Model, wird es bevorzugte Quelle; die stabilen Enums (kettenglied/signal/
  befund) sind die harte Vertragsgrenze und können vor dem fertigen Endpoint feststehen.

### Querschnitt
- `app/services/ki_service.py` (Claude-Anbindung, Prompt-Caching) — siehe §8.
- `app/api/...` Tenant-/Auth-Pattern (`get_current_context` → `ctx.org_id`, `require_usable_org`)
  — Cross-Tenant-404-Garantie gilt auch hier (alle Sessions org-scoped).
- AP0-Fachfixes als Vorbedingung: Sind QB-Skalen/§-Anker im Katalog falsch, bewertet P8 falsch.

---

## 4. Datenmodell & Migrationen

Neue Migration **`0019_fachgespraech_sessions.py`** (`down_revision = '0018'`, Konvention
wie `0018_user_org_memberships.py`). Zwei Tabellen, beide tenant-scoped.

### `fachgespraech_sessions`
| Spalte | Typ | Hinweis |
|---|---|---|
| `id` | Integer PK | |
| `org_id` | FK → organizations, `ondelete=CASCADE`, indexed | Tenant-Scope |
| `created_by_user_id` | FK → users, `ondelete=SET NULL` | wer geübt hat |
| `pruefteil` | String(4) | `'1a'`/`'1b'` (zum Zeitpunkt der Session eingefroren) |
| `qb_key` | String(8) | gewählter QB (CheckConstraint analog `_QB_KEYS`) |
| `mode` | String(16) | `'einfach'`/`'standard'`/`'streng'` (Schwierigkeit) |
| `status` | String(16) | `'laufend'`/`'abgeschlossen'`/`'abgebrochen'` (CheckConstraint) |
| `facts_snapshot` | JSON | eingefrorener RAG-Kontext (welche facts flossen ein — Reproduzierbarkeit) |
| `summary_json` | JSON, nullable | Gesamt-Auswertung am Ende (s. §6) |
| `created_at` / `closed_at` | DateTime | |

### `fachgespraech_turns`
| Spalte | Typ | Hinweis |
|---|---|---|
| `id` | Integer PK | |
| `session_id` | FK → fachgespraech_sessions, `ondelete=CASCADE`, indexed | |
| `seq` | Integer | Reihenfolge (UniqueConstraint `(session_id, seq)`) |
| `item_code` | String(24), nullable | bezogenes Katalog-Item (`checklist_items.item_code`) |
| `frage` | Text | von der KI gestellte Fachfrage |
| `antwort` | Text, nullable | Antwort der Fachkraft (null bis beantwortet) |
| `bewertung` | String(10), nullable | `'A'`/`'B'`/`'C'`/`'D'`/`'binaer_ja'`/`'binaer_nein'`/`'freitext'` |
| `feedback` | Text, nullable | begründetes KI-Feedback |
| `feedback_json` | JSON, nullable | strukturiert: `{luecken:[], staerken:[], quelle_item_code, disclaimer}` |
| `created_at` | DateTime | |

- **Kein** Klartext-Name versorgter Personen in `fachgespraech_turns` (DSGVO, §12). Falls
  P3-Fallbezug aktiv: nur pseudonyme Fall-ID, nie Klarname.
- `bewertung` ist explizit ein **Übungs-Indikator**, kein freigegebenes Readiness-Signal —
  schreibt **nie** in `readiness_*` oder `org_facts` zurück (kein Falsch-grün).
- Modelle unter `app/models/fachgespraech.py`, registriert in `app/models/__init__.py`.

---

## 5. API / Endpunkte

Neuer Router `app/api/fachgespraech.py` (gemountet wie die übrigen unter `/api`).
Alle Endpunkte: `ctx = Depends(require_usable_org)` (org-scoped, Cross-Tenant → 404).
KI-getriebene Endpunkte zusätzlich `_check_quota`/Rate-Limit analog `generator.py`.

| Methode | Pfad | Zweck |
|---|---|---|
| `GET` | `/api/fachgespraech/optionen` | Verfügbare QBs (gefiltert nach `pruefteil`) + Modi |
| `POST` | `/api/fachgespraech/sessions` | Session starten: `{qb_key, mode}` → erstellt Session, friert `facts_snapshot` ein, liefert **erste Frage** |
| `GET` | `/api/fachgespraech/sessions` | Eigene Sessions der Org (paginiert, Historie) |
| `GET` | `/api/fachgespraech/sessions/{id}` | Session + alle Turns (404 bei fremder Org) |
| `POST` | `/api/fachgespraech/sessions/{id}/antwort` | `{antwort}` zum offenen Turn → erzeugt `bewertung`+`feedback`, liefert **nächste Frage** (oder Ende) |
| `POST` | `/api/fachgespraech/sessions/{id}/abschluss` | Session beenden → `summary_json` (Auswertung, Übungsempfehlungen) |
| `DELETE` | `/api/fachgespraech/sessions/{id}` | Session löschen (DSGVO-Löschrecht, §12) |

- 503, wenn `ki_service.is_enabled()` False → klare Meldung „Simulator derzeit nicht
  verfügbar" (analog Generator-Fallback-Verhalten, aber **ohne** Halluzinations-Fallback:
  ein erfundenes Gespräch wäre wertlos, daher hier echtes 503 statt Stub).
- Antworten enthalten immer das `disclaimer`-Feld (Übungshinweis, §12).

---

## 6. Services / Kernlogik

Neuer Service `app/services/fachgespraech_service.py`.

### 6.1 RAG-Kontext aus `facts` (Grounding)
- `build_facts(db, ctx.org_id)` → `Facts`; daraus ein **kompakter, deterministischer
  Kontextblock** (nur relevante `fact_key`s für den gewählten QB; keine PII).
- **Soll-Maßstab je QB** aus dem Katalog: `checklist_aspects` (qb_key, aspect_title,
  `bewertungstyp`) + zugehörige `checklist_items` (`text`, `help_text`, `evidence_hint`).
  Dieser Katalog-Auszug ist der **autoritative Wissens-Anker** — die KI darf Fragen und
  Bewertung NUR daraus ableiten, nicht aus Weltwissen (Halluzinations-Guard, §10).
- Optionaler P3-Fallblock (pseudonym), wenn vorhanden.

### 6.2 Prompt-Design (zweigeteilt für Caching)
- **System-Prompt (stabil, gecacht):** Rolle „MD-Prüfer:in im Fachgespräch", QPR-2026-Kontext,
  A/B/C/D-Definitionen (verbatim aus `qpr-fachgrundlagen.md` §4), strikte Regeln:
  *nur aus dem mitgelieferten Katalog-Auszug bewerten; bei Unsicherheit „offen" statt raten;
  niemals eine Prüfung als „bestanden" deklarieren; Antworten als Übung kennzeichnen.*
- **User-Prompt (variabel):** QB-Katalog-Auszug + facts-Kontextblock + bisheriger
  Gesprächsverlauf (Turns) + Aufgabe („stelle die nächste Frage" bzw. „bewerte diese Antwort").
- **Strukturierte Ausgabe:** Tool-Use / JSON-Schema erzwingen
  (`{naechste_frage, bewertung, begruendung, luecken[], staerken[], quelle_item_code}`),
  damit Parsing robust ist und kein freies „grün"-Signal entsteht.

### 6.3 Bewertungs-Heuristik je QB (bewertungstyp-bewusst)
Die Bewertung folgt dem `bewertungstyp` des Aspekts (vorhanden im Modell):
- **`ABCD`** (QB1–3/1a, QB1/1b): A/B/C/D mit Begründung; C/D nur mit benanntem,
  katalog-belegtem Defizit (sonst Downgrade auf „offen").
- **`binaer`** (QB5/1a, QB3/1b): ja/nein nachgewiesen.
- **`freitext`** (QB4/1a, QB2/1b): qualitatives Feedback ohne Score (kein A/B/C/D erzwingen).
- **Konservativ by design:** Im Zweifel die *strengere/offene* Einstufung. Eine gute
  Übungsantwort darf nie fälschlich „A" suggerieren — der Schaden eines falschen „grün"
  ist größer als der eines zu strengen Feedbacks (§12).

### 6.4 Prompt-Caching & Modellwahl
- **Modell:** `settings.ki_model` (aktuell `claude-opus-4-7`, die neueste Claude-Generation).
  Für die hohe Frequenz an Bewertungs-Turns ist optional `claude-haiku-4-5` als günstigeres
  Modell pro Antwort-Turn erwägbar (Modell pro Session/Modus konfigurierbar) — Opus für die
  fachlich anspruchsvolle Bewertung, ein schnelleres Modell für Frage-Formulierung.
- **Prompt-Caching:** System-Prompt + der QB-Katalog-Auszug ändern sich innerhalb einer
  Session nicht → `cache_control: {type: "ephemeral"}` auf diesem Prefix (wie in
  `ki_service.generate_section`). Über viele Turns einer Session spart das massiv Tokens/Latenz.
- **Latenz/Kosten:** Multi-Turn ist teurer als die Einmal-Generierung der Dokumente →
  Caching ist hier nicht Kür, sondern Voraussetzung für tragbare Kosten.

### 6.5 Neue Service-Funktion in `ki_service`
`generate_section` gibt heute nur Fließtext zurück. P8 braucht **strukturiertes JSON** +
**Mehr-Nachrichten-Verläufe**. Daher eine neue Funktion `ki_service.chat_structured(*,
system_blocks, messages, schema) → dict` (Tool-Use/JSON-Mode, Caching auf System+Prefix,
gleiche Fehler-/Lazy-Import-Behandlung wie `generate_section`). `generate_section` bleibt
unverändert (§8).

---

## 7. Frontend / UI

- **Einstieg:** Eigener Bereich „Fachgespräch üben" (neben Mappe/Generator). QB-Auswahl +
  Modus + „Gespräch starten".
- **Gesprächs-UI:** Chat-artiger Verlauf — KI-Frage als Sprechblase, Eingabefeld für die
  Antwort, danach das Feedback inline mit **Ampel** (A=grün/B=gelb/C=orange/D=rot bzw.
  ja-nein/Freitext-Badge) + ausklappbarer Begründung („…würde ein C auslösen, weil …") und
  **Quellen-Chip** auf das `item_code` (Nachvollziehbarkeit). Prominenter, dauerhaft
  sichtbarer **Übungs-Disclaimer** (§12).
- **Abschluss:** Auswertungskarte (Verteilung der Einschätzungen, Top-Lücken,
  Übungsempfehlungen, Verweis auf passende Mappen-Dokumente/Generator-Vorlagen).
- **Historie:** Liste früherer Sessions (Lern-Fortschritt).
- **Voice (optional, out-of-scope für v1, §13):** Browser-`SpeechRecognition` (Antwort
  diktieren) + `SpeechSynthesis` (Frage vorlesen) als spätere Stufe — realistischeres
  Gesprächs-Sparring, aber zusätzliche DSGVO-/Browser-Komplexität.

---

## 8. Wiederverwendung (`ki_service`)

- **Genutzt wie vorhanden:** Lazy-Import von `anthropic`, `is_enabled()`,
  `settings.ki_model`/`ki_max_tokens`/`anthropic_api_key`, das Fehler-Mapping
  (503 bei ≥500/Key-fehlt, 502 bei sonstigen API-Fehlern), das Caching-Pattern
  (`system=[{type,text,cache_control:ephemeral}]`).
- **Erweitert um:** `chat_structured(...)` für Multi-Turn + JSON-Schema (§6.5) — additiv,
  bricht bestehende Dokument-Generierung nicht.
- **Bewusst NICHT wiederverwendet:** `document_generator._KI_FALLBACKS` (statische
  Stub-Texte). Ein gefälschtes Übungsgespräch hätte keinen Wert → P8 nutzt echtes 503
  statt Fallback.
- **HTML-Hygiene:** Feedback wird im Frontend als Text gerendert; falls serverseitig
  HTML-Einbettung nötig, `ki_service.to_paragraphs_html()` wiederverwenden (escaped).

---

## 9. Akzeptanzkriterien

1. Nutzer:in startet Session für QB seines/ihres `pruefteil`; nicht-anwendbare QBs (z. B.
   QB3 für 1b) werden gar nicht angeboten.
2. KI stellt mindestens 5 fachlich einschlägige, prüfungstypische Fragen je Session, die
   nachweislich aus dem Katalog des gewählten QB stammen (`quelle_item_code` gesetzt).
3. Jede Antwort erhält eine `bewertung` (passend zum `bewertungstyp` des Aspekts) **plus**
   eine begründete Erklärung, die mindestens einen konkreten Soll-Bezug nennt.
4. Beispiel-Feedback der Form „Ihre Antwort zu {item_code} würde ein {C} auslösen, weil {…}"
   ist reproduzierbar erzeugbar.
5. RAG: Bei gesetzten facts (z. B. fehlende FEM-Schulung) bezieht sich mindestens eine Frage
   nachweislich auf den Einrichtungs-Kontext, nicht generisch.
6. Prompt-Caching aktiv: ab Turn 2 wird ein Cache-Read auf System+Katalog-Prefix erzielt
   (in API-Response/Logs verifizierbar).
7. Kein Schreibpfad nach `readiness_*`/`org_facts`; Session/Turns sind strikt org-scoped
   (Fremd-Org → 404).
8. Übungs-Disclaimer in API-Response und UI dauerhaft präsent.
9. Ohne API-Key: sauberes 503 mit verständlicher Meldung, kein Crash.

---

## 10. Teststrategie

### Fachliche Plausibilität
- **Golden-Set je QB:** Kuratierte (Frage, Musterantwort, erwartete Bewertungs-Bandbreite)
  durch Fachexpert:in (die offenen KLÄREN-Punkte aus dem Experten-Review, R2-Vorbedingung).
  Regressionstest: Eine klar mangelhafte Antwort darf nie „A" bekommen; eine klar gute nie „D".
- **Konsistenz:** Gleiche Antwort bei niedriger Temperatur → stabile Einstufung (±1 Stufe).

### Halluzinations-Guards
- **Grounding-Test:** Frage/Bewertung referenziert ein `item_code`, das es im geladenen
  Katalog-Auszug tatsächlich gibt (sonst Turn verwerfen + neu anfordern).
- **§-/Rechts-Anker-Check:** Erfindet die KI Paragraphen/Fristen außerhalb des Auszugs →
  Test schlägt fehl; Prompt verbietet freies Rechtswissen.
- **Anti-Falsch-grün-Test:** Leere/ausweichende Antwort („weiß ich nicht") darf nie A/B
  oder „ja" erzeugen, sondern „offen"/C.
- **PII-Leak-Test:** Keine Klarnamen versorgter Personen in Turns/Snapshots.
- **Schema-Test:** Jede KI-Antwort validiert gegen das JSON-Schema (§6.2); Parse-Fehler →
  kontrollierter Retry, kein Roh-Text an die UI.

### Technisch
- Tenant-Isolation (Fremd-Org-Session → 404), Quota/Rate-Limit, 503 ohne Key, Migration
  up/down. KI-Aufrufe in Tests gemockt (deterministische Fixtures).

---

## 11. Aufwand

**Gesamt: L** (größtes der KI-Inkremente, weil Multi-Turn + Bewertungs-Korrektheit +
Halluzinations-Guards alle nicht-trivial sind).

| Teil | Größe |
|---|---|
| Datenmodell + Migration 0019 | S |
| `ki_service.chat_structured` (Tool-Use/JSON, Caching) | M |
| `fachgespraech_service` (RAG-Kontext, Prompt, Heuristik, Guards) | L |
| API-Router + Schemas + Quota/Tenant | M |
| Frontend (Chat-UI, Auswertung, Historie) | M–L |
| Golden-Set + Tests + Experten-Abnahme | M (fachlich teuer) |

**Reihenfolge:** Modell/Migration → `chat_structured` → Service mit Guards → API → Tests →
Frontend. Voice ist eine separate spätere Stufe.

---

## 12. Risiken (prominent)

> **Dies ist ein KI-System in einem regulierten, haftungsnahen Feld. Die folgenden Risiken
> sind die eigentliche Schwierigkeit des Projekts — nicht die Technik.**

- **Haftung / Falsch-grün-Signal (höchstes Risiko):** Suggeriert P8 fälschlich, eine Antwort
  sei „A"/„bestanden", und der Dienst verlässt sich darauf, ist das im Schadensfall haftungs-
  und reputationskritisch. **Gegenmaßnahmen:** konservative Bewertung im Zweifel; nie
  „Prüfung bestanden" formulieren; kein Rückschreiben in Readiness; dauerhafter Übungs-Disclaimer
  („Trainings-Werkzeug, ersetzt keine Prüfung/Beratung; keine Rechtsberatung"); Mensch-im-Loop
  (die Fachkraft bewertet die KI-Einschätzung mit, nicht umgekehrt). Vorlage juristisch prüfen.
- **Halluzination:** KI erfindet Paragraphen, Fristen oder Bewertungslogik. **Gegenmaßnahmen:**
  strikt nur aus mitgeliefertem Katalog-Auszug bewerten; `quelle_item_code`-Pflicht +
  serverseitige Validierung gegen den geladenen Katalog; Verbot freien Rechtswissens im
  System-Prompt; AP0-Fachfixes als Vorbedingung (falscher Katalog → falsche, aber „sichere"
  Bewertung).
- **Art. 9 DSGVO — Gesundheitsdaten / besondere Kategorien:** Antworten der Fachkraft können
  Aussagen über konkrete versorgte Personen enthalten (Gesundheitsdaten). **Gegenmaßnahmen:**
  keine Klarnamen speichern (pseudonyme Fall-IDs); Hinweis in der UI, keine identifizierenden
  Daten einzutippen; Auftragsverarbeitungs-Verhältnis zum KI-Anbieter (Anthropic) prüfen/AVV;
  Löschrecht via `DELETE`-Endpunkt; Aufbewahrung der Sessions zeitlich begrenzen; ggf.
  EU-Datenresidenz/Zero-Retention beim Anbieter klären.
- **Autonomie der KI im regulierten Feld:** v1 ist bewusst *Sparring*, kein Auto-Urteil über
  Prüfungsreife. Eskalation zu „Vorhersage"/„Freigabe" ist out-of-scope und erst nach
  belastbarer Validierung + rechtlicher Klärung denkbar.
- **Kosten/Latenz Multi-Turn:** ohne Caching wirtschaftlich untragbar (→ §6.4).
- **Reihenfolge-Risiko (R5):** Ohne P1-Grounding nur generischer Text; ohne AP0/R2 fachlich
  unzuverlässig. P8 daher korrekt als spätes Inkrement (Roadmap Q4) eingeordnet.

---

## 13. Out-of-scope (v1)

- **Voice** (Diktat/Vorlesen) — separate spätere Stufe (§7).
- **Echte Prüfungs-Vorhersage / „bestanden"-Urteil** — bewusst nicht (Haftung, §12).
- **Rückschreiben in Readiness/`org_facts`** — kein Falsch-grün-Pfad.
- **Tiefe P3-Fall-Integration** über den optionalen Kontext-Hook hinaus — folgt, wenn die
  Personen-/Fall-Ebene aus P3 steht.
- **Mehrsprachigkeit / Leichte Sprache** im Gespräch — separater Quick-Win-Track.
- **Multi-User-Live-Gespräch / Prüfer-Rollenspiel mit Menschen** — nur KI-Sparring in v1.
