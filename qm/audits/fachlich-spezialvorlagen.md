# Fachliches Audit — SPEZIAL- und 1b-Vorlagen (QPR-2026)

**Datum:** 2026-05-24
**Prüfer:** Fachexperte AKI/pHKP & Betreuungsdienste (§53b/§45a)
**Quelle der Wahrheit:** `docs/qpr-fachgrundlagen.md` + Original-PDFs (`PDFs/QPR_Teil_1a_…pdf`, `PDFs/QPR_Teil_1b_…pdf`)
**Geprüfte Dokumente:** `qm/audits/_doctext/` (extrahierter Text)

> Hinweis: Die Original-PDFs wurden als oberste Wahrheit herangezogen. Dabei wurde festgestellt, dass `docs/qpr-fachgrundlagen.md` selbst in einem zentralen Punkt von der amtlichen QPR Teil 1b abweicht (siehe Befund B-01). Dieser Fund war für die fachliche Bewertung der 1b-Vorlagen ausschlaggebend.

---

## Executive Summary

| # | Dokument | Schweregrad | Kurzbefund |
|---|---|---|---|
| B-01 | Fachgrundlagen + ALLE 1b-Vorlagen | **KRITISCH** | QB-Struktur 1b falsch: amtliche QPR 1b kennt **3 QB** (QB1/QB2 personenbezogen, QB3 = Einrichtung „QM und Hygiene"), NICHT „QB1/2/4/5 ohne QB3". Fachgrundlagen.md ist hier falsch. |
| B-02 | 1b__leitlinien_nutzungsnachweis | **HOCH** | Listet 9 klinische DNQP-Expertenstandards (Dekubitus, Wunden, Schmerz …) + § 113a SGB XI als „verbindliche Grundlage" für einen Betreuungsdienst. Amtliche 1b-RL nennt weder DNQP noch § 113a — unzulässiger klinischer Inhalt. |
| B-03 | 1b__risikoassessment_bogen | **MITTEL** | Grundsätzlich sauber abgegrenzt (beobachtungsbasiert, Skalen explizit ausgeschlossen), ABER Abschnitt 7 „offenkundige Risiken" mit Beispielen Schluckstörung/Kontraktur/Hilfsmittel und Restbegriff „pflegerelevant" zieht klinische Themen zurück in das Dokument. |
| A-01 | aki_risikoplan | **HOCH** | Für AKI/Beatmung fachlich zu dünn: reine Leertabelle ohne hinterlegte Soll-Sofortmaßnahmen; keine strukturierten Beatmungs-Notfallalgorithmen, kein Bezug zu § 132l SGB V / Erhebungsbogen außerklinische Intensivpflege. |
| A-02 | aki_aufnahmedokumentation | **MITTEL** | Parameter gut, aber kein laufendes Beatmungs-/SBT-Verlaufsprotokoll (nur Aufnahme-Snapshot); Weaning-Re-Evaluation nicht als wiederkehrendes Protokoll geführt. |
| A-03 | phkp_aufnahmedokumentation | **MITTEL** | Sehr knapp (1 Seite Inhalt), reine Freitext-Blöcke ohne Strukturierung; Suizidalität/Eigen-Fremdgefährdung bei Aufnahme nicht systematisch erfasst (erst im Krisenplan). |
| A-04 | aki_angehoerigen_schulungsnachweis | **MITTEL** | Kein Nachweis der Handlungskompetenz (nur „verstanden ja/nein"); keine praktische Rückdemonstration, keine Wiederholungs-/Auffrischungslogik. |
| A-05 | fallbesprechungsprotokoll_phkp | **MITTEL** | Keine Schweigepflichtentbindung verankert, obwohl externe Beteiligte (SpDi, Tagesstätte, gesetzl. Betreuung) einbezogen werden — datenschutzrechtliche Lücke. |
| A-06 | phkp_krisenplan | A (ok) | 3-stufiger Stufenplan fachlich korrekt und prüfungssicher. Keine Beanstandung. |
| K-01 | risikoassessment_bogen (1a), wunddokumentation, schmerzprotokoll, leitlinien_checkliste_hkp, leitlinien_nutzungsnachweis (1a) | A (ok) | Klinisch korrekt, valide Skalen, korrekte §- und DNQP-Bezüge, korrekte Maßnahmen-Codes 3.1.27/3.1.28. Keine Beanstandung. |

---

## 2. Befunde im Detail

### B-01 — QB-Struktur Teil 1b grundlegend falsch — KRITISCH

**Dokument:** `docs/qpr-fachgrundlagen.md` (Wurzelfehler) und in der Folge ALLE 1b-Vorlagen.

**Lücke:** Die Fachgrundlagen (§2, §8) behaupten, Teil 1b habe „QB1, QB2, QB4, QB5, **kein QB3**". Die amtliche QPR Teil 1b (Stand 05.12.2025) gliedert dagegen in **drei** Qualitätsbereiche:
- **QB1** (personenbezogen): 1.1 Aufnahmemanagement, 1.2 Erfassung/Reaktion auf Risiken und Gefahren, 1.3 Destabilisierung der Versorgungssituation, 1.4 Alltagsgestaltung + soziale Kontakte
- **QB2** (sonstige personenbezogene Aspekte): 2.1 Zusammenarbeit An-/Zugehörige, 2.2 Gewalt/Vernachlässigung/Unterversorgung
- **QB3** (Einrichtungsebene, Prüfbogen B): **„Qualitätsmanagement und Hygiene"**

Es gibt in Teil 1b also weder einen „QB4" noch einen „QB5", und QB3 ist gerade NICHT entfallen, sondern ist der Einrichtungsbereich. Die Aussage „QB3 entfällt vollständig bei Teil 1b" ist sachlich falsch (sie gilt nur sinngemäß für klinische Behandlungspflege, nicht für die QB-Nummerierung).

**Auswirkung auf die Vorlagen:** Die generierten 1b-Vorlagen ordnen Hygiene, Qualifizierung und Expertenstandards „QB3 (1b)" zu. Gemessen an der amtlichen RL ist das (zufällig) im Ergebnis richtig (QB3 = Einrichtung/QM+Hygiene), aber die zugrunde liegende Fachgrundlage widerspricht dem. Vorlagen, die sich auf „QB4/QB5" der Fachgrundlagen beziehen, würden gegenüber dem MD ins Leere verweisen.

**Empfehlung:**
1. `docs/qpr-fachgrundlagen.md` §2 und §8 korrigieren: Teil 1b = 3 QB (QB1/QB2 personenbezogen, QB3 Einrichtung „QM und Hygiene"). YAML `qpr_2026_teil_1b.yaml` gegen diese 3-QB-Struktur und die o.g. Aspekt-Nummern (1.1–1.4, 2.1–2.2) prüfen.
2. Alle „QB"-Verweise und „Mitgeltende Unterlagen → QPR"-Felder der 1b-Vorlagen auf die amtliche Nummerierung umstellen.

**Quelle:** `PDFs/QPR_Teil_1b_Ambulante_Betreuungsdienste_05_12_2025.pdf` (Inhaltsverzeichnis Anlage 1 + Anlage 2 „Prüfbogen B … Qualitätsbereich 3: Qualitätsmanagement und Hygiene"); Widerspruch zu `docs/qpr-fachgrundlagen.md` §2/§8.

---

### B-02 — 1b-Leitlinien-Nutzungsnachweis enthält unzulässige klinische Expertenstandards — HOCH

**Dokument:** `1b__leitlinien_nutzungsnachweis.txt`

**Lücke:** Das Dokument listet als „Genutzte Expertenstandards (DNQP)" neun klinische Pflege-Expertenstandards: Dekubitusprophylaxe, Sturzprophylaxe, Schmerzmanagement (akut/chronisch), Ernährungsmanagement, Kontinenzförderung, **Pflege von Menschen mit chronischen Wunden**, Entlassungs-/Überleitungsmanagement, Beziehungsgestaltung bei Demenz. Außerdem wird **§ 113a SGB XI (Expertenstandards als verbindliche Grundlage)** als Norm zitiert.

Das ist für einen reinen Betreuungsdienst nach § 45a/§ 53b SGB XI fachlich nicht zutreffend: Betreuungskräfte erbringen keine pflegefachlichen Maßnahmen und führen die DNQP-Standards (Wundversorgung, Dekubitus-, Schmerz-, Ernährungs-Assessment) nicht. Die amtliche QPR Teil 1b enthält **null** Treffer für „Expertenstandard", „DNQP" und „§ 113a". Der Standard „Pflege von Menschen mit chronischen Wunden" ist Behandlungspflege und damit für 1b fachfremd. Wird dieses Blatt dem MD vorgelegt, signalisiert es einen falschen Leistungsumfang und kann eine Abgrenzungs-/Zulassungsdiskussion auslösen.

**Empfehlung:** Den DNQP-Block ersatzlos streichen oder durch betreuungsrelevante fachliche Grundlagen ersetzen (z. B. § 36 SGB XI Betreuungsleistungen, Rahmenvereinbarung Betreuungsdienste, Betreuungskräfte-Richtlinie § 53c, ggf. Standard „Beziehungsgestaltung bei Demenz" nur als methodische Orientierung, ohne § 113a-Verbindlichkeit). § 113a SGB XI und alle behandlungspflegenahen Standards entfernen. Norm-Verweis auf § 113 SGB XI / interne QM-Konzepte beschränken.

**Quelle:** `1b__leitlinien_nutzungsnachweis.txt` Abschnitt 2/3/5; `PDFs/QPR_Teil_1b_…pdf` (keine DNQP/§113a-Bezüge, QB3 = „QM und Hygiene"); `docs/qpr-fachgrundlagen.md` §2 (1b betreuungsorientiert, kein QB3-Behandlungspflege).

---

### B-03 — 1b-Risikoassessment: klinische Restbegriffe in Abschnitt 7 — MITTEL

**Dokument:** `1b__risikoassessment_bogen.txt`

**Befund (überwiegend positiv):** Die Abgrenzung ist im Kern vorbildlich gelöst — Braden/Norton/MNA werden explizit als „für ambulante Betreuungsdienste nach § 36 SGB XI nicht erforderlich" ausgeschlossen, die Erfassung ist durchgängig „beobachtungsbasiert ohne klinische Skala", und der Fokus liegt auf Weitergabe an Angehörige/Pflegedienst/Arzt. Das ist § 53b-konform.

**Restlücke:** Zweck (Abschnitt 1) spricht von „pflege- und betreuungsrelevanten Risiken" (Wort „pflege" sollte für 1b raus). Abschnitt 7 „Weitere/offenkundige Risiken" nennt als Beispiele „Schluckstörung, Kontraktur, Versorgung mit Hilfsmitteln" — das sind pflegefachlich einzuschätzende Themen, die eine Betreuungskraft nicht bewerten darf. Der Schlusssatz verweist zudem auf „Wirksamkeit im Rahmen der Evaluation überprüfen", was eine pflegerische Maßnahmenevaluation suggeriert.

**Empfehlung:** In Abschnitt 1 „pflege- und" streichen. In Abschnitt 7 Beispiele auf beobachtbare Alltagsrisiken umstellen und einen Satz ergänzen: „Pflegefachliche Einschätzungen (z. B. Schluckstörung, Kontraktur) werden nicht durch die Betreuungskraft vorgenommen, sondern als Auffälligkeit an Pflegedienst/Arzt weitergegeben."

**Quelle:** `1b__risikoassessment_bogen.txt` Abschnitte 1/7; `docs/qpr-fachgrundlagen.md` §2/§5 (Personal §53b, keine Pflegefachpersonen).

---

### A-01 — AKI-Risikoplan fachlich zu dünn — HOCH

**Dokument:** `1a__aki_risikoplan.txt`

**Lücke:** Der Plan listet zwar die richtigen Notfallszenarien (Geräte-/Stromausfall, Kanülenverlegung, Sekretverhalt, Weaning-Krise), liefert aber eine **komplett leere Tabelle ohne hinterlegte Soll-Sofortmaßnahmen**. Für die außerklinische Intensivpflege (AKI) ist ein einsatzfähiger Notfallalgorithmus erforderlich (z. B. bei Kanülendislokation: Schritt-für-Schritt-Vorgehen, Notfallkanüle, Beatmungsbeutel, Notruf). Ein reines Tabellengerüst belegt im MD-Fachgespräch keine Handlungskompetenz und ist bei C/D-relevanten Risiken (Lebensgefahr) unzureichend. Außerdem fehlt der Bezug zum **§ 132l SGB V** (Versorgung außerklinische Intensivpflege) und zum strukturierten Erhebungs-/Behandlungsplan, den die AKI-RL des G-BA vorsieht.

**Empfehlung:** Je Szenario einen ausformulierten Muster-Sofortmaßnahmenalgorithmus hinterlegen (anpassbar, nicht leer), Verweis auf § 132l SGB V ergänzen, Verknüpfung mit Beatmungs-Verlaufsprotokoll und 24h-Gerätenotdienst konkret machen. Tiefe an die Aufnahmedokumentation angleichen.

**Quelle:** `1a__aki_risikoplan.txt`; `PDFs/QPR_Teil_1a_…pdf` (AKI § 37c SGB V, Abschnitt außerklinische Intensivpflege/Weaningpotenzial); § 132l SGB V; AKI-Richtlinie G-BA.

---

### A-02 — AKI-Aufnahmedokumentation: kein laufendes Beatmungs-/SBT-Verlaufsprotokoll — MITTEL

**Dokument:** `1a__aki_aufnahmedokumentation.txt`

**Befund (positiv):** Beatmungsparameter sind sehr gut strukturiert (Modus, AF, Vt, PEEP, Pinsp, FiO₂, I:E, SpO₂-Ziel, Alarmgrenzen, Cuffdruck), Weaning-/SBT-Block mit Abbruchkriterien und Re-Evaluation ist vorhanden und die Schweigepflichtentbindung ist sauber (Art. 5/9 DSGVO). Das ist fachlich überdurchschnittlich.

**Lücke:** Es ist ein reiner Aufnahme-Snapshot. Es fehlt das verpflichtend regelmäßig zu wiederholende Beatmungs-/SBT-**Verlaufsprotokoll** (Spontanatmungsversuche, fortlaufende Parameter, Re-Evaluationen). In den „Mitgeltenden Unterlagen" werden „Beatmungs-/Verlaufsprotokolle" zwar genannt, eine eigene Vorlage dafür liegt aber nicht im Set vor.

**Empfehlung:** Separates „AKI-Beatmungs- und SBT-Verlaufsprotokoll" als Vorlage ergänzen (Datum, Parameter, SBT-Dauer/Ergebnis, Re-Evaluation, Arztrückmeldung). Andernfalls bleibt der pflichtige Weaning-Verlauf undokumentiert.

**Quelle:** `1a__aki_aufnahmedokumentation.txt`; `PDFs/QPR_Teil_1a_…pdf` (Weaningpotenzial-Einschätzung, regelmäßige Wiederholung).

---

### A-03 — pHKP-Aufnahmedokumentation zu knapp, Gefährdung nicht systematisch — MITTEL

**Dokument:** `1a__phkp_aufnahmedokumentation.txt`

**Lücke:** Nur ein einseitiger Inhalt mit fünf Freitext-Blöcken. Für psychiatrische häusliche Krankenpflege (HKP-RL Nr. 27a) fehlt eine systematische Ersterfassung von Suizidalität / Eigen-/Fremdgefährdung, von Medikation/Adhärenz (psychiatrische Bedarfsmedikation) und von der Vernetzung (SpDi, gesetzliche Betreuung, Klinik) bereits bei Aufnahme. Diese Punkte tauchen erst im Krisenplan auf — eine Gefährdungseinschätzung gehört aber bereits in die Aufnahme.

**Empfehlung:** Strukturierte Felder ergänzen: psychischer Befund/Belastung bei Aufnahme, Suizidalitäts-Screening (ja/nein + Vorgehen), Medikation/Adhärenz, beteiligtes Versorgungsnetz, Verweis auf Krisenplan. Tiefe an die AKI-Aufnahme angleichen.

**Quelle:** `1a__phkp_aufnahmedokumentation.txt`; HKP-Richtlinie Nr. 27a; § 37 SGB V.

---

### A-04 — AKI-Angehörigen-Schulungsnachweis ohne Kompetenznachweis — MITTEL

**Dokument:** `1a__aki_angehoerigen_schulungsnachweis.txt`

**Lücke:** Erfasst nur „verstanden ja/nein". Bei lebenserhaltenden Geräten (Absaugung, Beatmung, Alarmreaktion, Notfallhandgriffe) genügt das nicht — erforderlich ist die dokumentierte **praktische Rückdemonstration** (Handlungskompetenz) und eine Wiederholungs-/Auffrischungslogik. Ohne nachgewiesene Handlungskompetenz greift im MD-Fachgespräch der Grundsatz „Dokumentation ohne Fachkompetenz reicht nicht".

**Empfehlung:** Spalten „praktisch vorgeführt/sicher durchgeführt" und „Auffrischung fällig am" ergänzen; Pflicht-Schulungsthemen vorausfüllen statt offen lassen.

**Quelle:** `1a__aki_angehoerigen_schulungsnachweis.txt`; `docs/qpr-fachgrundlagen.md` §5 (Gleichgewicht Doku/Fachkompetenz).

---

### A-05 — pHKP-Fallbesprechung ohne Schweigepflichtentbindung — MITTEL

**Dokument:** `1a__fallbesprechungsprotokoll_phkp.txt`

**Lücke:** Das Protokoll bindet ausdrücklich externe Beteiligte ein (behandelnde:r Ärzt:in, sozialpsychiatrischer Dienst, Tagesstätte, gesetzliche Betreuung), enthält aber — anders als die AKI-Aufnahmedokumentation — keinen Verweis auf eine vorliegende Schweigepflichtentbindung/Einwilligung der versorgten Person. Bei psychiatrischen, besonders sensiblen Daten (Art. 9 DSGVO) ist das eine relevante datenschutzrechtliche Lücke.

**Empfehlung:** Pflichtfeld/Hinweis ergänzen: „Austausch erfolgt auf Basis der vorliegenden Schweigepflichtentbindung vom __; Umfang auf das Erforderliche begrenzt." Verknüpfung mit dem Einwilligungs-/Entbindungsdokument herstellen.

**Quelle:** `1a__fallbesprechungsprotokoll_phkp.txt`; Art. 9 DSGVO; Analogie zu sauberer Regelung in `1a__aki_aufnahmedokumentation.txt` Abschnitt 7.

---

### A-06 / K-01 — Ohne Beanstandung (A)

**`1a__phkp_krisenplan.txt`** — 3-stufiger Stufenplan (Frühwarnzeichen → Deeskalation → akute Gefährdung) mit Notruf 112/116117, Abgrenzung Selbst-/Fremdgefährdung, Ereignis-Log. Fachlich korrekt und mehrstufig wie gefordert.

**`1a__risikoassessment_bogen.txt`** — valide Skalen korrekt zugeordnet (STRATIFY/Morse; Braden/Norton; MNA/MUST; NRS/VRS/BESD), korrekte DNQP-Verankerung, korrekte Einordnung „offenkundige Risiken" gem. neuer QPR.

**`1a__wunddokumentation.txt`** — korrekte Maßnahmen-Codes **3.1.27 (akut) / 3.1.28 (chronisch/schwer heilend)** (deckungsgleich mit Original-PDF), korrektes QB3-Prüfschema, § 37 SGB V / HKP-RL / § 132a Abs. 4 SGB V / DNQP chronische Wunden.

**`1a__schmerzprotokoll.txt`** — korrekte Einordnung als QB3-Querschnittsthema (kein eigener Maßnahmencode), valides Assessment (NRS/VRS/BESD), DNQP Schmerzmanagement, Arzt-Eskalation, Verbot eigenmächtiger Medikationsanpassung.

**`1a__leitlinien_checkliste_hkp.txt` / `1a__leitlinien_nutzungsnachweis.txt`** — fachlich und normativ korrekt (§ 132a SGB V, § 113a SGB XI, DNQP) — für Teil 1a zutreffend (Kontrast zu B-02 für 1b).

---

## 3. Priorisierte Maßnahmenliste

1. **KRITISCH (B-01):** QB-Struktur 1b in `qpr-fachgrundlagen.md` und YAML auf amtliche 3-QB-Gliederung korrigieren; alle 1b-Vorlagen-QB-Verweise angleichen.
2. **HOCH (B-02):** DNQP-Expertenstandards + § 113a aus `1b__leitlinien_nutzungsnachweis` entfernen.
3. **HOCH (A-01):** AKI-Risikoplan mit echten Notfallalgorithmen + § 132l SGB V hinterlegen.
4. **MITTEL:** B-03 (1b-Restbegriffe), A-02 (AKI-Beatmungsverlaufsprotokoll), A-03 (pHKP-Aufnahme-Gefährdung), A-04 (Kompetenznachweis), A-05 (Schweigepflichtentbindung Fallbesprechung).
