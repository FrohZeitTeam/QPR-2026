# Tiefenrecherche-Bundles (Phase 4)

Reihenfolge und Inhalt der Tiefenrecherchen, abgeleitet aus der Workshop-Vorlage. Jedes Bundle wird mit [`prompts/qm-research-agent.md`](../prompts/qm-research-agent.md) + Validator-Pass durchgeführt.

## Reihenfolge-Logik

Sortiert nach Sanktionsrisiko × Launch-Notwendigkeit × Quellen-Komplexität:

| Welle | Bundle | Pflichten (nach Dedup) | Aufwand | Trigger |
|---|---|---|---|---|
| **1** | B1 Zulassung & Versorgungsvertrag | 5 | 9 h | Ohne diesen Cluster läuft nichts |
| **1** | B3 MD-QPR + Expertenstandards + internes QM | 6 | 22 h | Höchstes laufendes Sanktionsrisiko |
| **2** | B4 ArbSchG/DGUV/BetrSichV Grundpflichten | 5 | 6 h | Größter Dedup-Effekt |
| **2** | B5 ArbMedVV/BioStoffV/IfSG-Personalprävention | 4 | 6 h | Beschäftigungsverbot-Risiko |
| **3** | B6 IfSG-Hygieneplan + KRINKO | 2 | 3 h | Parallel zu B5 (IfSG-Materie) |
| **3** | B7 Patientenrechte/Dokumentation/Vertrag | 6 | 10 h | Beweislastumkehr §630h |
| **4** | B8 DSGVO/Schweigepflicht | 3 | 5 h | Quick-Win, klare Quellenlage |
| **4** | B10 Strafrecht/Abrechnung/Ausland | 4 | 6 h | Awareness-Bundle |
| **5** | B9 Pflege-WG/Tagespflege/Verhinderungspflege | 4 | 10 h | Landesvariant — nach Mainstream-Bündeln |
| **5** | B2 AKI/SAPV/Kinder (nur conditional) | 10 | 17 h | Erst wenn Zielsegment erweitert |

**Gesamt:** ~75 h nach Dedup für alle 30 Tier-A + 10 Tier-B + Spezialsegmente.

---

## Welle 1 — Bundle B1: Zulassung & Versorgungsvertrag

**Pflichten:**
- `versorgungsvertrag-72-sgbxi`
- `rolle-pdl-bestellung-§71-sgb-xi`
- `rolle-pdl-stellvertretung`
- `tariftreue-nachweis-72-sgbxi`
- `ik-nummer-beantragen`

**Gemeinsame Quellen:** SGB XI §§71, 72, 72a; SGB V §293; jeweilige Rahmenverträge nach §75 SGB XI; Landesgesetze für PDL-Qualifikation.

**Recherche-Knackpunkte:**
- PDL-Stundenzahl-Varianz: §71 SGB XI nennt mind. 460h; einzelne Bundesländer (z. B. NRW) verlangen 720h. Tiefenrecherche muss Stand 2026 prüfen.
- Stellvertretung-Qualifikation: in NRW volle Quali, in anderen BL geringer — sauberes `landesrechtlich_variant: true` setzen.
- Tariftreue §72 Abs. 3a: seit 09/2022 Zulassungsvoraussetzung, Übergangsfristen ggf. abgelaufen — Stichtag-Klärung in Tiefenrecherche.

---

## Welle 1 — Bundle B3: MD-QPR + Expertenstandards + internes QM

**Pflichten:**
- `internes-qm-system-113-sgbxi`
- `expertenstandard-dekubitusprophylaxe-dnqp`
- `pflegedokumentation-vollstaendigkeit` (mit BGB §630f als zweite Rechtsgrundlage)
- `qpr-mdk-pruefung-anlasslos`
- `pflegevertrag-mit-klienten`
- `erreichbarkeit-24-7`

**Gemeinsame Quellen:** SGB XI §§113-114, §113a Expertenstandards (DNQP), §120 Pflegevertrag, BGB §§630a-h, MD-QPR-Richtlinie 2026, Maßstäbe und Grundsätze nach §113.

**Recherche-Knackpunkte:**
- Wann genau wird MD-QPR-Richtlinie 2026 wirksam? (1.7.2026 ist intern bekannt)
- Welche DNQP-Expertenstandards sind über §113a verbindlich vs. welche „nur" Best Practice?
- Pflegedokumentation: BGB §630f formelle Dokumentationspflicht — wie verhält sie sich zur SIS (Strukturierte Informationssammlung)?

---

## Welle 2 — Bundle B4: ArbSchG/DGUV/BetrSichV

**Pflichten:**
- `arbschg-gefaehrdungsbeurteilung-§5`
- `dguv-v1-unterweisung-jaehrlich`
- `dguv-v2-betriebsaerztliche-betreuung`
- `dguv-arbeitsunfall-anzeige-3tage`
- `dguv-v1-ersthelfer-quote`
- `betrsichv-pruefung-arbeitsmittel` *(Tier-B)*

**Gemeinsame Quellen:** ArbSchG §§3, 5, 6, 12, 22, 25; DGUV V1 §§4, 13, 20, 22, 26; DGUV V2; BetrSichV; ASiG §§2, 6, 11.

---

## Welle 2 — Bundle B5: ArbMedVV/BioStoffV/IfSG-Personalprävention

**Pflichten:**
- `arbmedvv-pflichtvorsorge-pflege`
- `dguv-i-250-014-hep-b-impfangebot` *(Tier-B)*
- `biostoffv-gefaehrdungsbeurteilung-pflege`
- `masern-nachweis-einstellung`

**Gemeinsame Quellen:** ArbMedVV mit Anhang; BioStoffV §§4-8; TRBA 250; IfSG §20 Abs. 9a (Masern); IfSG §43 (Belehrung).

---

## Welle 3 — Bundle B6: IfSG-Hygieneplan + KRINKO

**Pflichten:**
- `ifsg-hygieneplan-§36`
- (KRINKO-Empfehlungen als verbindliche Konkretisierung — Aliase, evtl. eigene Sub-Pflichten)

---

## Welle 3 — Bundle B7: Patientenrechte/Dokumentation

**Pflichten:**
- `schweigepflicht-203-stgb`
- `rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg`
- `pflegedokumentation-vollstaendigkeit` *(bereits in B3 — Cross-Ref)*
- weitere aus Patientenrechte-Cluster (BGB §§630a-h Aufklärung, Einsichtsrecht)

---

## Welle 4 — Bundle B8: DSGVO

**Pflichten:**
- `rolle-dsb-bestellung-art37-dsgvo`
- `dsgvo-vvt-art30`
- `dsgvo-tom-art32`

---

## Welle 4 — Bundle B10: Strafrecht/Abrechnung/Ausland

**Pflichten:**
- `abrechnungsbetrug-strafrecht`
- `bgw-anmeldung-gruendung`
- `ausland-pflegekraefte-anerkennungsverfahren` *(Tier-B)*
- `ausland-pflegekraefte-aufenthalt-arbeitserlaubnis` *(Tier-B)*

---

## Welle 5 — Spezialsegmente (B9 + B2)

Nur recherchieren, wenn das Produkt das jeweilige Segment freischaltet (per `betrifft_branche`). Mainstream-ambulant kann ohne diese Welle starten.

## Workflow-Definition für jede Welle

1. **Pro Pflicht** ein `qm-research-agent`-Aufruf mit klar abgegrenztem Thema → Output: Themen-Notebook + Pflicht-YAML.
2. **Cross-Validator** über jeden Output — anderes Modell, sucht Halluzinationen.
3. **Pflicht-YAML** ablegen unter `pflichten/<kategorie>/<id>.yaml`, initial `atlas_reife: entwurf`.
4. **Lokale Validierung** mit `scripts/validate.py`.
5. **PR-Review** (Lucas oder externer QM-Berater) — Reife auf `review` oder `freigegeben`.
6. **Inventar-Eintrag** wechselt `status: vermutet` → `recherchiert`.
