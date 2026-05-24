# QPR Testrunde 7-1 — Greta Sommer (Tagespflege Sonnenhof)
**Squad:** Neue Use-Cases/Marktsegmente · **Level:** 3 · **Datum:** 2026-05-24
**Persona:** Greta Sommer, 54, Inhaberin einer Tagespflege (teilstationär), 18 Plätze, Schwerpunkt Demenz. Nutzt QPR-2026 neugierig-prüfend: passt es trotz ambulantem Zuschnitt? Was fehlt für eine echte Tagespflege?
**Org:** Tagespflege Sonnenhof · **Prüfteil:** 1a (kein „Tagespflege"-Typ verfügbar) · **User-ID:** 65 · **Org-ID:** 64
**Assessment:** ID 52, Token: `9c9ca0c131ef4c149eaa9918f4477fbf`, Titel: „Tagespflege Sonnenhof — MD-Vorbereitung 2026"
**Score:** 1.0 (100 % beantwortet), Ampel: rot (wegen QB1=rot durch 3×C, QB5=rot durch 2×nein)
**Dokumente generiert:** ID 138 (QM-Handbuch), ID 139 (FEM-Dokumentation — Tagespflege-irrelevant, trotzdem erzeugbar)
**Screenshots:** `/tmp/qpr-r7-1/shots/` · PDFs: `/tmp/qpr-r7-1/`

---

## Durchlauf

1. Registrierung via `POST /api/org/onboard` mit pruefteil=1a (kein „tagespflege"-Typ im Onboarding) → User 65, Org 64.
2. Login → Cookie-Auth. Dashboard zeigt „Tagespflege Sonnenhof | Prüfteil 1a" im Topbar.
3. Assessment erstellt → ID 52 mit gesetztem Titel (Assessment-Titel korrekt gesetzt).
4. Katalog: 69 Items, 5 QBs. QB1=9, QB2=35, QB3=4, QB4=6 (freitext), QB5=15 (binär).
5. Antworten eingetragen: QB1 gemischt (B/C), QB2 gemischt (B/entfällt), QB3=A/B, QB4=erfüllt, QB5 13×ja/2×nein.
6. Gaps: 3×C in QB1 (Risikomanagement), 2×nein in QB5 (Hygiene/Zeit). CSV-Export via `/gaps.csv` → funktioniert.
7. Dokument erzeugt: QM-Handbuch (ID 138), FEM-Dokumentation (ID 139) — letztere nicht blockiert trotz Tagespflege-Irrelevanz.
8. Mappe-PDF und Report-PDF heruntergeladen und visuell geprüft.
9. Frontend-Screenshots: /dashboard, /readiness, /dokumente.

---

## Befunde

### Use-Case/Marktsegment: Tagespflege

#### Kernbefund: Falscher Rechtsrahmen — Tagespflege mit 1a-Systematik nicht kompatibel [NEU, P0-konzeptuell]

QPR-2026 ist ausschließlich für ambulante Pflegedienste (Prüfteil 1a: § 71 Abs. 1 SGB XI, § 114 SGB XI) und Betreuungsdienste (Prüfteil 1b: § 36 SGB XI) gebaut. Die MD-Prüfsystematik für **Tagespflegeeinrichtungen (§ 41 SGB XI)** ist ein eigenes, separates Prüfinstrument (QPR teilstationär 2021, zuletzt aktualisiert 2023).

**Konkrete Belege aus diesem Testlauf:**
- Mappe-Deckblatt: „Teil 1a — Ambulanter Pflegedienst (§ 71 Abs. 1 SGB XI)" — für eine Tagespflege vollständig falsch. MD-Gutachter würde das sofort beanstanden.
- QM-Handbuch-Vorlage (ID 138) referenziert §§ 112, 113, 114 SGB XI (ambulante Qualitätsprüfungsregelungen) — für Tagespflege gilt § 41 SGB XI.
- Katalog QB1 prüft „Informationssammlung und Pflegeplanung" nach ambulantem Schema (Neuaufnahme, KH-Aufenthalt, HKP-Verordnung) — für Tagespflege ist dies die Tagesgast-Aufnahmedokumentation nach anderem Standard.
- QB3 prüft ausschließlich Häusliche Krankenpflege (HKP, §§ 132a SGB V) — Tagespflege erbringt keine HKP.
- 6 von 42 Mappe-Slots sind klinisch-ambulant (Sturz/Dekubitus-Assessment, Wunddokumentation, Behandlungspflege-Leistungsnachweis, Arzt-Verordnungsblatt, Medikamentenplan) — für Tagespflege nicht vorgesehen.
- FEM-Dokumentation (Freiheitsentziehende Maßnahmen) wurde für Tagespflege-Org problemlos erzeugbar — thematisch relevant, aber ohne richterlichen Beschluss-Fokus (Tagespflege hat eigene FEM-Regeln).

**Was trotzdem passt (Tagespflege-Überschneidungen mit ambulant):**
- QB2.2 (kognitive Beeinträchtigungen) und QB2.8 (Tagesstruktur, Interessen) sind für Tagespflege mit Demenz-Schwerpunkt direkt relevant — das sind 4 von 35 QB2-Items.
- QB4 (Gewaltschutz, Angehörigenkommunikation) passt vollständig — Tagespflege hat ähnliche Anforderungen.
- QB5 (QM-System, Hygiene, Personalqualifikation) ist zu ~70 % übertragbar.
- QM-Handbuch, Hygieneplan, Stellenbeschreibung, Fortbildungsplan als Vorlagen sind nützlich — wenn inhaltlich auf Tagespflege angepasst.
- Der Gap-Check-Mechanismus (QB → Lücke → Vorlage) als Konzept wäre für Tagespflege wertvoll, wenn der richtige Katalog hinterlegt wäre.

---

### P1 — Blocker (neue Befunde)

#### P1-A · Onboarding bietet keinen Prüfteil „Tagespflege" — Nutzer landet in falschem Rechtsrahmen [NEU, ×1]
**Beobachtung:** Tagespflege-Inhaberin wählt zwangsweise pruefteil=1a. Alle Folge-Artefakte (Mappe-Titel, Rechtsgrundlage, Katalog) sind für ambulante Pflege konzipiert. Kein Hinweis im Onboarding, dass die Systematik für Tagespflege nicht passend ist.
**Fix kurzfristig:** Warnhinweis im Onboarding-Schritt 1: „QPR-2026 ist für ambulante Pflegedienste (§ 114 SGB XI) entwickelt. Tagespflegeeinrichtungen (§ 41 SGB XI) nutzen eine andere QPR-Systematik." Mit CTA: „Mehr erfahren" oder „Benachrichtigung bei Tagespflege-Modul".
**Fix mittelfristig:** Eigenes Prüfteil „tp" (Tagespflege) mit QPR-teilstationär-Katalog.

#### P1-B · IK-Nummer + Adresse leer auf Mappe-Deckblatt [×6 kumuliert R2/R4/R5/R6/R7]
**Beobachtung:** Mappe zeigt „IK-Nummer: [bitte im Org-Profil eintragen]" und „Anschrift: [bitte im Org-Profil eintragen]". Org-API: alle Felder `null`. Tagespflege-Inhaberin (wie alle Vorläufer) sieht beim ersten Aufruf eine unbrauchbare Mappe.
Schärft alle Vorrundenbelege. Seit R2 unbehoben.

---

### P2 — Wichtig

#### P2-A · FEM-Dokumentation für 1a-Org erzeugbar ohne Relevanzprüfung [Schärfung R2/R6]
`POST /api/generator/generate` mit `template_id=fem_dokumentation` → HTTP 200, Dokument erzeugt (ID 139). Für ambulante Pflege fragwürdig, für Tagespflege teilweise relevant (FEM kommen vor), aber ohne inhaltliche Anpassung (Tagespflege-FEM-Regeln vs. ambulante). Template-Pruefteil-Filter fehlt weiterhin — alle 49 Templates pruefteil=ALL.

#### P2-B · QM-Handbuch referenziert falsche Rechtsgrundlage für Tagespflege [NEU]
Generiertes QM-Handbuch (ID 138): nennt §§ 112, 113, 114 SGB XI (ambulante Pflegekassen-Regelungen). Für Tagespflege gilt §§ 41, 112, 113 SGB XI anders. MD-Prüfer erkennt sofort, dass Vorlage nicht auf die Einrichtungsart passt. Beleg: `doc138.png` — „§ 112, 113, 114 SGB XI" in Einleitungstext. Selbst wenn Tagespflege QPR-2026 nutzte, müssten alle Vorlagen einen pruefteil-Parameter kennen.

#### P2-C · Mappe-Checkliste 1a-kontaminiert (Sturz/Dekubitus/HKP-Slots) für Tagespflege [NEU, Schärfung R4/R6]
6 von 42 Mappe-Slots mit Ambulant-Pflege-Inhalten (Sturzprotokoll, Wunddokumentation, Behandlungspflege-Leistungsnachweis, Arzt-Verordnungsblatt, Blutzuckerprotokoll, Medikamentenplan). Eine Tagespflege-Mappe mit diesen Slots erzeugt falsche Vollständigkeitserwartung.

#### P2-D · QB3 komplett irrelevant für Tagespflege (HKP §132a SGB V) [NEU]
QB3 = „Maßnahmen im Rahmen ärztlich verordneter Leistungen" (Häusliche Krankenpflege §132a SGB V). Tagespflege erbringt keine HKP. Trotzdem 4 QB3-Items im Assessment, mit help_text: „Gemeinsamer Prüfkern für JEDE der 31 verordneten HKP-Maßnahmen". Tagespflege-Inhaberin antwortet auf diese Items mit Fragezeichen.

---

### P3 — Schärfungen bekannter Befunde

#### P3-A · Report-PDF Seite 1 mit QB-Überblick — VERBESSERT [positiv, Schärfung]
**POSITIV:** Dieser Testlauf zeigt erstmals einen Report mit QB-Ampeltabelle auf Seite 1 (QB1 rot, QB2 gelb, QB3 gelb, QB4 n/a, QB5 rot) + 5 wichtigste offene Punkte. Das R2-P1-Problem „blank bei 100 %" scheint behoben oder partiell behoben. Allerdings: bei nur 56/69 beantwortet (13 entfällt) ist unklar ob dies bei sparse Data noch blank wäre. Klare Verbesserung gegenüber Vorrundenbelegen.

#### P3-B · Dashboard-Lückenliste ohne QB-Farbbadge [×3 kumuliert R5/R6/R7]
Lückenkarten auf /dashboard zeigen Text-Präfix „QB1" ohne Farbkodierung — schwer unterscheidbar bei schnellem Scan.

#### P3-C · Mappe TOC `(gültig: – – –)` für Entwürfe [×4 kumuliert]
Mappe-TOC zeigt `[QM-Handbuch] [ENTWURF] QM-Handbuch (gültig: – – –)`. Kryptisch. Besser: `(Entwurf)` ohne Datum-Tripel.

---

## Use-Case/Marktsegment

### Passt QPR-2026 für Tagespflege?

**Fazit:** Nein — nicht ohne Anpassung. Die MD-Prüfsystematik Tagespflege (QPR teilstationär) ist ein eigenes Instrument des MDS/GKV-Spitzenverbands, das sich von QPR ambulant (1a/1b) grundlegend unterscheidet. Prüfbereiche, Stichprobe, Rechtsgrundlage (§ 41 vs. § 114 SGB XI) und Dokumentenerwartungen sind anders.

**Was eine Tagespflegeeinrichtung von QPR-2026 trotzdem mitnehmen könnte (mit Einschränkungen):**
- QB5 (QM-System, Hygiene, Personal) ca. 70 % übertragbar — QM-Handbuch, Hygieneplan, Stellenbeschreibungen sind universell.
- QB4 (Gewaltschutz, Angehörigenkommunikation) vollständig übertragbar.
- QB2 Teilabschnitte: Kognition (QB2.2), Tagesstruktur (QB2.8), soziale Teilhabe (QB2.3.2, QB2.8.3) — ca. 5–6 von 35 Items passen.
- Konzept Gap-Check → Dokument-Generator als Methode ist für Tagespflege wertvoll.

**Was fehlt für ein echtes Tagespflege-Modul:**
- Eigener Katalog: QPR teilstationär hat Prüfbereiche Aufnahme/Entlassung, Tagesverlauf/Betreuungsplanung, Aktivierung & Beschäftigung, Kommunikation mit Hausarzt und Angehörigen, Fahrdienst, Mahlzeiten/Ernährung. Kein Überlapp mit HKP-QB3.
- Rechtsgrundlage § 41 SGB XI im Deckblatt / Templates.
- Andere Stichprobengröße: MD Tagespflege prüft ca. 6–8 Tagesgäste vor Ort, nicht Pflegedokumentation ambulant.
- Tagespflege-spezifische Dokumente: Tagesablaufplan, Aktivierungs-/Beschäftigungsprotokoll, Fahrdienst-Dokumentation, Aufnahme/Entlassung-Protokoll, Betreuungsplanung Tagespflege (nicht PESR-Pflegeplanung).
- Eigene Mappe-Slot-Struktur.

**Marktpotenzial-Einschätzung:**

Deutschland hat ca. 3.200 zugelassene Tagespflegeeinrichtungen (2024, Tendenz steigend: +8 % p.a.). Alle unterliegen MD-Qualitätsprüfungen nach QPR teilstationär — regelmäßig oder anlassbezogen. Die meisten sind kleine Einzelstandorte (10–25 Plätze) ohne eigene QMB. Das Marktpotenzial entspricht strukturell dem ambulanten Markt: kleine Einheiten, kaum Ressourcen, hoher Dokumentationsdruck.

**Realistischer Entwicklungsaufwand:** Ein Tagespflege-Modul erfordert einen separaten Prüfkatalog (~50–60 Items nach QPR teilstationär), eigene Mappe-Slots (~25), angepasste Vorlagen (~15–20) und Rechtsgrundlagen-Änderungen in allen Dokumenten. Geschätzter Aufwand: 6–10 Wochen Entwicklung. Preisfrage: 80 €/Mt ist für Tagespflege plausibel, möglicherweise sogar eher 60–70 € (kleinere Einrichtungen, geringerer Prüfdruck als ambulant).

**Empfehlung:** Priorität mittel. Kurzfristig: Warnhinweis im Onboarding für Tagespflege. Mittelfristig: pruefteil=„tp" als eigenes Modul, wenn ambulant stabil und mindestens 3–4 Tagespflege-Interessenten signalisiert haben. Nicht „nebenbei" machen — erfordert Fachexpertise QPR teilstationär.

---

## Fragen-/Antwort-Design

### (a) Systematische Verzerrung durch Selbsteinschätzung (Tagespflege-Perspektive bestätigt globalen Befund)

Als Tagespflege-Inhaberin mit Demenz-Schwerpunkt fällt auf: QB2.4 (Verhaltensauffälligkeiten) wird mit B beantwortet — nicht weil die Betreuung gut ist, sondern weil „teilweise" die ehrlichste Selbsteinschätzung ist, ohne dass dies dokumentenbasiert prüfbar wäre. Die ABCD-Skala lädt zur Selbstschutzantwort ein.

### (b) Fragebeispiele und bessere Formulierungen

**Item QB1.2.1 (ID 164, ABCD):**
Heute: „Wurden offenkundige Risiken und Gefahren erkannt?"
Problem: Selbsteinschätzungs-Frage. Wer sagt „nein" (=C)? Nur wer schon einen Unfall hatte. → Für ambulante Pflege und Tagespflege gleich problematisch.
Besser objektiv: „Liegt für jeden Klienten/Tagesgast eine dokumentierte Risikoeinschätzung vor (Sturz, Ernährung, kognitive Situation)? — Ja, schriftlich / Ja, mündlich erfasst / In Bearbeitung / Kein System"

**Item QB5.3.4 (ID 242, binär):**
Heute: „Steht der verantwortlichen Pflegefachperson genügend Zeit für ihre Aufgaben zur Verfügung (bezogen auf die Dienstgröße)?"
Problem: „genügend" normativ undefiniert; ehrliches „nein" dokumentiert eigene Unterversorgung.
Besser objektiv: „Ist der zeitliche Umfang der Leitungsaufgaben schriftlich festgelegt (Stellenbeschreibung, Dienstplanung)?" + bei nein: CTA „Stellenbeschreibung erzeugen" [×4 Tester bestätigen, schärft Nowak/Aydin/Fischer]

### (c) Tagespflege-spezifisches Item-Problem: QB3 komplett fehl am Platz

QB3.1.1: „Wurden die Maßnahmen entsprechend der ärztlichen An- bzw. Verordnung erbracht?"
Für Tagespflege-Inhaberin: „Welche Maßnahmen? Wir erbringen keine HKP." Der help_text nennt explizit 31 HKP-Maßnahmen (Beatmung, Stoma, Wundversorgung etc.). Diese Fragen sind für Tagespflege strukturell falsch — nicht nur schwer zu beantworten, sondern konzeptuell nicht anwendbar.

### (d) Positive Designbeobachtung: Evidenz-Hinweise (evidence_hint) gut gelöst

Jedes Item hat einen `evidence_hint` — z.B. QB1.2.1: „Inaugenscheinnahme; Befragung; Pflegedokumentation". Das ist der richtige Ansatz: nicht Selbsteinschätzung, sondern Dokumentenreferenz als Anker. Konsequenz wäre: die Fragen müssen in dieselbe Richtung gedreht werden (was ist dokumentiert? vs. was wird getan?). Tagespflege-Inhaberin würde sofort verstehen: „Zeig mir das Dokument."

---

## HEART-Bewertung

| Dimension | Wert (1–5) | Begründung |
|---|---|---|
| Happiness | 3 | Tool funktioniert, aber falscher Rechtsrahmen frustriert — ich prüfe meine Einrichtung gegen ambulante Standards |
| Usability | 3 | Dashboard klar, Readiness-Wizard verständlich, aber QB3-Items ratlos-machend |
| Simplicity | 4 | Onboarding einfach, Schritte klar, keine unnötigen Ablenkungen |
| Aesthetics | 3 | Professionell aber generisch; Mappe-Deckblatt mit leerem IK/Adresse und falschem §71 wirkt unprofessionell |
| Task_success | 2 | Ziel „MD-Vorbereitung Tagespflege" nicht erreichbar — falscher Katalog, falsche Dokumente |

**would_recommend:** 4/10 — Für Tagespflege nicht empfehlenswert; für ambulante Pflege-Kolleginnen würde ich es empfehlen (sagen, dass es nicht für uns passt).
**worth_80eur:** nein — nicht für Tagespflege. Wäre für ambulante Pflege ein klares „ja wenn Bugs behoben".

---

## Sonstige Beobachtungen

### Positiv
- Report-PDF Seite 1 verbessert: QB-Ampeltabelle + Top-Lücken sichtbar (Fortschritt gegenüber R2-P1).
- CSV-Gap-Export (`/gaps.csv`) funktioniert und liefert strukturierten Output — solide Berater-Grundlage.
- Assessment-Titel korrekt gesetzt und im PDF sichtbar.
- QM-Handbuch-Generator übernimmt Org-Namen korrekt.
- Dashboard Schnellzugriff übersichtlich.

### Negativ/Offen
- Topbar zeigt „Prüfteil 1a" für eine Tagespflege — kein Mechanismus um das zu korrigieren.
- Dokumente-Seite: 0 % Mappe-Vollständigkeit trotz teilweise korrekter Dokumente — Slot-Logik zu restriktiv.
- IK/Adresse seit R2 leer — hier erstmalig als Tagespflege-Inhaberin erlebt: Tagespflege hat eigene IK beim MdK.

---

## Zusammenfassung für Wissensbasis

**Neue Befunde (nicht in Wissensbasis):**
- ⬜ **Tagespflege: Kein eigener Prüfteil im Onboarding — falscher Rechtsrahmen** [Sommer, NEU] — QPR-2026 hat kein Tagespflege-Modul. Tagespflege-Inhaberinnen landen in 1a (ambulant). Deckblatt §71 Abs. 1, QB3=HKP, Mappe-Slots ambulant-klinisch. MD-Vorbereitung für Tagespflege mit QPR-2026 nicht möglich. → Kurzfristig: Warnhinweis im Onboarding. Mittelfristig: pruefteil=„tp" + QPR-teilstationär-Katalog.
- ⬜ **QM-Handbuch-Vorlage referenziert §§112-114 statt §41 SGB XI für Tagespflege** [Sommer, NEU, visuell] — Generierter Text nimmt ambulante Rechtsgrundlage. Template-Pruefteil-Bewusstsein fehlt.
- ⬜ **QB3 (HKP §132a SGB V) strukturell nicht anwendbar auf Tagespflege** [Sommer, NEU] — 4 Items zu HKP-Maßnahmen, 6 Mappe-Slots klinisch-ambulant ohne Tagespflege-Relevanz.

**Schärfungen:**
- ⬜ IK/Adresse leer [×6 kumuliert, R2/R4/R5/R6/R7 Sommer] — Prio erhöhen.
- ⬜ Report-PDF Seite 1: QB-Überblick jetzt sichtbar — als **möglicherweise behoben** kennzeichnen, aber bei sparse Data (<50%) nachprüfen.
- ⬜ QB5.3.4 „genügend Zeit" [×4 Tester, schärft Nowak/Aydin/Fischer/Sommer] — Reformulierung dringend.
