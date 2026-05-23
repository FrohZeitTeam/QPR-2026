# QM-Umsetzungsplan — Konsolidierung der 4 Katalog-Audits

> Aggregiert die vier Frage-für-Frage-Audits ([1a-qb1-qb2](1a-qb1-qb2.md),
> [1a-qb3-qb4](1a-qb3-qb4.md), [1a-qb5](1a-qb5.md), [1b-komplett](1b-komplett.md))
> in eine priorisierte Roadmap. Grundlage: [../qm-frage-entwurf-mapping.md](../qm-frage-entwurf-mapping.md).

## Audit-Kennzahlen (gesamt)

| Katalog | Fragen | Doppelfragen | Neue Vorlagen | Mitarbeiter-Link | Leitlinien |
|---|---|---|---|---|---|
| 1a QB1+QB2 | 30 → 36 | 3 | 4 | 4 | 7 |
| 1a QB3+QB4 | 24 | 4 | 8 | 3 | 6 |
| 1a QB5 | 15 | 1 | 4 | 4 | 3 |
| 1b komplett | 20 | 1 | 5 | 4 | 8 |
| **Summe** | **~89 (→ ~95)** | **9** | **~21** (dedupliziert ~16) | **15** | — |

**Befund quer über alle Audits:** Jede Frage hat jetzt einen Lösungsweg
(Prinzip 2 erfüllt). Drei Systemfähigkeiten fehlen noch: (1) Mapping pro Frage,
(2) Leitlinien-Bibliothek, (3) Mitarbeiter-Qualifikations-Check.

## Neue Vorlagen (dedupliziert + priorisiert)

**Prio Hoch (Flagship — lösen die Auftraggeber-Beispiele):**
1. `massnahmen_evaluierungsbogen` — PDCA-Evaluationsnachweis (QB5.1.3/5.1.4 **+** 1b QB3.1.2/3.1.4; ersetzt auch `massnahmenplan_qm`)
2. `leitlinien_nutzungsnachweis` — Tabelle aller DNQP-Standards + Umsetzung (QB5.1.2)
3. `beratungsprotokoll_risiken` — Risikoberatungsnachweis, sichert A-Wertung trotz abgelehnter Konsequenz (QB1.2.3/1.2.4/1.3.2/2.1.3b/2.7.3a)

**Prio Mittel:**
4. `besprechungsprotokoll` — Team-/Fallbesprechung (QB5.1.1/5.1.5; generisch, ersetzt `fallbesprechungsprotokoll_phkp`)
5. `hautbefund_verlaufsbogen` (QB2.5.3)
6. `anleitungsplan_angehoerige` (QB2.9.2/2.9.4)
7. `anleitungsplan_patient` (QB2.10.2/2.10.4)
8. `betreuungsverlaufsdokumentation` (1b QB1.2.3/1.3.x/1.4.3)
9. `betreuungsplanung_1b` — §36 SGB XI (1b QB1.4.2/3.3.5)
10. `qualifizierungsnachweis_betreuungskraft` — §53b 173 UE (1b QB3.3.1)
11. `hygiene_begehungsprotokoll_1b` — füllt bestehenden Slot ohne Template (1b QB3.2.3/3.2.4)

**Prio Niedrig / spezialisiert (außerklinische Intensiv- & psychiatr. HKP):**
12. `hkp_kommunikationslog` · 13. `leitlinien_checkliste_hkp` ·
14. `aki_aufnahmedokumentation` · 15. `aki_risikoplan` ·
16. `aki_angehoerigen_schulungsnachweis` · 17. `phkp_aufnahmedokumentation` ·
18. `phkp_krisenplan` · 19. `psa_materialliste` (durch Desinfektionsplan abgedeckt)

## Drei Querschnitt-Systeme

### A) Mapping pro Frage (Architektur-Kern)
- `checklist_item` erhält `suggested_template_keys: list[str]` + `resolution_type`
  (∈ template/mitarbeiter/leitlinie/laufend). Quelle: Seed-YAML je Item.
- Migration (additiv) + Seed-Loader liest die neuen Felder.
- `GET /api/catalog/active` + Readiness-Antworten liefern die Mapping-Keys.
- `ItemTemplateActions` filtert künftig nach **item-Mapping** (Fallback: qbKey).

### B) Leitlinien-/Expertenstandard-Bibliothek
- Neue Entität `LibraryResource` (typ, titel, quelle, jahr, kurzfassung, link,
  lizenz). Kuratiert (9 DNQP-Standards + KRINKO/RKI + SGB-Bezüge).
- **Urheberrecht:** DNQP-Volltexte sind kostenpflichtig → QPR liefert
  Kurzfassung + Bestelllink + generierbare „Umsetzungs-SOP", NICHT den Volltext.
- UI: an der Frage „Leitlinie ansehen / in Mappe übernehmen".

### C) Mitarbeiter-Qualifikations-Check
- Service `staff_qualification_check.py`: prüft Anforderung (z. B. Leitung mit
  `weiterbildung_ue ≥ 460`, §71) gegen aktiven `StaffMember`-Stamm.
- UI-Ampel an der Frage: erfüllt / nicht erfüllt + welche Funktion/Qualifikation fehlt.
- Anforderungs-Katalog: QB5.3.1–5.3.3 (1a), QB3.3.1–3.3.4 (1b).

### Querschnitt: Logo-Wortmarke-Fallback ✅ (umgesetzt)
PDF-Header zeigt eigenes Logo (`org.logo_data_url`), sonst die QPR-2026-Wortmarke
+ Dienstname statt der alten `[Logo]`-Box. Echtes Logo-Upload in Konto = Folgeschritt.

## Phasen (Vorschlag)

- **Phase 0 (Foundation):** Logo-Fallback ✅ · Mapping-pro-Frage (A) · Antwort-Reframing-UI
- **Phase 1 (Flagship):** `massnahmen_evaluierungsbogen` · `leitlinien_nutzungsnachweis` + Bibliothek-MVP (B) · Mitarbeiter-Check (C)
- **Phase 2:** Vorlagen Prio Mittel (beratung/anleitung/hautbefund/1b-betreuung)
- **Phase 3:** spezialisierte HKP/AKI/pHKP-Vorlagen + Datenmodell für 31-fache HKP-Instanziierung (QB3.1.x)
- **Phase 4:** echtes Logo-Upload · Gesamtmappe-Druck (ein PDF) · PDF-Layout-Politur

## Bekannte offene Modellfrage
QB3.1.x (1a) muss je der 31 ärztlichen HKP-Maßnahmen instanziierbar sein — das
Datenmodell bildet diese Mehrfachinstanziierung noch nicht ab (eigener Roadmap-Punkt).
