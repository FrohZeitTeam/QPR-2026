# Frage→Vorlage-Mapping: Teil 1a — QB1 + QB2

> Erstellt: 2026-05-23 | Basis: Katalog-Version 2026.2 | Verifiziert gegen: 1a-qb1-qb2.md  
> Scope: QB1 (QB1.1–QB1.3) + QB2 (QB2.1–QB2.10)  
> Nur EXISTIERENDE Template-IDs (aus `document_generator.REGISTRY`).

---

## 1. Python-Dict-Block (direkt einfügbar in `item_template_map.py`)

```python
# ── Teil 1a · QB1 (unabhängig von vereinbarten Leistungen) ──────────────────

# QB1.1 Aufnahmemanagement
# QB1.1.1 ist eine Doppelfrage; das Audit empfiehlt Aufteilung in 1a+1b.
# Solange der YAML nur QB1.1.1 kennt, wird dieser Code mit beiden Vorlagen belegt.
# Die Split-Codes (QB1.1.1a, QB1.1.1b) sind zusätzlich vorab hinterlegt,
# damit sie nach Katalog-Migration sofort greifen.
"QB1.1.1":  ["pflegeanamnese", "aufnahmebogen", "pflegeplanung"],
"QB1.1.1a": ["aufnahmebogen", "pflegeanamnese"],
"QB1.1.1b": ["pflegeplanung"],
"QB1.1.2":  ["pflegeanamnese", "pflegeplanung"],
"QB1.1.3":  ["aufnahmebogen", "stammblatt"],

# QB1.2 Erfassung von und Reaktion auf Risiken und Gefahren
"QB1.2.1":  ["risikoassessment_bogen"],
"QB1.2.2":  ["pflegeplanung"],
# QB1.2.3 + QB1.2.4: kein existierendes Template → siehe LÜCKEN
# (Lösungsweg laut Audit: NEUES_TEMPLATE:beratungsprotokoll_risiken)

# QB1.3 Erfassung von und Reaktion auf Anzeichen einer Destabilisierung
"QB1.3.1":  ["sturzprotokoll"],
# QB1.3.2: kein existierendes Template → siehe LÜCKEN
# (Lösungsweg laut Audit: NEUES_TEMPLATE:beratungsprotokoll_risiken)

# ── Teil 1a · QB2 (Versorgung im Rahmen vereinbarter Leistungen) ─────────────

# QB2.1 Mobilität
# QB2.1.3 ist eine Doppelfrage; Audit empfiehlt Aufteilung in 3a+3b.
"QB2.1.1":  ["risikoassessment_bogen", "pflegeanamnese"],
"QB2.1.2":  ["pflegeplanung", "leistungsnachweis"],
"QB2.1.3":  ["risikoassessment_bogen"],
# QB2.1.3a vollständig durch existierendes Template lösbar:
"QB2.1.3a": ["risikoassessment_bogen"],
# QB2.1.3b: kein existierendes Template → siehe LÜCKEN
# (Lösungsweg laut Audit: NEUES_TEMPLATE:beratungsprotokoll_risiken)

# QB2.2 Beeinträchtigte Kognition
"QB2.2.1":  ["pflegeanamnese", "pflegeplanung"],
"QB2.2.2":  ["pflegeplanung"],
"QB2.2.3":  ["angehoerigen_kommunikationsprotokoll"],

# QB2.3 Kommunikation
"QB2.3.1":  ["pflegeanamnese", "pflegeplanung"],
"QB2.3.2":  ["pflegeplanung"],
"QB2.3.3":  ["angehoerigen_kommunikationsprotokoll"],

# QB2.4 Verhaltensauffälligkeiten und psychische Problemlagen
"QB2.4.1":  ["pflegeanamnese", "pflegeplanung"],
"QB2.4.2":  ["pflegeplanung"],
"QB2.4.3":  ["angehoerigen_kommunikationsprotokoll"],
"QB2.4.4":  ["pflegeplanung"],

# QB2.5 Körperpflege
"QB2.5.1":  ["leistungsnachweis"],
"QB2.5.2":  ["pflegeanamnese", "leistungsnachweis"],
# QB2.5.3: existierendes Template (leistungsnachweis) deckt Teilaspekt ab;
# vollständiger Nachweis erfordert neues Template → in Mapping TROTZDEM aufgenommen,
# da leistungsnachweis als Mindest-Evidenz gilt (Audit: BESTEHENDES_TEMPLATE:leistungsnachweis + NEUES_TEMPLATE).
"QB2.5.3":  ["leistungsnachweis", "wunddokumentation"],

# QB2.6 Nahrungs- und Flüssigkeitsaufnahme
"QB2.6.1":  ["pflegeanamnese", "risikoassessment_bogen"],
"QB2.6.2":  ["pflegeplanung", "leistungsnachweis"],
"QB2.6.3":  ["leistungsnachweis"],

# QB2.7 Ausscheidung
# QB2.7.3 ist eine Doppelfrage; Audit empfiehlt Aufteilung in 3a+3b.
"QB2.7.1":  ["pflegeanamnese", "risikoassessment_bogen"],
"QB2.7.2":  ["pflegeplanung", "leistungsnachweis"],
"QB2.7.3":  ["leistungsnachweis"],
# QB2.7.3a: kein existierendes Template → siehe LÜCKEN
# (Lösungsweg laut Audit: NEUES_TEMPLATE:beratungsprotokoll_risiken)
# QB2.7.3b vollständig durch existierendes Template lösbar:
"QB2.7.3b": ["leistungsnachweis"],

# QB2.8 Alltagsleben und soziale Kontakte
"QB2.8.1":  ["pflegeanamnese"],
"QB2.8.2":  ["pflegeplanung"],
"QB2.8.3":  ["pflegeplanung", "leistungsnachweis"],

# QB2.9 Anleitung und Beratung pflegender An- und Zugehöriger
"QB2.9.1":  ["pflegeanamnese", "angehoerigen_kommunikationsprotokoll"],
# QB2.9.2: kein existierendes Template → siehe LÜCKEN
# QB2.9.3: kein vollständiges Template; Qualifikationsnachweis via Mitarbeiter-Link.
#           angehoerigen_kommunikationsprotokoll deckt Dokumentationsaspekt.
"QB2.9.3":  ["angehoerigen_kommunikationsprotokoll"],
# QB2.9.4: kein existierendes Template → siehe LÜCKEN
# QB2.9.5: rein Mitarbeiter-Link, kein Dokumenten-Template → siehe MITARBEITER

# QB2.10 Anleitung und Beratung der versorgten Person (Selbstpflegekompetenz)
"QB2.10.1": ["pflegeanamnese"],
# QB2.10.2: kein existierendes Template → siehe LÜCKEN
# QB2.10.3: kein vollständiges Template; Qualifikationsnachweis via Mitarbeiter-Link.
#            leistungsnachweis deckt Durchführungsdokumentation.
"QB2.10.3": ["leistungsnachweis"],
# QB2.10.4: kein existierendes Template → siehe LÜCKEN
# QB2.10.5: rein Mitarbeiter-Link, kein Dokumenten-Template → siehe MITARBEITER
```

---

## 2. LÜCKEN

Item-Codes, für die **keine existierende Vorlage** die Frage vollständig löst. Alle benötigen ein neues Template.

### Lückengruppe A — `beratungsprotokoll_risiken` (neu)

**Name:** Beratungs- und Hinweisprotokoll (Risiken / Destabilisierung / Hilfsmittel)  
**Zweck:** Dokumentiert Beratung zu Risiken, Schutzmaßnahmen, Hilfsmittelnutzung und Destabilisierungsanzeichen gegenüber der versorgten Person oder Bezugspersonen.

| item_code | Frage (Kurzform) |
|-----------|-----------------|
| **QB1.2.3** | Hinweis auf Risiken/Gefahren gegenüber der versorgten Person/Angehörigen |
| **QB1.2.4** | Beratung zu konkreten Vermeidungs-/Schutzmaßnahmen |
| **QB1.3.2** | Hinweis auf Destabilisierungsanzeichen + Gegensteuern besprochen |
| **QB2.1.3b** | Anleitung/Beratung zur Hilfsmittelnutzung (Mobilität) |
| **QB2.7.3a** | Beratung zu geeigneten Ausscheidungs-Hilfsmitteln |

> Hinweis: QB1.2.3 und QB1.2.4 könnten interim durch `arzt_kommunikationsblatt` oder `angehoerigen_kommunikationsprotokoll` halb abgedeckt werden, aber keines dieser Templates ist spezifisch genug für eine A-Wertung im Sinne der QPR. Empfehlung: neues Template anlegen.

---

### Lückengruppe B — `hautbefund_verlaufsbogen` (neu)

**Name:** Hautbefund- und Verlaufsbogen  
**Zweck:** Strukturierte Dokumentation von Hautauffälligkeiten mit Verlaufsverfolgung — unterhalb der Schwelle der Wunddokumentation.

| item_code | Frage (Kurzform) |
|-----------|-----------------|
| **QB2.5.3** | Auffälligkeiten des Hautzustands dokumentiert und Maßnahmen eingeleitet |

> Hinweis: `wunddokumentation` ist im Mapping als Fallback aufgenommen (Lösungsweg Audit: „leistungsnachweis + neues Template"). Für eine QPR-konforme A-Wertung ohne manifeste Wunde reicht `wunddokumentation` allein nicht; ein spezifischer Hautbefund-Bogen ist nötig.

---

### Lückengruppe C — `anleitungsplan_angehoerige` (neu)

**Name:** Anleitungsplan für pflegende Angehörige  
**Zweck:** Planung, Durchführung und Verlaufsdokumentation von Anleitungs-/Beratungsmaßnahmen für Angehörige (methodisch, mit Kompetenzentwicklung).

| item_code | Frage (Kurzform) |
|-----------|-----------------|
| **QB2.9.2** | Abgestimmte Planung edukativer Maßnahmen für Angehörige vorhanden |
| **QB2.9.4** | Kompetenzentwicklung der Angehörigen erfasst und in Planung einbezogen |

---

### Lückengruppe D — `anleitungsplan_patient` (neu)

**Name:** Anleitungsplan für die versorgte Person (Selbstpflegeförderung)  
**Zweck:** Analog zu `anleitungsplan_angehoerige`, ausgerichtet auf die Förderung der Selbstpflegekompetenz der versorgten Person.

| item_code | Frage (Kurzform) |
|-----------|-----------------|
| **QB2.10.2** | Abgestimmte Planung edukativer Maßnahmen für die versorgte Person vorhanden |
| **QB2.10.4** | Fortschritt der Selbstpflegekompetenz erfasst und in Planung einbezogen |

---

## 3. LEITLINIE

Item-Codes, die explizit auf externe Expertenstandards oder Leitlinien verweisen. In der App sollte an diesen Fragen ein Link zur kuratierten Leitlinien-Ressource angezeigt werden.

| item_code | Leitlinie / Standard |
|-----------|---------------------|
| **QB2.1.1** | DNQP-Expertenstandards: Dekubitusprophylaxe, Sturzprophylaxe, Erhaltung und Förderung der Mobilität |
| **QB2.1.2** | DNQP-Expertenstandards: Sturzprophylaxe, Dekubitusprophylaxe, Mobilität |
| **QB2.5.1** | DNQP-Expertenstandards: Erhaltung und Förderung der Hautintegrität, Mundgesundheit |
| **QB2.6.1** | DNQP-Expertenstandard: Ernährungsmanagement zur Sicherung und Förderung der oralen Ernährung |
| **QB2.7.1** | DNQP-Expertenstandard: Förderung der Harnkontinenz in der Pflege |
| **QB2.9.2** | § 45 SGB XI (Beratung pflegender Angehöriger) |
| **QB2.9.3** | § 45 SGB XI |
| **QB2.9.4** | § 45 SGB XI |
| **QB2.9.5** | § 45 SGB XI |
| **QB2.10.2** | § 37 Abs. 3 SGB V (Patientenschulung) |
| **QB2.10.3** | § 37 Abs. 3 SGB V |
| **QB2.10.4** | § 37 Abs. 3 SGB V |
| **QB2.10.5** | § 37 Abs. 3 SGB V |

---

## 4. MITARBEITER

Item-Codes, die einen direkten Abgleich mit dem Mitarbeiterstamm erfordern (Qualifikationsprüfung). Für diese Fragen **kann kein Dokumenten-Template allein** die A-Wertung sichern; der Mitarbeiter-Link-Service muss aktiv prüfen, ob ein gültiger Qualifikationsnachweis (Berufsabschluss ≥ 3 Jahre) hinterlegt ist.

| item_code | Anforderung | Aktion bei fehlender Qualifikation |
|-----------|-------------|-----------------------------------|
| **QB2.9.3** | Anleitung durch Pflegefachperson (mind. 3-j. Ausbildung) | Warnung: „Keine Pflegefachperson als anleitende Kraft hinterlegt → Qualifikationsnachweis eintragen oder Person neu zuweisen" |
| **QB2.9.5** | Beratung durch Pflegefachperson (mind. 3-j. Ausbildung) | Warnung: „Qualifikationsnachweis für beratende Person fehlt → Personalakte prüfen" |
| **QB2.10.3** | Anleitung durch Fachkraft (mind. 3-j. Ausbildung) | Warnung analog QB2.9.3 |
| **QB2.10.5** | Beratung durch Fachkraft (mind. 3-j. Ausbildung) | Warnung analog QB2.9.5 — Wortlautabweichung „Pflegefachperson" vs. „Fachkraft" im YAML klären |

> **QB2.9.3** und **QB2.10.3** sind zusätzlich im Mapping unter Abschnitt 1 aufgeführt (mit `angehoerigen_kommunikationsprotokoll` bzw. `leistungsnachweis` für den Dokumentationsaspekt der Durchführung). Beide Aspekte — Dokumentation UND Qualifikation — müssen erfüllt sein.

---

## 5. Vollständige Einordnungsübersicht (alle YAML-Originalcodes QB1+QB2)

| item_code | Mapping (existierende Templates) | Lücke (neues Template nötig) | Mitarbeiter-Link |
|-----------|----------------------------------|------------------------------|-----------------|
| QB1.1.1 | pflegeanamnese, aufnahmebogen, pflegeplanung | — | — |
| QB1.1.2 | pflegeanamnese, pflegeplanung | — | — |
| QB1.1.3 | aufnahmebogen, stammblatt | — | — |
| QB1.2.1 | risikoassessment_bogen | — | — |
| QB1.2.2 | pflegeplanung | — | — |
| QB1.2.3 | — | beratungsprotokoll_risiken | — |
| QB1.2.4 | — | beratungsprotokoll_risiken | — |
| QB1.3.1 | sturzprotokoll | — | — |
| QB1.3.2 | — | beratungsprotokoll_risiken | — |
| QB2.1.1 | risikoassessment_bogen, pflegeanamnese | — | — |
| QB2.1.2 | pflegeplanung, leistungsnachweis | — | — |
| QB2.1.3 | risikoassessment_bogen (Teil a); Lücke für Teil b | beratungsprotokoll_risiken (Teil b) | — |
| QB2.2.1 | pflegeanamnese, pflegeplanung | — | — |
| QB2.2.2 | pflegeplanung | — | — |
| QB2.2.3 | angehoerigen_kommunikationsprotokoll | — | — |
| QB2.3.1 | pflegeanamnese, pflegeplanung | — | — |
| QB2.3.2 | pflegeplanung | — | — |
| QB2.3.3 | angehoerigen_kommunikationsprotokoll | — | — |
| QB2.4.1 | pflegeanamnese, pflegeplanung | — | — |
| QB2.4.2 | pflegeplanung | — | — |
| QB2.4.3 | angehoerigen_kommunikationsprotokoll | — | — |
| QB2.4.4 | pflegeplanung | — | — |
| QB2.5.1 | leistungsnachweis | — | — |
| QB2.5.2 | pflegeanamnese, leistungsnachweis | — | — |
| QB2.5.3 | leistungsnachweis, wunddokumentation (Fallback) | hautbefund_verlaufsbogen | — |
| QB2.6.1 | pflegeanamnese, risikoassessment_bogen | — | — |
| QB2.6.2 | pflegeplanung, leistungsnachweis | — | — |
| QB2.6.3 | leistungsnachweis | — | — |
| QB2.7.1 | pflegeanamnese, risikoassessment_bogen | — | — |
| QB2.7.2 | pflegeplanung, leistungsnachweis | — | — |
| QB2.7.3 | leistungsnachweis (Teil b); Lücke für Teil a | beratungsprotokoll_risiken (Teil a) | — |
| QB2.8.1 | pflegeanamnese | — | — |
| QB2.8.2 | pflegeplanung | — | — |
| QB2.8.3 | pflegeplanung, leistungsnachweis | — | — |
| QB2.9.1 | pflegeanamnese, angehoerigen_kommunikationsprotokoll | — | — |
| QB2.9.2 | — | anleitungsplan_angehoerige | — |
| QB2.9.3 | angehoerigen_kommunikationsprotokoll | — | Pflegefachperson (3-j. Ausb.) |
| QB2.9.4 | — | anleitungsplan_angehoerige | — |
| QB2.9.5 | — | — | Pflegefachperson (3-j. Ausb.) |
| QB2.10.1 | pflegeanamnese | — | — |
| QB2.10.2 | — | anleitungsplan_patient | — |
| QB2.10.3 | leistungsnachweis | — | Fachkraft (3-j. Ausb.) |
| QB2.10.4 | — | anleitungsplan_patient | — |
| QB2.10.5 | — | — | Fachkraft (3-j. Ausb.) |

---

## 6. Ergebnis

| Kennzahl | Wert |
|----------|------|
| **Originalcodes QB1+QB2 gesamt** | 30 |
| **Davon gemappt** (≥1 existierende Vorlage) | **22** |
| **Davon Lücken** (kein existierendes Template vollständig ausreichend) | **8** |
| — davon `beratungsprotokoll_risiken` benötigt | QB1.2.3, QB1.2.4, QB1.3.2, QB2.1.3(b), QB2.7.3(a) → **5 Fragen** |
| — davon `hautbefund_verlaufsbogen` benötigt | QB2.5.3 → **1 Frage** (Fallback im Mapping) |
| — davon `anleitungsplan_angehoerige` benötigt | QB2.9.2, QB2.9.4 → **2 Fragen** |
| — davon `anleitungsplan_patient` benötigt | QB2.10.2, QB2.10.4 → **2 Fragen** |
| — davon nur Mitarbeiter-Link, kein Template | QB2.9.5, QB2.10.5 → **2 Fragen** |
| **Fragen mit Mitarbeiter-Link** | QB2.9.3, QB2.9.5, QB2.10.3, QB2.10.5 → **4** |
| **Fragen mit Leitlinien-Ressource** | QB2.1.1, QB2.1.2, QB2.5.1, QB2.6.1, QB2.7.1, QB2.9.2–9.5, QB2.10.2–10.5 → **13** |

> **QB2.5.3** zählt als „gemappt" (Fallback leistungsnachweis/wunddokumentation vorhanden), ist aber auch in den Lücken gelistet, da der vollwertige Nachweis erst mit `hautbefund_verlaufsbogen` gelingt. Streng gerechnet: **22 gemappt / 8 echte Lücken** (ohne QB2.5.3-Fallback) oder **23 gemappt / 7 vollständige Lücken** (QB2.5.3 als Fallback-gemappt gezählt).
