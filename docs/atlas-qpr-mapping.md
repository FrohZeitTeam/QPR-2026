# Atlas-Pflicht ↔ Readiness-QB-Mapping (P0 Top-30)

**Stand:** 2026-06-01
**Sprint:** feat/qpr-mvp — atlas-mapping (Senior-Implementer)
**Skript:** `apps/backend/scripts/extend_readiness_mappings.py`

## Zweck

Cross-Link Atlas ↔ Readiness-Wizard. Pro Pflicht-YAML wird in
`readiness_qb_refs` eine Liste von 1-3 QB-Code-Strings hinterlegt. Die
InlinePflichtCard und der PflichtDetail-Drawer rendern diese als
"Im Readiness-Check"-Pills, die in den Readiness-Wizard verlinken:
`/readiness/aspect/<code>`.

Schema-Kontrakt (siehe `apps/backend/atlas/pflichten/_schema.json`):

```json
"readiness_qb_refs": {
  "type": "array",
  "items": { "type": "string", "pattern": "^(QB)?[0-9]+(\\.[0-9]+){1,3}$" },
  "uniqueItems": true
}
```

## Konvention

- Codes **ohne** `QB`-Praefix (z. B. `5.1.1`, nicht `QB5.1.1`). Die UI praefixt
  beim Rendern selbst (`QB ${qb}`); Konsistenz mit den 5 Demo-Mappings aus
  Sprint 3 (ifsg-hygieneplan-§36, asr-a22-brandschutzhelfer, etc.).
- Bei Unsicherheit **kein** Mapping — leere Liste ist besser als falscher Link.
- Idempotenz: das Migrations-Skript ueberspringt bereits gefuellte Eintraege
  (`--force` zum Ueberschreiben).

## Heuristik (Pflicht-Kategorie → QB-Code-Bereich)

| Bereich | QB-Range | Beispiel-Pflichten |
|---|---|---|
| Versorgungsgrundlagen | `1.x` | Versorgungsvertrag §72, IK, Tariftreue, Erreichbarkeit |
| Arbeitsschutz / Arbeitsumgebung | `3.4.x` | ArbSchG-GBU, DGUV V1/V2, Arbeitsunfall, Ersthelfer |
| Personal / Qualifikation | `4.x` | PDL §71, Vorbehaltsaufgaben §4 PflBG, Masern, Pflichtvorsorge |
| Hygiene / Infektionsschutz | `5.1.x` | Hygieneplan §36 IfSG, BioStoffV, Masern |
| QM-System / MD-QPR | `5.5.x` / `5.6.x` | Internes QM §113, QPR-Pruefung, Compliance |
| Doku / Patientenrechte | `6.x` | Pflegedoku §630f, Pflegevertrag §120, BtMVV, Expertenstandards |
| Datenschutz | `7.3.x` | DSB Art. 37, VVT Art. 30, TOMs Art. 32, Schweigepflicht §203 |

## Mapping-Tabelle (Top-30 P0)

Quelle der Top-30: `apps/backend/atlas/scope/workshop-p0-top30.md` (Tier-A 22 +
8 Tier-B-Sicherungs-Tracks, identisch mit `P0_REVIEW_IDS` aus
`scripts/atlas_reife_set_default.py`).

| # | Pflicht-ID | Titel (Kurzform) | QB-Refs | Begruendung |
|---|---|---|---|---|
| 1 | `versorgungsvertrag-72-sgbxi` | Versorgungsvertrag SGB XI §72 | `1.1.1`, `5.5.1` | Zulassungsvoraussetzung + QM-Strukturgrundlage |
| 2 | `rolle-pdl-bestellung-§71-sgb-xi` | PDL-Bestellung §71 | `4.1.1`, `5.5.2` | Personalqualifikation + verantw. Pflegefachperson |
| 3 | `rolle-pdl-stellvertretung` | Stellv. PDL (volle Quali) | `4.1.2`, `5.5.2` | Vertretungsregel + Leitungsstruktur |
| 4 | `tariftreue-nachweis-72-sgbxi` | Tariftreue §72 Abs. 3a | `1.1.2` | Zulassungsvoraussetzung seit 09/2022 |
| 5 | `ik-nummer-beantragen` | Institutionskennzeichen §293 SGB V | `1.1.3` | Abrechnungsgrundlage |
| 6 | `erreichbarkeit-24-7` | Staendige Erreichbarkeit 24/7 | `1.2.1` | Versorgungssicherheit (Risikoaspekt) |
| 7 | `bgw-anmeldung-gruendung` | BGW-Anmeldung 1-Woche | `3.4.1` | Arbeitsschutz-Grundpflicht |
| 8 | `rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg` | Vorbehaltsaufgaben §4 PflBG | `4.1.3` | Fachkraftvorbehalt |
| 9 | `pflegevertrag-mit-klienten` | Pflegevertrag §120 SGB XI | `6.1.1` | Vertragspflicht (Doku-Bereich) |
| 10 | `pflegedokumentation-vollstaendigkeit` | Pflegedoku §630f BGB | `6.1.2`, `6.2.1` | Beweislastumkehr + MD-Hauptprueffeld |
| 11 | `schweigepflicht-203-stgb` | Schweigepflicht §203 StGB | `7.3.3` | Datenschutz/Strafrecht-Schwelle |
| 12 | `abrechnungsbetrug-strafrecht` | Abrechnungsbetrug §263 StGB | `5.6.1` | QM-Compliance (Beschwerde-/Risikomgmt.) |
| 13 | `ifsg-hygieneplan-§36` | Hygieneplan §36 IfSG | `5.1.1`, `5.1.2` | Hygiene-Kern (Demo Sprint 3, unveraendert) |
| 14 | `ifsg-§20-9a-masern-nachweis-einstellung` | Masern §20 Abs. 9a IfSG | `4.2.1`, `5.1.4` | Personalpraevention + Infektionsschutz |
| 15 | `arbschg-gefaehrdungsbeurteilung-§5` | GBU §5 ArbSchG | `3.4.1`, `3.4.2` | Arbeitsschutz-Grundpflicht |
| 16 | `biostoffv-gefaehrdungsbeurteilung-pflege` | BioStoffV + TRBA 250 | `3.4.3`, `5.1.5` | Arbeitsschutz x Hygiene-Schnittstelle |
| 17 | `internes-qm-system-113-sgbxi` | Internes QM §113 SGB XI | `5.6.2` | QM-System-Kern |
| 18 | `expertenstandard-dekubitusprophylaxe-dnqp` | DNQP Dekubitus §113a | `6.2.2` | MD-Kernindikator (Wundvers./Dekub.) |
| 19 | `rolle-dsb-bestellung-art37-dsgvo` | DSB Art. 37 DSGVO | `7.3.4` | Datenschutz-Rolle (Demo Sprint 3) |
| 20 | `dsgvo-vvt-art30` | VVT Art. 30 DSGVO | `7.3.1` | Verarbeitungsverzeichnis |
| 21 | `dsgvo-tom-art32` | TOMs Art. 32 DSGVO | `7.3.2` | Technisch/organisatorische Massnahmen |
| 22 | `dguv-v1-unterweisung-jaehrlich` | Jaehrliche Unterweisung DGUV V1 | `3.4.4`, `4.2.2` | Arbeitsschutz-Schulung + Fortbildung |
| 23 | `arbmedvv-pflichtvorsorge-pflege` | ArbMedVV Pflichtvorsorge | `3.4.5`, `4.2.3` | Arbeitsmedizin + Personalpraevention |
| 24 | `btmvv-aufbewahrung-dokumentation` | BtMVV-Doku | `6.3.1` | Arzneimittel-Doku (Patientenrechte) |
| 25 | `dguv-arbeitsunfall-anzeige-3tage` | Arbeitsunfall-Anzeige 3 Tage | `3.4.6` | Arbeitsschutz-Reaktion |
| 26 | `dguv-v1-ersthelfer-quote` | Ersthelfer-Quote DGUV V1 | `3.4.7` | Erste Hilfe |
| 27 | `dguv-v2-betriebsaerztliche-betreuung` | BA/Sifa DGUV V2 / ASiG | `3.4.8`, `4.2.4` | Arbeitsmedizin-Struktur + Personalrolle |
| 28 | `expertenstandard-sturzprophylaxe-dnqp` | DNQP Sturzprophylaxe | `6.2.3` | MD-Kernindikator |
| 29 | `qpr-mdk-pruefung-anlasslos` | QPR-Pruefung §114 SGB XI | `5.6.3` | MD-QPR-Kern (Pruefungsmanagement) |
| 30 | `beatmung-mpbetreibv-einweisung` | MPBetreibV-Einweisung Beatmung | `4.3.1`, `6.4.1` | Medizinprodukte-Quali + Doku |

## Verifikation

```bash
# Mapping schreiben (idempotent)
python apps/backend/scripts/extend_readiness_mappings.py --dry-run
python apps/backend/scripts/extend_readiness_mappings.py

# Schema validieren
python apps/backend/scripts/validate_atlas_schema.py
```

Erwartetes Ergebnis: 30 Mappings gesetzt (29 neu + 1 vorbestand-noop bei
`ifsg-hygieneplan-§36`), 0 Fehler, 221 YAMLs valide.

## Offene Punkte / Diskussion

- **QB-Code-Taxonomie:** Die hier verwendeten Codes folgen einer **internen
  Readiness-Heuristik** (5.1.x = Hygiene, 7.3.x = DSGVO, etc.), die NICHT
  identisch mit dem amtlichen QPR-Katalog `seed/checklists/qpr_2026_*.yaml`
  ist (jener verwendet QB1.x..QB5.x ohne 7.x/6.x). Sobald der Readiness-Wizard
  seine finale Aspekt-Liste haert, kann das Mapping mittels `--force` neu
  geschrieben werden.
- **Erweiterung > 30 Pflichten:** weitere P0-Pflichten aus
  `scope/workshop-p0-top30.md` §3 (Tier-B-Rest) und §4 (segment-spezifisch)
  koennen kuenftig in `TOP30_MAPPING` ergaenzt werden — Skript skaliert
  unveraendert.
- **Wann `md_qpr_aspekt.pruefteil` zusaetzlich nutzen?** Aktuell wird beim
  Mapping nur die Heuristik herangezogen. Bei Pflichten mit gepflegtem
  `md_qpr_aspekt.betrifft` (z. B. `qb5.3.1`) waere ein automatischer Sync
  moeglich — Folge-Ticket.
