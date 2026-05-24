# QPR 2026 — Fachgrundlagen

Dieses Dokument beschreibt die fachlichen und rechtlichen Grundlagen der neuen MD-Qualitätsprüfungsrichtlinie für die ambulante Pflege, gültig ab **1. Juli 2026**. Die YAML-Kataloge in `apps/backend/seed/checklists/` sind die operative Umsetzung dieser Grundlagen.

---

## 1. Prüfteile: Teil 1a vs. Teil 1b

### Teil 1a — Ambulante Pflegedienste

**Rechtsgrundlage:** §71 Abs. 1 SGB XI

Teil 1a gilt für zugelassene ambulante Pflegedienste, die körperbezogene Pflegeleistungen und/oder Behandlungspflege erbringen. Das Personal umfasst Pflegefachpersonen (examinierte Pflegekräfte, Krankenpfleger/-innen) sowie angelernte Hilfskräfte unter Fachaufsicht.

Teil 1a deckt alle fünf Qualitätsbereiche ab, einschließlich QB3 (ärztlich verordnete Maßnahmen).

### Teil 1b — Ambulante Betreuungsdienste

**Rechtsgrundlagen:** §71 Abs. 1a SGB XI, §53b SGB XI

Teil 1b gilt für ambulante Betreuungsdienste, die ausschließlich allgemeine Betreuungs- und Entlastungsleistungen nach §45a SGB XI erbringen. Das Personal richtet sich nach §53b SGB XI (Betreuungskräfte mit entsprechender Qualifikation, keine examinierten Pflegefachpersonen erforderlich). Fachliche Leitung obliegt einer **verantwortlichen Betreuungsleitung** (nicht Pflegefachperson).

**Teil 1b hat eine eigene, deutlich schlankere Struktur mit nur DREI Qualitätsbereichen** (kein Trigger-Mechanismus, alle Aspekte werden geprüft) — er übernimmt NICHT die 1a-Nummerierung:

| 1b-QB | Titel | Bewertung |
|---|---|---|
| **QB1** | Unabhängig und abhängig von vereinbarten Leistungen zu prüfende Qualitätsaspekte | A/B/C/D |
| **QB2** | Sonstige Qualitätsaspekte in der personenbezogenen Prüfung | Freitext (kein Score) |
| **QB3** | Einrichtungsbezogene Qualitätsaspekte: Qualitätsmanagement und Hygiene | binär (ja/nein) |

> **Wichtig:** Die früher angenommene 1b-Struktur „QB1/QB2/QB4/QB5 (QB3 entfällt)" ist **falsch**. Die personenbezogenen Aspekte (Risiken, vereinbarte Leistungen, weitere Aspekte) sind in 1b-QB1/QB2 zusammengefasst; die organisatorisch-einrichtungsbezogenen Aspekte (entspr. 1a-QB5) bilden 1b-QB3. Quelle: `docs/qpr-quelle/QPR-1b-Wissensbasis.md`; operative Umsetzung: `seed/checklists/qpr_2026_teil_1b_2026_2.yaml` (aktive Version 2026.2). Verbindlich bleibt die amtliche QPR-1b-Richtlinie.

---

## 2. Die fünf Qualitätsbereiche (QB)

> **Die folgende QB1–QB5-Gliederung beschreibt Teil 1a.** Teil 1b hat eine eigene 3-QB-Struktur (siehe Abschnitt 1 und die Tabelle dort) — die inhaltlichen Themen unten finden sich in 1b unter dessen eigenen QB1–QB3 wieder, nicht unter denselben QB-Nummern. Wo unten „gilt für beide Prüfteile" steht, ist das Thema gemeint, nicht die QB-Nummer.

### QB1 — Allgemeine und risikobezogene Aspekte

Umfasst das strukturierte Aufnahme- und Informationsmanagement, die systematische Risikoerfassung (Sturz, Dekubitus, Mangelernährung/Dehydration, Schmerz sowie bei Teil 1b: soziale Isolation), die Reaktion auf Risiken und Destabilisierung sowie die Durchführung und Dokumentation eines Erstgesprächs mit daraus abgeleiteter Versorgungs- bzw. Betreuungsplanung.

### QB2 — Individuell vereinbarte Leistungen

**Teil 1a (pflegefachlich):** Mobilität und Bewegungsförderung, Körperpflege und persönliche Hygiene, Ernährung und Flüssigkeitsversorgung, Ausscheidung und Kontinenz, Kommunikation und psychosoziales Wohlbefinden, Aktivierung, Beratung und Unterstützung von Angehörigen, häusliche Umgebung und Sicherheit.

**Teil 1b (betreuungsorientiert):** Tagesstrukturierung und Alltagsgestaltung, soziale Teilhabe und Kommunikation, kognitive Förderung und Orientierungshilfe, Haushaltsführung und Alltagsunterstützung, psychosoziales Wohlbefinden und Begleitung.

### QB3 — Ärztlich verordnete Maßnahmen (NUR Teil 1a)

Enthält: Medikamentenmanagement, Wundversorgung und Dekubitusprophylaxe, Schmerzmanagement, Injektionen und Infusionen, Katheter- und Stomamanagement, Vitalzeichen- und Blutzuckermessung, Behandlungspflegedokumentation und Zusammenarbeit mit Ärzten.

Dieser Qualitätsbereich **entfällt vollständig bei Teil 1b**.

### QB4 — Weitere personenbezogene Aspekte

Gilt für beide Prüfteile: Zusammenarbeit mit Angehörigen und Bezugspersonen, Erkennen und Umgang mit Gewalt/Vernachlässigung/Unterversorgung (einschließlich dokumentierter Meldekette), freiheitsentziehende Maßnahmen (rechtliche Grundlage und Dokumentation), Autonomie und Selbstbestimmung, Schutz vor sexuellen Übergriffen und Machtmissbrauch.

### QB5 — Organisatorische und einrichtungsbezogene Aspekte

Gilt für beide Prüfteile mit folgenden Unterschieden:

| Kriterium | Teil 1a | Teil 1b |
|---|---|---|
| Fachliche Leitung | Verantwortliche Pflegefachperson (§71 SGB XI) | Verantwortliche Betreuungsleitung (§71 Abs.1a, §53b SGB XI) |
| Personalqualifikation | Pflegefachpersonen, Pflegehilfskräfte | Betreuungskräfte nach §53b SGB XI |

Gemeinsame Inhalte: QM-System und QM-Handbuch, Fortbildungsplanung und -nachweise, Hygieneplan und Infektionsschutz, Dienst- und Tourenplanung, Versorgungssicherheit, Beschwerde- und Risikomanagement, Datenschutz.

---

## 3. Prüfablauf

### Ankündigung

Die Qualitätsprüfung wird in der Regel **1–2 Tage vorher angekündigt**. Eine unangekündigte Prüfung ist bei begründetem Verdacht auf Qualitätsmängel möglich.

### Stichprobenauswahl

Es werden ca. **9 versorgte/betreute Personen** in die Stichprobe einbezogen. Die Auswahl erfolgt differenziert nach:
- Mobilitätsgrad (mobil, eingeschränkt mobil, immobil)
- Kognitionsstatus (kognitiv nicht eingeschränkt, leicht bis mittelgradig eingeschränkt, schwer eingeschränkt)
- Aufwand der Behandlungspflege (bei Teil 1a: HKP-Aufwand)

### Prüfmethoden

Die Prüfung umfasst drei gleichgewichtige Methoden:
1. **Dokumentenprüfung:** Pflegedokumentation, Leistungsnachweise, QM-Unterlagen, Verträge
2. **Fachgespräch:** mit Pflegefach-/Betreuungspersonen zur Überprüfung mündlicher Fachkompetenz
3. **Inaugenscheinnahme:** Beobachtung des Versorgungszustands der betreuten Person (mit Einwilligung)

---

## 4. Bewertungssystem A/B/C/D

Ab 1.7.2026 gilt ein neues vierstufiges Bewertungsschema, das die bisherige Prozentwertung ablöst:

| Bewertung | Bedeutung |
|---|---|
| **A** | Keine Auffälligkeit — die Anforderungen werden vollständig erfüllt |
| **B** | Auffälligkeit ohne erkennbares Risiko — Abweichung vorhanden, aber keine negativen Folgen zu erwarten |
| **C** | Defizit mit Risiko negativer Folgen — Mängel sind dokumentiert und es besteht konkretes Gefährdungspotenzial |
| **D** | Defizit mit eingetretenen negativen Folgen — Mängel haben sich bereits nachteilig auf die versorgte Person ausgewirkt |

Bewertungen C und D lösen in der Regel Nachprüfungen, Beratungspflichten und ggf. Konsequenzen für den Versorgungsvertrag aus.

---

## 5. Was ist neu 2026?

Gegenüber der bisherigen QPR ergeben sich folgende wesentliche Neuerungen:

- **Fokus auf Ergebnisqualität und Personenzentrierung:** Nicht mehr primär Strukturmerkmale werden bewertet, sondern das tatsächliche Erleben und der Versorgungszustand der betreuten Person.
- **Gleichgewicht Dokumentation und mündliche Fachkompetenz:** Das Fachgespräch mit Mitarbeitenden ist formal gleichrangig mit der Dokumentenprüfung. Allein lückenlose Dokumentation ohne Fachkompetenz führt nicht zu guten Bewertungen.
- **Stark reduzierte Einrichtungskriterien in QB5:** Strukturmerkmale (Raumausstattung, Ausstattungsstandards) wurden erheblich reduziert zugunsten fachinhaltlicher und prozessualer Kriterien.
- **Neues Bewertungsschema A/B/C/D:** Ablösung der bisherigen Prozentwertung durch ein outcomes-orientiertes Stufenmodell.
- **Trennung Teil 1a / Teil 1b:** Erstmals werden ambulante Pflegedienste und ambulante Betreuungsdienste mit eigenen, aufgabenspezifischen Prüfinstrumenten geprüft.
- **Stärkere Gewichtung von Schutzkonzepten:** Gewalt-, Übergriffs- und Machtmissbrauchsprävention sind als eigenständige Prüfkategorien etabliert.

---

## 6. Markt und Relevanz

- Ca. **18.000 ambulante Pflegedienste** (§71 Abs.1 SGB XI) in Deutschland unterliegen Teil 1a
- Ca. **5.000 ambulante Betreuungsdienste** (§71 Abs.1a SGB XI) in Deutschland unterliegen Teil 1b
- Alle zugelassenen Einrichtungen werden in der Regel einmal jährlich oder anlassbezogen geprüft
- Die Prüfergebnisse werden auf Pflege-Transparenzportalen veröffentlicht und sind für die Öffentlichkeit einsehbar

---

## 7. Quellenverzeichnis

Die folgenden Quellen wurden bei der Erstellung der Fachgrundlagen und der YAML-Prüfkataloge herangezogen:

- Medizinischer Dienst Bund — QPR Teil 1a und 1b (PDF-Fassungen): https://www.md-bund.de
- GKV-Spitzenverband — Qualitätsprüfungsrichtlinien ambulante Pflege: https://www.gkv-spitzenverband.de
- AOK — Qualitätsprüfung ambulante Pflege: https://www.aok.de/gp
- QM-Praxis-Pflege — Fachbeiträge zu neuer QPR: https://www.qm-praxis-pflege.de
- Relias — Fortbildung und Qualitätsmanagement Pflege: https://www.relias.de
- media4care — Digitale Betreuungsunterstützung: https://www.media4care.de
- Statistisches Bundesamt — Pflegestatistik: https://www.destatis.de
- Paritätischer Wohlfahrtsverband MV — Praxishinweise ambulante Pflege: https://www.paritaet-mv.de

---

## 8. Hinweis zur operativen Umsetzung

Die YAML-Kataloge in `apps/backend/seed/checklists/` sind die direkte operative Umsetzung dieser Fachgrundlagen:

- `qpr_2026_teil_1a.yaml` — Prüfkatalog für ambulante Pflegedienste (QB1–QB5, ca. 70 Items)
- `qpr_2026_teil_1b.yaml` — Prüfkatalog für ambulante Betreuungsdienste (QB1, QB2, QB4, QB5, kein QB3, ca. 48 Items)

Beide Kataloge folgen dem einheitlichen Schema `pruefteil / version / valid_from / qbs[].aspects[].items[]` und werden durch den Seed-Loader in die QPR-2026-Datenbank importiert.
