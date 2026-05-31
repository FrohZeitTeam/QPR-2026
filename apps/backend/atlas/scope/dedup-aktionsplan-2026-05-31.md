# Dedup-Aktionsplan für qm-research Atlas
**Stand:** 2026-05-31 (nach Mega-Welle, 14 Kategorien, 221 YAMLs)

## Executive Summary
- **Echte Duplikate gefunden:** 27 Cluster (entspricht 58 redundanten YAMLs, die auf 27 Master kollabieren → −31 Pflichten)
- **Vorschläge cross_refs:** 48 Verlinkungen
- **Fehl-kategorisiert:** 21 Pflichten (davon 8 mit hoher Dringlichkeit, 13 Grenzfälle)
- **ID-Verbesserungen:** 32 Slugs (vor allem §-Sonderzeichen, Doppler, Wortmonster)
- **Atlas nach Dedup:** ~190 unique Pflichten (von 221), bei zusätzlicher Auflösung der Sammelpflichten (Brandschutz, BetrSichV) ggf. ~194

## 1. Echte Duplikate (Merge-Aktionen)

| Master | Aliase | Kategorie | Begründung |
| --- | --- | --- | --- |
| `dguv-v1-asa-sitzung-vierteljaehrlich` | `asa-sitzung-quartalsweise` | arbeitsschutz | Identische ASA-Pflicht §11 ASiG, gleiche Schwellen/Frequenz |
| `dguv-v1-sicherheitsbeauftragter-bestellung` | `rolle-sicherheitsbeauftragte-dguv-v1-§20` | arbeitsschutz | DGUV V1 §20 ab >20 Beschäftigte, gleicher Sachverhalt |
| `arbschg-13-pflichtenuebertragung` (umbenennen) | `rolle-13-arbschg-pflichtenuebertragung`, `dguv-v1-pflichtenuebertragung-schriftlich` | arbeitsschutz | Schriftform-Übertragung Inhaber→PDL/QMB, gleicher Sachverhalt trotz unterschiedlicher §-Zitation |
| `dguv-v3-pruefung-ortsveraenderlich` | `dguv-v3-pruefung-elektrische-geraete`, `e-check-dguv-v3` | arbeitsschutz | Dreifache Erfassung derselben DGUV V3 §5-Prüfung |
| `arbschg-arbeitszeit-dokumentation` | `arbeitszeiterfassung-laufend` | arbeitsschutz | BAG 1 ABR 22/21 + ArbSchG §3, gleiche Aufbewahrungsfristen |
| `muschg-10-gbu-mutterschutz` (umbenennen) | `muschg-gefaehrdungsbeurteilung-werdende-muetter`, `muschg-gbu-§10`, `rolle-schwangerschaft-mutterschutzbeauftragte`, `dguv-mutterschutz-gefaehrdungsbeurteilung` | arbeitsschutz | Vierfach erfasste MuSchG §10-GBU; Master vereint allgemeine + individuelle Stufe |
| `arbmedvv-pflichtvorsorge-pflege` | `arbmedvv-vorsorge-pflicht-hepatitis-b`, `arbeitsmedizinische-vorsorge-einstellung` | arbeitsschutz | ArbMedVV §4 + Anhang Teil 2 Biostoffe; Hep-B ist Teil der Pflichtvorsorge, nicht eigenständig |
| `masernschutz-nachweis-pflege` | `ifsg-masern-§20`, `ifsg-§20-9a-masern-nachweis-einstellung`, `ifsg-§20-masern-einstellung` | personalqualifikation | IfSG §20 Abs. 8/9/9a Vierfacherfassung, identische Mechanik |
| `sgb-xi-§71-pdl-qualifikation-bestellung` | `rolle-pdl-bestellung-§71-sgb-xi` | personalqualifikation | PDL-Bestellung nach §71 SGB XI, identische 460h-Anforderung |
| `pflbg-§4-vorbehaltene-taetigkeiten` (umbenennen) | `pflbg-vorbehaltene-taetigkeiten-§4`, `rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg` | personalqualifikation | Pflicht-vs-Rolle-Schnitt, gleiche Quelle |
| `pflichtfortbildung-fachkraefte` | `fortbildungs-pflicht-verband` | personalqualifikation | ~24h/Jahr aus SGB XI §72/Landesrahmenvertrag |
| `fuehrungszeugnis-einsicht` | `kinderpflege-erweitertes-fuehrungszeugnis-72a` | personalqualifikation | §72a SGB VIII + §30a BZRG, gleiche Speicher-/Lösch-Regelung |
| `expertenstandard-sturzprophylaxe-dnqp` | `sgb-xi-§113a-sturzprophylaxe` | qualitaetsmanagement | DNQP-Standard als §113a-Pflicht, Geltungsbereich aus Alias übernehmen |
| `expertenstandard-schmerzmanagement-dnqp` | `dnqp-expertenstandard-schmerz-akut`, `dnqp-expertenstandard-schmerz-chronisch` | qualitaetsmanagement | Bereits in Master konsolidiert (akut+chronisch zusammengeführt) |
| `expertenstandard-beziehungsgestaltung-demenz-dnqp` | `expertenstandard-beziehungsgestaltung-demenz` | qualitaetsmanagement | Identischer DNQP-Standard, Namens-Suffix harmonisieren |
| `expertenstandard-chronische-wunden-dnqp` | `expertenstandard-wunde` | qualitaetsmanagement | Gleicher Standard, längere Form ist präziser |
| `expertenstandard-erhaltung-mobilitaet-dnqp` | `expertenstandard-mobilitaet` | qualitaetsmanagement | DNQP-Mobilität 1. Aktualisierung 2020 |
| `expertenstandard-kontinenzfoerderung-dnqp` | `expertenstandard-kontinenz` | qualitaetsmanagement | DNQP-Harnkontinenz |
| `expertenstandard-ernaehrungsmanagement-dnqp` | `expertenstandard-ernaehrung` | qualitaetsmanagement | DNQP-Ernährung oral |
| `sgb-xi-113-qm-system-ambulant` (umbenennen) | `sgb-xi-§113`, `internes-qm-system-113-sgbxi` | qualitaetsmanagement | §113-QM-System-Pflicht ambulant doppelt erfasst |
| `stgb-§203-schweigepflicht` | `schweigepflicht-203-stgb` | patientenrechte | Master deckt zusätzlich Abs. 4 (externe Mitwirkende) ab |
| `ifsg-meldepflicht-§§6-8` | `ifsg-meldepflicht-§6`, `ifsg-meldung-vorfall` | hygiene | 24h-Meldung Gesundheitsamt, gleiche Sanktion §73 IfSG |
| `kuechenpflege-haccp-tagespflege` | `tagespflege-lebensmittelhygiene-haccp` | hygiene | HACCP Tagespflege, Master ist operativ konkreter |
| `btmvv-§14-nachweisfuehrung-ambulant` | `btm-dokumentation-laufend`, `btm-dokumentation-haeuslich`, `btmvv-aufbewahrung-dokumentation` | arzneimittel | Vierfache BtM-Dokumentationspflicht, gleiche Quelle BtMVV §13/§14 |
| `dsgvo-meldung-datenpanne-art33` | `dsgvo-art-33` | datenschutz | DSGVO Art. 33 72h-Meldung, Master sprechender + Art. 33 Abs. 5 |
| `rolle-dsb-bestellung-art37-dsgvo` | `bdsg-bestellung-dsb-§38` | datenschutz | DSB-Bestellung Pflegedienst (Art. 9 = Kerntätigkeit) |
| `dguv-v1-ersthelfer-quote` | `dguv-v1-ersthelfer-§26`, `erste-hilfe-ausbildung-periodisch`, `rolle-ersthelfer-quote-dguv-v1-§26` | erste-hilfe | Vierfache Erfassung DGUV V1 §26 Quote+Fortbildung |
| `dguv-i-205-023-brandschutzhelfer-quote` | `rolle-brandschutzhelfer-asr-a2-2`, `asr-a22-brandschutzhelfer-ausbildung` | brandschutz | Dreifache Brandschutzhelfer-Ausbildung; Bestellung (`asr-a22-brandschutzhelfer`) bleibt eigenständig |
| `mpbetreibv-einweisung-§4` | `rolle-mp-einweisung-§4-mpbetreibv` | md-qpr | MPBetreibV §4-Einweisung, §12-Aspekt in Master mergen |

**Spezialfall Sammelpflichten (Auflösung empfohlen, nicht Dedup):**
- `dguv-v1-erste-hilfe-organisation` (erste-hilfe) — Aggregat über §§24-26, sollte gestrichen oder als Aggregat markiert werden, sonst 5 Einträge für eine Pflicht.
- `arbstaettv-asr-a22-brandschutz` (brandschutz) — Sammelpflicht (Helfer + Feuerlöscher + Fluchtplan), Auflösung in 3 Atom-Pflichten geplant; Frequenz-Mismatch (`jaehrlich` vs. `alle-3-jahre` vs. `anlassbezogen`) bestätigt Splitting-Bedarf.
- `mpbetreibv-medizinprodukte-buch` (medizinprodukte) — gemischt §13 + §14, sollte gespaltet werden in `mpbetreibv-13-bestandsverzeichnis` (Master) + neue `mpbetreibv-14-medizinproduktebuch`.

## 2. Cross-Refs zu setzen

| ID-A | ID-B | Begründung |
| --- | --- | --- |
| `betrsichv-pruefung-arbeitsmittel` | `dguv-v3-pruefung-ortsveraenderlich`, `dguv-v70-uvv-fahrzeugpruefung-jaehrlich` | Sammelnorm BetrSichV §14 vs. Spezial-UVV |
| `dguv-i-250-014-hep-b-impfangebot` | `arbmedvv-pflichtvorsorge-pflege` | Impfangebot ist Teil der Pflichtvorsorge |
| `rolle-pruefungspflicht-elektrik-dguv-v3` | `dguv-v3-pruefung-ortsveraenderlich` | EFK-Bestellung vs. Prüfdurchführung (`setzt_voraus`) |
| `trba-250-nsv-protokoll` | `dguv-arbeitsunfall-anzeige-3tage`, `arbmedvv-pflichtvorsorge-pflege` | NSV-Folgepflichten |
| `dguv-v3-pruefung-ortsfest` | `dguv-v3-pruefung-ortsveraenderlich` | gleiche Norm, unterschiedlicher Sachverhalt |
| `dguv-v1-massnahmen-aggression-uebergriffe` | `arbschg-gefaehrdungsbeurteilung-§5` | Spezialfall der allgemeinen GBU |
| `biostoffv-gefaehrdungsbeurteilung-pflege` | `arbschg-gefaehrdungsbeurteilung-§5` | Lex specialis (`konkretisiert`) |
| `pdl-stellvertretung-dauerhaft` | `rolle-pdl-stellvertretung`, `sgb-xi-§71-pdl-vertretung` | Drei Schnitte (Bund/NRW/Meldepflicht), behalten + verknüpfen |
| `erweitertes-fuehrungszeugnis-§72a` | `fuehrungszeugnis-einsicht` | BZRG §30a + LRV vs. §72a SGB VIII |
| `bhk-standards-kinderintensivpflege` | `kinderkrankenpflege-fachweiterbildung-paediatrie` | Pädiatrie-Cluster |
| `pflbg-praxisanleitung-10prozent` | `rolle-praxisanleiter-pflbg-§4` | 10%-Quote vs. Bestellung |
| `aki-24-7-pflegefachkraft-praesenz` | `aki-leitende-pflegefachkraft-qualifikation`, `bhk-standards-kinderintensivpflege`, `kinderkrankenpflege-fachweiterbildung-paediatrie` | AKI-Cluster vollverknüpfen |
| `rolle-pdl-anwesenheit` | `rolle-pdl-bestellung-§71-sgb-xi`, `rolle-pdl-fortbildung` | PDL-Lifecycle |
| `ausland-pflegekraefte-anerkennungsverfahren` | `ausland-pflegekraefte-sprachnachweis-b2`, `pflbg-berufsbezeichnung-erlaubnis` | Anerkennungs-Cluster |
| `sgb-xi-113-qm-system-ambulant` | `sgb-xi-§113-internes-qm-audit` | Teilpflicht im §113-System (`setzt_voraus`) |
| `sgb-xi-113-qm-system-ambulant` | `rolle-qmb-benennung` | QMB-Bestellung leitet sich aus §113+MuG ab |
| `sgb-xi-113-qm-system-ambulant` | `bpa-musterverfahrensanweisungen-qm`, `abvp-qm-handbuch-vorlage`, `beschwerdemanagement-konzept-verband`, `sis-strukturmodell-einsatz` | Hilfsmittel/Teilpflichten |
| `sgb-xi-§113a` | alle `expertenstandard-*-dnqp` | §113a Dach-Pflicht (`setzt_voraus` bei jedem Standard) |
| `expertenstandard-erhaltung-mobilitaet-dnqp` | `expertenstandard-sturzprophylaxe-dnqp` | Mobilitäts-Assessment = Vorstufe Sturzrisiko |
| `notfallkonzept-stromausfall-pandemie` | `beatmung-notfallplan-stromausfall` | allgemein vs. patientenindividuell |
| `kurzzeitpflege-uebergangsmanagement` | `expertenstandard-entlassungsmanagement-dnqp` | Schnittstellenmanagement |
| `heimaufsicht-bei-pflege-wg` | `pflege-wg-landesheimrecht-wtg` | Landesheimrecht WG, Konsolidierung prüfen |
| `versorgungsvertrag-72-sgbxi` | `sgb-xi-§72-strukturmeldung`, `tariftreue-nachweis-72-sgbxi`, `rolle-inhaber-traegerverantwortung`, `haftungsversicherung-betriebshaftpflicht-pflege` | §72-Zulassungs-Cluster |
| `ik-nummer-beantragen` | `ik-stelle-aenderungsmeldung`, `abrechnung-302-sgbv-datentraegeraustausch` | IK-Lifecycle |
| `aki-versorgungsvertrag-132l` | `aki-uebergangsfrist-rezertifizierung-2026`, `sgbv-rahmenempfehlung-§132a` | AKI-Versorgungs-Cluster |
| `verhinderungspflege-abrechnung-39` | `pflegerische-leistungserbringung-leistungskomplexe` | Abrechnungsbetrugs-Risiko |
| `pflegemindestlohn-pflegekommission` | `mindestlohn-zoll-aufzeichnungspflicht` | FKS-relevanter Cluster |
| `betreutes-wohnen-abgrenzung-heim` | `pflege-wg-landesheimrecht-wtg`, `heimaufsicht-bei-pflege-wg` | ambulant-stationär-Abgrenzung |
| `pflegedoku-aufbewahrung-nach-ende` | `pflegedokumentation-vollstaendigkeit` | beide §630f BGB, 10 Jahre |
| `pflegevertrag-mit-klienten` | `kostenvoranschlag-vor-leistungserbringung` | §120 SGB XI, KV ist Bestandteil des Pflegevertrags |
| `schweigepflichtsentbindung-dokumentiert` | `stgb-§203-schweigepflicht` | Spiegelseite (Entbindung vs. Verpflichtung) |
| `gewaltschutzkonzept-bagfw` | `freiheitsentziehende-massnahmen-fem`, `kinderpflege-schutzkonzept-kinderschutz` | FeM + Kinderschutz als Subbereiche |
| `mug-ambulant-bargeldverwaltung-klient` | `mug-ambulant-schluesselverwaltung-klient` | Geschwister-Pflichten (Cross-Ref statt setzt_voraus, da keine Voraussetzung) |
| `ifsg-hygieneplan-§36` | `hygiene-empfehlungen-rki-fachverband`, `hygiene-begehung-intern`, `rki-haendehygiene-empfehlung`, `medizinprodukte-aufbereitung-empfehlung` | Hygieneplan ist Voraussetzung — ID-Refs harmonisieren (aktuell 4 unterschiedliche Slugs in `setzt_voraus`!) |
| `ifsg-belehrung-§43` | `kuechenpflege-haccp-tagespflege` | Lebensmittelhygiene-Klammer |
| `ifsg-meldepflichten-pflege` | `ifsg-meldepflicht-§§6-8` | Häufung (§6 Abs.3) vs. Einzelfall (§6 Abs.1) |
| `btmvv-§14-nachweisfuehrung-ambulant` | `btmvv-§5c-sapv-notfallvorrat`, `rolle-arzneimittel-verantwortung-btmvv` | SAPV-Spezialfall + Rollenbestellung |
| `arzneimittel-richten-stellen` | `rolle-arzneimittel-verantwortung-btmvv` | Delegation grenzt BTM aus |
| `dsgvo-art9-einwilligung-gesundheitsdaten` | `dsgvo-vvt-art30` | Art. 9-Grundlage muss im VVT |
| `dsgvo-tom-art32` | `dsgvo-meldung-datenpanne-art33`, `dsgvo-dsfa-pflegedokumentation` | Prävention-Reaktion-Bewertung-Triade |
| `datenschutz-verpflichtung-einstellung` | `dsgvo-art9-einwilligung-gesundheitsdaten`, `aufbewahrung-personalakte` | Berufsgeheimnis-Voraussetzung |
| `dguv-v1-ersthelfer-quote` | `dguv-v1-ersthelfer-fortbildung-2j`, `dguv-v1-verbandmaterial-vorhalten` | §26 Abs.1 vs. Abs.3 + §25 Material |
| `dguv-v1-verbandbuch-fuehren` | `dguv-v1-verbandmaterial-vorhalten` | §24/§25-Komplex |
| `asr-a22-brandschutzhelfer` (Bestellung) | `dguv-i-205-023-brandschutzhelfer-quote` | Bestellung vs. Ausbildung, bidirektional |
| `rolle-brandschutzbeauftragte-erforderlich` | `asr-a22-brandschutzhelfer` | Abgrenzung Beauftragte/Helfer |
| `mpbetreibv-bestandsverzeichnis-§13` | `mpbetreibv-stk-mtk-§11`, `rolle-mp-beauftragte-mpbetreibv`, `mpbetreibv-einweisung-§4` | MPBetreibV-Cluster (Bestandsverzeichnis = Voraussetzung) |
| `qpr-mdk-pruefung-anlasslos` | `indikatorenerhebung-stationaer-nicht` | ambulant/stationär-Abgrenzung |
| `mpbetreibv-bestandsverzeichnis-medproducte` | `mpbetreibv-vorkommnis-meldung-bfarm` | UDI/Serien-Nr. für BfArM-Meldung |

## 3. Re-Kategorisierungen

| ID | von → nach | Begründung |
| --- | --- | --- |
| `medizinprodukt-vorkommnis` | arbeitsschutz → **medizinprodukte** | MPAMIV/MPBetreibV/MPDG, kein ArbSchG-Bezug; Recherche-Notiz bestätigt |
| `bgw-anmeldung-gruendung` | arbeitsschutz → **gruendung/verwaltung** | SGB VII §192 BG-Anmeldung bei Eröffnung |
| `sgbix-bem-§167` | arbeitsschutz → **personalmanagement/arbeitsrecht** | BEM ist SGB IX, kein ArbSchG-Regime |
| `rolle-agg-beschwerdestelle-§13` | personalqualifikation → **arbeitsrecht** | AGG-Beschwerdestelle, keine pflegerische Qualifikation |
| `rolle-arbeitnehmervertretung-betriebsrat-pflicht` | personalqualifikation → **arbeitsrecht** | BetrVG-Mitbestimmung |
| `rolle-inklusionsbeauftragte-sgb-ix-§181` | personalqualifikation → **arbeitsrecht/rollen** | Bestellpflicht ab 20 AP, kein Qualifikationsbezug |
| `dgsmp-pebem-personalbemessung` | personalqualifikation → **organisation/personalbemessung** | Planungspflicht, nicht Qualifikation |
| `ausland-pflegekraefte-unterkunft-anwerbung` | qualitaetsmanagement → **personalqualifikation/personal** | Recruiting + WHO-Kodex, kein QM-System |
| `palliativ-versorgung-aapv-sapv-dgp` | qualitaetsmanagement → **leistungserbringung** | §37b/§132d SGB V Versorgungsangebot |
| `beatmung-notfallplan-stromausfall` | qualitaetsmanagement → **intensivpflege** | AKI-RL/MPBetreibV, OWi-bewehrt |
| `tagespflege-bewegungs-und-beschaeftigungsangebot` | qualitaetsmanagement → **leistungserbringung** (Grenzfall) | §43b SGB XI Leistungspflicht |
| `kurzzeitpflege-uebergangsmanagement` | qualitaetsmanagement → **leistungserbringung** (Grenzfall) | Leistungsablauf, nicht QM-System |
| `agg-beschwerdestelle-§13` | verwaltung → **personal** | Arbeitsrecht, falls Kategorie `personal` existiert |
| `bgb-§613a` | verwaltung → **personal** | Betriebsübergang = Arbeitsrecht |
| `nachweisgesetz-arbeitsbedingungen` | verwaltung → **personal** | Arbeitsvertragliche Nachweispflicht |
| `muschg-mitteilung-aufsicht-§27` | verwaltung → **personal/arbeitsschutz** | Mutterschutz-Meldung |
| `ausland-pflegekraefte-aufenthalt-arbeitserlaubnis` | verwaltung → **personal** | Personalakte/Einstellung |
| `mindestlohn-zoll-aufzeichnungspflicht` | verwaltung → **personal** | Arbeitszeitaufzeichnung |
| `pflegemindestlohn-pflegekommission` | verwaltung → **personal** | PflegeArbbV-Entlohnung |
| `gobd-aufbewahrung-pflegedoku` | verwaltung → **dokumentation/steuern** | Aufbewahrungsrecht |
| `abrechnungsbetrug-strafrecht` | patientenrechte → **strafrechtsrisiko/compliance** | §263 StGB Vermögensschutz Kassen, keine Patientenrechte-Norm |
| `pflegeberatung-37-3-sgbxi` | patientenrechte → **leistungserbringung** | Eigenes Geschäftsfeld, Tag bestätigt selbst |
| `pflege-wg-38a-anbieterverantwortungstrennung` | patientenrechte → **geschaeftsmodell/leistungserbringung** | Anbietertrennung ist strukturell |
| `mug-ambulant-bargeldverwaltung-klient` | patientenrechte → **md-qualitaetspruefung/verwaltung** | MuG/QPR-Quelle |
| `mug-ambulant-schluesselverwaltung-klient` | patientenrechte → **md-qualitaetspruefung/verwaltung** | s.o. |
| `kostenvoranschlag-vor-leistungserbringung` | patientenrechte → **verwaltung/leistungserbringung** | Vertrags-/Abrechnungsthema (Konsistenz mit Pflegevertrag) |
| `mpbetreibv-§13-bestandsverzeichnis` | arzneimittel → **medizinprodukte** | Aktive MP, kein Arzneimittelbezug |
| `mpbetreibv-§4-einweisung-beatmung` | arzneimittel → **medizinprodukte/schulung** | Geräte-Einweisung |
| `mpbetreibv-§6-beauftragte-mp-sicherheit` | arzneimittel → **medizinprodukte/rollen** | BfMS, kein Arzneimittel |
| `aufbewahrung-personalakte` | datenschutz → **personal** (Dual) | Primärquelle AO §147 + HGB §257, DSGVO nur flankierend |

**KONFLIKT:** `kostenvoranschlag-vor-leistungserbringung` und `pflegevertrag-mit-klienten` werden vom patientenrechte-Spezialisten unterschiedlich behandelt: KV wird als fehl-kategorisiert markiert, Pflegevertrag nicht — obwohl beide aus §120 SGB XI stammen. Empfehlung: **Beide gemeinsam** entweder in patientenrechte halten (Selbstbestimmungs-/Transparenzaspekt) oder beide nach verwaltung verschieben. Konsistenz-Entscheidung durch Mensch.

## 4. ID-Verbesserungen

| Alte ID | Neue ID | Begründung |
| --- | --- | --- |
| `muschg-gbu-§10` | `muschg-10-gbu-mutterschutz` | §-Sonderzeichen entfernen |
| `arbschg-gefaehrdungsbeurteilung-§5` | `arbschg-5-gefaehrdungsbeurteilung-allgemein` | §-Sonderzeichen |
| `rolle-sicherheitsbeauftragte-dguv-v1-§20` | `dguv-v1-20-sicherheitsbeauftragte-bestellung` | §-Sonderzeichen + Rolle-Präfix raus |
| `rolle-13-arbschg-pflichtenuebertragung` | `arbschg-13-pflichtenuebertragung` | „rolle-13" missverständlich |
| `rolle-schwangerschaft-mutterschutzbeauftragte` | (entfällt als Alias) | Slug irreführend (keine Beauftragten-Bestellung) |
| `e-check-dguv-v3` | (entfällt als Alias) | Markenbegriff ZVEH, keine DGUV-Terminologie |
| `dguv-i-250-014-hep-b-impfangebot` | `biostoffv-10-hep-b-impfangebot` | DGUV-I-Nummer fragil; Rechtsgrundlage ist BioStoffV |
| `ifsg-masern-§20` | (entfällt als Alias) | §-Sonderzeichen + zu generisch |
| `pflbg-vorbehaltene-taetigkeiten-§4` | `pflbg-§4-vorbehaltene-taetigkeiten` | Schema-Konsistenz `<gesetz>-<§>-<thema>` |
| `erweitertes-fuehrungszeugnis-§72a` | `efz-bzrg-30a-patientenkontakt` | §-Bezug irreführend (eigentlich BZRG §30a + SGB XI §75) |
| `rolle-pdl-anwesenheit` | `pdl-mindestpraesenz-landesrahmenvertrag` | präziser |
| `rolle-pdl-stellvertretung` | `pdl-stellvertretung-nrw-460h` | Bundesland explizit |
| `sgb-xi-§113` | `sgb-xi-113-qm-system-ambulant` | §-Sonderzeichen + §113 hat mehrere Pflichten |
| `sgb-xi-§113a` | `sgb-xi-113a-expertenstandards-dach` | §-Sonderzeichen + Dachnorm spezifizieren |
| `sgb-xi-§113-internes-qm-audit` | `qm-internes-audit-management-review-jaehrlich` | §-Sonderzeichen + sachliche Bezeichnung |
| `rolle-qmb-benennung` | `qmb-bestellung-und-qualifikation` | Rolle-Präfix raus |
| `bgb-§630e-aufklaerung-einwilligung` | `bgb-630e-aufklaerung-einwilligung` | §-Sonderzeichen |
| `stgb-§203-schweigepflicht` | `stgb-203-schweigepflicht` | §-Sonderzeichen |
| `pflege-wg-38a-anbieterverantwortungstrennung` | `pflege-wg-38a-anbietertrennung` | Wortmonster |
| `pflichten-pflege-charta-aufnahme` | `pflege-charta-aufnahmegespraech` | Redundantes Präfix |
| `aki-wohnformpruefung` | `aki-versorgungsort-eignungspruefung` | AKI-RL-Wortlaut |
| `bdsg-bestellung-dsb-§38` | (entfällt als Alias) | §-Sonderzeichen |
| `dsgvo-art9-einwilligung-gesundheitsdaten` | `dsgvo-rechtsgrundlage-gesundheitsdaten-art9h` | Titel sagt explizit „NICHT Einwilligung" |
| `bgb-§613a` | `bgb-613a-unterrichtung-betriebsuebergang` | §-Sonderzeichen + Sachhinweis |
| `sgbv-rahmenempfehlung-§132a` | `hkp-versorgungsvertrag-132a-sgbv` | Schema-Konsistenz mit `aki-versorgungsvertrag-132l` |
| `pflege-wg-landesheimrecht-wtg` | `pflege-wg-landesheimrecht-master` | Platzhalter-Charakter offenbar machen |
| `rolle-inhaber-traegerverantwortung` | `traegerverantwortung-zuverlaessigkeit-72-sgbxi` | Rolle-Präfix raus |
| `ifsg-meldepflichten-pflege` | `ifsg-meldepflicht-haeufung-§6abs3` | präziser |
| `hygiene-empfehlungen-rki-fachverband` | `krinko-konformitaet-hygieneplan` | Mischbegriff bereinigen |
| `arzneimittel-richten-stellen` | `pflbg-§4-delegation-medikamentenstellen` | Schema-Konsistenz |
| `rolle-arzneimittel-verantwortung-btmvv` | `btmvv-rolle-btm-verantwortliche-person` | Rolle-Präfix nachgestellt |
| `qpr-mdk-pruefung-anlasslos` | `sgb-xi-114-md-qualitaetspruefung` | Titel umfasst Regel + Anlass |
| `indikatorenerhebung-stationaer-nicht` | `abgrenzung-indikatorenerhebung-nur-stationaer` | Negation entstellt |
| `mpbetreibv-bestandsverzeichnis-medproducte` | `mpbetreibv-13-bestandsverzeichnis` | Tippfehler + Schema |
| `mpbetreibv-einweisung-personal` | `mpbetreibv-4-einweisung-anwender` | offizieller MPBetreibV-Begriff |
| `mpbetreibv-vorkommnis-meldung-bfarm` | `mpdg-83-vorkommnismeldung-bfarm` | richtige Primärquelle |
| `arbstaettv-asr-a22-brandschutz` | (auflösen oder `brandschutzorganisation-buerostandort-konzept`) | Sammelpflicht-Konflikt |

## 5. Auto-Apply-fähig vs. Mensch-Entscheidung

**Auto-apply (N = 19):** Klare 1:1-Duplikate mit identischer Quelle, identischem Sachverhalt, gleicher Sanktionslogik. Diese können scriptbasiert konsolidiert werden (Master behalten, Aliase als `alias_of`-Marker in Frontmatter eintragen, Datei nicht löschen sondern als Redirect markieren, ID-Refs in `setzt_voraus`/`cross_refs` umschreiben).

Konkret auto-apply: `asa-sitzung-quartalsweise`, `rolle-sicherheitsbeauftragte-dguv-v1-§20`, `dguv-v3-pruefung-elektrische-geraete`/`e-check-dguv-v3`, `arbeitszeiterfassung-laufend`, `arbeitsmedizinische-vorsorge-einstellung`, `ifsg-masern-§20`/`ifsg-§20-9a-…`/`ifsg-§20-masern-…`, `rolle-pdl-bestellung-§71-sgb-xi`, `fortbildungs-pflicht-verband`, `kinderpflege-erweitertes-fuehrungszeugnis-72a`, `expertenstandard-wunde`/`-mobilitaet`/`-kontinenz`/`-ernaehrung`/`-beziehungsgestaltung-demenz`, `dnqp-expertenstandard-schmerz-akut`/`-chronisch`, `internes-qm-system-113-sgbxi`, `schweigepflicht-203-stgb`, `ifsg-meldepflicht-§6`/`ifsg-meldung-vorfall`, `tagespflege-lebensmittelhygiene-haccp`, `btm-dokumentation-laufend`/`-haeuslich`/`btmvv-aufbewahrung-dokumentation`, `dsgvo-art-33`, `bdsg-bestellung-dsb-§38`, `dguv-v1-ersthelfer-§26`/`erste-hilfe-ausbildung-periodisch`/`rolle-ersthelfer-quote-dguv-v1-§26`, `rolle-brandschutzhelfer-asr-a2-2`/`asr-a22-brandschutzhelfer-ausbildung`, `rolle-mp-einweisung-§4-mpbetreibv`.

**Mensch-Entscheidung nötig (M = 10):**

1. **`muschg-gbu-§10`-Cluster** — 4 YAMLs, Master-Wahl + Inhaltsfusion (allgemein vs. individuell vs. Beauftragte) erfordert Fach-Review.
2. **`arbschg-13-pflichtenuebertragung`-Cluster** — KONFLIKT zwischen ArbSchG §13 vs. DGUV V1 §13 als Primärquelle; juristische Klärung nötig.
3. **`arbmedvv-pflichtvorsorge-pflege`-Cluster** — Hep-B als eigene Pflicht behalten oder einarbeiten? Verbandskonventionen prüfen.
4. **`expertenstandard-schmerzmanagement-dnqp`** — KONFLIKT: Spezialist schlägt sowohl Merge zur konsolidierten Form als auch alternativ Erhalt der zwei Einzelstandards vor. Produktentscheidung (Granularität).
5. **`pdl-stellvertretung`-Cluster (3 YAMLs)** — Bundes-allgemein vs. NRW vs. Wechselmeldung — Granularitäts-Entscheidung.
6. **Re-Kat `verwaltung` → `personal`** (8 IDs) — abhängig davon, ob Kategorie `personal` existiert oder geschaffen wird.
7. **Sammelpflichten-Auflösung** (`dguv-v1-erste-hilfe-organisation`, `arbstaettv-asr-a22-brandschutz`, `mpbetreibv-medizinprodukte-buch`) — Splitting in Atom-Pflichten ist mehr als Dedup, erfordert neue YAMLs.
8. **`kostenvoranschlag`/`pflegevertrag`-KONFLIKT** (s.o. §3) — Konsistente Kategorisierungs-Entscheidung.
9. **`heimaufsicht-bei-pflege-wg` vs. `pflege-wg-landesheimrecht-wtg`** — Voll-Merge oder Master-mit-Länder-Kindern (16 Landesvarianten geplant).
10. **`betrsichv-pruefung-arbeitsmittel`** — Sammelnorm vs. Spezial-UVVs: Behalten als Aggregat oder zugunsten Atom-Pflichten streichen.

**Empfohlene Reihenfolge:** (1) Auto-apply-Block durchziehen → −19 Pflichten, (2) ID-Verbesserungen ohne Dedup-Konflikt → 32 Slugs, (3) Mensch-Sprint für die 10 Entscheidungen, (4) Cross-Refs-Bulk-Update inkl. Harmonisierung der inkonsistenten `setzt_voraus`-IDs im Hygiene-Bereich, (5) Re-Kategorisierungen erst nach Kategorien-Schema-Beschluss (`personal` ja/nein, `medizinprodukte` als eigene Sparte ja/nein).

**Risiko-Hinweis:** Atlas enthält strukturell inkonsistente ID-Schemata (mal `<gesetz>-<§>-<thema>`, mal `<thema>-<§>-<gesetz>`, mal mit `rolle-`-Präfix, mal mit/ohne `§`-Sonderzeichen). Vor jeder weiteren Welle: **ID-Konvention verbindlich festlegen** (Empfehlung: `<gesetz>-<paragraph_nummer>-<thema-slug>` ohne Sonderzeichen, ohne Rolle-Präfix; Rolle/Schulung/Konzept als Achse im YAML, nicht im Slug).