# Workshop-Vorlage: Top-30-Auswahl aus 74 p0-Pflichten
**Stand:** 2026-05-31

## Executive Summary (3-min-Lesung)

- **74 Roh-Einträge → 53 unique Pflichten** nach Dedup (21 echte Duplikate, 4 Mehrfach-Cluster mit bis zu 5 IDs pro Sachverhalt)
- **TIER-A-Empfehlung: 22 Pflichten** für Tag-1-Launch — ehrliche Konsens-Zahl statt aufgeblähter 30
- **TIER-B-Empfehlung: 18 Pflichten** für die ersten 90 Tage
- **13 Pflichten p0 → p1 demoten** (Konsens Devil + Konsistenz, Konfidenz hoch) — primär Spezialsegmente (AKI/SAPV/WG/Päd/Tagespflege) und Empfehlungs-Soft-Law (DIGAB, RKI, DGUV-Informationen)
- **Wenn Top-30 erzwungen:** 22 ehrliche A + 8 Grenzfälle aus B (siehe §6, Frage 2). Empfehlung: lieber 22 ehrlich als 30 weichgespült
- **3 Konflikte zwischen Spezialisten** explizit markiert (siehe §2)
- **9 Recherche-Bundles** mit Reihenfolge — B1 (Zulassung) und B3 (MD-QPR) zwingend zuerst

---

## 1. Konsolidierungs-Vorschläge (vor allem anderen!)

**Pflicht: Dedup VOR Top-30-Auswahl.** Sonst belegen Doppelungen wertvolle Slots. Konsens aller drei kritischen Spezialisten (Konsistenz, Devil, Bundles).

| Master-ID (behalten) | Merge-mit (streichen) | Sachverhalt |
|---|---|---|
| `versorgungsvertrag-72-sgbxi` | `versorgungsvertrag-sgbxi-72` | SGB XI §72 |
| `rolle-pdl-bestellung-§71-sgb-xi` | `verantwortliche-pflegefachkraft-pdl-qualifikation` | PDL §71 |
| `bgw-anmeldung-gruendung` | `dguv-bgw-mitgliedschaft-anmeldung` | BGW-Anmeldung |
| `arbschg-gefaehrdungsbeurteilung-§5` | `gefaehrdungsbeurteilung-initial` | GBU §5 |
| `dguv-v1-unterweisung-jaehrlich` | `arbschg-unterweisung-§12`, `unterweisung-wiederholung-jaehrlich`, `rolle-unterweisungspflicht-arbschg-§12`, `erstunterweisung-arbeitsschutz` | **5-fach-Cluster Unterweisung** |
| `dguv-v2-betriebsaerztliche-betreuung` | `asig-bestellung-ba-sifa-§§2-5`, `dguv-v2-betriebsarzt-sifa`, `rolle-betriebsarzt-bestellung-asig-§2`, `rolle-fasi-bestellung-asig-§6` | **5-fach-Cluster BA/Sifa** (Rollen-Einträge optional als Sub-Items behalten) |
| `dguv-arbeitsunfall-anzeige-3tage` | `arbeitsunfall-meldung` | Arbeitsunfall-Meldung |
| `biostoffv-gefaehrdungsbeurteilung-pflege` | `biostoffv-gefaehrdungsbeurteilung-biostoffe` | BioStoffV GBU |
| `ifsg-hygieneplan-§36` | `gesundheitsamt-hygieneplan-§36`, `hygieneplan-initial`, `ifsg-hygieneplan-ambulant` | **4-fach-Cluster Hygieneplan** |
| `dsgvo-vvt-art30` | `dsgvo-verzeichnis-verarbeitungstaetigkeiten` | VVT Art. 30 |
| `rolle-dsb-bestellung-art37-dsgvo` | `dsgvo-dsb-benennen` | DSB Art. 37 |
| `pflegedokumentation-vollstaendigkeit` | `pflegedoku-laufend`, `bgb-§630f-dokumentationspflicht` | **3-fach Pflegedoku** (BGB-Bezug in Hinweis bewahren) |
| `qpr-mdk-pruefung-anlasslos` | `sgbxi-qpr-pruefung-§114` | QPR §114 |
| `internes-qm-system-113-sgbxi` | `sgbxi-internes-qm-§113` | Internes QM §113 |
| `expertenstandard-dekubitusprophylaxe-dnqp` | `expertenstandard-dekubitus` | DNQP Dekubitus |

**Effekt:** 74 → 53 unique Pflichten. **Zwingend cross_refs-Feld einführen**, sonst entstehen die gleichen Duplikate beim nächsten Crawl wieder.

---

## 2. Tier-A: Launch-Day-Bundle (22 Pflichten)

Nach Konsens Launch-Essential + Devil-Cross-Check. Alle Tier-A-Einträge haben Devil-Confidence "hoch behalten" oder sind unstrittig.

| # | id (Master) | Titel-Skizze | Warum Tier-A | Imposter? | Devil-Conf. |
|---|---|---|---|---|---|
| 1 | `versorgungsvertrag-72-sgbxi` | §72-Vertrag dauerhaft erfüllen | Eintrittskarte. Ohne Vertrag keine Kasse. | — | hoch |
| 2 | `rolle-pdl-bestellung-§71-sgb-xi` | PDL §71 SGB XI (460h + 2J) | Vertragsvoraussetzung, MD prüft sofort | — | hoch |
| 3 | `rolle-pdl-stellvertretung` | Stellv. PDL mit voller Quali | Landes-Falle (NRW: volle 460h), MD-Dienstplan-Prüfung | **Ja (#5)** | hoch |
| 4 | `tariftreue-nachweis-72-sgbxi` | Tariftreue §72 Abs. 3a | Seit 09/2022 harte Zulassungsvoraussetzung | — | hoch (mit Komplexitäts-Flag) |
| 5 | `ik-nummer-beantragen` | IK §293 SGB V | Ohne IK keine elektronische Abrechnung | — | hoch |
| 6 | `erreichbarkeit-24-7` | Rufbereitschaft 24/7 | Vertragsvoraussetzung, Klient bemerkt Lücke sofort | — | hoch |
| 7 | `bgw-anmeldung-gruendung` | BGW-Anmeldung (1-Wochen-Frist) | Säumniszuschläge sofort | — | hoch |
| 8 | `rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg` | Vorbehaltsaufgaben §4 PflBG | Erstbesuch/SIS Fachkraft-vorbehalten | — | hoch |
| 9 | `pflegevertrag-mit-klienten` | §120 SGB XI schriftlich vor Einsatz | Ohne = Rechnung anfechtbar | — | hoch |
| 10 | `pflegedokumentation-vollstaendigkeit` | Pflegedoku (BGB §630f + SGB XI) | Beweislastumkehr, MD-Hauptprüffeld | — | hoch |
| 11 | `schweigepflicht-203-stgb` | StGB §203 Verpflichtung pro MA | Strafrecht ab erster Klienteninfo | — | hoch |
| 12 | `abrechnungsbetrug-strafrecht` | §263 StGB / SOKO-Pflege-Risiko | Persönliche Strafbarkeit Inhaber/PDL | **Ja (#10)** | hoch |
| 13 | `ifsg-hygieneplan-§36` | Hygieneplan §36 IfSG vor Aufnahme | Gesundheitsamt-Begehung jederzeit | **Ja (#13)** | hoch |
| 14 | `masern-nachweis-einstellung` | IfSG §20 Abs. 9a Nachweis | Beschäftigungsverbot bei Lücke (auch Honorar/Azubi) | **Ja (#4)** | hoch |
| 15 | `arbschg-gefaehrdungsbeurteilung-§5` | GBU ArbSchG §5 vor Tätigkeit | Bußgeldbewehrt, MD/BG-Prüffeld | — | hoch |
| 16 | `biostoffv-gefaehrdungsbeurteilung-pflege` | BioStoffV + TRBA 250 | Pflegespezifisch zwingend zur Tätigkeit | — | hoch |
| 17 | `internes-qm-system-113-sgbxi` | Internes QM §113 SGB XI | MD-Erstprüfung Pflichtvorlage | — | hoch |
| 18 | `expertenstandard-dekubitusprophylaxe-dnqp` | DNQP Dekubitus §113a verbindlich | MD-Kernindikator | — | hoch |
| 19 | `rolle-dsb-bestellung-art37-dsgvo` | DSB Art. 37 + Meldung Aufsicht | Art.9-Gesundheitsdaten ab 1 MA argumentierbar | **Ja (#6)** | hoch |
| 20 | `dsgvo-vvt-art30` | Verarbeitungsverzeichnis | Bei Beschwerde sofort vorzulegen | — | mittel (siehe §4 Konflikt 2) |
| 21 | `dsgvo-tom-art32` | TOMs für mobile Pflege-IT | Tablets ab Tag 1, Datenpanne-Risiko | — | mittel (siehe §4 Konflikt 2) |
| 22 | `dguv-v1-unterweisung-jaehrlich` | Erst- + jährliche Unterweisung | Erstunterweisung vor 1. Einsatz pflicht | — | hoch |

### KONFLIKT-Markierungen

- **KONFLIKT 1 — BA/Sifa-Bestellung:** Launch-Essential platziert in Tier-B (90-Tage-Frist BGW-Onboarding tolerierbar). Imposter-Killer Rang 3 (FaSi ab 1 MA) sagt: Wow-Faktor hoch. Devil sagt: p1, BG sanktioniert selten ohne Anlass. **Auflösung:** Tier-B mit explizitem 90-Tage-Deadline-Track, nicht Tier-A. Imposter-Sales-Anker (siehe §7) trotzdem nutzbar.

- **KONFLIKT 2 — DSGVO-VVT + TOMs als Tier-A:** Launch-Essential = Tag 1. Devil = p1 (Bußgeldpraxis schwach gegen kleine Dienste). **Auflösung:** Tier-A behalten, weil bei Datenpanne haftungs- und reputationskritisch — aber Lucas-Entscheidung in §6, Frage 4.

- **KONFLIKT 3 — Verhinderungspflege-Abrechnung §39:** Launch-Essential = Tier-B. Imposter-Killer #9 = hoher Wow-Faktor. User-Memory deutet auf Famora-VP-Fokus. **Auflösung:** Tier-B im Default, **falls Famora-Launch VP-zentriert** → Tier-A (siehe §6, Frage 1).

---

## 3. Tier-B: 90-Tage-Bundle (18 Pflichten)

Alle Mainstream-p0, die nicht in Tier-A sind. Reaktive, anlassbezogene oder mit Vorlaufzeit kompatible Pflichten.

| id (Master) | Warum nicht Tag 1 |
|---|---|
| `dguv-v2-betriebsaerztliche-betreuung` | BGW-Unternehmermodell mit Schulungs-Vorlauf, 90-Tage-Toleranz |
| `arbmedvv-pflichtvorsorge-pflege` | Pflichtvorsorge anlassbezogen pro MA, erste Termine planbar |
| `dguv-i-250-014-hep-b-impfangebot` | Greift sobald BA bestellt — kein Tag-1-Blocker |
| `betrsichv-pruefung-arbeitsmittel` | Prüfintervalle 6–24 Mo, Erstprüfung bei Anschaffung |
| `dguv-arbeitsunfall-anzeige-3tage` | Reaktive Pflicht, Prozess in Q1 dokumentieren reicht |
| `dguv-v1-ersthelfer-quote` | Lehrgangstermine (9 UE) brauchen Vorlauf |
| `qpr-mdk-pruefung-anlasslos` | Neue Dienste mit Schonfrist, Vorbereitung Q1 |
| `expertenstandard-sturzprophylaxe-dnqp` | Pro Klient anwendbar, Doku-Vorlage Q1 |
| `expertenstandard-chronische-wunden-dnqp` | Anlassbezogen (nur bei Wundpatienten) |
| `btmvv-aufbewahrung-dokumentation` | Nur bei BtM-Klienten — viele Launch-Klientel ohne |
| `beatmung-mpbetreibv-einweisung` | Nur bei eigenen Medizinprodukten |
| `verhinderungspflege-abrechnung-39` | Spezial-Abrechnung — falls angeboten (siehe §6 Frage 1) |
| `ausland-pflegekraefte-anerkennungsverfahren` | Anlassbezogen pro Einstellung |
| `ausland-pflegekraefte-aufenthalt-arbeitserlaubnis` | Anlassbezogen pro Einstellung |
| `sapv-team-strukturqualitaet` | Nur SAPV-Anbieter |
| `sapv-btm-notfallvorrat` | Nur SAPV + BtM |
| `pflege-wg-38a-anbieterverantwortungstrennung` | Nur WG-Geschäft |
| `pflege-wg-landesheimrecht-wtg` | Nur WG-Geschäft + landesvariant |

---

## 4. Demote-Vorschläge (p0 → p1 oder p2)

Konsens Devil + Konsistenz. Diese fließen NICHT in Tier-A/B oben ein.

| id | aktuell | empfohlen | Begründung | Conf. |
|---|---|---|---|---|
| `digab-empfehlung-1-zu-1-aki` | p0 | **p2** | DIGAB = Verbandsempfehlung, kein Recht. Doppelt zu G-BA-RL. | hoch |
| `hygiene-empfehlungen-rki-fachverband` | p0 | **p1** | RKI/KRINKO = Soft-Law, eingezogen via §36 IfSG (bereits p0) | hoch |
| `aki-24-7-pflegefachkraft-praesenz` | p0 | **p1 (nur AKI)** | Nischensegment <5% aller Dienste | hoch |
| `aki-leitende-pflegefachkraft-qualifikation` | p0 | **p1 (nur AKI)** | AKI-spezifisch | hoch |
| `aki-beatmungsentwoehnung-potenzialerhebung` | p0 | **p1 (nur AKI)** | AKI-spezifisch | hoch |
| `aki-versorgungsvertrag-132l` | p0 | **p1 (nur AKI)** | AKI-spezifisch | hoch |
| `aki-uebergangsfrist-rezertifizierung-2026` | p0 | **p1 (nur AKI)** | Stichtag — Klären ob noch relevant (siehe §6 Frage 5) | mittel |
| `beatmung-notfallplan-stromausfall` | p0 | **p1 (nur Beatmung)** | Sub-Set AKI | hoch |
| `kinderkrankenpflege-fachweiterbildung-paediatrie` | p0 | **p1 (nur Päd.)** | Nischensegment | mittel |
| `tagespflege-mug-eigenstaendig` | p0 | **p1 (nur Tagespflege)** | Falsches Segment für ambulanten Launch | hoch |
| `pflege-wg-landesheimrecht-wtg` | p0 | **p1 (nur Pflege-WG)** | Bereits in Tier-B als conditional | hoch |
| `pflege-wg-38a-anbieterverantwortungstrennung` | p0 | **p1 (nur Pflege-WG)** | Bereits in Tier-B als conditional | hoch |
| `sapv-team-strukturqualitaet` / `sapv-btm-notfallvorrat` | p0 | **p1 (nur SAPV)** | Bereits in Tier-B als conditional | hoch |

### Niedrige-Confidence Demotes — DISKUSSIONS-Fragen an Lucas

- **DSGVO-TOM/VVT** (Devil sagt p1): Soll TOM/VVT bei kleinem Dienst (<20 MA) erst nach erster Aufsichtsanfrage? Devil-Argument: Sanktionspraxis schwach. Counter: bei Datenpanne ist Haftung enorm. **→ §6, Frage 4**
- **BetrSichV-Prüfung** (Devil sagt p1): Hat Standard-ambulanter Dienst eigene Pflegebetten/Lifter — oder nur PC/Drucker/Kfz? **→ §6, Frage 6**
- **Expertenstandards Sturz/Wunden**: §113a macht sie verbindlich, aber MD-Sanktion ist D-Note nicht Bußgeld. Day-1 oder 90-Tage?

---

## 5. Recherche-Bundles (für Phase 4)

| # | Bundle | Pflichten | Recherche-h | Reihenfolge | Begründung |
|---|---|---|---|---|---|
| **B1** | Zulassung & Versorgungsvertrag SGB XI | 7 (nach Dedup 5) | 9 h | **1.** | Ohne diesen Cluster läuft nichts. Definiert alle anderen Pflichten. |
| **B3** | MD-QPR + Expertenstandards + internes QM | 10 (nach Dedup 6) | 22 h | **2.** | Höchstes laufendes Sanktionsrisiko (Vergütungskürzung), jährliche MD-Prüfung |
| **B4** | ArbSchG/DGUV/BetrSichV Grundpflichten | 11 (nach Dedup 5) | 12.5 h (mit Dedup 6 h) | **3.** | Größter Dubletten-Cluster — Dedup schafft sofort Top-30-Slots frei |
| **B5** | ArbMedVV/BioStoffV/IfSG-Personalprävention | 5 (nach Dedup 4) | 6 h | **4. (parallel B6)** | Beschäftigungsverbot-Risiko (Masern), MD/BG-Prüffeld |
| **B6** | IfSG-Hygieneplan + KRINKO | 5 (nach Dedup 2) | 10 h (mit Dedup 3 h) | **4. (parallel B5)** | Gleicher Researcher: IfSG-Materie |
| **B7** | Patientenrechte/Dokumentation/Vertrag | 6 | 10 h | **5.** | Beweislastumkehr §630h — hohe zivilrechtliche Wirkung |
| **B8** | DSGVO/Schweigepflicht | 5 (nach Dedup 3) | 8 h (mit Dedup 5 h) | **6.** | Quick-Win mit externem DSB, klare Quellenlage |
| **B10** | Strafrecht/Abrechnung/Ausland | 4 | 6 h | **7.** | Awareness-Bundle, persönliche Strafbarkeit |
| **B9** | Pflege-WG/Tagespflege/Verhinderungspflege | 4 | 10 h | **8.** (bei VP-Fokus → **3.**) | Landesvariant. Bei Famora-VP-Fokus hoch-priorisieren |
| **B2** | AKI/SAPV/Kinder | 10 | 17 h | **9. (oder skip)** | Nur wenn Zielsegment einschließt — sonst auf p1 |

**Gesamtaufwand:** ~92 h roh / ~75 h nach Dedup. Brutto-Reihenfolge B1→B3→B4→B5+B6→B7→B8→B10→B9→B2.

---

## 6. Konkrete Diskussions-Fragen für den Workshop

**Diese kann nur Lucas beantworten — sie steuern die Tier-A/Tier-B-Verschiebungen:**

1. **Famora-Launch-Profil — VP-Schwerpunkt ja/nein?**
   User-Memory zeigt Verhinderungspflege als Famora-Kernkonzept. Wenn ja: `verhinderungspflege-abrechnung-39` von Tier-B nach Tier-A ziehen, und Bundle B9 als Recherche-Rang 3 (vor B4). Wenn nein (allgemeiner ambulanter Pflegedienst): Tier-B bleibt.

2. **Lieber ehrliche 22 Tier-A oder forcierte 30?**
   Devil sagt: nur 22-23 sind echte Show-Stopper. Wenn 30 erzwungen: 8 aus Tier-B vorziehen (Empfehlung: BA/Sifa, Arbeitsunfall-Anzeige, ArbMedVV-Vorsorge, Ersthelfer-Quote, MPBetreibV-Einweisung, Sturzprophylaxe, BtMVV-Doku, VVP §39). Lucas' Wahl, was kommunikativ besser wirkt.

3. **Zielsegment-Schärfung: Ambulant-Mainstream oder Multi-Segment?**
   Wenn Multi-Segment (AKI + SAPV + WG): 6-10 Demote-Items wandern in Tier-A zurück. Konfidenz steigt nur, wenn Lucas das Segment explizit benennt. Default-Annahme aller Spezialisten: Mainstream ambulant.

4. **DSGVO-TOMs/VVT als Tag-1 oder 90-Tage?**
   Devil-Position: schwache Sanktionspraxis, p1 reicht. Counter: Datenpanne = sofort Aufsicht + Mandanten-Vertrauensverlust. Für Famora-Produkt-Glaubwürdigkeit gegenüber Pflegedienst-Kunden eher Tier-A. Lucas entscheidet.

5. **AKI-Übergangsfrist 2026 — heute 31.05.2026: schon abgelaufen?**
   `aki-uebergangsfrist-rezertifizierung-2026` ist zeitkritisch. Externe Klärung nötig: Ist die G-BA-Rezertifizierungsfrist bereits durch (Stichtagsende) oder läuft Bestandsschutz noch? Wenn durch → komplett aus Inventar streichen, sonst p0 für AKI-Anbieter behalten.

6. **BetrSichV-Pflegebetten — Dienst-eigene Geräte oder Klient-via-Sanitätshaus?**
   Devil: Im ambulanten Setting hat Klient sein Lifter vom Sanitätshaus, Dienst hat nur Bürotechnik + Kfz. Wenn ja → Pflicht wird schmal, p1 reicht. Wenn Famora-Dienste Geräte stellen → p0 bleibt.

7. **Cross-Refs jetzt einführen oder später?**
   Konsistenz-Lane warnt: ohne `cross_refs`-Feld im Datenmodell entstehen die Duplikate beim nächsten Crawl wieder. Entscheidung: Schema-Erweiterung vor oder nach Top-30-Launch? Empfehlung: vor Launch, Aufwand ~1-2 PT.

---

## 7. Top-10 Imposter-Killer (Tier-A-Anteil) — Sales-Anker

Nur jene aus Imposter-Top-15, die auch in Tier-A landeten oder als Sales-Story unabhängig vom Tier funktionieren. Volle Beschreibungen siehe Imposter-Spezialist-Output.

| Rang | id (Tier) | Konversations-Anker |
|---|---|---|
| 1 | `masern-nachweis-einstellung` (A) | "Unsere Personalakten haben für jeden ab Jahrgang 1970 den Masern-Nachweis — auch für Honorarkräfte und Azubis. Ohne den darf keiner ans Bett." |
| 2 | `rolle-pdl-stellvertretung` (A) | "Unsere stellv. PDL hat die volle 460h-Weiterbildung — in NRW reicht keine normale Fachkraft als Vertretung. Wie habt ihr das gelöst?" |
| 3 | `rolle-dsb-bestellung-art37-dsgvo` (A) | "Wir haben einen externen DSB benannt und an die Landesdatenschutzbehörde gemeldet — wegen Art. 9 Gesundheitsdaten greift das ab dem ersten Mitarbeiter, nicht erst ab 20." |
| 4 | `abrechnungsbetrug-strafrecht` (A) | "Wir haben eine Compliance-Erklärung der Geschäftsführung im QM — wer Leistungen anders abrechnet als erbracht, sitzt persönlich vor der SOKO Pflege." |
| 5 | `ifsg-hygieneplan-§36` (A) | "Unser Hygieneplan §36 IfSG liegt griffbereit, das Gesundheitsamt darf jederzeit begehen — wir haben den Plan mit Eingangsstempel beim GA hinterlegt." |
| 6 | `dguv-v2-betriebsaerztliche-betreuung` (B) | "Unsere FaSi-Bestellungsurkunde hängt im Büro — formelle Pflicht ab dem ersten Mitarbeiter, nicht erst ab 50." |
| 7 | `arbmedvv-pflichtvorsorge-pflege` (B) | "Unsere Vorsorgekartei führen wir nach ArbMedVV — nicht nur einzelne G42-Bescheinigungen, sondern strukturiert." |
| 8 | `verhinderungspflege-abrechnung-39` (B/A?) | "Wir haben unser §39-Abrechnungsschema mit dem KZP-Übertrag schwarz auf weiß — bei falscher Tag-Hochrechnung ab PG 4 läuft das schnell als Betrug nach §263 StGB." |
| 9 | `dguv-v1-ersthelfer-quote` (B) | "Unsere Ersthelfer-Quote steht als Aushang im Büro — mit DGUV-Zertifikaten, nicht nur Examen. BLS-Training reicht nicht." |
| 10 | `ausland-pflegekraefte-anerkennungsverfahren` (B) | "Unsere ausländischen Kolleg:innen mit Defizitbescheid arbeiten bei uns als Hilfskraft — Vorbehaltsaufgaben gehen erst nach Kenntnisprüfung." |

---

## Workshop-Ablauf-Vorschlag (60-90 min)

1. **15 min** — §1 Konsolidierung durchwinken (Dedup-Liste ist Konsens, keine Diskussion nötig)
2. **20 min** — §6 Fragen 1-3 entscheiden (Profil, 22 vs. 30, Segment) — das steuert alle weiteren Verschiebungen
3. **20 min** — §2 Tier-A durchgehen, Konflikte 1-3 final entscheiden, fehlende aus §3 nachziehen falls 30 erzwungen
4. **15 min** — §4 Demotes confirmen, niedrig-Confidence-Fragen (4,5,6) entscheiden
5. **10 min** — §5 Recherche-Reihenfolge fixieren, B9-Position abhängig von Frage 1
6. **10 min** — §7 Sales-Anker priorisieren für Messe-Material

**Output am Ende:** Finalisierte Top-30 (oder Top-22) als YAML-Update + Recherche-Auftrags-Reihenfolge.