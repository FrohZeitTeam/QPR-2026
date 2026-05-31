# scope/ — Discovery-Phase (Pflichten-Landkarte)

Bevor wir einzelne Pflichten tief recherchieren, kartografieren wir das **Universum** der QM- und Compliance-Pflichten ambulanter Pflegedienste. Ziel: keine Lücke übersehen, keine Pflicht doppelt, klare Priorisierung.

## Status

- **Phase 1 — Quellen-Discovery:** läuft (8 parallele Discovery-Achsen)
- **Phase 2 — Long-List:** offen
- **Phase 3 — Priorisierung:** offen
- **Phase 4 — Einzel-Recherchen:** offen (nutzt dann `prompts/qm-research-agent.md`)

## Artefakte

| Datei | Zweck |
|---|---|
| [quellen-landkarte.md](quellen-landkarte.md) | Alle relevanten Rechtsquellen mit Kurzbeschreibung — „Table of Contents" der Pflichten-Quellen. |
| [inventar.yaml](inventar.yaml) | Long-List aller vermuteten Pflichten gegen leichtes Inventar-Schema. Status `vermutet` / `recherchiert` / `verworfen`. |
| [_inventar_schema.json](_inventar_schema.json) | JSON-Schema für `inventar.yaml`-Einträge (leichter als das volle Pflicht-Schema). |
| [kategorien-sanity-check.md](kategorien-sanity-check.md) | Pro Kategorie: erwartete Anzahl Pflichten + typische „Aha"-Pflichten, die übersehen werden. Lücken-Detektor. |

## Discovery-Achsen (8 parallel)

Jede Achse erkundet das Pflichten-Universum aus einer anderen Perspektive — Redundanz ist gewollt, weil Lücken-Schließung das Ziel ist.

1. **Rechtsquellen-Achse** — SGB V/XI/IX, ArbSchG-Familie, IfSG, DSGVO/BDSG, MPDG, GefStoffV, MuSchG, JArbSchG, GeldwG, GoBD, BGB-Patientenrechte
2. **DGUV-Achse** — Vorschriften (V1, V2, V3 …) + branchenrelevante DGUV-Regeln/Informationen
3. **Verbands-Achse** — bpa, ABVP, Caritas, Diakonie, AWO Compliance-Checklisten
4. **Behörden-Achse** — RKI, BAuA, BfDI/Landes-DSB, MD/GKV-Spitzenverband, Heimaufsicht, BfArM
5. **Rolle-Achse** — was muss Brandschutzbeauftragter / DSB / Hygienebeauftragter / Sicherheitsbeauftragter — Pflichten über Rollen identifizieren
6. **Lebenszyklus-Achse** — Pflichten bei Einstellung / monatlich / jährlich / bei Vorfall / bei Kündigung
7. **Sonderfälle-Achse** — Intensivpflege, Tagespflege, Hospiz, §38a-WG, betreutes Wohnen
8. **Branchenspezifika-Achse** — Pflegedoku (SIS), Personalbemessung, Pflegeberufegesetz, Versorgungsverträge, Abrechnung

## Was hier NICHT passiert

- **Keine Vollrecherche pro Pflicht** — das kommt erst in Phase 4. Long-List-Einträge sind Vermutungen, klar als solche markiert.
- **Keine Bundesländer-Spezifika ausrecherchiert** — nur Marker `landesrechtlich variant: true` setzen. 16-Bundesländer-Recherche pro Pflicht kommt nach Launch.
- **Keine YAML-Pflichten erzeugen** — die Long-List-Schema ist leichter als das Pflicht-Schema. Long-List-Einträge wandern später (mit Status `recherchiert`) ins volle Pflicht-Schema und in `pflichten/<kat>/<id>.yaml`.
