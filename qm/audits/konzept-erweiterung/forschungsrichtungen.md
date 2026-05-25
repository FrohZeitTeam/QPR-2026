# Forschungsrichtungen — Wohin lohnt sich Forschung & Entwicklung?

> Strategische Standortbestimmung des Teammate **forschung** (Team `qpr-konzept`).
> Stand 2026-05-25. Frage: *Wo liegt die lohnendste F&E-Richtung* — zwischen den Polen
> „mehr Alltags-Anwendungsfelder" (Teammate **alltag**) und „bessere Prüfungsmappe"
> (Teammate **mappe**), und darüber hinaus (Daten / Integration / KI / Markt)?
>
> Geerdet in: `README.md`, `docs/qpr-readiness-redesign-konzept.md` (Vision:
> „intelligentes vernetztes QM-System, Single Source of Truth + Schlussfolgerung +
> Generierung"), `docs/redesign-plan/10-master-synthese.md` (148 intake-Einheiten,
> Engine/Schema-Umbau AP0–AP7), `docs/persona-tests/_use-cases-untapped.md`
> (Multi-Org als größter Markthebel). Markt-/Regulatorik-Kontext per WebSearch (Quellen unten).

---

## 0. Der eine Befund, der alles rahmt

Drei Dinge aus dem Marktscan ändern, *wo* Wert liegt — und damit, wohin wir forschen sollten:

1. **Das System-of-Record gehört den Incumbents.** MEDIFOX DAN + Connext Vivendi
   besitzen die Pflegedokumentation (>50 Mio. € bzw. ~39 Mio. € Umsatz). Wer mit ihnen
   um „die zentrale Doku" konkurriert, verliert. **Unser Platz ist die Schicht *über*
   der Doku: Prüfungs-/QM-Intelligenz, die deren Daten konsumiert, nicht ersetzt.**
2. **Die QPR ab 1.7.2026 prüft Ergebnis- statt Strukturqualität.** Stichprobe von
   **9 versorgten Personen**, direktes Gespräch mit Pflegefachpersonen,
   **Plausibilitätskontrolle** (gemeldete Indikatoren ↔ Realität vor Ort). Eine
   „vollständige Mappe" allein besteht diese Prüfung nicht mehr — gefragt ist eine
   **plausible, personenbezogene Wirksamkeits-Geschichte**. Das verschiebt Wert von
   *Dokumenten-Sammeln* zu *Fall-Plausibilität + Selbstbefähigung der Fachkraft im Gespräch*.
3. **Single-Org ist der harte Deckel.** `User.org_id` = ein FK auf eine Org; kein
   Org-Switch, Billing pro Org. Die drei attraktivsten Marktsegmente (QM-Berater,
   Franchise/Verbund, Träger) scheitern alle daran. Ein Multi-Org-Fundament ist der
   *einzelne* größte Markthebel — aber Plattform-Investition, kein Inhalt.

**Konsequenz für die Polarität alltag↔mappe:** Beide Pole sind *Inkremente auf derselben
Engine*, nicht echte Alternativen. Die strategisch lohnendste Richtung ist weder „mehr
Alltag" noch „bessere Mappe" für sich, sondern das **gemeinsame Fundament, das beide erst
verteidigbar macht: die vernetzte Datenwahrheit + die Fall-/Plausibilitäts-Intelligenz.**
„Alltag" und „Mappe" sind die zwei *Ausgabekanäle* dieses Fundaments.

---

## 1. Sechs Forschungsrichtungen

Jede mit These · erwartetem Nutzen · Risiko/Unsicherheit · Voraussetzungen.

### R1 — Daten-Moat: die vernetzte QM-Wahrheit härten (Engine/Graph-Schicht)
- **These:** Der eigentliche, kopiersichere Wert ist nicht ein Dokument oder eine Frage,
  sondern der **Graph** „Fakt → Frage → Dokument → Nachweis → Item-Status", der EINE
  Eingabe überallhin propagiert (Vision §6a). Je dichter vernetzt, desto höher die
  Wechselkosten und desto schwerer kopierbar.
- **Nutzen:** Macht *alle* anderen Richtungen billiger (Alltag, Mappe, Multi-Org, KI
  greifen auf dieselbe `facts`-Schicht zu). Erfüllt die Inhaber-Vision direkt.
- **Risiko:** Größter Bauaufwand (AP1–AP3, Migrationen 0017–0020); vor Reife kein
  sichtbarer Endnutzer-Wert → „Plattform-Falle". Katalog-Code-Reconciliation
  (Querschnitt-Befund 1 der Master-Synthese) ist Vorbedingung und unterschätzt.
- **Voraussetzungen:** AP0-Fixes zuerst (fachliche Katalog-Korrekturen, Mapping-Bugs);
  `facts_service` + Regel-Registry + `readiness_engine.derive()`.

### R2 — Fall-/Plausibilitäts-Intelligenz (die QPR-2026-Antwort)
- **These:** Die neue Prüfung ist *personen-* und *plausibilitätsgetrieben* (9er-Stichprobe,
  Inaugenscheinnahme, Fachkraft-Gespräch). Ein Modul, das **pro versorgter Person** prüft,
  ob die Wirksamkeits-Kette (Bedarf→Planung→Maßnahme→Ergebnis) plausibel und im Gespräch
  vertretbar ist, trifft den Kern des Paradigmenwechsels — dort, wo die Incumbents (reine
  Doku) und eine reine Mappe (nur Dokumente) *nicht* hinreichen.
- **Nutzen:** Stärkstes fachliches Alleinstellungsmerkmal; adressiert die echte Angst der
  Dienste („D-Befund = K.O."). Speist direkt den Fachgespräch-Simulator (im Datenmodell
  schon vorgesehen).
- **Risiko:** Fachlich anspruchsvoll und haftungsnah — falsche „grün"-Signale sind
  gefährlich. Braucht belastbare Primärquellen-Abnahme (die 9 KLÄREN-Punkte aus dem
  Experten-Review sind noch offen).
- **Voraussetzungen:** R1-Engine (Signal-Stränge QB1–3 / QB4-Schutz / QB5-QM getrennt);
  Personen-/Fall-Ebene im Datenmodell; Experten-Endabnahme.

### R3 — Multi-Org-Fundament (Markterschließung Berater/Verbund/Träger)
- **These:** Ein „Account → viele Tenants" + Org-Switch + Sammel-Dashboard
  (`parent_org_id`) erschließt mit *einem* Bau drei Segmente gleichzeitig (Untapped #3/#4c/#8).
- **Nutzen:** Größter *Markt*-Hebel (Kanal + Mengenlizenz + Partner-Tier 45–60 €/Mandant).
  Berater werden zum Vertriebskanal statt Wettbewerb.
- **Risiko:** Plattform-Investition (Aufwand L), Auth/Billing/Tenancy-Umbau berührt
  Sicherheitskern (Cross-Tenant-404-Garantie!). Ohne Nachfragebeweis spekulativ.
- **Voraussetzungen:** Pilot-LOI eines Beraters/Verbunds *vor* dem Bau (Nachfrage-Validierung);
  Tenancy-Refactor mit Sicherheits-Review.

### R4 — Integration / Daten-Import aus den Doku-Systemen
- **These:** Statt gegen MEDIFOX/Vivendi zu konkurrieren, **andocken** — Stammdaten,
  Mitarbeiter, Leistungen, Ereignisse importieren (Datei-Export → später API/GDT/FHIR).
  Das senkt die Eingabelast (Kern-Painpoint) und füttert R1.
- **Nutzen:** Killt die „Doppeleingabe"-Hürde, die jedes QM-Tool bremst; macht uns zum
  *Komplement* statt Konkurrent; verstärkt den Moat (mehr Fakten → dichterer Graph).
- **Risiko:** Incumbents bieten keine offenen APIs gern an; Datenqualität/-formate
  heterogen; Schnittstellenpflege ist Dauer-Last. DSGVO-Auftragsverarbeitung.
- **Voraussetzungen:** R1-`facts`-Schema als Importziel; mit 1–2 konkreten Quellsystemen
  beginnen (CSV/Export-Mapping als MVP, nicht Voll-API).

### R5 — Generative KI-Schicht (Konzept-Generator + Fachgespräch-Simulator)
- **These:** Die im Datenmodell vorgesehenen KI-Module (Konzept-Generator,
  Fachgespräch-Simulator) heben das Produkt von „Vorlage ausfüllen" zu „individuelle,
  einrichtungsspezifische QM-Welt + Prüfungs-Sparring".
- **Nutzen:** Hoher wahrgenommener Mehrwert, starkes Marketing-Narrativ, differenziert
  gegen statische Vorlagen-Anbieter. Fachgespräch-Simulator passt exakt zur
  Gesprächs-Prüfung der QPR-2026.
- **Risiko:** Halluzinations-/Haftungsrisiko in reguliertem Feld; ohne R1-Faktenbasis
  produziert KI generischen Text statt einrichtungsspezifischer Wahrheit. Kosten/Latenz.
- **Voraussetzungen:** R1 (Faktenbasis als Grounding/RAG-Kontext), R2 (Fachlogik);
  klare Mensch-im-Loop-Freigabe; nutzt die latest Claude-Modelle mit Prompt-Caching.

### R6 — Outcome-Benchmark / anonymisierter Branchen-Datensatz (langfristiger Daten-Moat)
- **These:** Mit genug Diensten auf der Plattform entsteht ein anonymisierter
  Vergleichsdatensatz („Wie steht Ihr Dienst vs. vergleichbare Dienste in QB1–5?").
  Das ist ein *netzwerk-* und *datengetriebener* Moat, den niemand ohne Marktanteil hat.
- **Nutzen:** Verteidigbarkeit, die mit jedem Kunden wächst; Upsell (Benchmark-Tier);
  potenzieller B2B2G-Wert (Verbände, Kassen).
- **Risiko:** Erst ab kritischer Masse relevant (Henne-Ei); DSGVO/Wettbewerbsrecht beim
  Daten-Pooling; Reputationsrisiko bei Fehlinterpretation.
- **Voraussetzungen:** R1 (strukturierte Fakten), nennenswerte Kundenbasis, Datenschutz-/
  Anonymisierungs-Konzept. → **Spätwette, nicht jetzt.**

---

## 2. Einordnung von „alltag" und „mappe" + ehrliche Priorisierung

> Anfrage an beide Teammates nach ihren Top-3 ist raus (SendMessage). Diese Einordnung
> wird mit deren Antworten konkretisiert; die *strukturelle* Bewertung steht aber schon:

- **„Mappe" (Teammate mappe)** = der **Ausgabekanal für die Prüfung**. Notwendig, aber
  als *isolierte* Stärke entwertet: Die QPR-2026 prüft nicht mehr Dokumenten-Vollständigkeit,
  sondern Plausibilität am Fall. Eine bessere Mappe ist nur dann ein echter Hebel, wenn sie
  aus R1/R2 **lebende, personenbezogene Nachweise** zieht („Sie beherrschen Risiken — hier
  3 dokumentierte Ereignisse als Beleg"). → **Mappe ist Pflicht-Hygiene + Vitrine des Moats,
  kein eigenständiger Moat.**
  - **Bestätigte Top-3 (von mappe, 2026-05-25; Detail `bessere-pruefungsmappe.md`):**
    (1) **Coverage-Deckblatt** gegen den Slot-Katalog (Vollständigkeits-Garantie Seite 1) —
    Aufwand **S** (Daten/Renderer existieren, nur Verdrahtung); (2) **Prüfer-Index
    Item→Beleg** (QB3.2.1 → Beleg + Seite, „denkt wie der MD") — Aufwand **M**; (3)
    **digitale interaktive Web-Mappe** (Viewer, Ampel-Baum, Read-only-Link für MD) — Aufwand
    **L**, höchstes Risiko (Sicherheit signierter Links, DSGVO, + offene Annahme: nutzt der
    Prüfer am Prüftag überhaupt einen Online-Link?). **Einordnung:** Hebel 1+2 sind genau die
    „Vitrine des Moats" — sie hängen *direkt* an der Korrektheit von Slot-Katalog und
    `item_codes`, also an **AP0-Fixes + R1**; mappe nennt das Falsch-grün-/Mapping-Risiko
    selbst als Hauptunsicherheit. Das bestätigt: **bessere Mappe ist günstig (S/M), aber nur
    so gut wie die darunterliegende Fachlogik** → R1/AP0 ist Vorbedingung, nicht Konkurrenz.
    Hebel 1 ist ein echter Quick-Win (S, geringes Risiko), sobald der Katalog fachlich sauber
    ist. mappe nennt zudem selbst die **Brücke zu alltag**: die digitale Mappe (Hebel 3) ist
    außerhalb des Prüftags ein lebendes Dokumentenlenkungs-Cockpit.
- **„Alltag" (Teammate alltag)** = der **Ausgabekanal für Bindung/Frequenz**. Je mehr das
  Tool im Tagesgeschäft genutzt wird (Ereignislog, laufende To-dos, Fortbildungs-Fristen),
  desto mehr Fakten fließen in R1 und desto höher die Wechselkosten. → **Alltag ist der
  Motor, der den Datengraphen füllt — strategisch wertvoller als „Mappe", weil er den Moat
  speist statt ihn nur zu zeigen.** Risiko: konkurriert frontal mit der Tages-Doku der
  Incumbents, wenn er zu breit zielt; muss QM-/prüfungsnah bleiben, nicht „noch eine Doku".
  - **Bestätigte Abgrenzung (von alltag, 2026-05-25):** Alltags-Jobs wie Fortbildungs-Wächter
    und Tour-/Vertretungs-Check sind **wiederkehrende Trigger-Konsumenten** der Regelschicht
    (`staff_qualification_check`, `org_facts`) — sie sollen den **Output der generalisierten
    Regel-Engine aus R1 konsumieren, NICHT eigene Schwellwert-Logik duplizieren**. Das
    untermauert die Reihenfolge „R1 zuerst": Ohne die generalisierte Engine müssten Alltags-
    Felder Logik nachbauen, die R1 ohnehin liefert. R1 ist damit nicht nur Moat, sondern
    direkte Voraussetzung für saubere, nicht-redundante Alltags-Module.

**Priorisierung (Wette):**

| Rang | Richtung | Begründung |
|---|---|---|
| **1 (jetzt)** | **AP0-Fixes + R1-Engine-Kern** | Ohne korrekte Fachlogik und `facts`-Schicht ist alles andere instabil. AP0 verbessert sofort das Live-Produkt (kein Schema-Risiko), R1 ist das gemeinsame Fundament. |
| **2 (jetzt parallel)** | **R2 Fall-/Plausibilitäts-Intelligenz** | Direkteste Antwort auf den QPR-2026-Paradigmenwechsel; das fachliche Alleinstellungsmerkmal. Speist „Mappe" mit lebenden Nachweisen und „Alltag" mit sinnvollen To-dos. |
| **3 (Quick-Win, parallel)** | **„Alltag"-Inkremente, die R1 füttern** + Leichte Sprache/Glossar + **Mappen-Hebel 1 (Coverage-Deckblatt, S)** | Bindung + Faktenzufluss bei kleinem Aufwand; adressiert den dokumentierten P1-Befund. Alltag bevorzugt, weil er den Moat *speist*; Coverage-Deckblatt (mappe-Hebel 1) ist ebenfalls S und liefert sofort sichtbaren Prüfungswert — aber **erst sinnvoll nach AP0** (sonst Falsch-grün-Risiko). |
| **4 (Markt-Wette, LOI-gated)** | **R3 Multi-Org** | Größter Markthebel, aber erst nach Pilot-LOI bauen — sonst spekulative Plattform-Investition. |
| **5 (Komplement)** | **R4 Integration / Import** | Senkt Eingabelast, macht uns zum Komplement der Incumbents. Als CSV/Export-MVP klein startbar; Voll-API später. |
| **6 (später)** | **R5 KI-Schicht**, dann **R6 Benchmark** | KI erst auf belastbarer Faktenbasis (R1) sinnvoll; Benchmark erst ab kritischer Masse. |

**Die Kernwette in einem Satz:** *Nicht* „Alltag vs. Mappe" entscheiden, sondern in
**R1 (Daten-Moat) + R2 (Plausibilität)** investieren und Alltag/Mappe als deren zwei
Ausgabekanäle bauen — Alltag priorisiert, weil er den Graphen füllt, Mappe als Vitrine.

---

## 3. 12-Monats-Forschungs-Roadmap (Skizze)

> Quartale ab Juni 2026. „F" = Forschungs-/Validierungs-Anteil, „B" = Bau.

**Q1 (Jun–Aug 2026) — Fundament + Prüfungs-Stunde-Null (1.7.2026!)**
- B: AP0-Fixes scharf (QB1-Skalen, QB5-Intervalle, §-Anker, Mapping-Bugs, `_derive_bewertungstyp`).
- B: R1-Engine-Kern (`facts_service`, Regel-Registry, `derive()`), QB1 als Referenz (AP4).
- F: 9 KLÄREN-Punkte des Experten-Reviews mit Primärquellen abschließen (Vorbedingung R2).
- F: R3 Nachfrage-Validierung — 3–5 QM-Berater/Verbünde für Pilot-LOI ansprechen.

**Q2 (Sep–Nov 2026) — Plausibilität + Alltag, der den Graphen füllt**
- B: R2 Fall-/Plausibilitäts-Modul (Personen-/Fall-Ebene, Wirksamkeits-Kette, Signal-Stränge).
- B: Alltags-Inkremente mit hohem Faktenzufluss (Ereignislog→Item-Kopplung, Fortbildungs-Fristen,
  laufende To-dos) + Leichte Sprache/Glossar (Quick-Win).
- B: Rollout QB2–QB5 (AP5).
- F: Mit echten Pilot-Diensten testen, ob „Plausibilität" die MD-Realität trifft (Persona-Runden +
  idealerweise 1 reale Vor-Prüfung begleiten).

**Q3 (Dez 2026–Feb 2027) — Vernetzung scharf + Markt-Skalierung**
- B: AP6 Vernetzung (Leistungs-Relevanz 3-stufig, Mitarbeiter→Qualifikation, Dokument→„belegt").
- B: R3 Multi-Org *falls LOI bestätigt* (Tenancy-Refactor + Sicherheits-Review) → Berater-/Verbund-Tier.
- B: AP7 Output-Redesign („Stärken + Maßnahmenplan mit Ein-Klick-Vorlagen") — die *neue* Mappe als Vitrine.
- F: R4 Integration-Spike — 1 Quellsystem-Export (CSV-Mapping) als Import-MVP evaluieren.

**Q4 (Mär–Mai 2027) — Intelligenz oben drauf**
- B: R5 KI-Schicht v1 (Fachgespräch-Simulator zuerst — passt zur Gesprächs-Prüfung; RAG auf R1-Fakten,
  Mensch-im-Loop). Konzept-Generator v1.
- F: R6 Benchmark-Vorstudie (Datenschutz-/Anonymisierungs-Konzept, erst bei ausreichender Basis).
- F: Rückblick: Welche Richtung zeigt reale Retention/WTP? → Roadmap Jahr 2 neu gewichten.

**Durchgängig:** Experten-Fachabnahme vor jedem Inhalts-Scharfschalten; Persona-Test-Runden als
laufendes Querschnitt-Kriterium; PDF-QA-Gate vor Deploy.

---

## 4. Was ich bewusst NICHT empfehle (jetzt)
- **Eigene Voll-Pflegedokumentation** bauen — Frontalkampf gegen MEDIFOX/Vivendi, verloren.
- **R6 Benchmark vorziehen** — kein Wert ohne kritische Masse, hohes DSGVO-Risiko.
- **R3 Multi-Org spekulativ bauen** — erst LOI, sonst teure Plattform-Wette ins Blaue.
- **„Mappe" als eigenständigen Schwerpunkt** — ohne R1/R2 nur ein Dokumenten-Ordner, den die
  QPR-2026 nicht mehr belohnt.

---

## Quellen (Markt/Regulatorik)
- [MD Bund — Qualitätsprüfungen ambulante Pflege](https://md-bund.de/themen/pflegequalitaet/qualitaetspruefungen-ambulante-pflege.html)
- [MD Bund — Richtlinien veröffentlicht (PM 2025)](https://md-bund.de/presse/pressemitteilungen/2025/richtlinien-fuer-qualitaetspruefungen-in-ambulanten-pflegediensten-veroeffentlicht.html)
- [ppm-online — Neue QPR 2026](https://www.ppm-online.org/ambulante-pflege/neue-qpr/)
- [qpr-ambulant.de — Die neuen QPR ambulant](https://qpr-ambulant.de/)
- [livento-bildung — QPR ambulant ab 1.7.2026](https://livento-bildung.de/was-aendert-sich-bei-der-pruefung-von-ambulanten-einrichtungen-ab-1-juli-2026/)
- [MEDIFOX DAN — Software ambulante Pflege](https://www.medifoxdan.de/software-ambulante-pflege/)
- [Handelsblatt — Medifox Dan steht zum Verkauf (Marktgrößen)](https://www.handelsblatt.com/technik/thespark/gesundheitsbranche-pflegesoftwareanbieter-medifox-dan-steht-zum-verkauf/28220880.html)
- [Monitor Versorgungsforschung — Was sich 2026 ändert](https://www.monitor-versorgungsforschung.de/en/news/das-aendert-sich-2026-in-gesundheit-und-pflege/)
