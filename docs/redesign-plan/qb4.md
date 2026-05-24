# QB4 — Weitere personenbezogene Aspekte (1a UND 1b)

> Planungs-Agent QB4. Rahmen + Ausgabeformat: `docs/redesign-plan/00-uebersicht.md`.
> Vision: `docs/qpr-readiness-redesign-konzept.md`. NUR Plan, kein Code.

## 0. Fachliche Sonderstellung von QB4 (gilt für ALLES unten)

**QB4 wird nicht mit der A/B/C/D-Skala bewertet, sondern „beschreibend dargestellt".**
Die QPR-2026 führt für QB4 Qualitätsaspekte, die **„ausschließlich der Beratung/
Sensibilisierung dienen"** (Zusammenarbeit mit Angehörigen; Umgang mit Anzeichen von
Gewalt, Vernachlässigung, Unterversorgung). Der MD prüft zugleich, **ob Schutz-/Gewalt-
schutzkonzepte und FEM-Prozesse existieren und gelebt werden** — aber er vergibt dafür
keine Note (Quelle: qm-praxis-pflege.de, dmrz.de, MD-Bund; s. „Fachlicher Check"-Block).

Das hat drei harte Konsequenzen für das Redesign (decken die Tester-Befunde R3-Wolf,
R5-Nowak, R5-Vogt zu QB4 vollständig ab):

1. **QB4 ist KEIN Bewertungsbereich.** Items dürfen NICHT als „Lücke" zählen, nur weil sie
   unausgefüllt sind. Heutiges Verhalten (`build_gaps`, `readiness_service.py`) flaggt
   freitext-`offen` trotzdem als Gap → **Bug, hier mit-adressiert** (s. §Engine-Hinweise).
2. **Kein „erfüllt/offen"-Status** auf den beobachtungsnahen Items. Der heutige freitext-
   Status-Enum `{erfuellt, entfaellt, offen, nicht_zutreffend}` (`api/readiness.py`)
   erzwingt eine Selbst-Wertung, die hier fachlich falsch ist (Tester R3: „5× erfüllt"
   statt Notizen ist absurd). Der **Inhalt IST die Information** — gefragt ist *Beobachtung/
   Praxis*, nicht *Güte*.
3. **Zwei Item-Naturen in QB4 — sauber trennen:**
   - **Beobachtungs-/Beratungs-Items** (4.1 Angehörige, 4.2.4 Unterversorgung,
     4.4.1 Selbstbestimmung): reine **Informationserfassung** → Struktur-Häkchen
     (welche Praxis?) + optionale Freitext-Notiz. Kein Gefährdungs-Signal, kein Selbstvorwurf.
   - **Struktur-/Nachweis-Items** (4.2.1 Schulung, 4.2.2 Meldekette, 4.3.1–4.3.3 FEM-
     Rechtsgrundlage, 4.4.2 Schutzkonzept, 4.4.3 Schulung, 4.4.4 Anlaufstelle): hier gibt
     es eine **objektive Realität** („Konzept existiert ja/nein", „liegt ein Beschluss
     vor"). Diese erfassen wir als **faktische Bestandsaufnahme mit Vorlagen-Trigger** —
     aber das abgeleitete Signal speist eine **separate „Schutz-/Compliance"-Anzeige**,
     NICHT die benotete Ergebnisqualität-Ampel (QB1–QB3).

**Signal-Semantik in QB4 (Sonderfall):** Statt der vier Bereitschaftssignale verwenden
die Beobachtungs-Items intern `erfasst` (eine Praxis ist beschrieben) bzw. `n.z.`. Sie
zählen NIE als `offen`-Gap. Die Struktur-Items nutzen die normalen Signale
`stark | teil | offen`, aber gewichtet in den **Schutz-Strang** (s. Architektur-Hinweis),
nicht in die QB-Note. Vorschlag für den Architektur-Agenten: pro Option ein Feld
`signal_strang ∈ {ergebnisqualitaet, schutz, info}` ergänzen; QB4 setzt nur `schutz`/`info`.

**1a vs. 1b:** Die QB4-Itemstruktur ist in `qpr_2026_teil_1a.yaml` und `_1b.yaml`
**inhaltlich nahezu identisch** (4.1 Angehörige, 4.2 Gewalt/Vernachlässigung, 4.3 FEM,
4.4 Autonomie/Schutz). Unterschiede sind sprachlich (Pflege↔Betreuung, „versorgte"↔
„betreute Person") und im Eskalationspartner (1b nennt zusätzlich „Pflegedienst" als
Adressat, weil der Betreuungsdienst selbst keine Behandlungspflege erbringt). Pro Item
unten ist die 1b-Abweichung markiert mit **[1b]**. Wo nichts steht, gilt der Wortlaut für
beide Prüfteile gleich.

> **Latenter Bug für den Architektur-Agenten:** `seed_checklists.py::_derive_bewertungstyp`
> setzt `freitext` für **QB4 nur in 1a** und für **QB2 in 1b** — QB4/1b fällt durch auf den
> Default **`ABCD`**. Damit würde QB4 in 1b heute fälschlich benotet und als Lücke gezählt.
> Beim Rollout MUSS QB4/1b denselben „nicht bewerten"-Modus erhalten wie QB4/1a (bzw. den
> neuen `schutz/info`-Modus). Hier dokumentiert, da prüfteil-übergreifend relevant.

---

## QB4.1 — Zusammenarbeit mit Angehörigen und Bezugspersonen

### QB4.1.1 — Einbeziehung von Angehörigen/Bezugspersonen
- Amtlich heute: „Werden Angehörige und Bezugspersonen regelmäßig in die
  Versorgungsplanung und -kommunikation einbezogen?" (freitext) — **[1b]** „… in die
  **Betreuungsplanung** und Kommunikation …"
- NEU – objektive Frage(n): „Wie halten Sie den Austausch mit Angehörigen/Bezugspersonen
  fest?" (Beobachtung/Praxis — keine Güte-Frage)
- Optionen (fragenspezifisch, Mehrfachauswahl als Struktur-Häkchen):
   • Mit dokumentiertem Gesprächs-/Kommunikationsprotokoll je versorgter Person → signal: erfasst (Strang `info`) · aktion: nachweis:Angehörigen-Kommunikationsprotokoll in Mappe
   • Vermerke im Pflege-/Betreuungsbericht, ohne eigenes Protokoll → signal: erfasst · aktion: dokument:angehoerigen_kommunikationsprotokoll
   • Anlassbezogen telefonisch/mündlich, nicht durchgängig dokumentiert → signal: erfasst · aktion: dokument:angehoerigen_kommunikationsprotokoll + prozess:Kurz-Standard „wann/wie Angehörige einbinden"
   • Es gibt keine (erreichbaren) Angehörigen/Bezugspersonen bei dieser Klientel → signal: n.z. (dann Item ausgeblendet, kein Gap)
   • Freitext-Notiz (optional, immer sichtbar): „Besonderheiten der Angehörigenarbeit"
- Vernetzung: auto-befüllbar aus erzeugtem `angehoerigen_kommunikationsprotokoll`
  (Dokument existiert → Häkchen 1 vorbelegt, „belegt"-Rückkopplung); Bezugsperson-
  Stammdaten (QB1.1.3 Wünsche/Bezugspersonen) speisen, ob Angehörige vorhanden sind.
  Beantwortet inhaltlich QB1.4.3 (Einbezug in Planung) und QB2.5.3/1a bzw. QB2.5.3/1b
  (Angehörigen-Beratung) → keine Doppelerfassung. Leistungs-Relevanz: keine (immer
  relevant, außer „keine Angehörigen").
- Fachlicher Check: QPR-2026 QB4 = rein beratender/beschreibender Aspekt, **nicht
  benotet** (qm-praxis-pflege.de; MD-Bund). Daher KEIN Gefährdungs-Signal, kein „offen".
  Caveat: „regelmäßig" ist normativ — bewusst durch Praxis-Häkchen ersetzt (objektiv).
  Offene Frage Experten-Review: Soll der MD-Prüfer im Report eine Angehörigen-„Beschreibung"
  pro Stichproben-Person sehen? → ggf. später je-Person statt je-Org.
- Fehlende Vorlage? Nein — `angehoerigen_kommunikationsprotokoll` existiert (QB4-Template).

### QB4.1.2 — Anleitung/Schulung pflegender Angehöriger
- Amtlich heute: „Werden pflegende Angehörige bei Bedarf geschult und angeleitet?"
  (freitext) — **[1b]** „Werden pflegende und betreuende Angehörige bei Bedarf **angeleitet
  und beraten**?" (1b: Anleitung/Beratung, NICHT pflegerische Schulung)
- NEU – objektive Frage(n): „Wie gestalten Sie Anleitung/Beratung von Angehörigen, wenn
  Bedarf besteht?"
- Optionen (fragenspezifisch):
   • Mit dokumentiertem Anleitungsplan + Nachweis (beobachtet/unter Anleitung/selbstständig) → signal: erfasst · aktion: nachweis:Anleitungsplan in Mappe
   • Anleitung erfolgt, wird aber nur im Bericht vermerkt → signal: erfasst · aktion: dokument:anleitungsplan_angehoerige
   • Beratung situativ, kein strukturierter Plan → signal: erfasst · aktion: dokument:anleitungsplan_angehoerige + prozess:Anleitungsanlässe festlegen
   • Bislang kein Anleitungs-/Beratungsbedarf aufgetreten → signal: erfasst (Notiz)
   • Freitext-Notiz (optional): „typische Anleitungsthemen"
- Vernetzung: auto-befüllbar aus `anleitungsplan_angehoerige`; teilt Datengrundlage mit
  QB2.9.2/1a (Anleitung Angehörige) bzw. QB2.5.3/1b (Beratung) → vorbefüllen statt erneut
  fragen. Leistungs-Relevanz: stärker relevant, wenn Klientel von Angehörigen mitversorgt
  wird (aus Org-Profil/Leistungsspektrum ableitbar).
- Fachlicher Check: beratender QB4-Aspekt, nicht benotet. **[1b]**-Caveat: Betreuungsdienst
  leitet **keine Behandlungspflege** an — Vorlage muss betreuungsneutral bleiben
  (Alltag/Aktivierung/Entlastung), nicht klinisch. Anleitungsplan-Template ggf.
  prüfteil-sensibel rendern (vgl. R4-Befund „1a-Klinik in 1b").
- Fehlende Vorlage? Nein — `anleitungsplan_angehoerige` existiert (heute QB2-getaggt;
  Architektur-Agent: Mappe-Slot-Zuordnung für QB4-Kontext klären, Doppel-Nutzung erlaubt).

### QB4.1.3 — Umgang mit Konflikten/Belastungssituationen
- Amtlich heute: „Wird bei Konflikten oder belastenden Situationen zwischen Angehörigen und
  versorgter Person professionell reagiert?" (freitext) — **[1b]** „Wird bei Konflikten
  **innerhalb des sozialen Umfelds** der betreuten Person professionell gehandelt?"
- NEU – objektive Frage(n): „Wie gehen Sie vor, wenn es im Umfeld der versorgten Person zu
  Konflikten oder Überlastung kommt?"
- Optionen (fragenspezifisch):
   • Schriftlicher Leitfaden/Verfahrensanweisung für Konfliktsituationen vorhanden → signal: stark (Strang `schutz`) · aktion: nachweis:Verfahrensanweisung in Mappe
   • Konflikte werden dokumentiert (Gesprächsprotokoll) + an Leitung eskaliert → signal: teil · aktion: dokument:angehoerigen_kommunikationsprotokoll + prozess:Eskalationsweg festhalten
   • Reaktion erfahrungsbasiert im Team, ohne festen Ablauf → signal: offen · aktion: dokument:verfahrensanweisung_sop (Thema „Konflikt-/Deeskalation") + prozess:Ansprechpartner benennen
   • Freitext-Notiz (optional): „typische Konfliktlagen / Beispielfall"
- Vernetzung: speist die Schutz-Anzeige (nicht die QB-Note); verwandt mit QB4.4.4
  (Anlaufstelle bei Grenzverletzung) und QB5.6.1 (Beschwerdemanagement) — eine vorhandene
  Verfahrensanweisung/Beschwerdesystem kann Häkchen 1 vorbelegen. Eskalation an Leitung
  nutzt QB5.3 (verantwortliche Leitung).
- Fachlicher Check: beratender QB4-Aspekt. Deeskalation/Konfliktmanagement ist anerkannte
  Präventionssäule (vgl. Gewaltschutzkonzept-Prävention). Caveat: „professionell" durch
  „dokumentierter Ablauf + Eskalationsweg" objektiviert.
- Fehlende Vorlage? **Teilweise:** generische `verfahrensanweisung_sop` (Thema frei) deckt
  es ab, aber ein zielgerichteter **Deeskalations-/Konfliktleitfaden** (Anlässe, Gesprächs-
  führung, Eskalationsstufen, Doku) wäre passgenauer → **neue Template-Idee:
  `konflikt_deeskalation_leitfaden`** (KI, prüfteil-neutral).

---

## QB4.2 — Erkennen und Umgang mit Gewalt, Vernachlässigung, Unterversorgung

> Behebt direkt Tester-Befund R5-Vogt zu **Item 228 (QB4.2 / Suggestivfrage „Wie wurde
> reagiert?")**: die Beobachtungsfrage wird auf „Gab es Anzeichen? Ja/Nein/Unklar" gestellt
> und Freitext nur bei Ja/Unklar — KEINE vorausgesetzte Reaktion, KEIN Selbstvorwurf.

### QB4.2.1 — Schulung zur Erkennung von Gewalt/Vernachlässigung
- Amtlich heute: „Sind Mitarbeitende in der Erkennung von Anzeichen von Gewalt,
  Vernachlässigung oder Unterversorgung geschult?" (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „Wie ist das Thema Gewalt-/Vernachlässigungs-Erkennung bei
  Ihren Mitarbeitenden verankert?"
- Optionen (fragenspezifisch):
   • Pflichtschulung (mind. jährlich) mit Teilnahme-/Unterschriftenliste → signal: stark (Strang `schutz`) · aktion: nachweis:Fortbildungsnachweis in Mappe
   • Schulung erfolgt, aber unregelmäßig / ohne lückenlosen Nachweis → signal: teil · aktion: dokument:fortbildungsnachweis_register + prozess:jährlichen Turnus festlegen
   • Thema bislang nicht formal geschult → signal: offen · aktion: dokument:gewaltschutzkonzept (enthält Schulungskonzept) + dokument:fortbildungsnachweis_register
   • Freitext-Notiz (optional): „Schulungsinhalte/Anbieter"
- Vernetzung: auto-befüllbar aus **Mitarbeiterstamm/Fortbildungsdaten** (sobald
  Personalmodul Schulungen trackt → Häkchen + Fälligkeiten automatisch); teilt Nachweis
  mit QB4.4.3 (Schulung Machtmissbrauch) und QB5.2.2/5.2.3 (Fortbildungsplan/-nachweise).
  Eine Schulung „Gewaltschutz" kann beide Items zugleich belegen (Frage↔Frage-Inferenz).
- Fachlicher Check: Ab 7/2026 prüft der MD aktiv, ob **Gewaltschutz-Konzepte/-Prozesse
  existieren und gelebt** werden (MD-Bund; qm-praxis-pflege.de) — der Aspekt selbst bleibt
  unbenotet, ist aber sensibilisierungs-/nachweisrelevant. Caveat: kein Score → Signal nur
  in Schutz-Strang.
- Fehlende Vorlage? Nein direkt für Schulung — `gewaltschutzkonzept` (Schulungs-Abschnitt)
  + `fortbildungsnachweis_register` existieren. (Hinweis: `fortbildungsnachweis_register`
  ist im REGISTRY vorhanden, im `item_template_map` für QB4.2.1 bereits referenziert.)

### QB4.2.2 — Schriftliche Meldekette für Verdachtsfälle
- Amtlich heute: „Gibt es eine schriftlich festgelegte Meldekette für Verdachtsfälle von
  Gewalt oder Vernachlässigung?" (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „In welcher Form ist Ihre Meldekette für Gewalt-/Vernach-
  lässigungsverdacht festgehalten?"
- Optionen (fragenspezifisch):
   • Schriftlich im QM-Handbuch/Aushang, allen bekannt, mit Ansprechpartnern + externen Stellen → signal: stark (Strang `schutz`) · aktion: nachweis:Gewaltschutzkonzept/Meldekette in Mappe
   • Meldeweg existiert, aber nicht schriftlich/nicht allen zugänglich → signal: teil · aktion: dokument:gewaltschutzkonzept + prozess:Aushang + Teamkommunikation
   • Noch keine festgelegte Meldekette → signal: offen · aktion: dokument:gewaltschutzkonzept (definiert Meldekette + §47 SGB XI) + dokument:meldeprotokoll_gewalt
   • Freitext-Notiz (optional): „interne/externe Meldestellen"
- Vernetzung: auto-befüllbar aus erzeugtem `gewaltschutzkonzept` (Meldeketten-Abschnitt →
  Häkchen 1 + „belegt"); `meldeprotokoll_gewalt` = das passende Formular zum tatsächlichen
  Melden (verbindet zu 4.2.3). Org-Stammdaten (Leitung) speisen Konzept-Kopf + Ansprech-
  partner. Beantwortet teils QB4.4.4 (Anlaufstelle).
- Fachlicher Check: Meldekette inkl. **Meldepflicht nach § 47 Abs. 3 SGB XI** ggü.
  Kostenträger/Aufsicht; strafrechtlich relevante Fälle §§ 223 ff. StGB; Betreuungsgericht
  (Quelle: gewaltschutzkonzept-Prompt im Generator, fachlich abgesichert). Caveat: konkrete
  Aufsichtsbehörde ist landesrechtlich — Template fordert einrichtungsspezifische Prüfung.
- Fehlende Vorlage? Nein — `gewaltschutzkonzept` + `meldeprotokoll_gewalt` existieren (QB4).

### QB4.2.3 — Dokumentation und Meldung von Verdachtsfällen
- Amtlich heute: „Werden Verdachtsfälle dokumentiert und an zuständige Stellen gemeldet?"
  (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „Gab es im laufenden Zeitraum Verdachtsfälle — und wie wurde
  damit verfahren?" (Beobachtung; KEINE vorausgesetzte Reaktion)
   • Vorab-Abfrage: „Gab es Verdachtsfälle?" [Ja · Nein/keine · Unklar]
- Optionen (fragenspezifisch; Folge nur bei „Ja/Unklar"):
   • Ja → dokumentiert mit Meldeprotokoll + an zuständige Stelle gemeldet → signal: stark (Strang `schutz`) · aktion: nachweis:Meldeprotokoll in Mappe (lebender Nachweis)
   • Ja → wahrgenommen, aber (noch) nicht strukturiert dokumentiert/gemeldet → signal: offen · aktion: dokument:meldeprotokoll_gewalt + prozess:Meldekette anwenden (Verweis 4.2.2)
   • Nein/keine Verdachtsfälle im Zeitraum → signal: erfasst (Strang `info`, KEIN Gap) · aktion: — (Meldekette dennoch vorhalten, Verweis 4.2.2)
   • Unklar → signal: erfasst · aktion: prozess:Sensibilisierung + Verweis Schulung 4.2.1
   • Freitext-Notiz: nur bei Ja/Unklar sichtbar (Fallbeschreibung, anonymisiert)
- Vernetzung: **Ereignislog-Kandidat** — gemeldete Fälle als lebende Nachweise (analog
  Sturz/Beschwerde) an dieses Item koppeln (Konzept §Ereignislog). „Nein" darf NIE als
  Defizit erscheinen (zentrale Tester-Forderung). Setzt 4.2.2 (Meldekette) voraus.
- Fachlicher Check: dokumentierte, datierte Meldung; beschreibender QB4-Aspekt. Wichtig:
  „keine Vorfälle" ist ein **gutes, neutrales Ergebnis** — Framing darf keinen Verdacht
  unterstellen. Caveat: DSGVO — Fallnotizen sind hochsensibel; Freitext minimal/
  anonymisiert halten (Verweis Pre-Launch-DSGVO-Blocker).
- Fehlende Vorlage? Nein — `meldeprotokoll_gewalt` existiert (QB4).

### QB4.2.4 — Handeln bei Unterversorgung
- Amtlich heute: „Wird bei Unterversorgung (z. B. mangelnde Ernährung, unbehandelte
  Erkrankungen) aktiv gehandelt?" (freitext) — **[1b]** „Wird bei Unterversorgung **oder
  Vernachlässigung** aktiv gehandelt **und eskaliert**?" (1b nennt Eskalations-Adressaten
  zusätzlich „Pflegedienst", da Betreuungsdienst selbst nicht behandelt)
- NEU – objektive Frage(n): „Wie reagieren Sie, wenn Sie Anzeichen von Unterversorgung
  bemerken (z. B. mangelnde Ernährung, unbehandelte Beschwerden)?"
- Optionen (fragenspezifisch):
   • Fester Eskalationsweg: dokumentieren → Leitung → Arzt/Angehörige/Behörde informieren → signal: stark (Strang `schutz`) · aktion: nachweis:Verlaufs-/Kommunikationsnachweis in Mappe
   • Wir informieren situativ Arzt/Angehörige **[1b: Pflegedienst/Arzt/Angehörige]**, ohne festen Ablauf → signal: teil · aktion: dokument:arzt_kommunikationsblatt (1a) bzw. dokument:angehoerigen_kommunikationsprotokoll (1b) + prozess:Eskalationsschema
   • Kein festgelegtes Vorgehen für Unterversorgung → signal: offen · aktion: dokument:notfallplan (Eskalation) + prozess:Zuständigkeiten/Meldeweg festlegen
   • Freitext-Notiz (optional): „Beispiel einer eingeleiteten Maßnahme"
- Vernetzung: verwandt mit QB1.3 (Reaktion auf Destabilisierung) und QB1.2 (Ernährungs-/
  Dehydrationsrisiko) — vorhandener Notfall-/Eskalationsplan (QB1.3.1) belegt Häkchen 1.
  **[1b]** koppelt an Kooperation-Items QB1.3.3/1b (Pflegedienst/Arzt informieren).
- Fachlicher Check: beschreibender QB4-Aspekt, aber inhaltlich grenznah zur Garantenpflicht;
  Unterversorgung kann meldepflichtig sein (Verbindung 4.2.2/4.2.3). Caveat: bei **akuter
  Gefahr** Sofort-Eskalation — der Prozess-Hinweis muss das betonen, nicht nur Doku.
- Fehlende Vorlage? Nein direkt — `notfallplan` + `arzt_kommunikationsblatt` /
  `angehoerigen_kommunikationsprotokoll` decken Eskalation/Doku ab. (Item heute NICHT im
  `item_template_map` → Architektur-Agent: Mapping ergänzen.)

---

## QB4.3 — Freiheitsentziehende Maßnahmen (FEM)

> Sonderstellung: QB4 unbenotet, ABER FEM hat eine **harte rechtliche Realität**
> (§ 1831 BGB). Signale laufen in den Schutz-/Compliance-Strang. „Keine FEM" ist der
> **Idealzustand** und muss als positiver, neutraler Befund erfassbar sein (n.z. → kein Gap).

### QB4.3.1 — Rechtsgrundlage für FEM
- Amtlich heute: „Liegen für alle freiheitsentziehenden Maßnahmen rechtliche Grundlagen
  (Einwilligung oder Betreuungsbeschluss) vor?" (freitext) — **[1b]** kürzer: „… rechtliche
  Grundlagen vor?" (gleiche Bedeutung)
- NEU – objektive Frage(n): „Werden bei versorgten Personen freiheitsentziehende Maßnahmen
  angewandt — und auf welcher Grundlage?"
   • Vorab-Abfrage: „Kommen FEM vor?" [Nein, keine FEM · Ja · Unklar]
- Optionen (fragenspezifisch; Folge nur bei „Ja/Unklar"):
   • Nein, keine FEM → signal: n.z. (Strang `info`, KEIN Gap; positiver Befund) · aktion: — (FEM-Doku-Vorlage als Vorsorge anbieten, optional)
   • Ja → für jede FEM liegt richterlicher Beschluss bzw. wirksame Einwilligung vor, dokumentiert → signal: stark (Strang `schutz`) · aktion: nachweis:FEM-Dokumentation + Beschlüsse in Mappe
   • Ja → FEM werden angewandt, Rechtsgrundlage aber unvollständig/nicht durchgängig belegt → signal: offen · aktion: dokument:fem_dokumentation + prozess:Beschlüsse/Einwilligungen einholen & ablegen (DRINGEND, rechtlich)
   • Unklar, was als FEM zählt → signal: offen · aktion: dokument:fem_dokumentation + prozess:Sensibilisierung „Was ist eine FEM?" (Bettgitter, Gurte, Sedierung, Trickschlösser …)
- Vernetzung: `fem_dokumentation` (QB4-Template) ist Träger für Art, Dauer, Beschluss,
  Überprüfung; eine vorhandene FEM-Doku belegt Häkchen + speist 4.3.2/4.3.3. „Keine FEM"
  sperrt 4.3.2 und 4.3.3 (Frage↔Frage-Inferenz → beide n.z.).
- Fachlicher Check: **§ 1831 BGB** (Betreuungsrechtsreform 1.1.2023, ersetzt § 1906 a.F.) —
  FEM > 2 Tage / regelmäßig nur mit **Einwilligung des Betreuers/Bevollmächtigten UND
  Genehmigung des Betreuungsgerichts**; einwilligungsfähige Personen entscheiden selbst
  (Quellen: gesetze-im-internet.de § 1831 BGB; betreuungsrecht.de). Template referenziert
  § 1831 BGB bereits korrekt. Caveat: Im **rein ambulanten** Setting sind „echte" FEM
  selten/abgrenzungsschwer (unterbringungsähnlich); Sensibilisierung ist hier der Kernwert.
- Fehlende Vorlage? Nein — `fem_dokumentation` existiert (QB4). (Item heute nicht im
  `item_template_map` → ergänzen.)

### QB4.3.2 — Regelmäßige Überprüfung der Notwendigkeit
- Amtlich heute: „Werden freiheitsentziehende Maßnahmen regelmäßig auf ihre Notwendigkeit
  überprüft und dokumentiert?" (freitext) — **[1b]** ohne „und dokumentiert" im Wortlaut,
  gleiche Bedeutung.
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass laufende FEM weiterhin nötig
  sind?" (nur sichtbar, wenn 4.3.1 = „Ja")
- Optionen (fragenspezifisch):
   • Feste Überprüfungsintervalle, datiert dokumentiert (mit Beschluss-Befristung abgeglichen) → signal: stark (Strang `schutz`) · aktion: nachweis:FEM-Überprüfungsvermerke in Mappe
   • Überprüfung erfolgt anlassbezogen, nicht in festen Intervallen → signal: teil · aktion: dokument:fem_dokumentation (Überprüfungsteil) + prozess:Intervall festlegen
   • Keine geregelte Überprüfung → signal: offen · aktion: dokument:fem_dokumentation + prozess:Überprüfungsturnus + Befristung beachten
- Vernetzung: gesperrt/n.z. wenn 4.3.1 = „keine FEM"; nutzt dieselbe `fem_dokumentation`-
  Instanz wie 4.3.1/4.3.3 (eine Datengrundlage, Konsistenz).
- Fachlicher Check: Befristung & regelmäßige Überprüfung sind rechtlich/ethisch geboten
  (§ 1831 BGB, Verhältnismäßigkeit; geringstmögliche Einschränkung). Caveat: Intervall an
  gerichtliche Befristung koppeln.
- Fehlende Vorlage? Nein — `fem_dokumentation` deckt Überprüfung mit ab.

### QB4.3.3 — Prüfung von Alternativen zu FEM
- Amtlich heute: „Werden Alternativen zu freiheitsentziehenden Maßnahmen geprüft und
  dokumentiert?" (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „Wie gehen Sie vor, bevor eine FEM angewandt wird — welche
  Alternativen prüfen Sie?" (nur sichtbar, wenn 4.3.1 = „Ja/Unklar")
- Optionen (fragenspezifisch):
   • Dokumentierte Alternativenprüfung (z. B. Niederflurbett, Hüftprotektor, Sensormatte, Tagesstruktur) vor jeder FEM → signal: stark (Strang `schutz`) · aktion: nachweis:Alternativenprüfung in Mappe
   • Alternativen werden im Team besprochen, aber nicht schriftlich dokumentiert → signal: teil · aktion: dokument:fem_dokumentation (Alternativenteil) + prozess:Prüfung verschriftlichen
   • Keine systematische Alternativenprüfung → signal: offen · aktion: dokument:fem_dokumentation + prozess:Alternativen-Checkliste einführen
- Vernetzung: an `fem_dokumentation` gekoppelt; Grundsatz „geringstmögliche Einschränkung"
  verbindet zu 4.4.1 (Selbstbestimmung). n.z. wenn keine FEM.
- Fachlicher Check: Prinzip der geringstmöglichen Einschränkung / Subsidiarität von FEM ist
  anerkannter Standard (Werdenfelser Weg). Caveat: Alternativenkatalog sollte ambulante
  Spezifika abbilden (häusliches Umfeld, Angehörige als Akteure).
- Fehlende Vorlage? **Teilweise:** abgedeckt durch `fem_dokumentation`; eine eigenständige
  **Alternativen-Prüf-Checkliste (Werdenfelser-Logik)** wäre ein sinnvoller Zusatz →
  optionale Template-Idee `fem_alternativen_checkliste` (nice-to-have, kein Muss).

---

## QB4.4 — Autonomie, Selbstbestimmung und Schutz vor Übergriffen

### QB4.4.1 — Unterstützung der Selbstbestimmung
- Amtlich heute: „Wird die Selbstbestimmung der versorgten Person in Alltagsentscheidungen
  aktiv unterstützt?" (freitext) — **[1b]** „… der **betreuten** Person …" (sonst gleich)
- NEU – objektive Frage(n): „Wie ist die Selbstbestimmung der versorgten Person in Ihrer
  Praxis verankert?" (Beobachtung/Praxis)
- Optionen (fragenspezifisch):
   • Präferenzen/Wünsche dokumentiert + erkennbar in Planung umgesetzt (Wahlmöglichkeiten im Alltag) → signal: erfasst (Strang `info`) · aktion: nachweis:Biographie-/Anamnesebogen + Planung in Mappe
   • Wünsche werden berücksichtigt, aber nicht systematisch dokumentiert → signal: erfasst · aktion: prozess:Präferenzen in Anamnese/Planung aufnehmen (Verweis QB1.1.3)
   • Freitext-Notiz (optional): „wie Wahlmöglichkeiten konkret aussehen"
- Vernetzung: auto-befüllbar aus QB1.1.3 (Wünsche/Gewohnheiten dokumentiert) und
  Pflege-/Betreuungsplanung → KEINE Doppelerfassung; Selbstbestimmung ist Querschnitt zu
  4.3 (FEM als Eingriff in Autonomie). Leistungs-Relevanz: immer relevant.
- Fachlicher Check: Personenzentrierung/Autonomie = Leitprinzip QPR-2026 („Erleben &
  Versorgungszustand der Person", Fachgrundlagen §5). Beschreibender Aspekt, nicht benotet.
  Caveat: stark biografieabhängig — bewusst als Praxis-Beschreibung, nicht als Note.
- Fehlende Vorlage? Nein — Anamnese/Biographie/Planung (QB1) tragen die Information; kein
  eigenes QB4-Dokument nötig.

### QB4.4.2 — Schutzkonzept gegen sexuelle Übergriffe und Machtmissbrauch
- Amtlich heute: „Existiert ein schriftlich verankertes Schutzkonzept gegen sexuelle
  Übergriffe und Machtmissbrauch?" (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „In welcher Form ist Ihr Schutzkonzept gegen Übergriffe/
  Machtmissbrauch festgehalten?"
- Optionen (fragenspezifisch):
   • Schriftliches Schutzkonzept im QM-Handbuch, allen bekannt → signal: stark (Strang `schutz`) · aktion: nachweis:Schutz-/Gewaltschutzkonzept in Mappe
   • Einzelne Regelungen vorhanden, aber kein zusammenhängendes Konzept → signal: teil · aktion: dokument:gewaltschutzkonzept + prozess:zu Schutzkonzept zusammenführen
   • Noch kein Schutzkonzept → signal: offen · aktion: dokument:gewaltschutzkonzept (deckt Leitbild/Prävention/Meldekette/Schulung/Nachsorge) + Kurzanleitung
   • Freitext-Notiz (optional): „besondere Regelungen (z. B. Einzeleinsatz-Schutz)"
- Vernetzung: auto-befüllbar aus erzeugtem `gewaltschutzkonzept` (deckt sexuelle Übergriffe/
  Machtmissbrauch als Teil ab → Häkchen + „belegt"); teilt Konzept mit 4.2.2 (Meldekette);
  Org-Stammdaten (Leitung) → Konzept-Kopf.
- Fachlicher Check: Ab 7/2026 prüft MD aktiv Existenz + Umsetzung von Schutzkonzepten
  (MD-Bund; qm-praxis-pflege.de) → **stärker gewichteter QB4-Aspekt**, dennoch unbenotet
  (Schutz-Strang). Caveat: „Schutz vor sexuellen Übergriffen/Machtmissbrauch" ist enger als
  das allgemeine Gewaltschutzkonzept — derzeit decken wir es über `gewaltschutzkonzept` ab.
- Fehlende Vorlage? **Grenzfall:** `gewaltschutzkonzept` enthält die Bausteine, ist aber als
  „Gewaltschutz" betitelt. Optionale Template-Idee: eigenes **`schutzkonzept_uebergriffe`**
  ODER (schlanker) einen **Konzept-Baustein „Schutz vor sexualisierter Gewalt/
  Machtmissbrauch"** in `gewaltschutzkonzept` ergänzen + Titel/Scope erweitern. Empfehlung:
  Baustein erweitern statt zweites Konzept (vermeidet Doppelpflege; Single-Source).

### QB4.4.3 — Schulung zu Machtmissbrauch und professionellen Grenzen
- Amtlich heute: „Sind Mitarbeitende zum Thema Machtmissbrauch und professionelle Grenzen
  geschult?" (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „Wie ist das Thema professionelle Nähe/Distanz und
  Machtmissbrauch bei Ihren Mitarbeitenden verankert?"
- Optionen (fragenspezifisch):
   • Regelmäßige Schulung mit Nachweis (Teilnahmeliste) → signal: stark (Strang `schutz`) · aktion: nachweis:Fortbildungsnachweis in Mappe
   • Thema in Einarbeitung/Teamgesprächen, aber kein formaler Schulungsnachweis → signal: teil · aktion: dokument:fortbildungsnachweis_register + prozess:Turnus festlegen
   • Bislang nicht formal geschult → signal: offen · aktion: dokument:gewaltschutzkonzept (Schulungskonzept) + dokument:fortbildungsnachweis_register
   • Freitext-Notiz (optional): „Schulungsformat/Anbieter"
- Vernetzung: **Frage↔Frage-Inferenz** mit QB4.2.1 (Gewalt-Erkennungs-Schulung) und QB5.2.2/
  5.2.3 — eine kombinierte Schulung „Gewaltschutz & Grenzen" belegt mehrere Items;
  auto-befüllbar aus Mitarbeiter-/Fortbildungsstamm.
- Fachlicher Check: professionelle Nähe-Distanz/Machtgefälle = anerkannter Schutz-Baustein.
  Beschreibend, unbenotet, Schutz-Strang. Caveat: keine Doppelzählung mit 4.2.1 — beide aus
  einem Schulungsnachweis bedienbar.
- Fehlende Vorlage? Nein — `gewaltschutzkonzept` + `fortbildungsnachweis_register`.

### QB4.4.4 — Bekannte Anlaufstelle bei Grenzverletzungen
- Amtlich heute: „Ist bekannt, an wen sich Mitarbeitende bei Beobachtung von Grenz-
  verletzungen wenden können?" (freitext) — Wortlaut 1a=1b identisch.
- NEU – objektive Frage(n): „Wie ist geregelt, an wen sich Mitarbeitende bei beobachteten
  Grenzverletzungen wenden?"
- Optionen (fragenspezifisch):
   • Interne + externe Ansprechpartner schriftlich benannt + ausgehängt/zugänglich → signal: stark (Strang `schutz`) · aktion: nachweis:Ansprechpartner-Verzeichnis/Aushang in Mappe
   • Intern bekannt (Leitung), aber nicht schriftlich/keine externe Stelle benannt → signal: teil · aktion: dokument:gewaltschutzkonzept (Meldekette/Ansprechpartner) + prozess:externe Stelle ergänzen + Aushang
   • Nicht klar geregelt → signal: offen · aktion: dokument:gewaltschutzkonzept + prozess:Ansprechpartner intern/extern festlegen
   • Freitext-Notiz (optional): „benannte Stellen"
- Vernetzung: deckungsgleich mit Meldeketten-Daten aus 4.2.2 / Schutzkonzept 4.4.2 → aus
  vorhandenem `gewaltschutzkonzept` vorbelegbar; verbindet zu QB5.3 (Leitung) als interne
  Eskalationsinstanz und QB5.6.1 (Beschwerdesystem).
- Fachlicher Check: niederschwellige, bekannte Anlaufstelle ist Kernbaustein gelebter
  Schutzkultur (Whistleblowing-/Vertrauensstelle). Beschreibend, Schutz-Strang. Caveat:
  externe Stelle (z. B. Pflege-/Heimaufsicht, Beratungsstellen) ist landesspezifisch.
- Fehlende Vorlage? **Klein:** über `gewaltschutzkonzept`-Meldekette abgedeckt; ein
  einseitiger **Aushang „Ansprechpartner bei Grenzverletzungen/Gewaltverdacht"** (intern/
  extern, auch für Klienten/Angehörige sichtbar) wäre ein nützliches Mikro-Template →
  optionale Idee `aushang_ansprechpartner_schutz` (nice-to-have).

---

## Zusammenfassung QB4

- **Items gesamt: 14 je Prüfteil** (1a und 1b strukturell identisch: 4.1 ×3, 4.2 ×4,
  4.3 ×3, 4.4 ×4) → in Summe 14 Item-Einheiten, je mit 1a/1b-Wortlautvariante. Heutiges
  `item_template_map` deckt nur 4.1.1–4.2.3 (6 Items) ab → **Mapping für 4.2.4, 4.3.1–4.3.3,
  4.4.1–4.4.4 ergänzen** (alle Vorlagen existieren bereits, s. u.).
- **Neue/erweiterte Vorlagen nötig (klein, überwiegend optional):**
  1. `konflikt_deeskalation_leitfaden` (QB4.1.3) — sinnvoll, KI, prüfteil-neutral.
  2. Schutzkonzept-Erweiterung: Baustein „Schutz vor sexualisierter Gewalt/Machtmissbrauch"
     in `gewaltschutzkonzept` (QB4.4.2) + Titel/Scope erweitern — **empfohlen** (statt
     zweitem Konzept).
  3. `fem_alternativen_checkliste` (QB4.3.3) — optional (Werdenfelser-Logik).
  4. `aushang_ansprechpartner_schutz` (QB4.4.4) — optional, Mikro-Template.
  Alles andere ist mit bestehenden Vorlagen abgedeckt (`angehoerigen_kommunikations-
  protokoll`, `anleitungsplan_angehoerige`, `gewaltschutzkonzept`, `meldeprotokoll_gewalt`,
  `fem_dokumentation`, `fortbildungsnachweis_register`, `notfallplan`, `arzt_kommunikations-
  blatt`).
- **Größte fachliche/technische Risiken:**
  1. **QB4 darf nicht benotet werden** und **darf nicht als Gap zählen** — heute tut es das
     (freitext-`offen` in `build_gaps`; zusätzlich QB4/1b fällt durch auf `ABCD` in
     `_derive_bewertungstyp` → Doppel-Bug). **Pflicht-Fix beim Rollout** (Architektur-Agent).
  2. **Fehlender semantischer Beobachtungs-Status:** `freitext`-Enum kennt kein
     `erfasst/beobachtet` → Tester-422. Neuer Status `erfasst` (+ `n.z.`) nötig; QB4-Inhalt
     = Information, nicht Wertung.
  3. **Zwei Signal-Stränge:** Schutz-/Compliance-Items (Schulung, Meldekette, FEM,
     Schutzkonzept) dürfen die benotete QB1–QB3-Ampel NICHT mischen (vgl. R3-Osei „Ampel
     mischt Skalen"). Vorschlag `signal_strang` (ergebnisqualitaet/schutz/info).
  4. **DSGVO:** Verdachts-/FEM-Freitexte sind hochsensibel — Minimal-/anonymisierte
     Erfassung (Pre-Launch-DSGVO-Blocker beachten).
  5. **1b-Klinik-Kontamination:** Anleitungs-/Eskalations-Vorlagen prüfteil-neutral halten
     (vgl. R4-Befund).

## HEART-/Mehrwert-Hypothese

QB4 ist heute der frustrierendste Bereich: beratende Freitext-Fragen erscheinen als rote
„Lücken", ein ehrliches „keine Gewaltvorfälle / keine FEM" wird zum Defizit umgedeutet, und
für reine Beobachtung gibt es keinen passenden Status (Tester R3/R5: „fachlich absurd").
Das Redesign dreht das um:

- **Happiness/Trust:** QB4 fühlt sich an wie ein **geführtes Schutz-Gespräch**, nicht wie
  eine Prüfung mit Durchfall-Note. „Keine Vorfälle/keine FEM" ist sichtbar ein **guter,
  neutraler Befund** — kein roter Eintrag, kein Schuldgefühl.
- **Task-Success:** Jede beschriebene Praxis erzeugt sofort einen konkreten Nachweis
  (Schutzkonzept, Meldeprotokoll, FEM-Doku, Ansprechpartner-Aushang) in der Mappe — genau
  die Belege, die der MD ab 7/2026 zu Schutzkonzepten **aktiv sehen will**.
- **Ehrlichere Daten:** Weil keine Option ein Schuldeingeständnis ist (Beobachtung statt
  Wertung; „gab es Anzeichen?" statt „wie haben Sie reagiert?"), beschreiben Dienste ihre
  echte Praxis — und das System leitet treffsicher die richtige Vorlage/den Prozess ab,
  ohne falsche Sicherheit oder falschen Alarm.
- **Vernetzungs-Mehrwert:** Schulungsnachweise, Meldekette und Schutzkonzept werden EINMAL
  erfasst und belegen mehrere QB4-Items zugleich (Frage↔Frage-Inferenz) sowie QB5.2 —
  spürbar weniger Aufwand bei wachsender Vollständigkeit.

---

### Quellen (Experten-Check, knapp)
- MD-Bund — QPR ambulante Pflege (Veröffentlichung 19.05.2025, gültig ab 01.07.2026):
  https://md-bund.de/themen/pflegequalitaet/qualitaetspruefungen-ambulante-pflege.html
- qm-praxis-pflege.de — „Neue QPR ambulant ab 2026 im Fokus" (QB4 wird **nicht mit Skala
  bewertet, sondern beschreibend dargestellt**): https://www.qm-praxis-pflege.de/neue-qpr-ambulant-ab-2026-im-fokus/
- dmrz.de — QPR für Betreuungsdienste ab Juli 2026 (QB4 = beratend/sensibilisierend, 1b):
  https://www.dmrz.de/blog/betreuungsdienste-neue-qualitaetspruefungs-richtlinien-des-md-ab-juli-2026
- § 1831 BGB (Freiheitsentziehende Unterbringung/Maßnahmen, seit Betreuungsrechtsreform
  01.01.2023): https://www.gesetze-im-internet.de/bgb/__1831.html ·
  https://www.betreuungsrecht.de/freiheitsentziehende-masnahmen/
- Rechtsanker im bestehenden `gewaltschutzkonzept`-Template (verifiziert): § 1831 BGB,
  §§ 223 ff. StGB, § 47 Abs. 3 SGB XI (Meldepflicht ggü. Kostenträger/Aufsicht).
