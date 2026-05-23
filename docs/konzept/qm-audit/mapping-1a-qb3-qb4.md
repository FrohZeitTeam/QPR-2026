# Frage→Vorlage-Mapping: Teil 1a · QB3 + QB4

> Erstellt: 2026-05-23 | Basis: `1a-qb3-qb4.md` + `qpr_2026_teil_1a_2026_2.yaml`
> Vorlagen-Universum: nur EXISTIERENDE IDs aus `document_generator.REGISTRY`
> (keine neuen IDs, auch wenn die Konzeptdatei neue Templates vorschlägt).
>
> Jede Frage einzeln geprüft. 19 QB3-Items + 6 QB4-Items = 25 Fragen gesamt.

---

## 1. Python-Dict-Block (direkt einfügbar in `item_template_map.py`)

```python
    # ── Teil 1a · QB3 (Maßnahmen ärztlich verordneter Leistungen) ─────────────

    # QB3.1 — HKP je verordneter Maßnahme (HKP-RL Ziffer 6–31d)
    # QB3.1.1: Verordnungskonformität — Leistungsnachweis + Arztkommunikation
    "QB3.1.1": ["behandlungspflege_leistungsnachweis", "arzt_kommunikationsblatt"],
    # QB3.1.2: Bedarfsorientierte Arzt-Kommunikation (Zustandsveränderungen, Ablauf, unklare Verordnung)
    "QB3.1.2": ["arzt_kommunikationsblatt"],
    # QB3.1.3: Qualifikationsanforderungen § 132a Abs. 4 SGB V — Tourenplan + Qualifikationsmatrix
    "QB3.1.3": ["dienst_tourenplan", "qualifikationsmatrix"],
    # QB3.1.4: Stand des Wissens / leitlinienkonform — SOP (maßnahmenspezifisch)
    "QB3.1.4": ["verfahrensanweisung_sop", "fortbildungsnachweis_register"],

    # QB3.2 — Außerklinische Intensivpflege (AKI, § 37c SGB V)
    # QB3.2.1: Aufnahme/Übernahme — kein vollständiges Template vorhanden, nur Arztkommunikation als Nothilfe
    "QB3.2.1": ["arzt_kommunikationsblatt"],
    # QB3.2.2: Reaktion auf Gefährdungen / Notfallvorbereitung — Notfallplan
    "QB3.2.2": ["notfallplan"],
    # QB3.2.3: AKI verordnungskonform — Vitalwertprotokoll + Leistungsnachweis + Arztkommunikation
    "QB3.2.3": ["vitalwertprotokoll", "behandlungspflege_leistungsnachweis", "arzt_kommunikationsblatt"],
    # QB3.2.4: Regelmäßige Arzt-Kommunikation bei AKI
    "QB3.2.4": ["arzt_kommunikationsblatt"],
    # QB3.2.5: Vertragliche Übereinstimmung § 132l Abs. 5 — SOP als Verfahrensnachweis
    "QB3.2.5": ["verfahrensanweisung_sop"],
    # QB3.2.6: Stand des Wissens AKI — SOP + Fortbildungsnachweis + Qualifikationsmatrix
    "QB3.2.6": ["verfahrensanweisung_sop", "fortbildungsnachweis_register", "qualifikationsmatrix"],
    # QB3.2.7: Information/Anleitung Angehörige bei AKI
    "QB3.2.7": ["angehoerigen_kommunikationsprotokoll"],
    # QB3.2.8: Bedarfsgerechtigkeit AKI — Pflegeplanung + Arztkommunikation
    "QB3.2.8": ["pflegeplanung", "arzt_kommunikationsblatt"],

    # QB3.3 — Psychiatrische häusliche Krankenpflege (pHKP, HKP-RL Ziffer 27a)
    # QB3.3.1: pHKP-Aufnahme — kein vollständiges Template vorhanden, Arztkommunikation als Nothilfe
    "QB3.3.1": ["arzt_kommunikationsblatt"],
    # QB3.3.2: Reaktion auf Gefährdungen/Krisensituationen pHKP — Risikoassessment + Arztkommunikation
    "QB3.3.2": ["risikoassessment_bogen", "arzt_kommunikationsblatt"],
    # QB3.3.3: pHKP verordnungskonform — Leistungsnachweis + Arztkommunikation
    "QB3.3.3": ["behandlungspflege_leistungsnachweis", "arzt_kommunikationsblatt"],
    # QB3.3.4: Bedarfsgerechtigkeit + Alltagsbewältigung pHKP — Pflegeplanung + Arztkommunikation
    "QB3.3.4": ["pflegeplanung", "arzt_kommunikationsblatt"],
    # QB3.3.5: Anleitung/Beratung Angehörige bei pHKP
    "QB3.3.5": ["angehoerigen_kommunikationsprotokoll"],
    # QB3.3.6: Arzt-Kommunikation + weitere Beteiligte pHKP — Arztkommunikation
    "QB3.3.6": ["arzt_kommunikationsblatt"],
    # QB3.3.7: Vertrag § 132a Abs. 4 + Qualifikation pHKP — Qualifikationsmatrix
    "QB3.3.7": ["qualifikationsmatrix", "fortbildungsnachweis_register"],

    # ── Teil 1a · QB4 (Sonstige Qualitätsaspekte, kein Score, Beratungsanlass) ─

    # QB4.1 — Zusammenarbeit mit An- und Zugehörigen
    # QB4.1.1: Gespräche über die Pflegesituation — Kommunikationsprotokoll
    "QB4.1.1": ["angehoerigen_kommunikationsprotokoll"],
    # QB4.1.2: Feste Vereinbarungen zur gemeinsamen Gestaltung
    "QB4.1.2": ["angehoerigen_kommunikationsprotokoll"],
    # QB4.1.3: Wünsche der Angehörigen — Protokoll + Beschwerdeformular
    "QB4.1.3": ["angehoerigen_kommunikationsprotokoll", "beschwerdeformular"],

    # QB4.2 — Erfassung von und Reaktion auf Anzeichen von Gewalt/Vernachlässigung/Unterversorgung
    # QB4.2.1: Anzeichen wahrgenommen — Gewaltschutzkonzept + Meldeprotokoll + Fortbildungsnachweis
    "QB4.2.1": ["gewaltschutzkonzept", "meldeprotokoll_gewalt", "fortbildungsnachweis_register"],
    # QB4.2.2: Reaktion / eingeleitete Maßnahmen — Meldeprotokoll + Gewaltschutzkonzept
    "QB4.2.2": ["meldeprotokoll_gewalt", "gewaltschutzkonzept"],
    # QB4.2.3: Offene Fragen/Unsicherheiten im Umgang — Gewaltschutzkonzept + Fortbildungsnachweis
    "QB4.2.3": ["gewaltschutzkonzept", "fortbildungsnachweis_register"],
```

---

## 2. LÜCKEN — item_codes ohne vollständig passendes existierendes Template

Die folgenden item_codes haben ein Mapping erhalten, das nur **Näherungslösungen** abbildet, weil das eigentlich benötigte Template noch nicht im REGISTRY existiert. Die fehlenden Vorlagen sind im Konzept unter `1a-qb3-qb4.md` Abschnitt 3 spezifiziert.

| item_code | Frage (Kurzform) | Nächstmögliche bestehende Vorlage(n) | Fehlende Vorlage (neu zu erstellen) |
|---|---|---|---|
| **QB3.1.2** | Bedarfsorientierte Arzt-Kommunikation | `arzt_kommunikationsblatt` (Einzelgespräch) | `hkp_kommunikationslog` — laufendes Verlaufsprotokoll aller Kommunikationsereignisse je Person/Monat |
| **QB3.1.4** | Stand des Wissens je HKP-Maßnahme | `verfahrensanweisung_sop`, `fortbildungsnachweis_register` | `leitlinien_checkliste_hkp` — Nachweis Leitlinien-Nutzung je Maßnahmentyp (DNQP-Verweis) |
| **QB3.2.1** | AKI-Aufnahme/Übernahme | `arzt_kommunikationsblatt` (nur Notlösung) | `aki_aufnahmedokumentation` — strukturierte AKI-Aufnahme mit Weaningpotenzial, Beatmungsparametern, Notfallkontakten |
| **QB3.2.2** | AKI-Gefährdungen / Notfallvorbereitung | `notfallplan` (generisch, unvollständig) | `aki_risikoplan` — AKI-spezifische Szenarien (Beatmungsausfall, Stromversorgung, Weaningkrise) |
| **QB3.2.4** | Regelmäßige Arzt-Kommunikation AKI | `arzt_kommunikationsblatt` (Einzelgespräch) | `hkp_kommunikationslog` (s.o., auch für AKI nutzbar) |
| **QB3.2.7** | Angehörigen-Information/-Anleitung AKI | `angehoerigen_kommunikationsprotokoll` (generisch) | `aki_angehoerigen_schulungsnachweis` — spezifischer Schulungsnachweis Gerätehandhabung/Notfall |
| **QB3.3.1** | pHKP-Aufnahme / Behandlungsplan | `arzt_kommunikationsblatt` (nur Notlösung) | `phkp_aufnahmedokumentation` — pHKP-Aufnahme mit Behandlungsplan, psychiatrischer Anamnese, Krisenplan |
| **QB3.3.2** | Reaktion auf Krisensituationen pHKP | `risikoassessment_bogen` (generisch) | `phkp_krisenplan` — personenspezifischer psychiatrischer Krisenplan (Frühwarnzeichen, Deeskalation, Notfallkontakte) |
| **QB3.3.6** | Arzt-Kommunikation + weitere Beteiligte pHKP | `arzt_kommunikationsblatt` (kein Fallbesprechungsnachweis) | `fallbesprechungsprotokoll_phkp` — interprofessionelles Fallbesprechungsprotokoll (Arzt, SPdD, Tagesstätte) |

**Zusammenfassung Lücken:** 9 item_codes mit Näherungslösung, davon 6 einzigartige neue Vorlagen nötig:
`hkp_kommunikationslog`, `leitlinien_checkliste_hkp`, `aki_aufnahmedokumentation`, `aki_risikoplan`, `aki_angehoerigen_schulungsnachweis`, `phkp_aufnahmedokumentation`, `phkp_krisenplan`, `fallbesprechungsprotokoll_phkp`

---

## 3. LEITLINIE-Sonderpfade

Items, bei denen das Mapping eine externe Leitlinie/Standard erfordert (nicht durch eine Vorlage ersetzbar):

| item_code | Benötigte Leitlinie/Standard | Zugänglichkeit |
|---|---|---|
| QB3.1.4 | DNQP-Expertenstandards (alle 8: Dekubitus, Sturz, Schmerz, Kontinenz, Ernährung, Wunde, Entlassung, Demenz) | Käuflich/lizenzpflichtig → QPR-2026 bietet Verweis + Zusammenfassung, keinen Volltext |
| QB3.1.4 (Wundversorgung 3.1.27/28) | DNQP Expertenstandard „Pflege von Menschen mit chronischen Wunden" (aktuelle Fassung) | s.o. |
| QB3.2.6 | DGP-Empfehlungen zur außerklinischen Beatmung / AKI-RL (§ 37c SGB V) | Frei zugänglich (Bundesanzeiger / DGP-Website) |
| QB3.3.2 / QB3.3.4 | S3-Leitlinien / DGPPN-Empfehlungen (je psychiatrischer Diagnose) | Teils frei (AWMF-Register), teils kostenpflichtig |
| QB4.2.3 | BMFSFJ-Handlungsempfehlungen „Gewalt gegen ältere Menschen" | Frei zugänglich — Direktlink möglich |
| QB4.2.3 | §§ 223 ff. StGB, § 47 Abs. 3 SGB XI (Meldepflicht) | Frei (gesetze-im-internet.de) |

---

## 4. MITARBEITER-Sonderpfade

Items, bei denen das Mapping einen automatischen Check gegen den Personalstamm (`StaffMember`) erfordert — kein Dokumenten-Template genügt allein:

| item_code | Anforderung | Check gegen Personalstamm |
|---|---|---|
| QB3.1.3 | Qualifikation § 132a Abs. 4 SGB V je eingesetzter Fachkraft | `StaffMember.primary_qualification` + `functions` gegen Tourenplan-Einträge; Warnung wenn Qualifikation unzureichend |
| QB3.2.6 | AKI-spezifische Qualifikation (Weiterbildung Intensivpflege) | `StaffMember.additional_qualifications` auf AKI-Qualifikation prüfen; Warnung wenn kein AKI-qualifizierter MA im Dienst |
| QB3.3.7 | pHKP-Qualifikation (§ 132a Abs. 4 SGB V Weiterbildung Psychiatrie) | `StaffMember.additional_qualifications` auf pHKP-Qualifikation prüfen; Warnung wenn kein pHKP-qualifizierter MA |

**Datenmodell-Empfehlung:** Neues Feld `StaffMember.specialty_qualifications: list[str]` mit Werten `["aki", "phkp", "palliativ"]` — diese Spezialweiterbildungen sind über `primary_qualification` allein nicht abbildbar.

---

## 5. Prüfstatistik

| Kategorie | Anzahl |
|---|---|
| QB3-Fragen gesamt | 19 |
| QB4-Fragen gesamt | 6 |
| **Fragen gesamt (QB3+QB4)** | **25** |
| Vollständig durch existierende Vorlagen abgedeckt | 16 |
| Näherungslösung (Lücke, neue Vorlage nötig) | 9 |
| Nur MITARBEITER-Sonderpfad (kein Template-Hauptpfad) | 0 (alle haben min. 1 Template) |
| Fragen ohne jedes Mapping | **0** |
| Einzigartige neue Vorlagen benötigt | 8 |
| LEITLINIE-Sonderpfade | 6 |
| MITARBEITER-Sonderpfade | 3 |
