# Frage→Vorlage-Mapping — QPR Teil 1b (QB1 + QB2 + QB3)

> Erstellt: 2026-05-23 | Basis: 1b-komplett.md + qpr_2026_teil_1b_2026_2.yaml + item_template_map.py
>
> Scope: Ambulante Betreuungsdienste (§36 SGB XI).  
> KEINE ärztlichen QB3-Vorlagen aus 1a.  
> Nur EXISTIERENDE Template-IDs werden ins Mapping eingetragen.

---

## 1. Python-Dict-Block (direkt einfügbar in item_template_map.py)

```python
# ── Teil 1b · QB1 (personenbezogen — Bewertung A-D) ──────────────────────────

# QB1.1 Aufnahmemanagement
"QB1.1.1": ["aufnahmebogen", "pflegeanamnese"],
# QB1.1.1 ist eine Doppelfrage (s. Abschnitt 3); bei Aufteilung:
#   "QB1.1.1a": ["aufnahmebogen"],
#   "QB1.1.1b": ["pflegeanamnese"],

"QB1.1.2": ["pflegeanamnese", "aufnahmebogen"],

# QB1.2 Risiken und Gefahren
"QB1.2.1": ["risikoassessment_bogen"],
"QB1.2.2": ["pflegeplanung", "risikoassessment_bogen"],
# QB1.2.3: primär Laufender Nachweis (Betreuungsverlaufsdokumentation) —
#   kein existierendes Template; notfallplan als sekundäre Stütze
"QB1.2.3": ["notfallplan"],

# QB1.3 Destabilisierung
# QB1.3.1: primär Laufender Nachweis; notfallplan als Begleitdokument
"QB1.3.1": ["notfallplan"],
"QB1.3.2": ["angehoerigen_kommunikationsprotokoll"],

# QB1.4 Alltagsgestaltung und soziale Kontakte
"QB1.4.1": ["pflegeanamnese"],
# QB1.4.2: pflegeplanung als Übergangslösung (1b-spezifische Vorlage fehlt noch)
"QB1.4.2": ["pflegeplanung"],
"QB1.4.3": ["leistungsnachweis"],

# ── Teil 1b · QB2 (personenbezogen — Freitext, kein Score) ───────────────────

# QB2.1 Zusammenarbeit mit An- und Zugehörigen
"QB2.1.1": ["angehoerigen_kommunikationsprotokoll"],
"QB2.1.2": ["angehoerigen_kommunikationsprotokoll", "leistungsvertrag"],
"QB2.1.3": ["angehoerigen_kommunikationsprotokoll"],

# QB2.2 Anzeichen von Gewalt, Vernachlässigung, Unterversorgung
"QB2.2.1": ["gewaltschutzkonzept"],
"QB2.2.2": ["meldeprotokoll_gewalt", "gewaltschutzkonzept"],
"QB2.2.3": ["gewaltschutzkonzept"],

# ── Teil 1b · QB3 (einrichtungsbezogen — binär ja/nein) ──────────────────────

# QB3.1 Internes Qualitätsmanagement
"QB3.1.1": ["qm_handbuch", "verfahrensanweisung_sop"],
"QB3.1.2": ["qm_handbuch"],
# QB3.1.2 Anmerkung: massnahmen_evaluierungsbogen als Übergangslösung
# für den fehlenden massnahmenplan_qm:
# "QB3.1.2": ["qm_handbuch", "massnahmen_evaluierungsbogen"],
"QB3.1.3": ["qm_handbuch", "einarbeitungskonzept", "verfahrensanweisung_sop"],
"QB3.1.4": ["qm_handbuch", "massnahmen_evaluierungsbogen"],

# QB3.2 Hygiene
"QB3.2.1": ["hygieneplan", "desinfektionsplan"],
"QB3.2.2": ["hygieneplan"],
"QB3.2.3": ["desinfektionsplan"],
# QB3.2.4: primär Laufender Nachweis (Begehungsprotokoll) —
#   kein existierendes Template; hygieneplan als sekundäre Stütze
"QB3.2.4": ["hygieneplan"],

# QB3.3 Qualifikation der verantwortlichen Fachkraft
"QB3.3.1": ["qualifikationsmatrix"],
# QB3.3.2 + QB3.3.3: rein Mitarbeiter-Link + Laufender Nachweis (Arbeitsvertrag) —
#   kein Generator-Template passend; stellenbeschreibung als ergänzende Hilfe
"QB3.3.2": ["stellenbeschreibung"],
"QB3.3.3": ["stellenbeschreibung"],
"QB3.3.4": ["stellenbeschreibung", "organigramm"],
"QB3.3.5": ["qm_handbuch", "pflegeplanung"],
```

---

## 2. Lücken — Betreuungsspezifische Vorlagen (noch nicht vorhanden)

Die folgenden Template-IDs wurden im Audit als erforderlich identifiziert, existieren aber
**noch nicht** im Generator-Registry. Sie sind deshalb NICHT im Mapping oben eingetragen.

| Template-ID (neu) | Betroffene item_codes | Beschreibung |
|---|---|---|
| `betreuungsverlaufsdokumentation` | QB1.2.3, QB1.3.1, QB1.4.3 | Strukturierte Verlaufsdokumentation für Betreuungsbesuche nach §36 SGB XI (Stimmung, Aktivitäten, soziale Kontakte, besondere Wahrnehmungen). Ersetzt 1a-Verlaufsdoku im Betreuungskontext. |
| `betreuungsplanung_1b` | QB1.4.2, QB1.4.3, QB3.3.5 | Individuelle Betreuungsplanung (§36 SGB XI): Alltagskompetenzen, Betreuungsziele, geplante Maßnahmen, Tagesstruktur, Evaluation. KEIN PESR-Schema; Übergangslösung: `pflegeplanung`. |
| `qualifizierungsnachweis_betreuungskraft` | QB3.3.1 | Nachweis §53b SGB XI (173 UE): Deckblatt/Zusammenfassung Qualifizierungskurs (Bildungsträger, UE, Praktikum). Ergänzt `qualifikationsmatrix`. |
| `hygiene_begehungsprotokoll_1b` | QB3.2.3, QB3.2.4 | Hygiene-Begehungsprotokoll ambulanter Betreuungsdienst: Checkliste Desinfektionsmittel, Handschuhe, Schutzkleidung, Planbekanntheit, Mängel + Maßnahmen. |

**Übergangslösungen bis zur Umsetzung der neuen Templates:**

| item_code | Lücke | Übergangslösung (im Mapping) |
|---|---|---|
| QB1.2.3 | `betreuungsverlaufsdokumentation` fehlt | `notfallplan` (Risikoinformation als Teilaspekt) |
| QB1.3.1 | `betreuungsverlaufsdokumentation` fehlt | `notfallplan` |
| QB1.4.2 | `betreuungsplanung_1b` fehlt | `pflegeplanung` (PESR-Schema — Übergangslösung) |
| QB1.4.3 | `betreuungsplanung_1b` + `betreuungsverlaufsdokumentation` fehlen | `leistungsnachweis` |
| QB3.1.2 | `massnahmenplan_qm` fehlt | `massnahmen_evaluierungsbogen` (Teilfunktion) |
| QB3.1.4 | `massnahmenplan_qm` fehlt | `massnahmen_evaluierungsbogen` |
| QB3.2.4 | `hygiene_begehungsprotokoll_1b` fehlt | `hygieneplan` |
| QB3.3.1 | `qualifizierungsnachweis_betreuungskraft` fehlt | `qualifikationsmatrix` |

---

## 3. Leitlinien-Sonderpfade

Folgende item_codes erfordern zusätzlich eine Leitlinien-Verlinkung (keine Template-Erzeugung,
sondern Öffnen einer externen Ressource im Leitlinien-Panel):

| item_code | Leitlinie / Quelle | Zugang |
|---|---|---|
| QB3.2.2 | KRINKO „Händehygiene in Einrichtungen des Gesundheitswesens" (RKI 2016) | kostenfrei, RKI-Website |
| QB3.2.2 | KRINKO „Infektionsprävention bei Pflege und Behandlung" (RKI 2015) | kostenfrei, RKI-Website |
| QB3.2.1 | KRINKO — allgemeine Empfehlungen Basishygiene | kostenfrei, RKI-Website |
| QB3.1.1 | §113 SGB XI (Maßstäbe und Grundsätze) | kostenfrei, bundesrecht.juris.de |
| QB3.1.2 | §113 SGB XI | kostenfrei, bundesrecht.juris.de |
| QB3.1.3 | §113 SGB XI | kostenfrei, bundesrecht.juris.de |
| QB3.1.4 | §113 SGB XI | kostenfrei, bundesrecht.juris.de |
| QB3.3.1 | §71 Abs. 3 SGB XI (Leitungsqualifikation) | kostenfrei, bundesrecht.juris.de |
| QB3.3.1 | §53b SGB XI + §53b-RL 2022 (Betreuungskräfte 173 UE) | kostenfrei, GKV-Spitzenverband |
| QB2.2.3 | BMG-Handreichung Gewaltschutz ambulant / §47 Abs. 3 SGB XI | kostenfrei |

**DNQP-Expertenstandards (kostenpflichtig — nur Kurzfassung + Bestelllink in UI):**

| item_code | Standard | Urheberrecht |
|---|---|---|
| QB1.2.1 / QB1.2.2 | Expertenstandard Sturzprophylaxe (DNQP 2023) | kostenpflichtig |
| QB1.4.1 / QB1.4.3 | Expertenstandard Beziehungsgestaltung Demenz (DNQP 2019) | kostenpflichtig |
| QB1.4.2 | Expertenstandard Erhaltung und Förderung der Mobilität (DNQP 2020) | kostenpflichtig |

---

## 4. Mitarbeiter-Sonderpfade

Folgende item_codes lösen zusätzlich zum Template-Angebot einen Mitarbeiter-Qualifikations-Check
aus (automatische Prüfung gegen StaffMember-Stammdaten):

| item_code | Funktion (functions-Feld) | Anforderung | Norm |
|---|---|---|---|
| QB3.3.1 | `leitung` | primary_qualification + weiterbildung_ue ≥ 460 | §71 Abs. 3 SGB XI |
| QB3.3.1 | `stellv_leitung` | primary_qualification + weiterbildung_ue ≥ 460 | §71 Abs. 3 SGB XI |
| QB3.3.1 | `betreuungskraft` | weiterbildung_ue ≥ 173 | §53b SGB XI + §53b-RL 2022 |
| QB3.3.2 | `leitung` | Vorhandensein (SV-Nachweis via Personalakte) | §71 SGB XI |
| QB3.3.3 | `stellv_leitung` | Vorhandensein (SV-Nachweis via Personalakte) | §71 SGB XI |
| QB3.3.4 | `leitung` | weiterbildung_ue als Proxy für Stundenumfang Leitung | §113 SGB XI |

---

## 5. Vollständige Einordnung aller item_codes

| item_code | Gemappt (≥1 existierende Vorlage) | Lücke (neue Vorlage fehlt) | Leitlinie | Mitarbeiter-Check |
|---|---|---|---|---|
| QB1.1.1 | aufnahmebogen, pflegeanamnese | — | — | — |
| QB1.1.2 | pflegeanamnese, aufnahmebogen | — | — | — |
| QB1.2.1 | risikoassessment_bogen | — | Sturzprophylaxe-Standard (DNQP) | — |
| QB1.2.2 | pflegeplanung, risikoassessment_bogen | — | Sturzprophylaxe-Standard (DNQP) | — |
| QB1.2.3 | notfallplan (Übergangslösung) | betreuungsverlaufsdokumentation | — | — |
| QB1.3.1 | notfallplan (Übergangslösung) | betreuungsverlaufsdokumentation | — | — |
| QB1.3.2 | angehoerigen_kommunikationsprotokoll | — | — | — |
| QB1.4.1 | pflegeanamnese | — | Beziehungsgestaltung Demenz (DNQP) | — |
| QB1.4.2 | pflegeplanung (Übergangslösung) | betreuungsplanung_1b | Mobilität (DNQP) | — |
| QB1.4.3 | leistungsnachweis | betreuungsplanung_1b, betreuungsverlaufsdokumentation | Beziehungsgestaltung Demenz (DNQP) | — |
| QB2.1.1 | angehoerigen_kommunikationsprotokoll | — | — | — |
| QB2.1.2 | angehoerigen_kommunikationsprotokoll, leistungsvertrag | — | — | — |
| QB2.1.3 | angehoerigen_kommunikationsprotokoll | — | — | — |
| QB2.2.1 | gewaltschutzkonzept | — | — | — |
| QB2.2.2 | meldeprotokoll_gewalt, gewaltschutzkonzept | — | — | — |
| QB2.2.3 | gewaltschutzkonzept | — | BMG Gewaltschutz / §47 SGB XI | — |
| QB3.1.1 | qm_handbuch, verfahrensanweisung_sop | — | §113 SGB XI | — |
| QB3.1.2 | qm_handbuch, massnahmen_evaluierungsbogen | massnahmenplan_qm | §113 SGB XI | — |
| QB3.1.3 | qm_handbuch, einarbeitungskonzept, verfahrensanweisung_sop | — | §113 SGB XI | — |
| QB3.1.4 | qm_handbuch, massnahmen_evaluierungsbogen | massnahmenplan_qm | §113 SGB XI | — |
| QB3.2.1 | hygieneplan, desinfektionsplan | — | KRINKO/RKI | — |
| QB3.2.2 | hygieneplan | — | KRINKO/RKI (kostenfrei) | — |
| QB3.2.3 | desinfektionsplan | hygiene_begehungsprotokoll_1b | — | — |
| QB3.2.4 | hygieneplan (Übergangslösung) | hygiene_begehungsprotokoll_1b | KRINKO/RKI | — |
| QB3.3.1 | qualifikationsmatrix | qualifizierungsnachweis_betreuungskraft | §71 + §53b SGB XI | leitung, stellv_leitung, betreuungskraft |
| QB3.3.2 | stellenbeschreibung | — | — | leitung |
| QB3.3.3 | stellenbeschreibung | — | — | stellv_leitung |
| QB3.3.4 | stellenbeschreibung, organigramm | — | §113 SGB XI | leitung |
| QB3.3.5 | qm_handbuch, pflegeplanung (Übergangslösung) | betreuungsplanung_1b | — | — |

---

## Zusammenfassung

**Fragen gesamt:** 29 item_codes (QB1: 9, QB2: 6, QB3: 14)

**Gemappt mit ≥1 existierender Vorlage:** 29 / 29 (100 %)

**Lücken — neue Vorlagen nicht vorhanden (4):**
1. `betreuungsverlaufsdokumentation` — betrifft QB1.2.3, QB1.3.1, QB1.4.3
2. `betreuungsplanung_1b` — betrifft QB1.4.2, QB1.4.3, QB3.3.5
3. `qualifizierungsnachweis_betreuungskraft` — betrifft QB3.3.1
4. `hygiene_begehungsprotokoll_1b` — betrifft QB3.2.3, QB3.2.4

*Hinweis: `massnahmenplan_qm` (QB3.1.2, QB3.1.4) ist ebenfalls nicht vorhanden und wird in
1b-komplett.md als neue Vorlage geführt. Da er sinngemäß durch `massnahmen_evaluierungsbogen`
abgedeckt ist, wird er hier nicht als separate Lücke gezählt, aber für die Roadmap vorgemerkt.*

**Übergangslösungen aktiv (5 Fragen):** QB1.2.3, QB1.3.1, QB1.4.2, QB3.2.4, QB3.3.5

**Leitlinien-Sonderpfade:** 10 Einträge (4× KRINKO/RKI kostenfrei, 3× DNQP kostenpflichtig,
3× Bundesrecht kostenfrei)

**Mitarbeiter-Qualifikations-Check:** 6 Einträge (QB3.3.1–QB3.3.4)
