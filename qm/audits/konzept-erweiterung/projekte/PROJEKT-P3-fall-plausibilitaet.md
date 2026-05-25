# PROJEKT P3 — Fall-/Plausibilitäts-Modul (R2)

> Umsetzungsreife Spezifikation. Owner-Teammate: **p3-plausibilitaet** (Team `qpr-r1r2`).
> Stand 2026-05-25. Verbindlicher fachlicher Rahmen: `docs/qpr-fachgrundlagen.md` (Prüfablauf,
> 9er-Stichprobe, A/B/C/D), Detailpläne `docs/redesign-plan/qb1.md`–`qb4.md`, Experten-Review
> `docs/redesign-plan/20-experten-review.md`, Strategie `qm/audits/konzept-erweiterung/_konzept.md`
> + `forschungsrichtungen.md` (R2).
>
> ⚠️ **HAFTUNGSNAHES MODUL.** Dieses Modul erzeugt personenbezogene Plausibilitäts-Signale, die
> eine Einrichtung als Prüfungs-Selbsteinschätzung nutzt. Jede Stelle, die ein **fachliches**
> Urteil trifft („plausibel / nicht plausibel", „grün"), ist mit **[FACHABNAHME]** markiert und
> darf erst nach dokumentierter menschlicher Fach-Endabnahme scharf geschaltet werden.
> Leitprinzip durchgängig: **lieber falsch-gelb als falsch-grün** (siehe §6, §12).

---

## 1. Mappt auf

| Quelle | Bezug |
|---|---|
| **Forschungsrichtung R2** | „Fall-/Plausibilitäts-Intelligenz — die QPR-2026-Antwort" (`forschungsrichtungen.md` §1 R2; `_konzept.md` Rang 2). Dieses Projekt **ist** R2. |
| **QPR-2026 Prüfablauf** | `qpr-fachgrundlagen.md` §3: 9er-Stichprobe versorgter Personen, drei gleichgewichtige Methoden (Dokumentenprüfung · Fachgespräch · Inaugenscheinnahme), Differenzierung nach Mobilität/Kognition/HKP-Aufwand. |
| **Bewertungssystem** | `qpr-fachgrundlagen.md` §4: A/B/C/D — speziell die D-Logik „bereits eingetretene negative Folgen" (vgl. `ReadinessAnswer.negative_folgen`). |
| **Wirksamkeits-Kette** | `qb2.md` §0/§Zusammenfassung: „QB2 ist die Leistungskette — Bedarf → Planung → Durchführung → Wirksamkeit → Nachsteuerung". P3 macht diese Kette **pro versorgter Person** explizit prüfbar. |
| **Signal-Stränge** | `20-experten-review.md` Punkt 6 (GO): drei getrennte Bewertungsmodi — QB1–3 Ergebnisqualität (A/B/C/D), QB4 Schutz (beschreibend), QB5 QM/Hygiene (erfüllt/nicht erfüllt). `qb4.md` §0: Feld `signal_strang ∈ {ergebnisqualitaet, schutz, info}`. |
| **Datenschutz-Leitplanke** | `app/models/event.py`: `sample_person_ref` = **Pseudonym** („Person 3"), niemals Klardaten. P3 erbt diese Leitplanke 1:1. |

---

## 2. Ziel & Nutzen

**Ziel.** Ein Modul, das je **versorgter Person** (pseudonym) die fachliche Wirksamkeits-Kette
**Bedarf → Planung → Maßnahme → Ergebnis (Wirksamkeit) → Nachsteuerung** rekonstruiert und auf
zwei Dinge prüft:

1. **Plausibilität** — Hängt die Kette zusammen? Beispiele für *unplausible* Konstellationen, die
   ein MD im Fachgespräch sofort aufgreift:
   - Bedarf erfasst (z. B. Sturzrisiko bejaht), aber **keine Maßnahme im Plan**.
   - Maßnahme dokumentiert (z. B. Mobilisation), aber **keine Wirkungsprüfung** (Gehstrecke/Transfer).
   - Ereignis eingetreten (Sturz, `event.event_type='sturz'`), aber **keine Reaktion/Nachsteuerung**.
   - „Alles grün" in der Doku, aber Inaugenscheinnahme-/Realitäts-Indikator widerspricht.
2. **Gesprächs-Vertretbarkeit** — Kann eine Fachkraft die Kette im Fachgespräch *erklären*? Das
   Modul markiert je Fall die schwächsten Glieder als wahrscheinliche Prüferfragen.

**Nutzen.**
- **Stärkstes fachliches Alleinstellungsmerkmal** (R2): Genau dort, wo reine Doku-Systeme
  (Incumbents) und eine reine Mappe nicht hinreichen — die *personenbezogene Wirksamkeits-Geschichte*.
- **Stichproben-Vorbereitung**: Der Dienst kann seine eigenen ~9 wahrscheinlichen Stichproben-Fälle
  vorab durchspielen, schwache Glieder schließen, statt am Prüftag überrascht zu werden.
- **Speist zwei Nachbarn**: P8 (Fachgespräch-Simulator) zieht die schwachen Glieder als Fragen;
  die Mappe (anderes Projekt) zieht „lebende Nachweise pro Person" statt nur Dokumentenlisten.
- **Bekämpft die reale Angst** „D-Befund = K.O." durch frühzeitiges Sichtbarmachen von D-Mustern
  (eingetretene Folge ohne dokumentierte Reaktion).

**Bewusste Nicht-Ziele** siehe §13. Wichtigster: P3 ist **keine Pflegedokumentation** und ersetzt
keine MD-Bewertung — es ist eine *Selbst-Plausibilisierung auf pseudonymer Ebene*.

---

## 3. Abhängigkeiten

```
P1 (facts)  ──►  P3 (Fall-/Plausibilität)  ──►  P8 (Fachgespräch-Simulator)
P2 (engine) ──►        │
                       └──►  Mappe-Projekt (lebende personenbezogene Nachweise)
```

| Hängt an | Was P3 daraus nutzt | Stand der Abstimmung |
|---|---|---|
| **P1 — facts** | Konfliktregel `explizit > abgeleitet`, `Facts`-Dataclass-Muster, `set_fact`-Pattern. P3 braucht eine **fall-/personen-scoped** Faktenebene (heute ist `facts_service.build_facts(db, org_id)` rein org-scoped). | Abstimmung per SendMessage offen. **Default-Annahme bis zur Antwort:** P3 legt eine eigene additive `case_facts`-Tabelle an, die das P1-Pattern spiegelt, ohne `org_facts` zu berühren (§4). |
| **P2 — engine** | `readiness_engine.derive()`, `ItemReadiness`, `aggregate_signals`, Signal-Skala `stark/teil/offen/nz`. P3 ruft `derive()` **pro Fall** (statt org-weit) über die 5 Kettenglieder auf. Strang-Trennung (`signal_strang`). | Abstimmung per SendMessage offen. **Default-Annahme:** `derive()` bleibt rein funktional → P3 ruft es je Fall auf. Falls `signal_strang` **nicht** in die Engine wandert, hält P3 die Strang-Zuordnung selbst (§6). |
| **Bestehender Code (vorhanden)** | `event.py` (`sample_person_ref`, `EventAction.result_text` = Nachsteuerung-Beleg!), `readiness.py` (`negative_folgen` für C/D-Logik), `readiness_service.compute_scores` (Score = Bearbeitungsstand, **keine** Qualitätsnote — dieses Prinzip erbt P3). | Read-only analysiert, siehe §8. |

**Reihenfolge-Konsequenz:** P3 darf erst **scharf** geschaltet werden, wenn (a) P1/P2 ihre Kernteile
geliefert haben **und** (b) die 9 KLÄREN-Punkte des Experten-Reviews fachlich abgenommen sind
(R2-Vorbedingung, `forschungsrichtungen.md` §1 R2). Die Datenmodell-/API-Arbeit (§4–§5) kann
**parallel** und additiv beginnen, weil sie keine bestehende Logik verändert.

---

## 4. Datenmodell & Migrationen (additiv)

> **Grundsatz:** strikt additiv, neue Tabellen, keine Änderung an `events`, `readiness_*`,
> `organizations`. Alles tenant-scoped (`org_id` FK `ON DELETE RESTRICT`, wie im Bestand).
> **Datenschutz:** keine Klardaten — nur Pseudonyme; CHECK/Doc-Hinweis wie bei `events`.

### 4.1 `care_cases` — die versorgte Person (Fall-Ebene, pseudonym)

Eine Zeile = eine in eine (gedachte/reale) Stichprobe einbeziehbare versorgte Person.

| Spalte | Typ | Bemerkung |
|---|---|---|
| `id` | int PK | |
| `public_token` | str(32) unique | nicht erratbares URL-Kennzeichen (Muster wie `ReadinessAssessment.public_token`). |
| `org_id` | int FK→organizations RESTRICT, idx | tenant-scope. |
| `pruefteil` | str(4) | `'1a'`/`'1b'` — steuert, welche QB-Kette gilt (1b hat kein QB3). Default aus `org.pruefteil`. |
| `person_ref` | str(40) | **Pseudonym** „Person 3". CHECK + Doc-Hinweis: niemals Klardaten. |
| `mobilitaet` | str(20) nullable | `mobil`/`eingeschr`/`immobil` — Stichproben-Differenzierungsmerkmal (`qpr-fachgrundlagen.md` §3). |
| `kognition` | str(20) nullable | `unauffaellig`/`leicht_mittel`/`schwer`. |
| `hkp_aufwand` | str(20) nullable | `keiner`/`gering`/`hoch` (nur 1a relevant). |
| `in_musterstichprobe` | bool default False | markiert die ~9 vom Dienst vorausgewählten Fälle. |
| `status` | str(20) default `'aktiv'` | `aktiv`/`archiviert`. |
| `created_by_user_id`,`created_at`,`updated_at` | | wie Bestand. |

Index: `ix_care_cases_org_status (org_id, status)`.

### 4.2 `case_chain_links` — die Wirksamkeits-Kette je Fall × QB-Aspekt × Glied

Das Herzstück. Materialisiert pro Fall die Glieder der Kette für jeden relevanten QB-Aspekt.

| Spalte | Typ | Bemerkung |
|---|---|---|
| `id` | int PK | |
| `org_id` | int FK RESTRICT idx | tenant-scope (denormalisiert für Filter, wie `readiness_answers.org_id`). |
| `case_id` | int FK→care_cases CASCADE idx | |
| `qb_key` | str(8) | `'QB1'…'QB5'`, CHECK wie `events.qb_key`. |
| `aspect_code` | str(20) | = `checklist_aspects.aspect_code`, z. B. `'QB2.1'` (Mobilität). |
| `item_code` | str(20) nullable | = `checklist_items.item_code`, wo das Glied an ein konkretes Item hängt. **Load-bearing für P8** (Halluzinations-Guard, §6.4b). |
| `glied` | str(20) | **internes Kettenglied** (`glied_intern` im Read-Model), CHECK: `bedarf`/`planung`/`durchfuehrung`/`wirksamkeit`/`nachsteuerung`. |
| `signal` | str(10) | `stark`/`teil`/`offen`/`nz` (P2-Skala). |
| `signal_strang` | str(20) | `ergebnisqualitaet`/`schutz`/`info` (§6). CHECK. |
| `belegt_durch_event_id` | int FK→events SET NULL nullable | optionale Verknüpfung zu einem Ereignis (z. B. Sturz belegt Bedarf; `EventAction` belegt Nachsteuerung). |
| `note` | text nullable | Pseudonym-sichere Notiz. |
| `created_at`,`updated_at` | | |

Indizes: `ix_chain_case_qb (case_id, qb_key)`, `ix_chain_org (org_id)`.
UNIQUE `(case_id, aspect_code, glied)` — ein Glied je Fall/Aspekt.

### 4.3 `case_plausibility_findings` — abgeleitete Plausibilitäts-Befunde

**Nicht** vom Nutzer geschrieben, sondern vom Service abgeleitet (Cache der Check-Ausgabe, damit
P8/Mappe/UI ohne Neuberechnung lesen). Wird bei jeder Kettenänderung neu materialisiert.

| Spalte | Typ | Bemerkung |
|---|---|---|
| `id` | int PK | |
| `org_id`,`case_id` | FK idx | |
| `regel_code` | str(40) | stabiler Slug aus `PLAUSIBILITAETS_BEFUND` (§6.1), z. B. `bedarf_ohne_plan`, `massnahme_ohne_wirkung`, `ereignis_ohne_reaktion`. |
| `qb_key`,`aspect_code` | | Verortung. |
| `item_code` | str(20) nullable | konkretes Item, wo zutreffend (für P8s `quelle_item_code`-Validierung). |
| `schwere` | str(10) | `hinweis`/`risiko`/`schwer` (mappt grob auf B/C/D-Denken; `schwer` = D-Verdacht). CHECK. |
| `signal_strang` | str(20) | erbt vom betroffenen Glied. |
| `begruendung` | text | menschenlesbare Erklärung (Quelle der Prüferfrage für P8). |
| `vertretbar` | bool nullable | von Fachkraft quittierbar („im Gespräch erklärbar, weil …") — **deckt nie zu**, nur Vermerk. |
| `created_at` | | |

Index `ix_finding_case (case_id)`.

### 4.4 `case_facts` (nur falls P1 keine subject-scoped facts liefert — §3)

Spiegelt das P1-`org_facts`-Pattern, scope = Fall: `(org_id, case_id, fact_key, value_json,
source, confidence, valid_at)`, UNIQUE `(case_id, fact_key)`, gleiche Konfliktregel
`explizit > abgeleitet`. **Wenn P1 stattdessen `build_facts(..., subject_ref=)` liefert, entfällt 4.4.**

### Migrationen

Eine Migration (`00NN_p3_fall_plausibilitaet`) legt 4.1–4.3 (+ ggf. 4.4) an. **Rein additiv**,
kein `ALTER` an Bestandstabellen, kein Datenrückbau. Downgrade dropt nur die neuen Tabellen.

---

## 5. API/Endpunkte

> Alle tenant-scoped, Auth wie Bestand, Cross-Tenant-404-Garantie (Fall fremder Org → 404, nicht 403).
> Pseudonym-Validierung server-seitig: Felder, die Klardaten enthalten könnten, werden gegen ein
> einfaches Muster geprüft + Hinweis (kein hartes Verbot, aber Warnung im Audit-Log).

| Methode | Pfad | Zweck |
|---|---|---|
| `POST` | `/api/cases` | Fall (pseudonym) anlegen. |
| `GET` | `/api/cases` | Fälle der Org (Filter: status, in_musterstichprobe, mobilitaet/kognition/hkp_aufwand für Stichproben-Mix). |
| `GET` | `/api/cases/{token}` | Fall-Detail inkl. Kette + Befunde (Read-Model §6.4). |
| `PUT` | `/api/cases/{token}` | Fall-Stammdaten (Differenzierungsmerkmale, Stichproben-Flag). |
| `PUT` | `/api/cases/{token}/chain/{aspect_code}/{glied}` | Ein Kettenglied setzen (signal + note + optional event-Verknüpfung). Triggert Neuberechnung der Befunde. |
| `GET` | `/api/cases/{token}/plausibility` | Volles Fall-Detail: Befunde + Strang-getrennte Bereitschaft (Read-Model §6.4a, für UI/Mappe). |
| `GET` | `/api/cases/plausibilitaet?qb_key=` | **P8-Schnittstelle**: flache `FallBefund`-Liste über alle Fälle, optional QB-gefiltert (Read-Model §6.4b → `get_fall_plausibilitaet`). |
| `POST` | `/api/cases/{token}/findings/{id}/vertretbar` | Befund als „im Gespräch erklärbar" quitten (deckt nicht zu). |
| `GET` | `/api/cases/stichprobe/vorschlag` | Schlägt einen ~9er-Mix nach Differenzierungsmerkmalen vor (§7). |

**Bewusst kein** Endpunkt, der „Note pro Fall" oder eine Aggregat-Ampel über alle Fälle als
„Gesamtnote" liefert — analog zu `compute_scores` (kein amtlicher Gesamtscore). Aggregation nur als
**Bearbeitungsstand/Verteilung**, klar gelabelt.

---

## 6. Services/Kernlogik

Neues Modul `app/services/case_plausibility_service.py`. **Reine, unit-testbare Funktionen** für die
Checks (kein DB/IO), separat von den DB-lesenden Assemblern — exakt das Muster von
`readiness_service.compute_scores` / `readiness_engine.derive`.

### 6.1 Kettenglied-Modell + kanonische Enums (stabile Codes)

Die fünf **internen** Glieder kommen wörtlich aus `qb2.md` §0/§Zusammenfassung:

```
bedarf → planung → durchfuehrung → wirksamkeit → nachsteuerung
```

Je Fall × relevantem QB-Aspekt wird die Kette als Liste von Gliedern materialisiert. Welche Aspekte
relevant sind, steuert die **Leistungs-Relevanz** (aus P1/`offers_*` + Leistungsprofil) und der
`pruefteil` (1b ohne QB3). Nicht erbrachte Leistung → Glieder `nz`, **kein** Defizit (vgl.
`qb3.md` §0 Leistungs-Gating).

**Kanonische Enums (load-bearing, früh fixiert — P8 baut sein Mapping darauf, daher hier verbindlich):**

```
GLIED_INTERN   = {bedarf, planung, durchfuehrung, wirksamkeit, nachsteuerung}   # DB + interne Logik
SIGNAL         = {stark, teil, offen, nz}                                       # = P2-Skala / intake _SIGNALS
SIGNAL_STRANG  = {ergebnisqualitaet, schutz, info}
SCHWERE        = {hinweis, risiko, schwer}
PLAUSIBILITAETS_BEFUND = {bedarf_ohne_plan, plan_ohne_durchfuehrung,
                          massnahme_ohne_wirkung, ereignis_ohne_reaktion,
                          negative_folge_eingetreten, kette_nur_doku}           # = regel_code, stabile Slugs
```

**Glied-Mapping intern (5) ↔ extern für P8 (4).** P8 erwartet `kettenglied ∈ {bedarf, planung,
massnahme, ergebnis}`. P3 hält intern fünf Glieder (fachlich genauer: `durchfuehrung` und
`wirksamkeit` sind getrennt prüfbar), exponiert sie aber im Read-Model (§6.4) über eine **stabile,
verlustarme** Projektion:

| intern (DB, 5) | extern für P8 (4) | Begründung |
|---|---|---|
| `bedarf` | `bedarf` | 1:1 |
| `planung` | `planung` | 1:1 |
| `durchfuehrung` | `massnahme` | „Maßnahme erbracht" = Durchführung |
| `wirksamkeit` | `ergebnis` | „Ergebnis/Wirkung der Maßnahme" |
| `nachsteuerung` | `ergebnis` | Nachsteuerung ist die Reaktion *auf* das Ergebnis → demselben externen Glied zugeordnet, mit eigenem `glied_intern`-Feld zur Disambiguierung |

Das Read-Model liefert **beide** Felder (`glied_intern` + `kettenglied`), damit P8 mit seinem
4er-Enum arbeiten kann, ohne dass P3 die fachlich saubere 5er-Trennung aufgibt. Diese Mapping-Tabelle
ist **[FACHABNAHME]**-pflichtig (Zusammenfassung zweier Glieder darf keine D-Schwere verschlucken —
`ereignis_ohne_reaktion`/`negative_folge_eingetreten` bleiben als eigener Befund sichtbar).

### 6.2 Plausibilitäts-Checks (reine Funktionen)

Jeder Check ist eine benannte Regel `(regel_code, schwere, predicate)`. Beispiele
(**[FACHABNAHME]** für jede Schwere-Zuordnung):

| `regel_code` | Auslöser | Schwere | Strang |
|---|---|---|---|
| `bedarf_ohne_plan` | `bedarf=stark/teil` ∧ `planung=offen` | `risiko` | ergebnisqualitaet |
| `plan_ohne_durchfuehrung` | `planung≠offen` ∧ `durchfuehrung=offen` | `risiko` | ergebnisqualitaet |
| `massnahme_ohne_wirkung` | `durchfuehrung≠offen` ∧ `wirksamkeit=offen` | `risiko` | ergebnisqualitaet |
| `ereignis_ohne_reaktion` | verknüpftes `event` ∧ `nachsteuerung=offen` (oder kein `EventAction.result_text`) | `schwer` (D-Verdacht) | ergebnisqualitaet |
| `negative_folge_eingetreten` | Glied/Befund mit `negative_folgen=True` (vgl. `readiness.negative_folgen`) | `schwer` | ergebnisqualitaet |
| `kette_nur_doku` | alle Glieder `stark`, aber Wirksamkeit nur „dokumentiert", kein realer Wirkungs-/Inaugenschein-Indikator | `hinweis` | info |

### 6.3 Signal-Stränge — getrennt, damit kein „Falsch-grün"

Das ist die **zentrale Sicherheitsmechanik** (Experten-Review Punkt 6 GO). Drei Stränge laufen
**getrennt** und werden **nie zu einer Note gemischt**:

- **Ergebnisqualität (QB1–QB3, 1a; QB1/QB2 personenbezogen, 1b):** A/B/C/D-Denken. Hier zählt eine
  unplausible Kette. Aggregation pro Fall = strengstes Signal über die Glieder (`aggregate_signals`
  aus P2). **D/schwer wird nie übertönt** und nie auf grün hochgewertet.
- **Schutz (QB4):** beschreibend, **nie benotet** (`qb4.md` §0). Schutz-Items setzen `signal_strang=schutz`
  und speisen eine **separate** Schutz-Anzeige, **nicht** die Ergebnisqualität-Ampel. Ein offener
  Schutz-Punkt darf die Fall-Ergebnis-Ampel **nicht** rot/grün färben.
- **QM/Hygiene (QB5):** einrichtungsbezogen, „erfüllt/nicht erfüllt" — gehört **nicht** auf die
  Fall-Ebene; P3 zeigt QB5 je Fall **nicht** an (vermeidet Kategorienfehler).

**Wie „Falsch-grün" konkret vermieden wird** (Pflicht-Invarianten, in Tests fixiert):
1. **Unbeantwortet ≠ grün.** Ein leeres Glied ist `offen` (Lücke), nie `stark`. (Erbt
   `readiness_engine`-Prinzip.) „Vollständig grün" verlangt **jedes** bewertbare Glied explizit `stark`.
2. **Doku ohne Wirkung ≠ grün.** Das Glied `wirksamkeit` muss eigenständig belegt sein; eine
   dokumentierte Maßnahme allein hebt die Kette **nicht** auf grün (`qb2.md` QB2.1.2 Folgefrage).
3. **Severe deckelt.** Ein `schwer`/D-Befund setzt die Fall-Ergebnis-Ampel hart auf rot, unabhängig
   von anderen grünen Gliedern.
4. **Strang-Isolation.** Schutz-/Info-Befunde können die Ergebnis-Ampel nie verbessern *oder*
   verschlechtern — sie stehen daneben.
5. **`vertretbar`-Quittung deckt nie zu.** Sie ändert die Ampel nicht, sie vermerkt nur „erklärbar".

### 6.4 Read-Model (für P8 + Mappe + UI)

**(a) Volles Fall-Detail (UI/Mappe).** `build_case_plausibility(db, org_id, case_token) -> dict`,
rein lesend, ruft die reinen Checks auf:
```
{
  case: {person_ref, mobilitaet, kognition, hkp_aufwand, pruefteil},
  chains: [ {qb_key, aspect_code, glieder: [{glied_intern, signal, signal_strang, belegt_durch_event_id}]} ],
  findings: [ {regel_code, qb_key, aspect_code, item_code, schwere, strang, begruendung, vertretbar} ],
  straenge: { ergebnisqualitaet: {ampel, schwaechste_glieder:[...]}, schutz: {...}, info: {...} },
}
```

**(b) P8-Schnittstelle (Fachgespräch-Simulator) — abgestimmt mit P8 2026-05-25.**
`get_fall_plausibilitaet(db, org_id, qb_key=None) -> list[FallBefund]`, rein lesend, **org-scoped
mit Cross-Tenant-404**, optionaler `qb_key`-Filter (P8 wählt eine Session je QB und zieht gezielt die
schwachen Aspekte dieses QB). Muster wie `facts_service.build_facts`. Jeder `FallBefund`:

| Feld | Typ | Bemerkung |
|---|---|---|
| `fall_id` | str | **Pseudonym** „Person 3" (= `care_cases.person_ref`). Nie PII. |
| `qb_key` | str | `'QB1'…'QB5'`. |
| `aspekt_code` | str | = `checklist_aspects.aspect_code`. |
| `item_code` | str \| None | = `checklist_items.item_code`. **Load-bearing für P8** (Halluzinations-Guard: P8 validiert `quelle_item_code` serverseitig gegen den Katalog). Wo der Befund nur auf Aspekt-Ebene hängt → `None`; sonst immer mitgeben. |
| `kettenglied` | enum | **extern {bedarf, planung, massnahme, ergebnis}** (P8-Enum, Projektion aus §6.1). |
| `glied_intern` | enum | `{bedarf, planung, durchfuehrung, wirksamkeit, nachsteuerung}` zur Disambiguierung (Maßnahme↔Ergebnis-Splitting). |
| `signal` | enum | `{stark, teil, offen, nz}` (= intake `_SIGNALS`). |
| `plausibilitaets_befund` | enum/slug | **stabiler Code** aus `PLAUSIBILITAETS_BEFUND` (§6.1), kein Freitext — P8 mappt je Befund-Typ einen Frage-/Bewertungs-Hint. |
| `begruendung` | str | kurzer Klartext aus Prüfer-Perspektive, **ohne PII** — fließt in P8s RAG-Kontext. |
| `bewertungstyp` | str \| None | optional `ABCD`/`binaer`/`freitext` des Aspekts, falls P3 ihn bereits kennt; sonst holt P8 ihn selbst aus `checklist_aspects`. |

P8s v1 konsumiert diese Funktion als **optionalen Kontext-Hook** und funktioniert auch ohne P3
(katalog-/org-basiert); sobald `get_fall_plausibilitaet` steht, schaltet P8 sie als bevorzugte Quelle
scharf. **Wichtigste Lieferzusage an P8:** die Enums in §6.1 (`kettenglied`, `signal`,
`plausibilitaets_befund`) sind früh und stabil fixiert, damit P8 sein Mapping vor dem fertigen
Endpoint bauen kann.

---

## 7. Frontend/UI

> Stil & Komponenten wie Bestand. Durchgängig die Disclaimer-Sprache aus `compute_scores`:
> **„Selbsteinschätzung, keine MD-Bewertung / keine Qualitätsnote"**.

1. **Fall-Liste** — Tabelle der versorgten Personen (Pseudonym + Differenzierungsmerkmale +
   Strang-Ampeln). Filter nach Mobilität/Kognition/HKP-Aufwand (= die MD-Stichproben-Achsen).
2. **Fall-Ansicht (Kern)** — die Wirksamkeits-Kette als **horizontaler Glieder-Strang**
   Bedarf→Planung→Durchführung→Wirksamkeit→Nachsteuerung je QB-Aspekt, je Glied eine Signal-Ampel.
   Unplausible Übergänge (z. B. grün→leer) werden **visuell als Bruch** markiert. Schutz-Strang
   (QB4) **separat darunter**, ausdrücklich „beschreibend, nicht benotet".
3. **Stichproben-Vorbereitung** — „Stelle deine ~9er-Stichprobe zusammen": Vorschlag eines Mixes
   über die Differenzierungsmerkmale, Markierung `in_musterstichprobe`, Sammel-Sicht der schwächsten
   Glieder über alle 9 Fälle (= die wahrscheinlichsten Prüferfragen am Prüftag).
4. **Pseudonym-Wächter** — UI-Hinweis + Server-Validierung an jedem Freitextfeld: „Keine Namen,
   Geburtsdaten, Klardaten eingeben."

Alle Ergebnis-Darstellungen labeln klar: **Selbsteinschätzung**, keine amtliche Note.

---

## 8. Wiederverwendung

| Vorhanden | Wiederverwendung in P3 | Quelle |
|---|---|---|
| `event.sample_person_ref` Pseudonym-Leitplanke | 1:1 für `care_cases.person_ref` + alle Freitexte. | `app/models/event.py:6-8,58-59` |
| `events` + `event_actions` (`result_text`, `done_at`) | Belegen Bedarf (`event`) und Nachsteuerung (`EventAction.result_text`); Verknüpfung via `case_chain_links.belegt_durch_event_id`. | `app/models/event.py` |
| `readiness.negative_folgen` (C↔D-Logik) | speist `negative_folge_eingetreten`-Check / `schwere=schwer`. | `app/models/readiness.py:126-128` |
| `readiness_engine`: Signal-Skala, `aggregate_signals`, `derive`, `ItemReadiness.is_gap`, severe-Logik | P3 ruft sie **pro Fall** auf — keine eigene Signal-Logik. | `app/services/readiness_engine.py` |
| `compute_scores`-Prinzip „Score = Bearbeitungsstand, nicht Note" | P3 zeigt nie eine erfundene Aggregatnote. | `app/services/readiness_service.py:58-67` |
| `facts_service` Konfliktregel `explizit > abgeleitet`, `Facts`-Dataclass, `set_fact`-Upsert | Vorlage für `case_facts` (falls P1 keine subject-scoped facts liefert). | `app/services/facts_service.py` |
| `public_token`-Muster | für `care_cases.public_token` (URLs, kein laufender PK). | `app/models/readiness.py:46-49` |
| Cross-Tenant-404-Garantie / Repository-Filter-Muster | für alle neuen Endpunkte. | bestehende Repository-Schicht |

**Eigenlogik nur dort, wo es nichts gibt:** die fünf-Glieder-Kette, die Plausibilitäts-Checks
(§6.2), die Strang-Trennung auf Fall-Ebene (§6.3), die Stichproben-Vorschlagslogik (§7).

---

## 9. Akzeptanzkriterien

1. Ein Dienst kann ≥9 versorgte Personen (pseudonym) anlegen, mit Differenzierungsmerkmalen, ohne
   dass Klardaten gespeichert werden (Server-Validierung greift).
2. Pro Fall × relevantem QB-Aspekt sind die 5 Kettenglieder setzbar; nicht erbrachte Leistung wird
   `nz` (kein Defizit), 1b zeigt kein QB3.
3. Die Plausibilitäts-Checks aus §6.2 lösen exakt bei den definierten Konstellationen aus und
   erzeugen lesbare `begruendung`.
4. **Falsch-grün-Invarianten** (§6.3 Punkte 1–5) sind je als Test fixiert und grün.
5. Die drei Stränge sind in API-Antwort und UI **sichtbar getrennt**; ein offener Schutz-Punkt
   ändert die Ergebnis-Ampel nicht.
6. Ein `schwer`/D-Befund setzt die Fall-Ergebnis-Ampel hart auf rot (nicht übertönbar).
7. `GET …/plausibility` liefert `pruefer_fragen` im mit P8 abgestimmten Format.
8. Die Stichproben-Vorbereitung liefert einen Mix-Vorschlag und eine Sammel-Sicht der schwächsten
   Glieder über die 9 Fälle.
9. **[FACHABNAHME]** Alle Schwere-Zuordnungen (§6.2) und die Strang-Mappings (§6.3) sind durch eine
   QPR-Fachperson dokumentiert abgenommen, bevor das Modul produktiv „grüne" Signale ausgibt.

---

## 10. Teststrategie

- **Unit (rein, kein DB):** jede Check-Regel §6.2 mit Positiv-/Negativ-/Grenzfall; alle fünf
  Falsch-grün-Invarianten §6.3; `aggregate_signals`-Nutzung pro Fall; Strang-Isolation.
- **Property-/Invarianten-Test:** „Kein leeres/teilweises Glied erzeugt je `stark`-Fall-Ampel";
  „Schutz-Strang ändert Ergebnis-Ampel nie".
- **Integration:** Endpunkte tenant-scoped + Cross-Tenant-404; Befund-Neuberechnung beim
  Glied-Update; Pseudonym-Validierung.
- **Datenschutz-Test:** Klardaten-Muster im Freitext → Warnung/Audit-Eintrag; keine Klardaten in DB.
- **[FACHABNAHME] / Experten-Abnahme (blockierend vor Scharfschaltung):**
  - QPR-Fachperson prüft an **realistischen Beispiel-Fällen** (1a + 1b), ob die Plausibilitäts-Urteile
    der MD-Realität entsprechen (besonders: keine Falsch-grün-Fälle, D-Erkennung korrekt).
  - Gegenprüfung der Schwere-Mapping-Tabelle §6.2 gegen die A/B/C/D-Definitionen
    (`qpr-fachgrundlagen.md` §4) und gegen die 9 KLÄREN-Punkte des Experten-Reviews.
  - Idealerweise: Begleitung **einer realen Vor-Prüfung** mit einem Pilot-Dienst (vgl.
    `forschungsrichtungen.md` §3 Q2), um zu validieren, ob „Plausibilität" die MD-Realität trifft.
  - Fachabnahme dokumentiert (Datum, Person, Version) — ohne diesen Eintrag bleibt das Modul im
    „Entwurf/keine grünen Signale"-Modus.

---

## 11. Aufwand

| Block | Aufwand | Notiz |
|---|---|---|
| Datenmodell + Migration (§4) | **M** | additiv, 3–4 Tabellen, kein Bestandsumbau. |
| Reine Check-Logik + Read-Model (§6) | **M** | Kern; stützt sich auf P2-Engine, daher überschaubar. |
| API (§5) | **S–M** | Repository-/Endpoint-Muster vorhanden. |
| Frontend (§7) | **M–L** | Fall-Ansicht/Glieder-Strang ist neuartige UI; Stichproben-Vorbereitung. |
| Tests inkl. Invarianten (§10) | **M** | viele kleine reine Tests. |
| **Experten-Fachabnahme** (§10) | **S–M Aufwand, aber langer Vorlauf** | extern getaktet; **blockierend** für Scharfschaltung. |

**Gesamt ≈ L.** Kritischer Pfad ist nicht der Code, sondern die **Fachabnahme** (R2-Vorbedingung).

---

## 12. Risiken (Haftung / Falsch-grün!)

| Risiko | Wirkung | Gegenmaßnahme |
|---|---|---|
| **Falsch-grün** (Modul signalisiert „plausibel/grün", MD bewertet C/D) | Dienst wiegt sich in falscher Sicherheit → realer Prüfungsschaden, Haftungs-/Reputationsrisiko. | Falsch-grün-Invarianten §6.3 als Tests; „lieber falsch-gelb"; **keine** grünen Signale vor Fachabnahme; durchgängig „Selbsteinschätzung, keine MD-Note". |
| **Schwere-Fehlklassifikation** (D als B unterschätzt) | übersehenes K.O.-Kriterium. | severe-Deckelung; D-Verdacht über `negative_folgen` + `ereignis_ohne_reaktion`; Fachabnahme der Schwere-Tabelle. |
| **Strang-Vermischung** (Schutz/QM verfälscht Ergebnis-Ampel) | falsche Note, widerspricht amtlicher Bewertungsstruktur (Review Punkt 6). | harte Strang-Isolation §6.3 Punkt 4 + Test. |
| **Datenschutz** (Klardaten statt Pseudonym) | DSGVO-Verstoß bei personenbezogenen Gesundheitsdaten. | Pseudonym-Leitplanke wie `events`; Server-Validierung; Audit; keine Klardaten-Felder im Schema. |
| **Offene KLÄREN-Punkte** (Experten-Review) | fachliche Urteile auf unbestätigter Basis. | Scharfschaltung erst nach Abschluss der 9 KLÄREN-Punkte (Vorbedingung R2). |
| **Überfrachtung → „noch eine Doku"** | konkurriert mit Incumbent-Pflegedoku, Mehrarbeit. | bewusst **dünn**: pseudonyme Glieder-Signale, **keine** Voll-Pflegedoku (§13); zieht Belege aus vorhandenen `events`. |
| **P1/P2 liefern Schnittstelle anders als angenommen** | Nacharbeit an `case_facts`/Strang. | additive Default-Annahme entkoppelt P3; finale Verdrahtung nach SendMessage-Antworten. |

---

## 13. Out-of-scope

- **Keine Voll-Pflegedokumentation** — P3 ist Plausibilitäts-Sicht, nicht System-of-Record
  (Frontalkampf vs. Incumbents, `_konzept.md` „Bewusst NICHT").
- **Keine Klardaten** — ausschließlich pseudonyme Fälle.
- **Keine amtliche Note / kein Fall-übergreifender Gesamtscore** — nur Bearbeitungsstand + Verteilung.
- **Kein automatisches „grün"-Signal vor dokumentierter Fachabnahme.**
- **Kein QB5 auf Fall-Ebene** (einrichtungsbezogen, gehört nicht zum Fall).
- **Kein Import realer Patientendaten / keine MEDIFOX-/Vivendi-Anbindung** (das ist R4/anderes Projekt).
- **Fachgespräch-Simulator selbst** ist P8 — P3 liefert nur die Fall-/Frage-Daten dafür.
