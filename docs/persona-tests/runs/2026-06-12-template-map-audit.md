# Audit: Pflicht → Generator-Vorlage (atlas_template_map.py)

**Datum:** 2026-06-12 · **Auftrag:** Lucas — „bei jeder einzelnen Pflicht nachschauen, ob die passende Vorlage wirklich die richtige ist und das Problem löst, nicht doppelt ist"
**Quellen:** `apps/backend/app/services/atlas_template_map.py` (133 GENERATOR_VORLAGEN, 126 BESCHAFFUNG), `apps/backend/atlas/pflichten/**/*.yaml` (335 Pflichten), `apps/backend/app/services/document_generator.py` (53 Templates, `_ONLY_1A`/`_ONLY_1B`), Template-Dateien unter `app/templates/dokumente/`. Nur gelesen, nichts geändert.

**Methodik:** Vollständiger programmatischer Join (Pflicht-Titel/`pflicht.art`/`beschreibung`/`nachweis`/`geltungsbereich` × Template-id/doc_type/description) + fachliche Einzelbewertung aller 133 Generator-Einträge; 1a/1b-Kreuzcheck gegen `_ONLY_1A`/`_ONLY_1B` und den API-Filter in `app/api/cockpit_atlas.py:454-475`; alle 126 BESCHAFFUNG-Einträge gesichtet, ~25 vertieft. Strittige Templates im Quelltext geprüft (`einwilligungsdokument`, `medikamentenplan`, `aufnahmebogen`).

---

## 1. Zähl-Übersicht

| Kategorie | Anzahl | Anteil |
|---|---|---|
| **PASST** (fachlich tragfähig, inkl. „weich passend") | **108 / 133** | 81 % |
| **FRAGWÜRDIG** (Teilabdeckung, falsche Priorität, treffenderes Template existiert/fehlt) | **21 / 133** | 16 % |
| **FALSCH** (Template löst die Pflicht nicht oder widerspricht ihr / läuft für die Zielgruppe ins Leere) | **4 / 133** | 3 % |
| davon **Schein-Compliance-Verdacht** (Overlay über FALSCH/FRAGWÜRDIG) | **9** | — |
| BESCHAFFUNG: plausibel | 122 / 126 | 97 % |
| BESCHAFFUNG: Befund/Hinweis | 4 / 126 | 3 % |

Keine doppelten Dict-Keys, keine ID gleichzeitig in beiden Dicts, alle Template-Keys existieren in der Registry, alle Pflicht-IDs im Atlas. Die Struktur ist sauber — die Befunde sind rein fachlich.

**Wichtigster Systembefund vorab:** Der API-Filter (cockpit_atlas.py:464-468) blendet Vorlagen aus, die für den Org-Prüfteil nicht verfügbar sind. Das verhindert zwar die *Generierung* falscher Dokumente, erzeugt aber **stille Leerstellen**: Wenn alle Templates einer Pflicht für den Prüfteil der Org gesperrt sind, sieht die Org weder Vorlage noch Beschaffungs-Hinweis — die Pflicht wirkt wie „Lücke", obwohl die Map einen Eintrag hat (Fälle #3, #4 unten).

---

## 2. Nicht-PASST-Fälle (nach Schwere sortiert)

### 2a. FALSCH mit Schein-Compliance-Verdacht

| # | pflicht_id | Pflicht (kurz) | aktuelles Template | Problem | Vorschlag |
|---|---|---|---|---|---|
| 1 | `dsgvo-art9-einwilligung-gesundheitsdaten` | Rechtsgrundlage Gesundheitsdaten = Art. 9 II lit. h, **nicht** Einwilligung | `einwilligungsdokument` | Das Template widerspricht dem Pflichtinhalt: Die Pflicht sagt ausdrücklich „Eine Einwilligung zu verlangen ist in der Regel falsch" (widerrufbar → Versorgungsrisiko). Nachweis lt. Pflicht = VVT-Eintrag + Art.-13-Information. Wer hier das Einwilligungsdokument generiert, dokumentiert genau die falsche Rechtsgrundlage — ein Datenschutz-Auditor/MD wertet das als Fehler. | → `datenschutzkonzept` (enthält VVT-Tabelle); Patienteninformation Art. 13 ggf. als eigenes Template (Lücke) |
| 2 | `pflegeberatung-37-3-sgbxi` | Beratungseinsatz § 37 Abs. 3 SGB XI | `beratungsprotokoll_risiken` | Nachweis lt. Pflicht ist der **GKV-SV-Beratungsbogen** (bundeseinheitliches Formular, Voraussetzung der Bestätigung an die Pflegekasse). Ein internes „Beratungs- und Hinweisprotokoll (Risiken)" (gebaut für QB1.2/1.3-Risikoberatung) ersetzt ihn nicht — Kasse/MD akzeptieren das interne Protokoll nicht als § 37.3-Nachweis. Klassisches Schein-Compliance-Risiko. | → BESCHAFFUNG `extern` (offizielles GKV-SV-Formular) oder dediziertes Template `beratungsbogen_37_3` (Lücke); `beratungsprotokoll_risiken` allenfalls als Zusatz |

### 2b. FALSCH (tote bzw. fachlich verfehlte Zuordnung)

| # | pflicht_id | Pflicht (kurz) | aktuelles Template | Problem | Vorschlag |
|---|---|---|---|---|---|
| 3 | `mdqpr-1b-dnqp-aktueller-stand-des-wissens-expertenstandards-empfehlun` | **1b**: Stand des Wissens/Expertenstandards als Prüfgrundlage | `leitlinien_nutzungsnachweis` (einziges Template) | Template steht in `_ONLY_1A_EXPLICIT` → für 1b-Orgs (die Zielgruppe dieser 1b-Pflicht!) wird es gefiltert; die Pflicht zeigt dann **gar keine** Vorlage. Einzige Map-Zuordnung, die komplett ins Leere läuft. | → `betreuungsplanung_1b` (strukturiertes Assessment→Planung ist der Kern der Pflicht) oder 1b-fähige Variante des Nutzungsnachweises; sonst ehrliche Lücke |
| 4 | `tagespflege-bewegungs-und-beschaeftigungsangebot` | Tagespflege: § 43b-Konzept + Personalstellen + Tagesdoku Aktivierung | `betreuungsplanung_1b`, `betreuungsverlaufsdokumentation` (beide ONLY_1B) | Doppelter Mismatch: (a) Tagespflege ist teilstationär — eine Tagespflege-Org läuft im Cockpit als Prüfteil 1a, beide ONLY_1B-Templates werden gefiltert → leere Anzeige. (b) §-Ebene falsch: Templates sind für § 36-Betreuungsdienste gebaut, die Pflicht verlangt ein § 43b-Betreuungs-/Aktivierungskonzept. | Kurzfristig `verfahrensanweisung_sop` (Konzept) + `leistungsnachweis` (Tagesdoku); sauber: eigenes § 43b-Template — Lücke |

### 2c. FRAGWÜRDIG mit Schein-Compliance-Tendenz

| # | pflicht_id | Pflicht (kurz) | aktuelles Template | Problem | Vorschlag |
|---|---|---|---|---|---|
| 5–8 | `btm-dokumentation-haeuslich`, `btm-dokumentation-laufend`, `btmvv-aufbewahrung-dokumentation`, `btmvv-§14-nachweisfuehrung-ambulant` | BtM: lückenlose Nachweisführung (Bestand, **Restmenge**, Zu-/Abgang, Verbleib) | `medikamentenplan` | Template geprüft: nur Gabe-Abzeichnung + ein BtMVV-Hinweissatz; **keine Bestands-/Restmengen-Spalten**, keine Zu-/Abgangsführung. Ein Dienst, der den generierten Medikamentenplan für „BtM-Doku erledigt" hält, fällt bei MD-/Apotheker-/Polizei-Kontrolle durch. | BtM-Karteikarte/Bestandsblatt als eigenes Template — **Lücke** (wichtigste Template-Neuanlage dieses Audits); `medikamentenplan` nur als Zweitvorlage |
| 9 | `pflegekammer-mitgliedschaft-fortbildung-rlp` | Kammer-Pflichtmitgliedschaft + 40-Punkte-Nachweis (RLP) | `fortbildungsplan` | Nachweise (Mitgliedsbescheinigung, Punkte-Zertifikate) stellt die **Kammer/Anbieter** aus — interner Plan belegt nichts davon. Gleiches Muster wie `masernschutz-nachweis` (korrekt extern). | → BESCHAFFUNG `extern`; Fortbildungsplan höchstens unterstützend |
| 10 | `berufsordnung-pflege-kammer` | Kammer-Berufspflichten NRW (Fortbildung, Meldungen) | `fortbildungsplan` | dito — Nachweise/Meldebestätigungen kommen von der Kammer. | → BESCHAFFUNG `extern` |
| 11 | `rolle-inhaber-traegerverantwortung` | Zuverlässigkeit + wirtschaftliche Leistungsfähigkeit des Trägers | `organigramm` | Trägerakte besteht aus Führungszeugnis, Unbedenklichkeits-/Bonitätsbescheinigungen (alles Dritte). Ein Organigramm „belegt" hier nichts — suggeriert aber Erledigung. | → BESCHAFFUNG `extern`; Organigramm allenfalls Beigabe |

### 2d. FRAGWÜRDIG (Teilabdeckung / Spezifität / Konsistenz)

| # | pflicht_id | Pflicht (kurz) | aktuelles Template | Problem | Vorschlag |
|---|---|---|---|---|---|
| 12 | `bgb-§630e-aufklaerung-einwilligung` | Aufklärung + Einwilligung vor pflegerischen **Maßnahmen** | `einwilligungsdokument`, `beratungsprotokoll_risiken` | Template geprüft: `einwilligungsdokument` deckt nur Datenverarbeitung/Schweigepflicht — keine § 630e-Maßnahmen-Aufklärung. Erstplatzierung führt in die Irre. | `beratungsprotokoll_risiken` an Position 1; Aufklärungs-/Einwilligungsbogen „Maßnahmen" fehlt (Lücke) |
| 13 | `agg-beschwerdestelle-§13` | AGG-Stelle **benennen + bekanntmachen** (art=bestellung) | `beschwerdeformular` | Nachweis = Bestellungsschreiben + Aushang. Formular ist Beiwerk, erfüllt die Benennungs-/Bekanntmachungspflicht nicht. | Bestellungs-/Aushang-Vorlage fehlt (Lücke; Aushang-Variante existiert im Variants-System) |
| 14 | `rolle-agg-beschwerdestelle-§13` | dito (Duplikat-Pflicht) | `beschwerdeformular` | dito | dito — beide konsistent behandeln |
| 15 | `mdqpr-rahmenvertrag-75-10-schriftliche-regelungen-fuer-den-umgang` | Schriftliche Regelungen med./nichtmed. **Notfälle** (RV § 132l) | `verfahrensanweisung_sop`, `qualifikationsmatrix` | Spezifität: genau dafür existiert `notfallplan` („Notfall- und Eskalationsplan"); `qualifikationsmatrix` ist themenfremd. | → `notfallplan` (+ `aki_risikoplan` für Beatmungs-/Trachealkanülen-Szenarien), SOP optional |
| 16 | `mdqpr-sgb-v-37-37-abs-1-satz-1-sgb-v-haeusliche-krankenpflege-durc` | HKP „durch **geeignete** Pflegekräfte" (Eignungs-Sockel) | `behandlungspflege_leistungsnachweis` | Leistungsnachweis belegt Durchführung, nicht Eignung/Qualifikation. | → `qualifikationsmatrix` (primär), Leistungsnachweis ergänzend |
| 17 | `mdqpr-sgb-v-92-haeusliche-krankenpflege-richtlinie-hkp-rl-des-g-ba` | HKP-RL Nr. 27a **pHKP** inkl. ärztl. Behandlungsplan | `behandlungspflege_leistungsnachweis`, `leitlinien_checkliste_hkp` | Pflichtkern ist der pHKP-Behandlungsplan als Verordnungsbestandteil — das spezifische Template ist `phkp_aufnahmedokumentation` (erfasst Behandlungsplan). | `phkp_aufnahmedokumentation` ergänzen/voranstellen |
| 18 | `mdqpr-sgb-v-4-hkp-richtlinie-leistungsverzeichnis-nr-27a-psychiatr` | pHKP: Maßnahmen zur **Krisenbewältigung** als Kernleistung | `phkp_aufnahmedokumentation` | Das Krisen-Template existiert und fehlt ausgerechnet hier. | `phkp_krisenplan` an Position 1, Aufnahmedoku dahinter |
| 19 | `kinderpflege-schutzkonzept-kinderschutz` | Schutzkonzept **Kindeswohlgefährdung** (insoFa, Jugendamt, § 8a/8b SGB VIII) | `gewaltschutzkonzept` | KI-Template ist auf Erwachsenen-Pflege-Gewaltschutz zugeschnitten; Kinderschutz-Spezifika (insoFa-Anbindung, Jugendamt-Meldeweg, Verhaltenskodex, § 72a-Bezug) fehlen. Nächstliegendes Template, aber als „erledigt" riskant. | KI-Sektion „Kinderschutz" ins Gewaltschutz-Template oder eigenes `kinderschutzkonzept` (Lücke) |
| 20 | `kostenvoranschlag-vor-leistungserbringung` | Kostenunterrichtung **vor** Vertragsschluss + bei Änderungen | `leistungsvertrag` | Vorvertragliche Leistungs-/Entgeltübersicht ≠ Vertrag; Vertrag deckt nur die Vergütungsbeschreibung nach Abschluss. | Kostenvoranschlag-/Entgeltübersicht-Template fehlt (Lücke); Vertrag als Teilbeleg ok |
| 21 | `gobd-aufbewahrung-pflegedoku` | GoBD-Verfahrensdokumentation + § 147 AO-Aufbewahrung | `datenschutzkonzept` | GoBD-Verfahrensdoku ist ein steuerliches Dokument (DV-Verfahren beschreiben), kein Datenschutzkonzept. | → `verfahrensanweisung_sop` (näher dran); GoBD-Verfahrensdoku-Template fehlt |
| 22 | `digab-empfehlung-1-zu-1-aki` | 1:1-AKI: lückenloser **Dienstplan** + Quali-Nachweise + Notfallkonzept | `aki_risikoplan` | Deckt nur den Notfallkonzept-Teil; Kernnachweis (1:1-Besetzung im Dienstplan, Quali-Matrix) fehlt. Beatmungs-Zusatzqualifikation selbst ist extern. | + `dienst_tourenplan`, + `qualifikationsmatrix` |
| 23 | `expertenstandard-entlassungsmanagement-dnqp` | Überleitungs-/Schnittstellen-**Konzept** | `leitlinien_nutzungsnachweis` | Nutzungsnachweis belegt Standard-Einführung, nicht das geforderte Konzept; Schwester-Pflicht `kurzzeitpflege-uebergangsmanagement` bekommt korrekt die SOP. | + `verfahrensanweisung_sop` (Überleitungs-SOP) |
| 24 | `mdqpr-1b-ifsg-23-infektionshygiene-nach-stand-der-medizinischen-wisse` | Negativ-Befund: § 23 IfSG für ambulante Pflege **nicht einschlägig** | `hygieneplan` | Reines Rechtsgrundlagen-Wissensitem (wie die `nicht-sinnvoll`-Geschwister §114/§115 etc.); ein Template suggeriert Handlungsbedarf, den die Pflicht gerade verneint. | → BESCHAFFUNG `nicht-sinnvoll` (Konsistenz) |
| 25 | `pflichten-pflege-charta-aufnahme` | Pflege-Charta aushändigen + **Unterschrifts-Nachweis** | `aufnahmebogen` | Template geprüft: keine Charta-Zeile im Aufnahmebogen — der geforderte Aushändigungsnachweis entsteht so nicht; die Charta selbst ist ein BMFSFJ-Dokument. | Charta-Bestätigungszeile in `aufnahmebogen` aufnehmen oder Aushändigungsnachweis-Template (Lücke) |
| 26 | `kuechenpflege-haccp-tagespflege` | HACCP-**Eigenkontrolle + Temperaturdoku** (laufend) | `verfahrensanweisung_sop` | SOP deckt das Verfahren, nicht das laufende Temperaturjournal (eigentlicher Nachweis lt. Pflicht). Schwester-Pflicht `tagespflege-lebensmittelhygiene-haccp` (Konzept) passt zur SOP. | + `desinfektionsplan` (Reinigungsplan Küche); Temperaturjournal-Template fehlt (Lücke) |

---

## 3. Mehrfach-Zuordnungen / Redundanz-Auffälligkeiten

**Gut (komplementär, kein Handlungsbedarf):** `hygieneplan`+`desinfektionsplan`; `gewaltschutzkonzept`+`meldeprotokoll_gewalt`; `risikoassessment_bogen`+`sturzprotokoll`/`hautbefund_verlaufsbogen`+`leitlinien_nutzungsnachweis` (Expertenstandard-Trios); `pflegeanamnese`+`pflegeplanung` (SIS); `verfahrensanweisung_sop`+`cirs_meldebogen` (NSV); `qm_handbuch`+`massnahmen_evaluierungsbogen`.

Auffälligkeiten:

1. **Gemischtes 1a/1b-Paar als Feature:** `mdqpr-sgb-xi-36-…` → `pflegeplanung` (ONLY_1A) + `betreuungsverlaufsdokumentation` (ONLY_1B). Durch den API-Filter sieht jede Org genau die passende Hälfte — funktioniert, ist aber nirgends als Absicht dokumentiert und das einzige solche Paar. Kommentar in der Map ergänzen, sonst „repariert" das jemand versehentlich (und Fälle #3/#4 zeigen, wie schnell dasselbe Muster kippt, wenn nur eine Seite existiert).
2. **Inkonsistente Duplikat-Pflichten** (gleicher Expertenstandard, unterschiedliche Template-Sets): `expertenstandard-ernaehrungsmanagement-dnqp` (Assessment+Nutzungsnachweis) vs. `expertenstandard-ernaehrung` (nur Assessment); `expertenstandard-chronische-wunden-dnqp` (+Nutzungsnachweis) vs. `expertenstandard-wunde` (ohne); `expertenstandard-schmerzmanagement-dnqp` (+Nutzungsnachweis) vs. `dnqp-expertenstandard-schmerz-akut`/`-chronisch` (ohne). Nicht falsch, aber im UI wirken identische Pflichten unterschiedlich „gut versorgt". Einheitlich machen (eigentliches Problem: Atlas-Duplikate).
3. **Reihenfolge = Anzeige-Priorität** (laut Map-Kommentar „wichtigste zuerst") an drei Stellen verdreht: `beschwerdemanagement-konzept-verband` (Formular vor Konzept-SOP), `beatmung-notfallplan-stromausfall` (org-weiter `notfallplan` vor dem individuellen `aki_risikoplan`, obwohl die Pflicht den individuellen Plan pro Patient verlangt), `mdqpr-sgb-v-4-…-krisen` (s. #18).
4. **`arzt_kommunikationsblatt` vs. `hkp_kommunikationslog`** überlappen inhaltlich (Einzelvorgang vs. laufendes Log) — auf `mdqpr-sgb-v-7-…` als Paar vertretbar, aber Registry-seitig kandidiert das mittelfristig für Zusammenlegung.
5. **Hygiene-/QM-Wissensitems:** 8 KRINKO-/IfSG-Items → `hygieneplan`, 10 QM-/MuG-Items → `qm_handbuch`. Konsistent und vertretbar (das eine reale Dokument belegt alle), nur #24 fällt als Negativ-Befund heraus. Kein Redundanz-Problem der Map, sondern Atlas-Granularität.

---

## 4. BESCHAFFUNG-Stichprobe (alle 126 gesichtet, ~25 vertieft)

**Plausibel und konsequent (kein Schein-Compliance-Theater):**
- Erste-Hilfe-Block (6 IDs), Brandschutzhelfer (3), DGUV-V3/UVV/STK-MTK-Prüfungen (7): korrekt `extern` — interne Zertifikate wären genau das Schein-Compliance-Muster, das die Map hier sauber vermeidet (A6-Sperre greift).
- Personen-Nachweise (Masern, Führungszeugnisse, Anerkennung/Sprache/Aufenthalt, Berufsurkunde), Betriebsarzt-Block (6), Behörden-/Kassen-/Vertragsvorgänge (IK, BGW, BfArM, Versorgungsverträge, Tariftreue, TI/ePA, Statistik …), WTG-/VF-Länderblöcke (32): alle korrekt `extern`.
- `nicht-sinnvoll` für Sanktions-/Baseline-/Definitions-Wissen (§ 114/114a/115, § 72/75, BRi, § 323c …): korrekt.

**Befunde:**

| pflicht_id | aktuell | Problem | Vorschlag |
|---|---|---|---|
| `mdqpr-1b-qualitaetspruefungs-rich-qpr-ambulante-pflege-teil-1a-anlage` | `nicht-sinnvoll` | Pflicht ist die direkte Quelle der Prüffrage QB5.1.3 („geeignete Maßnahmen zur Behebung identifizierter Qualitätsprobleme"). Genau dafür existiert `massnahmen_evaluierungsbogen` (Registry-Beschreibung nennt QB5.1.3/5.1.4 wörtlich). | → GENERATOR_VORLAGEN `massnahmen_evaluierungsbogen` |
| `dgsmp-pebem-personalbemessung` | `nicht-sinnvoll` | Definition von `nicht-sinnvoll` = „kein eigenes vorzuhaltendes Dokument" — die Pflicht nennt aber ausdrücklich ein vorzuhaltendes Personalbemessungs-Konzept als Nachweis. Als Verbandsempfehlung kein Muss, aber die Klassifikation passt nicht zur eigenen Definition. | Ehrliche Lücke („fehlt") oder `verfahrensanweisung_sop` |
| `aki-24-7-pflegefachkraft-praesenz` | `extern` | Mischfall: Qualifikationsnachweise extern ✓, aber der laufende Präsenz-Nachweis ist der **eigene Dienstplan** (`dienst_tourenplan` existiert). Da das Schema Vorlage UND Beschaffung pro ID ausschließt, ist `extern` die konservative Wahl — kostet aber eine nützliche interne Vorlage. | Mittelfristig: Schema um „extern + unterstützende Vorlage" erweitern; bis dahin ok |
| `ethik-kodex-icn-dbfk` | `nicht-sinnvoll` | Nachweis nennt „Verweis im QM-Handbuch" — über `qm_handbuch` intern abbildbar. Vertretbar als nicht-sinnvoll (Kodex selbst ist ICN/DBfK-Dokument), aber grenzwertig. | Optional `qm_handbuch`; kein Muss |

**Umgekehrte Richtung (Generator-Eintrag, der eigentlich extern ist):** die Fälle #2, #9, #10, #11 oben — das sind die eigentlichen Schein-Compliance-Risiken der Map; die BESCHAFFUNG-Seite selbst ist auffallend diszipliniert.

---

## 5. Priorisierte Empfehlungsliste (kompakt)

1. **Sofort umhängen (FALSCH):** `dsgvo-art9` → `datenschutzkonzept`; `pflegeberatung-37-3` → extern/GKV-SV-Bogen; `mdqpr-1b-dnqp-…` → `betreuungsplanung_1b`; `tagespflege-bewegungs-…` → SOP+Leistungsnachweis (bis § 43b-Template existiert).
2. **In BESCHAFFUNG verschieben:** `pflegekammer-mitgliedschaft-fortbildung-rlp`, `berufsordnung-pflege-kammer`, `rolle-inhaber-traegerverantwortung` (alle `extern`), `mdqpr-1b-ifsg-23-…` (`nicht-sinnvoll`).
3. **Aus BESCHAFFUNG holen:** `mdqpr-1b-qualitaetspruefungs-rich-…` → `massnahmen_evaluierungsbogen`.
4. **Template-Lücken für den qm-research-Drip (nach Nutzen):** BtM-Karteikarte/Bestandsblatt (deckt 4 Pflichten, SC-Risiko), § 37.3-Beratungsbogen (falls nicht extern), Aufklärungs-/Einwilligungsbogen Maßnahmen (§ 630e), Bestellungs-/Benennungsschreiben generisch (AGG, PDL, Beauftragungen — deckt ≥6 `bestellung`-Pflichten), § 43b-Aktivierungskonzept, Temperaturjournal/HACCP, Kinderschutz-Erweiterung Gewaltschutz, Entgeltübersicht/Kostenvoranschlag, GoBD-Verfahrensdoku.
5. **Feinschliff:** Prioritäten-Reihenfolge (#18, Beschwerde, Beatmung); Duplikat-Pflichten vereinheitlichen (§ 3); `qualifikationsmatrix`/`phkp_*`-Tausch in #15–17.

*Audit: Claude (Fable 5), nur Lesezugriff. Alle Pfade relativ zu `/Users/lucas/Documents/famora/QPR/`.*
