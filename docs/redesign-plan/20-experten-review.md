# 20 — Fachlicher Experten-Review der Redesign-Pläne (vor Inhalts-Rollout)

> Unabhängiger QPR-2026-Fachreview (MD-Qualitätsprüfung ambulante Pflege Teil 1a & ambulante
> Betreuungsdienste Teil 1b, gültig ab 01.07.2026). Gegenstand: `10-master-synthese.md` + die fünf
> QB-Detailpläne `qb1.md`–`qb5.md`. Gegenprüfung an den Seed-Katalogen
> `apps/backend/seed/checklists/qpr_2026_teil_1a.yaml` + `_1b.yaml` und an externen amtlichen
> Quellen (G-BA, MD-Bund, GKV-SV, RKI, Gesetze).
> Stand 2026-05-24. **Reiner Fachreview — keine Code-Bewertung, keine Architektur.**

## Verdikt-Legende
- **GO** = fachlich korrekt, kann so scharf geschaltet werden.
- **ÄNDERN** = fachlich falsch/ungenau, muss vor dem Inhalts-Rollout korrigiert werden.
- **KLÄREN** = fachlich vertretbar, aber an einer offenen Stelle durch die finale amtliche MD-Fassung
  bzw. eine menschliche Fachabnahme zu bestätigen.

---

## Punkt 1 — QB1-Skalen-Streichung („offenkundige Risiken ohne gesonderte Assessmentschritte")

**Behauptung der Pläne:** Der amtliche QB1 (1a *und* 1b) hat nur 3 Qualitätsaspekte (1.1 Aufnahme,
1.2 Risiken/Gefahren, 1.3 Destabilisierung) und prüft Risiken **offenkundig, ausdrücklich ohne
gesonderte Assessmentschritte**. STRATIFY/Morse, Braden/Norton, MNA/MUST, NRS/VRS/BESD sind in QB1
**nicht** gefordert; § 53b-Betreuungskräfte (1b) dürfen/sollen keine klinischen Skalen anwenden.

### Verdikt: **GO** (mit zwei KLÄREN-Auflagen)

**Begründung.** Die Behauptung ist fachlich korrekt und die wichtigste richtige Korrektur des ganzen
Redesigns.

1. **Strukturelle Diskrepanz im Seed ist real und falsch.** Der Seed (`qpr_2026_teil_1a.yaml`,
   QB1.2.1–1.2.4) verlangt im `help_text`/`evidence_hint` ausdrücklich validierte Skalen:
   - QB1.2.1 „validierte Skala … (z.B. STRATIFY, Morse)"
   - QB1.2.2 „(z.B. Braden, Norton)"
   - QB1.2.3 „Screening-Instrumente wie MNA oder MUST"
   - QB1.2.4 „Schmerzassessment (NRS, VRS, BESD)"
   Das ist die Systematik des **stationären** MD-Instruments bzw. der Leistungs-/Behandlungspflege-
   Ebene (1a-QB3), **nicht** des ambulanten QB1. Die Streichung als QB1-Pflicht ist damit korrekt;
   die Skalen als *optionaler Stärke-Beleg* zu behalten (so QB1.2.1/2.2 im Plan) ist sachgerecht.

2. **Amtliches Prüfprinzip bestätigt.** Die externe Recherche bestätigt durchgängig, dass QB1 nicht
   das Formular/Instrument prüft, sondern die Kette **Risiko erkannt → eingeschätzt → Maßnahme
   geplant → Wirksamkeit**; konkrete validierte Instrumente werden nicht vorgeschrieben
   („Die Textstelle nennt keine Pflicht zu validierten Assessment-Skalen", qm-praxis-pflege; lindera:
   „Der MD prüft nicht nur *ob*, sondern *wie* Ihr das Sturzrisiko erfasst", mit Verweis auf den
   DNQP-Expertenstandard, **nicht** auf eine Pflicht-Skala). Der Plan zitiert hierfür intern die
   amtlichen QPR-1a-Seiten (S. 52–54) und QPR-1b (S. 38) mit dem Wortlaut „offenkundig … ohne
   gesonderte Assessmentschritte" — die Sekundärquellen decken die Systematik.

3. **1b-§-53b-Argument ist korrekt.** Betreuungskräfte nach § 53b sind keine Pflegefachkräfte; die
   amtliche § 53b-Richtlinie definiert eine Grundqualifikation (160 UE) + jährliche Pflichtfortbildung
   (siehe Punkt 4). Klinische Skalen (Braden/MNA/BESD) liegen außerhalb ihrer Kompetenz. Der Plan
   stellt 1b-QB1.2 zu Recht rein **beobachtungs-/kommunikationsbasiert** und nennt als offenkundiges
   gesundheitsbedingtes Risiko korrekt „z. B. Sturzgefahr".

**Risiko einer Fehlkorrektur — gering, aber zwei Auflagen:**

- **KLÄREN 1.a (Wortlaut-Verifikation an Primärquelle):** Die exakten Seitenzitate und der genaue
  Wortlaut „ohne gesonderte Assessmentschritte" stammen aus den im Plan referenzierten MD-PDFs (Teil
  1a 19.05.2025, Teil 1b). Die hier nutzbaren Sekundärquellen bestätigen die **Systematik** eindeutig,
  aber nicht jeden Seitenverweis. Vor dem Scharfschalten sollte eine Person den Wortlaut an der
  finalen MD-Primärfassung gegenlesen. (Faktisch geringes Risiko — die Systematik ist breit belegt.)
- **KLÄREN 1.b (1b-Quellenlage Teil 1b):** Eine der internen Quellenangaben datiert die 1b-Fassung auf
  „05.12.2025", eine im QB2-Plan verlinkte MD-PDF-URL trägt jedoch „2021-05". Die 1b-Richtlinie ist
  inhaltlich bestätigt (MD-Bund/Paritätischer/DMRZ: 1b ab 01.07.2026, § 71 Abs. 1a, § 53b), aber das
  **Fassungsdatum** der zugrunde gelegten 1b-PDF ist intern widersprüchlich → bei der Fachabnahme die
  tatsächlich gültige 1b-Fassung fixieren.

**Wichtige Nebenbedingung (GO, weil im Plan enthalten):** Das Prinzip „Fachhandeln ≥ Doku-
Vollständigkeit" (A trotz „Person zieht keine Konsequenz"; B bei Doku-Lücke, wenn fachlich reagiert
wurde; „mündlich reagiert, nicht dokumentiert" → `teil`, nicht `offen`) ist amtlich korrekt und in den
Optionen sauber abgebildet. Das muss erhalten bleiben, sonst entstehen falsche „Rot"-Signale.

**Quellen:** qm-praxis-pflege.de „Neue QPR ambulant ab 2026 im Fokus"; lindera.de „Neue QPR-Richtlinien
ambulante Pflege 2026"; ppm-online.org „Neue QPR 2026"; MD-Bund Qualitätsprüfungen ambulante Pflege /
ambulante Betreuungsdienste; GKV-SV § 53b-Richtlinie; Seed `qpr_2026_teil_1a.yaml` Z. 30–45.

---

## Punkt 2 — QB4 Score-Neutralität (nur beschreibend/beratend, nicht A/B/C/D)

**Behauptung der Pläne:** QB4 wird **nicht** mit A/B/C/D bewertet, sondern „beschreibend dargestellt".
Items dürfen nie als „Lücke" zählen, nur weil sie unausgefüllt sind. Schutz-/Compliance-Items
(Schulung, Meldekette, FEM, Schutzkonzept) speisen einen separaten „Schutz-Strang", nicht die benotete
Ergebnisqualität-Ampel. Ein heutiger Doppel-Bug (`build_gaps` flaggt freitext-`offen`;
`_derive_bewertungstyp` lässt QB4/1b auf `ABCD` durchfallen) muss beim Rollout gefixt werden.

### Verdikt: **GO**

**Begründung.** Eindeutig durch mehrere unabhängige Quellen bestätigt:

> „Dieser Bereich wird nicht mit einer Skala bewertet, sondern beschreibend dargestellt." (QB4,
> qm-praxis-pflege.de — wörtlich verifiziert)

Inhaltsgleich bestätigt durch dmrz.de (1b: QB4 beratend/sensibilisierend) und durch die
Bewertungssystematik-Übersicht (QB1–3 = A/B/C/D; QB4 = beschreibend; QB5 = erfüllt/nicht erfüllt).
Gleichzeitig prüft der MD ab 7/2026 **aktiv die Existenz und das Gelebtwerden von Gewaltschutz-/
Schutzkonzepten und FEM-Prozessen** — aber ohne Notenvergabe. Genau diese Doppelnatur (beschreiben +
Schutzkonzepte sehen, aber nicht benoten) bildet der Plan korrekt ab über:
- Beobachtungs-Items → Status `erfasst`/`n.z.`, nie `offen`-Gap;
- Struktur-Items → `stark/teil/offen`, aber gewichtet in **Schutz-Strang**, nicht in die QB-Note.

Der § 1831 BGB-Anker für FEM (Betreuungsrechtsreform 01.01.2023, ersetzt § 1906 a.F.) ist fachlich und
zeitlich korrekt; „keine FEM" als positiver, neutraler Befund (n.z., kein Gap) ist die fachlich
richtige Modellierung.

**Hinweis (kein ÄNDERN, da im Plan bereits als Fix benannt):** Beide Engine-Bugs sind im QB4-Plan §0
und in der Master-Synthese §3/§4 als Pflicht-Fix dokumentiert. Aus Fachsicht sind sie **blockierend**:
solange QB4/1b über `_derive_bewertungstyp` auf `ABCD` durchfällt, würde das Tool 1b fälschlich benoten
— das widerspricht der Richtlinie direkt. Gehört zwingend in die Vor-Rollout-Liste (s. u.).

**Quellen:** qm-praxis-pflege.de (wörtlich); dmrz.de „Betreuungsdienste QPR ab Juli 2026"; SkillUp
„MD ändert Prüfungen … Fokus Gewaltschutz"; § 1831 BGB (gesetze-im-internet.de).

---

## Punkt 3 — QB3 AKI/pHKP: Potenzialerhebung, HKP-RL Nr. 1–31, Leistungs-Gating

**Behauptungen der Pläne:** (a) QB3 nur in 1a; Leistungs-Gating (`offers_aki`/`offers_phkp` + HKP-
Leistungsprofil) blendet nicht erbrachte Leistungen als `n.z.` aus. (b) HKP-RL-Leistungsverzeichnis
Nr. 1–31; pHKP = Nr. 27a mit GAF-Wert. (c) AKI nach § 37c SGB V mit **Pflicht-Potenzialerhebung
(Muster 62A)**; QB3 (master-synthese §4 + qb3.md QB3.8.1) nennt eine **„2-Jahres-Ausnahme"** bzw.
„nach 2× dokumentiert kein Potenzial → Folgeverordnung ohne erneute Erhebung".

### Verdikt: **GO** für (a) und (b) · **ÄNDERN** für (c) — Intervall der AKI-Potenzialerhebung ist ungenau

**(a) Leistungs-Gating — GO.** Fachlich korrekt: Die QPR prüft nur tatsächlich erbrachte/vereinbarte
Leistungen; was ein Dienst nicht anbietet, ist nicht „Lücke", sondern nicht prüfgegenständlich. Das
Gating ist die fachlich saubere Umsetzung. Die Wording-Regel „Wie stellen Sie sicher, dass jede
Maßnahme verordnungsgedeckt ist?" statt „Liegt eine Verordnung vor?" ist sachgerecht (Verordnungs-
vorbehalt der Behandlungspflege, § 37 SGB V).

**(b) HKP-RL Nr. 1–31 / pHKP Nr. 27a / GAF — GO.**
- pHKP = **Nr. 27a** des HKP-RL-Leistungsverzeichnisses, **GAF-Wert** auf der Verordnung verpflichtend
  (Standardindikation GAF ≤ 50; im begründeten Einzelfall F00–F99 GAF ≤ 40), Behandlungsplan Teil der
  Verordnung (Muster 12) — extern bestätigt (KBV; G-BA HKP-RL; Ärzteblatt; hausaerztlichepraxis.digital).
- Die im QB3-Plan/in der Zusammenfassung genannten Einzel-Nummern (z. B. Nr. 26 Medikamentengabe,
  Nr. 31 Wundversorgung, Nr. 9 Blasenkatheter, Nr. 11/12 BZ/Insulin, Nr. 17/18 Infusion/Injektion,
  Nr. 4/30 Blutdruck) liegen plausibel im HKP-Leistungsverzeichnis. **KLÄREN 3.b (geringfügig):** Die
  HKP-RL wurde zuletzt geändert (neue Fassung mit Anwendung ab 12.12.2025) — die **exakte
  Nummern-Zuordnung** einzelner Verrichtungen ist gegen die ab 2026 gültige Leistungsverzeichnis-
  Fassung zu verifizieren, da Detail-Nummern sich verschieben können. Inhaltlich (welche Leistungen
  HKP sind) ist alles korrekt; nur die laufenden Nummern sind versionsabhängig.

**(c) AKI-Potenzialerhebung — ÄNDERN (Pflicht-Korrektur).** Die Pflicht zur Potenzialerhebung
(Beatmungsentwöhnungs-/Dekanülierungspotenzial, dokumentiert auf **Muster 62A**) ist korrekt benannt
und seit 01.07.2025 verbindlich (zuvor Soll). **Falsch ist das Intervall bzw. die „2-Jahres-Ausnahme":**

- Amtlich: Die Potenzialerhebung ist **mindestens alle 6 Monate** durchzuführen; **in Ausnahmefällen**
  (Negativbefund ohne Aussicht auf Besserung) genügt **einmal jährlich**.
- Die Dauerausnahme „ohne erneute Potenzialerhebung" greift erst, wenn **innerhalb eines
  Gesamt-Beobachtungszeitraums von mindestens 2 Jahren zweimal in Folge** dokumentiert wurde, dass
  Entwöhnung/Dekanülierung nicht erfolgen kann (G-BA AKI-RL).
- Verordnungsdauer: Erstverordnung bis 5 Wochen; Folgeverordnung max. 6 Monate; bei dauerhaft nicht
  möglicher Entwöhnung bis 12 Monate.

Die Plan-Formulierungen „**2-Jahres-Ausnahme**" (master-synthese §4) und „nach 2× dokumentiert kein
Potenzial → Folgeverordnung ohne erneute Erhebung" (qb3.md QB3.8.1) verkürzen das auf eine pauschale
2-Jahres-Regel und verschweigen das **6-Monats-Regelintervall**. Das ist fachlich missverständlich und
würde, falls in Nutzer-Hinweistext übernommen, falsche Sicherheit erzeugen.

→ **Vor Rollout korrigieren:** Wording auf „Potenzialerhebung grundsätzlich alle 6 Monate (Muster 62A);
jährlich nur bei dokumentiertem Negativbefund; vollständiger Verzicht erst nach 2× negativer Erhebung in
Folge über ≥ 2 Jahre" anpassen. Da der Readiness-Check ohnehin nur **Prozess/System** abfragt (nicht den
Einzelfall), reicht eine präzisere Hinweis-/Optionsformulierung; die Item-Logik selbst bleibt gültig.

**KLÄREN 3.c (s.c.-Insulin-Delegation):** Der QB3-Plan markiert selbst korrekt, dass s.c.-Injektion
(z. B. Insulin) ärztlich an angelernte Kräfte delegierbar sein kann, während Injektion/Infusion sonst
Vorbehaltsaufgabe der Pflegefachperson ist (HKP-RL Nr. 17/18). Diese Delegationsgrenze steuert die n.z.-
/Qualifikations-Logik (QB3.4.1) und ist vor Scharfschaltung fachlich/vertraglich zu fixieren.

**Quellen:** G-BA AKI-RL (2023-07-20, iK 2023-09-15) § 7; GKV-SV „Außerklinische Intensivpflege" + AKI-
Muster-62A; KBV AKI; gesund.bund.de; bvkm AKI-Ratgeber (2× in ≥ 2 J.); KBV/G-BA HKP-RL (Nr. 27a, GAF);
medi-suedwest.de (HKP-RL ab 12.12.2025); § 37/§ 37c SGB V.

---

## Punkt 4 — QB5 Fristen: Hygieneplan jährlich · § 71 (460 UE, 2 J. in 8-J.-Rahmenfrist) · § 53b (160 UE + 16 UE/Jahr)

**Behauptungen der Pläne:** Hygieneplan **jährlich** aktualisieren + jährliche Hygienebelehrung
(korrigiert die Wissensbasis-Annahme „2 Jahre"). § 71-Leitung: 460 UE + 2 Jahre einschlägige Tätigkeit
**innerhalb einer 8-Jahres-Rahmenfrist**. § 53b-Betreuungskräfte (1b): 160 UE Grundqualifikation +
**16 UE/Jahr** Pflichtfortbildung. 1b-Betreuungsleitung nach § 71 Abs. 1a mit ggf. anderen Schwellen.

### Verdikt: **GO** (alle vier Fristen amtlich bestätigt) · 2 KLÄREN

**Begründung — Frist für Frist extern verifiziert:**

| Frist | Plan | Extern bestätigt | Verdikt |
|---|---|---|---|
| Hygieneplan-Aktualisierung | jährlich | RKI-Rahmen-Hygieneplan amb. Pflege: „mindestens jährlich auf Aktualität prüfen, Datum dokumentieren" | **GO** |
| Hygienebelehrung/-schulung | mind. jährlich, dokumentiert | RKI-Rahmenplan: „mindestens 1×/Jahr, schriftlich dokumentiert" | **GO** |
| § 71-Leitung Weiterbildung | ≥ 460 Std | § 71 Abs. 3 SGB XI: Leitungs-Weiterbildung ≥ 460 Std | **GO** |
| § 71-Leitung Berufserfahrung | 2 J. in 8-J.-Rahmenfrist | § 71 SGB XI: „2 Jahre … innerhalb der letzten 8 Jahre" (Rahmenfrist beginnt 8 J. vor Bestellung) | **GO** |
| § 53b-Grundqualifikation (1b) | 160 UE | § 53b-Richtlinie GKV-SV: Grundqualifikation 160 Std | **GO** |
| § 53b-Pflichtfortbildung (1b) | 16 UE/Jahr | § 53b-Richtlinie: „jährlich mind. 16 Unterrichtsstunden" | **GO** |

Die Korrektur des Wissensbasis-Fehlers „2 Jahre Hygieneplan" → **12 Monate** ist fachlich richtig und
wichtig (der falsche 24-Monats-Wert hätte ein reales Defizit kaschiert).

**KLÄREN 4.a (§ 71-Check misst das Falsche — bereits im QB5-Plan als Befund markiert):** Der Plan weist
korrekt darauf hin, dass `staff_qualification_check._years_since(employment_date)` die **Betriebs-
zugehörigkeit** misst, nicht die **einschlägige Berufserfahrung in der 8-Jahres-Rahmenfrist**. Das ist
fachlich nicht deckungsgleich (jemand kann <2 J. im Betrieb sein, aber langjährig einschlägig erfahren —
und umgekehrt). Das ist ein **Code-/Datenmodell-Thema**, das die Fachabnahme kennen muss; für den
Inhalts-Rollout ist nur sicherzustellen, dass der Hinweistext nicht „2 Jahre im Betrieb" als Kriterium
suggeriert.

**KLÄREN 4.b (1b-Leitungsschwelle nicht = 460-UE-Pflegelogik):** § 71 Abs. 1a (Betreuungsdienste) stellt
**andere** Anforderungen an die verantwortliche Betreuungsleitung als § 71 Abs. 3 (Pflegedienst,
Pflegefachperson + 460 UE). Der Plan erkennt das und fordert prüfteil-spezifische Schwellen. **Wichtig
für die Fachabnahme:** Die exakte 1b-Leitungsqualifikation (insb. ob 460-UE-Leitungsweiterbildung
verlangt wird oder eine andere Eignung genügt) ist landes-/richtlinienspezifisch und muss vor dem 1b-
Scharfschalten gegen die gültige 1b-Fassung + Merkblatt § 71 Abs. 1a fixiert werden — sonst bewertet das
Tool 1b-Betreuungsleitungen mit zu harter Pflegelogik (vom Plan korrekt als Risiko benannt).

**KLÄREN 4.c (QB5-Bewertung ist binär, nicht A/B/C/D — Konsequenz für das Signal-Mapping):** Extern
bestätigt: QB5 (Prüfbogen B, einrichtungsbezogen) wird mit **„erfüllt / nicht erfüllt"** bewertet, nicht
mit der vierstufigen Skala. Der Seed setzt QB5 zu Recht auf `binaer`. Der QB5-Plan überführt jedes
ja/nein in ein 4-stufiges `signal {stark, teil, offen, n.z.}`. Das ist als **Readiness-Heuristik** sinnvoll
(differenzierter als erfüllt/nicht), darf aber in der Ergebnis-Kommunikation **nicht** als amtliche
QB5-Note dargestellt werden — der MD kennt hier nur erfüllt/nicht erfüllt. Empfehlung: `teil` und `offen`
zusammen klar als „voraussichtlich *nicht erfüllt* / noch nachzuschärfen" labeln. Nicht blockierend,
aber für die Output-Ehrlichkeit (Punkt 6) relevant.

**Quellen:** RKI/Länder-Rahmen-Hygieneplan ambulante Pflegedienste (verbraucherschutz.sachsen-anhalt.de
/ .thueringen.de / lzg.nrw.de); § 71 SGB XI (sozialgesetzbuch-sgb.de, buzer.de); GKV-SV § 53b-Richtlinie
(20221121); MD-Bund/vdek Merkblatt § 71 Abs. 1a; qm-praxis-pflege.de + AOK-GP (QB5 erfüllt/nicht erfüllt).

---

## Punkt 5 — QB2-Abgrenzung: Grundpflege ↔ Behandlungspflege (1a) und § 36/§ 45a (1b)

**Behauptungen der Pläne:** 1a: QB2 = vertraglich vereinbarte SGB-XI-Leistungen (Grundpflege/Betreuung),
QB3 = ärztlich verordnete Behandlungspflege (SGB V). Identische Verrichtung (Eincremen, Kompressions-
strümpfe, Hautinspektion vs. Wunde) kann je Rechtsgrund in QB2 *oder* QB3 fallen → Anti-Doppelzählung
über ein `offers_hkp`-Flag + Verordnungsfrage. 1b: QB2 = Betreuungs-/Entlastungsleistungen (§ 45a/§ 36),
**kein QB3**; Betreuungsdienst **beobachtet/meldet**, behandelt nicht.

### Verdikt: **GO** (mit KLÄREN zur ambivalenten Verrichtungs-Zuordnung)

**Begründung.**

1. **Rechtsgrund-Logik korrekt.** SGB XI (§ 36 Pflegesachleistung, § 45a Entlastungs-/Betreuungs-
   leistungen) vs. SGB V (§ 37 HKP) ist die zutreffende Trennlinie. Die Schwellenlogik „Hautbefund
   unterhalb Wundschwelle → QB2.2.3 (`hautbefund_verlaufsbogen`); Wunde + Verordnung → QB3.2
   (`wunddokumentation`)" ist fachlich sauber und vermeidet Doppelzählung.

2. **1b-Rollengrenze fachlich exakt.** Dass der Betreuungsdienst bei Ernährungs-/Hydrations-/
   Verwirrtheits-/Sicherheits-Auffälligkeiten **aufmerksam macht und meldet** (an Pflegedienst/Arzt/
   Angehörige), aber nicht pflegerisch/ärztlich interveniert, ist korrekt — und deckt sich mit dem
   amtlichen 1b-Destabilisierungs-D-Beispiel „in der Häuslichkeit keine ausreichenden Lebensmittel
   mehr" (Aufmerksam-machen-Pflicht, keine Behebungspflicht). Die Streichung jeder Behandlungspflege-
   Logik aus 1b ist richtig (§ 71 Abs. 1a / § 53b: keine examinierten Pflegefachkräfte).

3. **§ 45a-Inhalte korrekt zugeordnet.** Tagesstrukturierung, soziale Teilhabe, kognitive Förderung,
   Alltagsunterstützung, psychosoziales Wohlbefinden entsprechen dem Betreuungs-/Entlastungsauftrag.
   „Aktivierend statt ersetzend" ist die richtige QPR-1b-Kernunterscheidung.

**KLÄREN 5.a (ambivalente Verrichtungen — der heikelste Punkt, vom Plan selbst als R1 markiert):** Die
**konkrete** QB2/QB3-Zuordnung ambivalenter Tätigkeiten (Eincremen mit/ohne verordnete Salbe;
Kompressionsstrümpfe; Medikamentengabe = immer QB3) ist die einzige Stelle, an der eine fachjuristische
Validierung gegen das **amtliche QB3-Maßnahmenverzeichnis** unverzichtbar ist, bevor das HKP-Gating und
die Anti-Doppelzählung scharf gehen. Inhaltlich richtig angelegt, aber Detail-Zuordnung = Fachabnahme.

**KLÄREN 5.b (Verantwortungsabgrenzung Hilfsmittel):** Der Plan entschärft den amtlichen Wortlaut
„gewartet" (QB2.1.3) bewusst zu „sichtprüfen/melden", weil Wartung in der Häuslichkeit meist Sache von
Sanitätshaus/Verordnung ist. Fachlich plausibel, aber der **amtliche Item-Wortlaut** verlangt evtl. mehr
— bei der Abnahme gegen die finale Formulierung prüfen, damit das Tool nicht zu lasch wirkt.

**ÄNDERN 5.c (Mapping-Bugs — fachlich kritisch, Inhaltsebene):** Die Pläne (QB2 §4 + master-synthese §3)
weisen mehrere `item_template_map`-Fehlverdrahtungen aus, die **fachlich falsche Vorlagen** an Items
hängen — das ist kein reines Code-Thema, sondern verfälscht den fachlichen Output:
- `_MAP_1B`/QB2 verdrahtet Betreuungs-Items (Tagesstruktur/Teilhabe/Hauswirtschaft) auf
  **Gewaltschutz/Meldeprotokoll**-Vorlagen — inhaltlich grob falsch.
- `_MAP_1A["QB2.5.3"]` = `hautbefund_verlaufsbogen` (gehört zu QB2.2.3) statt Angehörigen-Vorlagen.
Diese Korrekturen gehören zwingend in die Vor-Rollout-Liste, weil sonst der Betreuungsdienst auf eine
Teilhabe-Frage ein Gewaltschutz-Dokument vorgeschlagen bekommt.

**Quellen:** § 36 SGB XI; § 45a SGB XI; § 37 SGB V; GKV-SV Leitfaden „Pflegerische Betreuungsmaßnahmen"
(§ 125-Projekt); qm-praxis-pflege.de + media4care (nur vereinbarte Leistungen werden geprüft); QB2-Plan
§3/§4; Seeds 1a/1b QB2.

---

## Punkt 6 — Signal-Stränge: Ergebnisqualität (QB1–3) vs. Schutz (QB4) vs. QM/Hygiene (QB5)

**Behauptung der Pläne:** Statt einer gemischten Gesamtnote drei getrennte Bereitschafts-Stränge —
Ergebnisqualität (QB1–QB3, A/B/C/D), Schutz (QB4, beschreibend), QM/Hygiene (QB5, einrichtungsbezogen);
D-Befunde als K.O. hervorheben.

### Verdikt: **GO** — entspricht exakt der amtlichen Bewertungsstruktur

**Begründung.** Die drei Stränge bilden **eins zu eins** die drei unterschiedlichen amtlichen
Bewertungsmodi ab — das ist nicht nur UX-sinnvoll, sondern fachlich zwingend, weil der MD diese Bereiche
**verschieden** bewertet:

- **QB1–QB3 → vierstufig A/B/C/D** (personenbezogen, Prüfbogen A) — bestätigt.
- **QB4 → beschreibend, keine Skala** (Prüfbogen A, aber unbenotet) — bestätigt (Punkt 2).
- **QB5 → erfüllt/nicht erfüllt** (einrichtungsbezogen, Prüfbogen B) — bestätigt (Punkt 4.c).

Eine **einzige gemischte Note** wäre fachlich falsch, weil sie inkommensurable Skalen (4-stufig +
beschreibend + binär) zusammenrührt. Die Trennung verfälscht die MD-Logik also **nicht**, sondern stellt
sie erst korrekt her. Auch die Hervorhebung von **D** (Defizit mit eingetretener negativer Folge) als
K.O./Sofort-Hinweis ist sachgerecht — D ist amtlich die schwerste Kategorie.

**Eine fachliche Präzisierung (KLÄREN 6.a), nicht blockierend:**
- Die Stränge laufen **nicht exakt entlang der QB-Grenzen**. Einzelne Seed-Items sind im falschen QB
  verortet und der Plan zieht sie über „Relevanz-Hinweise" in den fachlich richtigen Strang:
  - QB1.1.4 (Schweigepflicht/Einwilligung) → fachlich Datenschutz/QB5.6.4, nicht QB1-Ergebnisqualität.
  - QB1.3.1 (akuter medizinischer Notfall) + QB1.3.4 (Ereignisauswertung/CIRS) → fachlich QB5-
    organisatorisch, nicht personenbezogenes QA 1.3 (amtlich zielt QA 1.3 auf schleichende
    Destabilisierung, nicht den Akut-Notfall).
  - QB1.2.4 (Schmerz, 1a) → systematisches Schmerzassessment ist QB3.3; in 1b ganz streichen.
  Diese Umwidmungen sind **fachlich korrekt**, müssen aber in der Scoring-/Strang-Zuordnung konsequent
  umgesetzt werden, sonst zählt z. B. eine Datenschutz-Lücke fälschlich in die personenbezogene
  Ergebnisqualität. → Teil der Fachabnahme der Engine-Regeln.
- **Grenze der Aussagekraft transparent halten:** Die QPR-2026 wertet das **Fachgespräch gleichrangig**
  zur Dokumentenprüfung. Das Tool kann nur die Dokumenten-/Datenseite belegen; ein „stark" aus
  vorhandenen Dokumenten ist eine **Bereitschafts-Prognose**, keine Vorwegnahme der MD-Bewertung. Der
  QB5-Plan benennt das korrekt — diese Ehrlichkeit muss im Output stehen (kein Versprechen „Sie
  bestehen").

**Quellen:** qm-praxis-pflege.de (A/B/C/D für QB1–3; QB4 beschreibend; QB5 erfüllt/nicht erfüllt — alle
wörtlich verifiziert); AOK-GP QPR; MD-Bund (Prüfbogen A/B); interne Pläne QB1 §0, QB4 §0, QB5 §0.

---

## Zwingende Änderungen VOR dem Inhalts-Rollout

Diese Punkte sind fachlich blockierend bzw. sachlich falsch und müssen vor dem Scharfschalten der
Katalog-Inhalte korrigiert werden:

1. **AKI-Potenzialerhebung-Intervall (Punkt 3c — ÄNDERN).** „2-Jahres-Ausnahme" ist falsch.
   Korrekt: Regelintervall **6 Monate** (Muster 62A); jährlich nur bei dokumentiertem Negativbefund;
   vollständiger Verzicht erst nach **2× negativer Erhebung in Folge über ≥ 2 Jahre**. Wording in
   master-synthese §4 und qb3.md QB3.8.1 anpassen.

2. **QB1-Skalen aus Pflicht entfernen (Punkt 1 — GO, aber Seed ist noch falsch).** Die Seed-`help_text`/
   `evidence_hint` von QB1.2.1–1.2.4 verlangen weiterhin STRATIFY/Braden/MNA/BESD als Pflicht. Auf
   „offenkundig erkennen → in Planung berücksichtigen → aufzeigen → (1a) beraten" umstellen; Skalen nur
   als optionalen Stärke-Beleg. In 1b zusätzlich Schmerz-Item streichen.

3. **QB4 nicht benoten / nicht als Gap zählen (Punkt 2 — GO, aber Engine-Doppel-Bug offen).** Vor
   Rollout: `_derive_bewertungstyp` so, dass QB4/1b nicht auf `ABCD` durchfällt; freitext-/`erfasst`-
   `offen` nicht in `build_gaps` als Lücke. Sonst bewertet das Tool QB4/1b richtlinienwidrig.

4. **Mapping-Bugs `item_template_map` (Punkt 5c — ÄNDERN, Inhaltsebene).** `_MAP_1B`/QB2 (Gewaltschutz
   statt Betreuungsplan/-verlauf) und `_MAP_1A["QB2.5.3"]` (`hautbefund_verlaufsbogen` statt
   Angehörigen-Vorlagen) korrigieren; QB1.1.4 → `einwilligungsdokument` ergänzen (1a + 1b).

5. **Katalog-Code-Reconciliation QB5/1b (Punkt 4 — Voraussetzung).** YAML-Taxonomie (QB5.1–5.6) ↔
   Code-Maps (QB5.2=Hygiene, QB5.3.6, 1b unter QB3) re-mappen, sonst greift die Auto-Befüllung/das
   Gating fachlich ins Leere und Hygiene-/Leitungs-Logik landet am falschen Item.

6. **QB1.1.4 / QB1.3.1 / QB1.3.4 / Schmerz: Strang-Zuordnung (Punkt 6a).** Sicherstellen, dass diese
   fachlich umgewidmeten Items NICHT in den QB1-Ergebnisqualität-Score zählen, sondern in QB5/QB3.

---

## Offene Fragen für die menschliche Fachabnahme (KLÄREN-Sammlung)

1. **Primärquellen-Gegenlesen (1.a/1.b):** Exakten QB1-Wortlaut „ohne gesonderte Assessmentschritte" und
   die Seitenzitate an der **finalen MD-Primärfassung** Teil 1a/1b bestätigen; das tatsächliche
   **Fassungsdatum der 1b-Richtlinie** fixieren (intern widersprüchlich: 05.12.2025 vs. PDF-URL 2021-05).
2. **HKP-RL-Nummern (3.b):** Einzel-Nummern des Leistungsverzeichnisses gegen die ab 2026 gültige HKP-RL-
   Fassung (Änderung iK 12.12.2025) verifizieren — inhaltlich korrekt, Nummern versionsabhängig.
3. **s.c.-Insulin-Delegation (3.c):** Delegationsgrenze (Vorbehaltsaufgabe vs. an angelernte Kräfte
   delegierbar) fachlich/vertraglich fixieren — steuert QB3.4.1-Gating.
4. **§ 71-Berufserfahrung (4.a):** Datenmodell muss „2 J. einschlägig in 8-J.-Rahmenfrist" abbilden, nicht
   bloße Betriebszugehörigkeit; Hinweistext entsprechend.
5. **1b-Leitungsqualifikation § 71 Abs. 1a (4.b):** Exakte Schwelle der Betreuungsleitung gegen gültige
   1b-Fassung + Merkblatt fixieren; **nicht** die 460-UE-Pflegelogik auf 1b anwenden.
6. **QB5-Output-Semantik (4.c):** `teil/offen` klar als „voraussichtlich nicht erfüllt" kommunizieren
   (QB5 ist amtlich binär), keine Schein-Differenzierung als amtliche Note.
7. **Ambivalente QB2/QB3-Verrichtungen (5.a):** Fachjuristische Validierung der Zuordnung (Eincremen,
   Kompressionsstrümpfe etc.) gegen das amtliche QB3-Maßnahmenverzeichnis vor HKP-Gating.
8. **Hilfsmittel-Wortlaut „warten" (5.b):** Entschärfung „sichtprüfen/melden" gegen amtlichen Item-
   Wortlaut prüfen.
9. **Fachgespräch-Gleichrang (6.a):** Im Output transparent machen, dass das Tool nur die Dokumenten-/
   Datenseite belegt — Bereitschaft ≠ garantiertes Prüfergebnis.

---

## 8-Zeilen-Zusammenfassung

1. **GO — QB1-Skalen-Streichung (Punkt 1):** Richtig. Amtlich prüft QB1 offenkundige Risiken ohne Pflicht-Assessment; STRATIFY/Braden/MNA/BESD gehören nicht in QB1, § 53b-Kräfte (1b) dürfen keine Skalen — der Seed ist hier noch falsch und muss umgestellt werden.
2. **GO — QB4 nicht benotet (Punkt 2):** Mehrfach wörtlich bestätigt „beschreibend dargestellt"; Schutz-Strang statt Note ist korrekt. Engine-Doppel-Bug (QB4/1b → ABCD; `offen` als Gap) ist blockierend zu fixen.
3. **ÄNDERN — AKI-Potenzialerhebung (Punkt 3c):** Die „2-Jahres-Ausnahme" ist falsch; amtlich gilt 6-Monats-Regelintervall (Muster 62A), Verzicht erst nach 2× Negativbefund über ≥ 2 Jahre. Wording korrigieren.
4. **GO — HKP-RL/pHKP/Leistungs-Gating (Punkt 3a/b):** Nr. 27a + GAF-Wert und das n.z.-Gating korrekt; nur die laufenden Leistungs-Nummern gegen die HKP-RL-Fassung ab 12.12.2025 verifizieren.
5. **GO — QB5-Fristen (Punkt 4):** Hygieneplan + Belehrung jährlich, § 71 (460 UE / 2 J. in 8-J.-Rahmenfrist), § 53b (160 UE + 16 UE/Jahr) — alle vier extern bestätigt; § 71-Code misst aber Betriebszugehörigkeit statt Rahmenfrist (klären).
6. **GO — QB2/QB3- und § 36/§ 45a-Abgrenzung (Punkt 5):** Rechtsgrund-Logik und 1b-„beobachten/melden" korrekt; ambivalente Verrichtungen brauchen Fachabnahme; Mapping-Bugs (1b-QB2 → Gewaltschutz) sind fachlich falsch und vor Rollout zu fixen.
7. **GO — Signal-Stränge (Punkt 6):** Drei Stränge bilden exakt die drei amtlichen Modi ab (A/B/C/D · beschreibend · erfüllt/nicht erfüllt); eine Mischnote wäre falsch. Umgewidmete QB1-Items dürfen nicht in den QB1-Score zählen.
8. **Gesamt:** 5 von 6 Prüfpunkten **GO**; 1 echte Sach-**ÄNDERUNG** (AKI-Intervall). Zwingend vor Inhalts-Rollout: AKI-Wording, QB1-Seed-Entkernung, QB4-Engine-Fixes, QB2-Mapping-Bugs, QB5-Reconciliation. Fachabnahme der 9 KLÄREN-Punkte (v. a. Primärquellen 1a/1b + ambivalente HKP-Verrichtungen) durch Mensch erforderlich.
