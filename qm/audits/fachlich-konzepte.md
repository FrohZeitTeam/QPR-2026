# Fachliche Prüfung der QPR-2026 Konzept-Dokumente — MD-Prüfungssicherheit

**Prüfgegenstand:** Je 1a (Pflegedienst) und 1b (Betreuungsdienst) von: QM-Handbuch, Gewaltschutzkonzept, Datenschutzkonzept, Risikomanagement-Konzept, Verfahrensanweisung (SOP).
**Maßstab:** `docs/qpr-fachgrundlagen.md` (5 Qualitätsbereiche, A/B/C/D, Prüfablauf), neue MD-Qualitätsprüfung ab 1.7.2026.
**Quelle Texte:** `qm/audits/_doctext/*.txt`
**Prüfdatum:** 2026-05-24
**Prüfstatus der Dokumente:** Alle 10 Dokumente sind ausdrücklich als **ENTWURF** gekennzeichnet (Wasserzeichen + Haftungsausschluss + leere Freigabefelder). Die Bewertung „prüfungssicher" misst daher das **inhaltliche Potenzial nach Befüllung der Platzhalter**, nicht den Ist-Zustand des Entwurfs (der nie ohne Freigabe vorgelegt werden darf).

---

## Executive Summary

| Dokument | 1a prüfungssicher | 1b prüfungssicher | Höchster Schweregrad |
|---|---|---|---|
| QM-Handbuch | teilweise | **nein** | KRITISCH (1b: QB-Nummerierung falsch) |
| Gewaltschutzkonzept | teilweise | teilweise | HOCH (Risikoanalyse fehlt, QB-Verortung 1b) |
| Datenschutzkonzept | teilweise | teilweise | MITTEL (1b: Rechtsgrundlage Pflege-VVT für Betreuung unpassend) |
| Risikomanagement-Konzept | teilweise | **nein** | HOCH (1b: klinische Inhalte, QB3-Bezug falsch) |
| Verfahrensanweisung (SOP) | **nein** | **nein** | HOCH (Generische Hülle, keine konkrete SOP) |

**Gesamtbild:** Strukturell solide, rechtlich überwiegend aktuell (positiv: § 1831 BGB statt § 1906a, Art. 33/34 DSGVO, §§ 67 ff. SGB X). Drei systematische Schwächen ziehen sich durch:
1. **Falsche/widersprüchliche QB-Nummerierung bei 1b** (eigene Erfindung QB1/QB2/QB3 statt QB1/QB2/QB4/QB5 laut Fachgrundlage) — KRITISCH.
2. **1a/1b-Trennung unsauber** — 1b-Dokumente enthalten klinische/pflegefachliche Inhalte (Dekubitus, Braden, 5-R-Regel, Wundversorgung).
3. **SOP ist keine SOP** — nur eine leere Vorlage; in dieser Form für keine Prüfung verwertbar.

---

## KRITISCH

### K1 — 1b QM-Handbuch: QB-Nummerierung widerspricht den Fachgrundlagen und ist in sich widersprüchlich
**Dokument:** `1b__qm_handbuch.txt` (Abschnitt 5; Seite 1 „Aspekt 3.1 (QB3)")
**Lücke:** Das Handbuch bildet für Teil 1b folgende Struktur ab: QB1 (allg.), **QB2 = Sonstige Aspekte / Gewalt**, **QB3 = einrichtungsbezogen (QM 3.1, Hygiene 3.2, Fachkraft 3.3)**. Die Fachgrundlage (`qpr-fachgrundlagen.md`, Abschnitt 1/8) legt für Teil 1b dagegen eindeutig **QB1, QB2, QB4, QB5 (kein QB3)** fest — QB3 entfällt vollständig, QB4 = Gewalt/Sonstiges, QB5 = einrichtungsbezogen. Das Dokument hat QB3 (der entfallen soll) zur Einrichtungs-Kategorie umdefiniert. Zusätzlich ist QB2 hier mit „Sonstige Aspekte/Gewalt" belegt, während QB2 laut Fachgrundlage die individuell vereinbarten **Betreuungsleistungen** (Tagesstruktur, soziale Teilhabe etc.) abdeckt — die im 1b-Handbuch gar nicht erscheinen.
**Folge:** Ein MD-Prüfer arbeitet mit dem in der Richtlinie verankerten Aspektschlüssel. Eine Hausnummerierung, die QB4→QB2 und QB5→QB3 umdeutet, wirkt unprofessionell und erweckt den Eindruck, die Einrichtung habe die Prüfsystematik nicht verstanden. Querverweise (z. B. Gewaltschutz nennt „Aspekt 2.2", Datenschutz keinen) werden inkonsistent.
**Empfehlung:** 1b durchgängig auf QB1/QB2/QB4/QB5 umstellen; QB2 = vereinbarte Betreuungsleistungen ergänzen; Gewalt unter QB4; einrichtungsbezogenes QM unter QB5. Vereinheitlichen mit der Aspekt-Verortung im Gewaltschutzkonzept (dort „Aspekt 2.2 (QB2)").
**Quelle/§:** `qpr-fachgrundlagen.md` §1, §8; QPR Teil 1b; §§ 112, 113 SGB XI.

### K2 — 1b QM-Handbuch: vereinbarte Betreuungsleistungen (QB2) fehlen vollständig
**Dokument:** `1b__qm_handbuch.txt` (Abschnitt 5, Kernprozesse 6)
**Lücke:** Der zentrale leistungsbezogene Bereich für Betreuungsdienste — Tagesstrukturierung, soziale Teilhabe, kognitive Förderung, Haushaltsführung, psychosoziales Wohlbefinden (Fachgrundlage QB2 Teil 1b) — wird im Handbuch nicht abgebildet. Die Kernprozesse listen stattdessen „Pflegeprozess (Planung, Durchführung, Evaluation)" — Pflegeterminologie statt Betreuungsterminologie.
**Empfehlung:** QB2-Betreuungsinhalte als eigenen Abschnitt aufnehmen; „Pflegeprozess" durch „Betreuungsprozess / Betreuungsplanung" ersetzen.
**Quelle/§:** `qpr-fachgrundlagen.md` §2 QB2 (Teil 1b); §§ 45a, 53b SGB XI.

---

## HOCH

### H1 — Gewaltschutzkonzept (1a + 1b): Pflicht-Bestandteil „Risikoanalyse" fehlt strukturiert
**Dokument:** `1a__gewaltschutzkonzept.txt`, `1b__gewaltschutzkonzept.txt` (Abschnitt 3)
**Lücke:** Ein prüfungssicheres Gewaltschutzkonzept erwartet eine **systematische, schriftlich dokumentierte Risiko-/Gefährdungsanalyse** (welche Gewaltformen, welche besonderen Risikokonstellationen im eigenen Dienst: 1:1-Einzeleinsatz in der Häuslichkeit, Demenz/Agitation, pflegende Angehörige als Täter UND Opfer, Nacht-/Wochenendeinsätze). Das Konzept benennt diese Gefährdungen nur stichwortartig als Aufzählung in Abschnitt 3 und verschiebt die Konkretisierung in den Platzhalter „Prüferfordernis: … sind zu ergänzen". Eine echte Analyse (Eintritt × Schwere, Ableitung konkreter Maßnahmen) fehlt.
**Empfehlung:** Eigenen Abschnitt „Risiko-/Gefährdungsanalyse" mit Matrix einrichtungsspezifischer Gewaltrisiken und je zugeordneter Präventionsmaßnahme ergänzen. Andernfalls bleibt das Konzept Boilerplate.
**Quelle/§:** `qpr-fachgrundlagen.md` §2 QB4 (Aspekt 4.2 bzw. 1b); MD-QPR Teil 1a/1b, Kategorie Gewalt/Vernachlässigung.

### H2 — 1b Risikomanagement-Konzept: enthält klinische Inhalte → 1a/1b-Trennung verletzt
**Dokument:** `1b__risikomanagement_konzept.txt` (Abschnitt 5 „Pflegespezifische Risikobereiche")
**Lücke:** Für einen reinen Betreuungsdienst (§§ 45a, 53b SGB XI, keine examinierten Pflegefachkräfte, kein QB3) werden weiterhin **Dekubitusrisiko (Braden-Skala, Lagerungsintervalle)** und **Sturzprophylaxe nach STRATIFY** als eigene Risikobereiche geführt. Dekubitus-/Lagerungsmanagement ist Behandlungspflege und gehört fachlich nicht zum Leistungsspektrum eines Betreuungsdienstes; die Überschrift heißt sogar „**Pflege**spezifische Risikobereiche". Es fehlen die für 1b einschlägigen Risiken: **soziale Isolation/Vereinsamung** (in der Fachgrundlage QB1 ausdrücklich für 1b genannt), Selbstgefährdung bei kognitiver Einschränkung, Hinlauftendenz/Weglaufgefährdung, Überforderung pflegender Angehöriger.
**Folge:** Der Prüfer erkennt sofort eine kopierte Pflege-Vorlage; das nährt Zweifel an der fachlichen Eigenständigkeit der Betreuungsleitung.
**Empfehlung:** Klinische Risikobereiche streichen, durch betreuungsspezifische ersetzen; Überschrift in „Betreuungsrelevante Risikobereiche" ändern. Auch der Verweis „ambulante Pflege **und Betreuung**" in Abschnitt 1 sollte für 1b auf Betreuung fokussiert werden.
**Quelle/§:** `qpr-fachgrundlagen.md` §1 (QB3 entfällt 1b), §2 QB1 (soziale Isolation Teil 1b); §53b SGB XI.

### H3 — 1b Risikomanagement-Konzept: falscher QB-Bezug (QB3) und „Pflege"-Terminologie
**Dokument:** `1b__risikomanagement_konzept.txt` (Seite 1 „Aspekt 3.1 (QB3)"; Abschnitt 1)
**Lücke:** Wie K1: internes QM wird Teil 1b als „Aspekt 3.1 (QB3)" verortet — falsch, korrekt ist QB5. Zusätzlich „gilt für alle **pflegerischen** … Bereiche" und „**Pflege**spezifische Risikobereiche".
**Empfehlung:** QB-Bezug auf QB5 korrigieren, durchgängig auf Betreuungsterminologie umstellen.
**Quelle/§:** `qpr-fachgrundlagen.md` §2 QB5; §§ 112, 113 SGB XI.

### H4 — Verfahrensanweisung (SOP) 1a + 1b: keine konkrete SOP, nur leere Hülle
**Dokument:** `1a__verfahrensanweisung_sop.txt`, `1b__verfahrensanweisung_sop.txt`
**Lücke:** Das Dokument hat als „Thema" buchstäblich „Verfahrensanweisung (SOP)" und enthält ausschließlich generische Schritte mit sichtbaren Platzhaltern: „[Einschlägige Norm/Leitlinie für dieses Thema hier konkretisieren]", „[Themenspezifische Schritte hier konkretisieren]". Eine SOP ohne konkretes Thema (z. B. Medikamentengabe, Wundversorgung, Sturzereignis, Notfall) hat keinen Prüfwert — sie belegt keine „geeigneten Methoden und Verfahren". Beim Fachgespräch (gleichgewichtig zur Doku ab 2026) kann eine Leerhülle nicht als Verfahrensbeleg dienen.
**Zusätzlich 1b:** Die Beispiele „5-R-Regel bei Medikamentengabe, Asepsis bei Wundversorgung" sind klinisch/Behandlungspflege und für einen Betreuungsdienst gegenstandslos (1a/1b-Trennung verletzt).
**Empfehlung:** Pro tatsächlich praktiziertem Verfahren eine eigene befüllte SOP erzeugen; die Vorlage nicht als „fertiges" Dokument in die Prüfmappe legen. Für 1b die klinischen Beispiele durch betreuungsbezogene ersetzen (z. B. Umgang mit herausforderndem Verhalten, Schlüsselverwaltung, Vorgehen bei Nichtöffnen der Tür).
**Quelle/§:** `qpr-fachgrundlagen.md` §3 (Fachgespräch gleichgewichtig), §5 (Ergebnisqualität); §§ 112, 113 SGB XI.

---

## MITTEL

### M1 — 1b Datenschutzkonzept: VVT-Rechtsgrundlagen aus dem Pflege-Kontext übernommen
**Dokument:** `1b__datenschutzkonzept.txt` (Abschnitt 3 VVT)
**Lücke:** Die Verarbeitungstätigkeit heißt „Pflegedokumentation … Pflegeplanung und -nachweis" mit Rechtsgrundlage „Art. 9 Abs. 2 lit. h DSGVO i. V. m. §§ 67 ff. SGB X, **§ 120 SGB XI**". Für einen reinen Betreuungsdienst nach § 45a SGB XI ist „Pflegedokumentation" begrifflich falsch (richtig: Betreuungsdokumentation) und § 120 SGB XI (Pflegevertrag) ist nicht die typische Grundlage; einschlägig sind eher §§ 45a/45b SGB XI bzw. der Betreuungsvertrag. Art. 9 (Gesundheitsdaten besondere Kategorie) ist bei reiner Betreuung nur teilweise einschlägig.
**Empfehlung:** VVT-Zeile auf „Betreuungsdokumentation" umbenennen, Rechtsgrundlage auf §§ 45a/45b SGB XI bzw. Betreuungsvertrag (Art. 6 Abs. 1 lit. b) anpassen; Art. 9 nur wo tatsächlich Gesundheitsdaten verarbeitet werden.
**Quelle/§:** Art. 9, Art. 6 DSGVO; §§ 67 ff. SGB X; §§ 45a/45b SGB XI.

### M2 — QM-Handbuch (1a + 1b): veralteter Richtlinienverweis „QPR 2019/2026"
**Dokument:** `1a__qm_handbuch.txt`, `1b__qm_handbuch.txt` (Abschnitt 1)
**Lücke:** Bezug auf „Qualitätsprüfungs-Richtlinien (QPR **2019/2026**)". Ab 1.7.2026 gilt ausschließlich die neue QPR 2026; der Doppelbezug auf die abgelöste Fassung 2019 wirkt unsauber und kann beim Prüfer die Frage aufwerfen, nach welcher Richtlinie der Dienst arbeitet.
**Empfehlung:** Klar auf die ab 1.7.2026 gültige QPR (Teil 1a bzw. 1b) referenzieren; „2019" entfernen oder nur als historischen Hinweis kennzeichnen.
**Quelle/§:** `qpr-fachgrundlagen.md` (Gültigkeit ab 1.7.2026); §§ 114, 114a SGB XI.

### M3 — QM-Handbuch (1a + 1b): QB4-Charakterisierung „ohne Bewertung" potenziell missverständlich
**Dokument:** `1a__qm_handbuch.txt` (Abschnitt 5, QB4), analog 1b
**Lücke:** QB4 wird als „beratungsorientiert, ohne Bewertung" beschrieben. Die Fachgrundlage und die Gewaltschutzkonzepte formulieren präziser: erfasst, aber „ohne A/B/C/D-Bewertung" — die Aspekte werden sehr wohl geprüft und beraten. Die Kurzform „ohne Bewertung" könnte intern den Fehlschluss nähren, QB4 sei irrelevant.
**Empfehlung:** Formulierung an das Gewaltschutzkonzept angleichen: „beratungsorientiert, ohne A/B/C/D-Einstufung, aber prüfungsrelevant".
**Quelle/§:** `qpr-fachgrundlagen.md` §2 QB4, §4 (A/B/C/D); MD-QPR Aspekt 4.2.

### M4 — Risikomanagement-Konzept (1a + 1b): Bezug auf „DNQP-Expertenstandards" ohne Benennung; 1b-Eignung
**Dokument:** `1a__risikomanagement_konzept.txt`, `1b__risikomanagement_konzept.txt` (Abschnitt 2)
**Lücke:** „einschlägige DNQP-Expertenstandards" wird pauschal genannt. Für 1a ist dies grundsätzlich korrekt (Sturz, Dekubitus, Schmerz, Ernährung etc.), sollte aber konkretisiert werden. Für 1b sind die meisten DNQP-Standards (klinisch/pflegerisch) nur eingeschränkt einschlägig; der pauschale Verweis suggeriert eine pflegefachliche Bindung, die ein Betreuungsdienst personell nicht abdeckt.
**Empfehlung:** 1a: einschlägige Standards namentlich auflisten. 1b: Verweis relativieren bzw. auf betreuungsrelevante Aspekte (z. B. Sturzprävention als allgemeine Sorgfaltspflicht) reduzieren.
**Quelle/§:** DNQP-Expertenstandards; §§ 112, 113 SGB XI; `qpr-fachgrundlagen.md` §1 (Personal 1b).

### M5 — Datenschutzkonzept (1a + 1b): zentrale TOM und Aufbewahrungsfristen sind reine Platzhalter
**Dokument:** `1a__datenschutzkonzept.txt`, `1b__datenschutzkonzept.txt` (Abschnitt 5 TOM, Abschnitt 2/3 Fristen)
**Lücke:** Zugangskontrolle, Verschlüsselung, Backup, eingesetzte Software sowie die Aufbewahrungsfristen der Pflege-/Betreuungsdoku sind durchgängig „— (einrichtungsspezifisch eintragen)". Datenschutz ist zwar kein eigener QB, aber Voraussetzung der Prüfung (§ 114a SGB XI, Einwilligung). Ohne ausgefüllte TOM ist das Konzept nicht belegfähig.
**Hinweis:** Die fachliche Struktur (Art. 5, Art. 15–21, Art. 33/34, §§ 67 ff. SGB X, Art. 37, § 147 AO) ist korrekt und aktuell — positiv.
**Empfehlung:** Vor Freigabe TOM und Fristen befüllen (Pflegedoku-Aufbewahrung regelmäßig 10 Jahre nach Behandlungsende anlehnbar; juristisch bestätigen).
**Quelle/§:** Art. 32 DSGVO (TOM); § 114a SGB XI; § 147 AO.

---

## Positive Befunde (prüfungsfördernd, kein Mangel)

- **Rechtsstand 2026 überwiegend korrekt:** § 1831 BGB statt § 1906a a. F. (FEM), Art. 33/34 DSGVO mit 72-Stunden-Frist, §§ 67 ff. SGB X als vorrangiges Sozialdatenschutzrecht, Art. 37 DSGVO (DSB), § 47 Abs. 3 SGB XI (Meldepflicht), §§ 223/340 StGB. Keine veralteten §§ gefunden außer dem QPR-„2019"-Doppelbezug (M2).
- **Gewaltschutz 1a/1b:** Meldekette (Wahrnehmen→Dokumentieren→Melden→Bewerten→Handeln), Eskalationsstufen, Schulung (jährlich, Nachweis), Schutz vor sexuellen Übergriffen, Nachsorge, Ansprechpartner-Verzeichnis und §-Bezüge sind vollständig angelegt — nach Befüllung prüfungsfähig (Hauptlücke: Risikoanalyse H1).
- **Konsequente Entwurfskennzeichnung** mit Haftungsausschluss und Freigabe-Workflow schützt davor, dass eine Leerhülle versehentlich als finales Dokument vorgelegt wird.
- **Datenschutz:** sauberer Verzicht auf einen erfundenen QB, korrekte Einordnung als Compliance-Voraussetzung.

---

## Zusammenfassung (4 Sätze)

Die zehn Konzept-Entwürfe sind strukturell sauber aufgebaut und in den Rechtsbezügen (BGB § 1831, DSGVO Art. 33/34, SGB X §§ 67 ff., § 47 Abs. 3 SGB XI) überwiegend aktuell und korrekt — keine veralteten Paragraphen außer dem QPR-„2019/2026"-Doppelbezug. Das gravierendste Problem ist die **falsche und in sich widersprüchliche QB-Nummerierung der 1b-Dokumente** (eigene QB1/QB2/QB3-Logik statt des in den Fachgrundlagen festgelegten QB1/QB2/QB4/QB5 ohne QB3), kombiniert mit dem **vollständigen Fehlen der vereinbarten Betreuungsleistungen (QB2)** im 1b-Handbuch. Die **1a/1b-Trennung ist nicht sauber durchgezogen**: 1b-Risikomanagement und 1b-SOP schleppen klinische Inhalte (Dekubitus/Braden, 5-R-Regel, Wundversorgung) mit, die ein Betreuungsdienst fachlich nicht erbringt. In der vorliegenden Entwurfsform sind insbesondere die **SOPs (leere Themenhülle) und alle 1b-Dokumente nicht prüfungssicher**; nach Beseitigung der QB-Nummerierung (K1/K2/H3), Ergänzung der Gewaltschutz-Risikoanalyse (H1) und konsequenter Betreuungsfokussierung sowie Befüllung der Platzhalter ist Prüfungssicherheit erreichbar.
