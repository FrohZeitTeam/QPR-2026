# Persona-Profile — Atlas-Cockpit (Phase 5)

**Status:** Profil-Definition (Stand 2026-05-31)
**Scope:** Vorbereitung der Test-Suite fuer das Atlas-Cockpit (Phase-5-Issues #251–#282).
**Verwendung:** Diese Profile sind die Persona-Linse fuer (a) internen Cross-Modell-Review pro Cockpit-Issue (Phase 5a, UI noch nicht klickbar) und (b) den ersten Live-Walkthrough, sobald das Cockpit-Frontend (Phase 5b) auf einer Staging-Umgebung verfuegbar ist.

**Abgrenzung zu Runden 1–13:** Die bisherigen Personas (Sonnenhof, Vitalplus, …) sind QPR-/MD-fokussiert (Readiness-Wizard, Vorlagen-Generator, Mappe-PDF). Das Cockpit-Scope ist **breiter**: Pflichten-Atlas (DSGVO, ArbSchG, IfSG, DGUV, MD-QPR, …), Rollen-Dashboards, Inferenz-Vorschlaege, Express-Modus. Bestehende Personas bleiben fuer den QPR-Pfad gueltig; die hier definierten 5 Personas decken die Cockpit-spezifischen Szenarien ab.

**Reuse:** Demografie/Org-Daten lehnen sich an `profil-vocabulary.yaml` an (30 Stammdaten-Felder). Die Fixtures-YAMLs (`apps/web/tests/personas/fixtures/<name>.yaml`) werden in einem Folge-Schritt erzeugt, sobald die Inferenz-Engine (Issue 'Inferenz-Engine: Regelauswertung pro Pflicht') deploybar ist.

---

## Persona 1 — Dr. Sandra Vogt, externe Datenschutzbeauftragte (DSB-Beratungs-Szenario)

**Hintergrund:** 47, promovierte Juristin, fuehrt eine DSB-Beratung in Koeln mit 14 Mandanten (12 Pflegedienste, 2 Tagespflegen). Loggt sich in das Cockpit ihres groessten Mandanten ein („Pflegestern GmbH", 28 MA, NRW, ambulant) — nicht als Inhaberin, sondern als externe DSB mit Lese- und Kommentar-Rechten. Erste Pruefung steht in 8 Wochen an.

**Motivation:** „Ich will in 10 Minuten sehen, welche der 31 DSGVO-Pflichten der Mandant noch offen hat — und nichts anderes. Wenn das Cockpit mir auch DGUV V1 und Hygieneplan vor die Nase setzt, mache ich es zu und nehme meine Excel-Liste."

**Erwartung:** Rollen-Filter `/cockpit/rolle/dsb` (#261) zeigt **nur** Pflichten mit `verantwortlich: datenschutzbeauftragte`. Sub-Score „X % Ihrer DSB-Pflichten erfuellt". Jede Pflicht hat klare Begruendung („faellt unter Sie, weil Mandant > 20 MA mit personenbezogener Verarbeitung").

### Szenarien

**1.1 — Erst-Login auf Rollen-Dashboard.**
Was wird getestet: `/cockpit/rolle/dsb` rendert ausschliesslich DSB-Pflichten (DSGVO Art. 30 Verzeichnis, Art. 32 TOMs, BDSG § 38 Bestellung, Art. 35 DSFA bei Pflege-Apps). Header-Score `42 %` (8 von 19 erfuellt). Ueberfaellig-Sektion zeigt 3 rote Pflichten oben.
Erwartet: Disjunkte Liste zur QMB-Sicht (`/cockpit/rolle/qmb`), keine MD-QPR-Pflichten, keine Hygieneplan-Pflichten.
Was schief gehen koennte: Atlas-Eintrag hat `verantwortlich: qmb,datenschutzbeauftragte` als Komma-Liste statt Enum-Array → DSB sieht QMB-Pflichten mit. Oder Filter macht Substring-Match auf „datenschutz" → Datenschutzkonzept-QM-Pflicht (QMB-Verantwortung) rutscht in DSB-Liste.

**1.2 — Pflicht „Verzeichnis der Verarbeitungstaetigkeiten (VVT)" oeffnen.**
Was wird getestet: Detail-View zeigt rechtliche Grundlage (DSGVO Art. 30 Abs. 1), Begruendung („Mandant verarbeitet Gesundheitsdaten i. S. v. Art. 9 → VVT-Pflicht unabhaengig von Mitarbeiterzahl"), Tier (A), naechste Aktion („Vorlage VVT herunterladen + auf Mandant anpassen").
Erwartet: Kein KI-Halluzinations-Paragraph („§ 47b DSGVO" o. Ae.), Quellenangabe aus `qm-research/scope/atlas-quellen.yaml`.
Was schief gehen koennte: Inferenz-Engine begruendet mit Schwellwert „> 20 MA" — falsch, VVT-Pflicht trifft ab dem ersten Verarbeitungsvorgang. Vogt erkennt den Fehler binnen Sekunden und verliert Vertrauen.

**1.3 — DSB-Bestellungs-Pflicht (BDSG § 38 ab 20 MA) bei 18-MA-Mandant.**
Was wird getestet: Wechsel auf zweiten Mandanten („Pflegelicht ambulant", 18 MA). DSGVO-Pflicht „DSB schriftlich benennen" steht auf `status_vorschlag: nicht-erforderlich` mit Begruendung „BDSG § 38 erst ab 20 staendig mit automatisierter Verarbeitung Beschaeftigten".
Erwartet: Inferenz greift sauber. Bei 19 MA + Tagespflege-Erweiterung: Pflicht steht auf `status_vorschlag: pruefen` mit Hinweis „Schwellwert bald erreicht".
Was schief gehen koennte: Engine inferiert hart auf `nicht-erforderlich` ohne den 20-MA-Puffer-Hinweis. Wachstums-Persona (#1 Wachsender-Dienst aus Issue #282) bekommt Pflicht-Aenderung erst nach Onboarding-Profil-Update — also zu spaet.

**1.4 — DSFA fuer Pflege-Software.**
Was wird getestet: Mandant hat „MEDIFOX dan" als Pflege-Software im Profil. Cockpit schlaegt DSFA-Pflicht vor mit Begruendung „Verarbeitung sensibler Daten i. S. v. Art. 9, hohes Risiko nach DSK-Liste".
Erwartet: Vorschlag mit Quelle (DSK-Whitelist/Blacklist Stand 2024).
Was schief gehen koennte: Cockpit nennt Software-Namen falsch („MEDIFOX dan AG" statt „MEDIFOX dan GmbH"), oder DSFA-Pflicht greift auch bei Anbietern, fuer die die DSK das nicht fordert (overshoot).

**1.5 — Multi-Mandant-Wechsel.**
Was wird getestet: Vogt wechselt per Top-Bar-Switcher zwischen 3 Mandanten in 60 Sekunden. Pro Mandant: DSB-Dashboard mit eigenem Sub-Score, eigene Pflicht-Liste.
Erwartet: Sauberer Org-Switch (kein Cache-Bleed wie in R13-P1 KI-Maßnahmen-Cache), klare Mandanten-Anzeige im Header.
Was schief gehen koennte: `_gap_signature`-aehnliches Caching auch im Cockpit-Backend (`/api/pflichten?verantwortlich=dsb`) → Pflicht-Liste zeigt Daten des ersten Mandanten an. Oder Org-Switcher fehlt komplett, weil Issue Phase 5 nur „Inhaber-Login" denkt.

---

## Persona 2 — Tomasz Krawczyk, PDL mit Brandschutz-Hut (Brandschutzhelfer-Tracking)

**Hintergrund:** 39, PDL seit 2018, „Hilfe24 GmbH" (24 MA, BY, ambulant + 1 Tagespflege). Tomasz ist zusaetzlich Brandschutzbeauftragter und benannter Brandschutzhelfer. Drei weitere Mitarbeitende sind als Brandschutzhelfer ausgebildet (Vorgabe DGUV V1: 5 % der Belegschaft, hier 2 — er hat zur Sicherheit 4). Letzte Schulung war vor 28 Monaten — die 24-Monats-Wiederholungsfrist (ASR A2.2) ist gerissen.

**Motivation:** „Ich will sehen: wer ist Brandschutzhelfer, wann war die letzte Schulung, wann ist die naechste. Und ich will den drei anderen einen Self-Service-Link schicken, damit sie ihren Schulungs-Nachweis selbst hochladen — ich habe keine Zeit, jedem PDF-Anhang aus WhatsApp hinterherzulaufen."

**Erwartung:** Pflicht „Brandschutzhelfer benennen + 24-monatlich schulen" (DGUV V1 § 22) im Cockpit. Status „ueberfaellig". Sub-View „Brandschutzhelfer" mit Liste, Status (gruen/gelb/rot pro Person), Self-Service-Upload-Link.

### Szenarien

**2.1 — Pflicht-Status korrekt aus Datum inferieren.**
Was wird getestet: Pflicht „Brandschutzhelfer-Wiederholungsschulung" hat `letzte_aktion_am: 2024-01-15`. Inferenz-Engine setzt Status auf `ueberfaellig` (heute 2026-05-31 → 28 Monate, Frist 24).
Erwartet: Rote Karte mit Klartext „Letzte Schulung 28 Monate her, Frist 24 Monate (ASR A2.2). Naechste sofort."
Was schief gehen koennte: Engine rechnet in Jahren („2 Jahre", >= 2 → noch okay), zaehlt Kalenderjahre statt Monate, oder ignoriert ASR-A2.2-Frist und nimmt nur DGUV V1 (das keinen exakten Rhythmus nennt) → Status faelschlich gruen.

**2.2 — Brandschutzhelfer-Liste (Atlas + Profil-Daten).**
Was wird getestet: Sub-View zeigt die 4 Helfer aus `org.brandschutzhelfer[]` (Profil-Feld aus 30er-Vocab). Pro Person: Name, E-Mail, Schulungs-Datum, Status (rot/gelb/gruen abhaengig von Frist).
Erwartet: Tabelle mit Sort/Filter. Personen ohne Mail-Adresse haben deaktivierten „Link senden"-Button mit Tooltip „Mail-Adresse im Profil ergaenzen".
Was schief gehen koennte: View nimmt `org.bestehende_rollen.brandschutzhelfer = true` als binaer und zeigt keine Personenliste — Tomasz muss zurueck ins Onboarding-Profil, um Personen zu pflegen (Reibung). Oder: Personen-Liste lebt nur als Frontend-State und persistiert nicht im Backend → naechster Login alles weg.

**2.3 — Self-Service-Upload-Link an alle 3 ausloesen.**
Was wird getestet: Tomasz klickt „Link an alle senden". System erzeugt 3 Tokens (`secrets.token_urlsafe(48)` analog zu R13-MD-Versand), schickt 3 Mails, zeigt Status „2 versendet, 1 fehlgeschlagen (lukas@…: bounce)".
Erwartet: Audit-Log persistiert (wer, wann, an wen, Token-ID). 7-Tage-TTL per Token. Empfaenger-Liste vorher zur Bestaetigung anzeigen (Two-Step, da R13-P0 Lehrgeld).
Was schief gehen koennte: Mail-Versand ist Fire-and-forget wie in R13 (Exception geschluckt). Oder: Token ohne TTL → 6 Monate spaeter laedt jemand seinen alten Token-Link mit Phishing-Risiko. Oder: Empfaenger-Adressen werden ohne Domain-Check verschickt → Tippfehler (`lukas@hilfe23.de`) geht an fremde Person.

**2.4 — Self-Service-Upload-Form (Empfaenger-Sicht).**
Was wird getestet: Anna Meier (Brandschutzhelferin) oeffnet Link auf Handy. Sieht: „Hallo Anna, Tomasz hat dich gebeten, deinen Schulungsnachweis hochzuladen. PDF/JPG bis 10 MB." Upload → Bestaetigung.
Erwartet: Kein Login noetig (Token reicht). Upload landet im Mandanten-Storage mit `uploaded_by: anna@hilfe24.de via token`. Pflicht-Status der Person springt nach Validierung (Datum + Trainer-Name) auf `gruen`.
Was schief gehen koennte: Form verlangt Login → Anna hat keinen Account → Friction-Bounce. Oder: Upload landet im falschen Mandanten (Token nicht org-scoped). Oder: Datei wird mit Klarnamen im Pfad gespeichert (DSGVO-Verstoss).

**2.5 — Quartalsbericht „Wer ist gruen / gelb / rot".**
Was wird getestet: Tomasz oeffnet `/cockpit/rolle/pdl` → Tab „Aufgaben" → Schulungs-Status aller 24 MA fuer alle delegierten Pflichten (Erste-Hilfe, Brandschutz, Hygiene-Unterweisung, DGUV V1 Unterweisung).
Erwartet: Pivot-Tabelle MA x Pflicht mit Ampel-Status. Export als CSV/PDF.
Was schief gehen koennte: View skaliert nicht (rendert 24 x 12 Pflicht-Karten flach untereinander). Oder: Status pro Person ist nur global pro Pflicht (Pflicht „rot", weil eine Person rot) — Tomasz braucht aber wer konkret.

---

## Persona 3 — Birgit Hassel, Inhaberin im Express-Modus (Morgen-Pruefung-Notfall)

**Hintergrund:** 56, Inhaberin „Pflegehand Hassel" (11 MA, RP, ambulant). Hat heute Abend per Brief vom MD erfahren, dass morgen frueh 9:00 die Regelpruefung kommt — die ihr eigentlich vor 2 Wochen schon hatte angekuendigt werden sollen (Brief lag bei der vorherigen QMB in der Schublade, die letzte Woche gekuendigt hat). Es ist 22:00 Uhr. Sie hat keine QM-Software und keinen Berater.

**Motivation:** „Ich brauche eine Liste, was ich morgen frueh um 9 vorzeigen koennen muss. Keine Erklaerungen zu QPR-2026. Keine Lern-Module. Eine Checkliste — abhaken, fertig, schlafen, hingehen."

**Erwartung:** Express-Modus (#256) als zweite gleichberechtigte Option direkt auf Start. Pro Pflicht 3 Aktionen (E/N/S Tastatur). Fortschritts-Bar mit Zeit-Schaetzung. Am Ende: was hat sie, was fehlt, was ist mit „spaeter" markiert.

### Szenarien

**3.1 — Express-Pfad-Auswahl, 15-Sekunden-Einstieg.**
Was wird getestet: Hassel registriert sich, sieht 2 Buttons („Normal 4 Wochen Drip" vs. „Express: Morgen-Pruefung"). Klickt Express. Direkt im Profil-Wizard mit minimalen 8 Feldern (statt 30) — nur was die Atlas-Filter wirklich brauchen.
Erwartet: Profil-Speed-Modus mit Pflichtfeldern: Land, Pruefteil 1a/1b, MA-Zahl, Anschrift, Rechtsform, Leistungstyp, IK-Nummer, vorhandene Rollen. Default-Vorbelegung wo moeglich.
Was schief gehen koennte: Express-Pfad zwingt trotzdem zu allen 30 Feldern (R10-Bug: Onboarding fragt keine Adresse, hier umgekehrt — fragt zu viel). Oder: Express-Pfad existiert nur als Button, fuehrt aber in dasselbe Drip-UI.

**3.2 — Priorisierte Pflicht-Liste sortiert: MD-QPR + Tier-A + erforderlich.**
Was wird getestet: Nach Profil-Submit zeigt System die 87 relevanten Pflichten. Sortierung: zuerst alles mit `kategorie: md-qpr` und `tier: A` und `status_vorschlag: erforderlich`. Pflicht-1-von-87 mit klarem Title.
Erwartet: Erste 20 Pflichten sind MD-QPR-Kernfragen (QB1.1.1 Pflegeprozess, QB5.2 Hygiene, QB5.3 Personalqualifikation, …). Tier-A vor Tier-B.
Was schief gehen koennte: Sortierung greift auf zufaellige `id`-Reihenfolge zurueck (PostgreSQL ohne ORDER BY). Oder: MD-QPR-Pflichten sind im Atlas nicht mit `kategorie: md-qpr` gelabelt, sondern unter „QPR 2026" einsortiert → Sortierung verfehlt.

**3.3 — Tastatur-Speed-Modus E/N/S.**
Was wird getestet: Hassel arbeitet mit Tastatur: `E` = erledigt, `N` = nicht relevant, `S` = spaeter. Kein Maus-Wechsel. Pflicht-Karte zeigt minimale Info (Titel, Begruendung, Quelle, Aktionen). Nach Tastendruck: naechste Karte in <100 ms.
Erwartet: 60 Pflichten in 30 Minuten machbar. Keine Tastenkonflikte mit Browser-Shortcuts (z.B. Ctrl+E).
Was schief gehen koennte: `useHotkeys` ohne `preventDefault` → Browser-Shortcut frisst Tasten. Oder: Karte braucht 800 ms zum Rendern (KI-Begruendung wird per Call gefetcht statt vorgeladen) → Rhythmus bricht.

**3.4 — Zeit-Schaetzung dynamisch.**
Was wird getestet: Pro 5 Karten neu rechnen: durchschnittliche Sekunden/Pflicht, Restliste, ETA. Anzeige „Noch ca. 35 Min bei aktuellem Tempo".
Erwartet: ETA updated alle 5 Karten oder alle 30 Sekunden, nicht hart verdrahtet wie R13-#236 (etwa 0:30 statisch). Bei `elapsed > estimated`: Fallback „dauert laenger als gedacht".
Was schief gehen koennte: ETA bleibt konstant „45 Min" (statisches Default), egal wie schnell sie ist. Oder: ETA wird pro Frame neu berechnet → Wert zuckt, lenkt ab.

**3.5 — Abschluss-Zusammenfassung mit Druck-Mappe.**
Was wird getestet: Nach 1:08 h hat Hassel alle 87 durch (63 erledigt, 18 nicht relevant, 6 spaeter). Zusammenfassung zeigt das + Knopf „Druckbare Pruefungs-Checkliste (PDF)". Sie druckt 1 Seite mit allen 63 + Quellen-Verweisen und 6 offenen Punkten.
Erwartet: PDF passt auf 2 Seiten, Print-CSS sauber. Mappe-PDF (Phase-4-Feature) ist hier wiederverwendet.
Was schief gehen koennte: PDF-Export ist explizit „Out of Scope" (#256 sagt Phase 2) → Hassel hat 1 Stunde gearbeitet, kann das Ergebnis aber nicht mit zur Pruefung nehmen → 0 € Wert generiert. Lehre: MVP-Out-of-Scope-Cut muss vor Sales-Versprechen abgeglichen werden.

---

## Persona 4 — Marcel Eberhart, externe QMB Multi-Standort (Multi-Standort-QMB)

**Hintergrund:** 51, externer QMB-Berater mit 12 Mandanten, davon eine gGmbH („Lebenshilfe Mittelfranken") mit 3 Standorten (Erlangen / Forchheim / Hoechstadt) in 2 Bundeslaendern (Bayern, da Erlangen + Forchheim — Hoechstadt liegt in BY, aber juristisch Niedersachsen-Querverweis weil Traeger dort Hauptsitz hat). Marcel betreut nur den groessten Standort (Erlangen, 23 MA) aktiv; die anderen beiden hat er als „Ueberblick-Sicht".

**Motivation:** „Ich will pro Standort sehen, welche Pflichten dort offen sind. Und ich will einen aggregierten Blick: welche Standorte haengen wo. Wenn alle 3 Standorte dieselbe Pflicht haben — soll ich die nicht zentral erledigen koennen?"

**Erwartung:** Multi-Standort-Schalter im Cockpit (Standort-Switcher analog Mandanten-Switcher). Aggregierte Sicht „Mandant gesamt" + Detailsicht pro Standort. Pflicht-Vererbung: Traeger-Ebene-Pflicht → automatisch auf alle Standorte.

### Szenarien

**4.1 — Standort-Switcher Top-Bar.**
Was wird getestet: Switcher zeigt „Alle Standorte | Erlangen | Forchheim | Hoechstadt". Wechsel ist sofort (kein Reload), Pflicht-Liste passt sich an.
Erwartet: URL persistiert Standort-Kontext (`/cockpit?standort=erlangen`) — Marcel kann Link an Kollege schicken.
Was schief gehen koennte: Switcher fehlt, weil Phase 5 MVP nur „1 Org = 1 Standort" denkt. Oder: Switcher existiert nur fuer Inhaber-Rolle, externer QMB hat nur Erlangen-Rechte und sieht Forchheim/Hoechstadt aus DSGVO-Gruenden nicht — aber das ist nicht erklaert (Forchheim-Karten leer mit „Kein Zugriff").

**4.2 — Landesrechtliche Pflicht (BayKiBiG-Querverweis bei Tagespflege).**
Was wird getestet: Standort Erlangen hat Tagespflege im Leistungsspektrum, faellt unter Bayerische Tagespflege-VO. Standort Hoechstadt hat (laut Profil) auch Tagespflege, aber sitzt in BY → gleiche Pflicht. Cockpit zeigt Pflicht pro Standort einmal.
Erwartet: Inferenz-Engine zieht aus Standort-Adresse Bundesland-Ableitung, nicht aus Mandant-Hauptsitz.
Was schief gehen koennte: Engine nutzt `org.bundesland` (Hauptsitz Niedersachsen) → bayerische Pflichten nicht ausgespielt. Oder PLZ-Heuristik (R13-#schluckt-Mehrdeutigkeiten) klassifiziert Hoechstadt falsch.

**4.3 — Traeger-Ebene-Pflicht: Versicherung, Tarifvertrag.**
Was wird getestet: Pflicht „Berufshaftpflicht fuer ambulante Pflege" wird auf Traeger-Ebene gehalten (eine Police fuer alle 3 Standorte). Cockpit zeigt sie im Standort-Dashboard nur als „erfuellt — Traeger-zentral".
Erwartet: Pflicht-Detail zeigt „Quelle: Traeger-Stammdaten, nicht standortspezifisch erfasst". Klick fuehrt zu Traeger-Vertrags-Sektion.
Was schief gehen koennte: Pflicht wird 3-mal als „offen" angezeigt (einmal pro Standort) → Marcel klickt jede einzeln durch, frustriert sich. Oder: Status `erfuellt` auf Standort-Ebene laesst sich abhaken und vermittelt damit faelschlich, dass das Standort-spezifisch sei.

**4.4 — Aggregierte Sicht „Mandant gesamt".**
Was wird getestet: Switcher „Alle Standorte" zeigt Heatmap (Standorte x Pflichten-Kategorien). Standort-Vergleich: Erlangen 78 %, Forchheim 42 %, Hoechstadt 19 %.
Erwartet: Klick auf rote Zelle springt direkt in Standort + Pflicht. Aggregat-Score ist gewichtet (kleinere Standorte zaehlen weniger? oder gleichgewichtet? — Doku noetig).
Was schief gehen koennte: Aggregation berechnet `mean(% pro Standort)` statt `% (erfuellte Pflichten / Gesamt-Pflichten across all)`, was bei stark ungleichen Standortgroessen das Bild verzerrt. Oder: Heatmap rendert 3 x 100 Zellen ohne Scroll-Container → Browser haengt.

**4.5 — Externe QMB Sub-User-Rolle.**
Was wird getestet: Marcel ist nicht Inhaber, sondern als „Externer QMB" eingeladen. Sieht das Cockpit, kann Pflicht-Status auf `erfuellt` setzen, aber keine Personen-Profile aendern, kein MD-Versand starten, keine Abrechnungs-Daten.
Erwartet: RBAC-Begrenzung sichtbar im UI (Knoepfe entweder weg oder deaktiviert mit Tooltip „Berechtigung erforderlich").
Was schief gehen koennte: Phase 5 hat noch keine RBAC (laut Issue #261 Out-of-Scope „erst Phase 6"). Marcel bekommt entweder volle Inhaber-Rechte (Compliance-Bombe) oder gar keinen Zugang (kein Wert). Mittel-Weg „Read-only" wird nicht angeboten.

---

## Persona 5 — Christina Bauer, Inhaberin erstmals vor MD-Pruefung (Onboarding-Komplexitaet)

**Hintergrund:** 34, Pflegefachkraft, hat zum 1.1.2026 mit ihrer Mutter (Verwaltung) den ambulanten Pflegedienst „Bauer & Tochter" gegruendet (4 MA, BW, GbR). Erste MD-Pruefung steht in 6 Monaten — Christina hat von QPR-2026 gehoert, aber nie eine QM-Software bedient. Sie hat den 30-Tage-Sprint-Flow gebucht.

**Motivation:** „Ich habe einen Pflegedienst, keinen QM-Studiengang. Ich brauche jemanden, der mir Schritt fuer Schritt sagt, was ich tun muss. Wenn ich nach 10 Minuten nicht verstehe, was passiert, mache ich es zu."

**Erwartung:** Normal-Onboarding (4-Wochen-Drip aus #256). Tag 1: Profil ausfuellen + 5 Tier-A-Pflichten. Tag 7: 10 weitere. Coach an jeder Stelle erklaert, was passiert. Glossar fuer jedes QM-Wort.

### Szenarien

**5.1 — Profil-Wizard ohne Vor-Wissen.**
Was wird getestet: 30 Felder aus `profil-vocabulary.yaml`. Christina kennt 18 davon (Adresse, MA-Zahl, Rechtsform), 12 sind unklar („IK-Nummer? bietet AKI an? pflegesoftware? bestehende Rollen?").
Erwartet: Jedes Feld hat InfoTooltip mit Klartext-Erklaerung + Beispiel. Pflichtfelder klar markiert. „Spaeter ausfuellen"-Option fuer optionale Felder.
Was schief gehen koennte: Wizard zwingt zu allen 30 Feldern → Christina bricht nach 8 Min ab (R10-Bug Adresse fehlt, hier umgekehrt zu viel). Oder: AKI/pHKP-Felder sind als Pflicht markiert, obwohl Christina diese nicht anbietet → sie waehlt zufaellig „nein" und wundert sich spaeter ueber fehlende Pflichten.

**5.2 — Drip-Tag-1-Lieferung: 5 Tier-A-Pflichten.**
Was wird getestet: Nach Profil-Submit sieht Christina nur 5 Pflichten (nicht 87). Liste: DGUV V1 Unterweisung, Hygieneplan, Pflegevertrag-Vorlage, Datenschutz-Information fuer Pflegebeduerftige, Schweigepflichterklaerung MA.
Erwartet: Jede Pflicht hat „warum jetzt"-Erklaerung. Coach (Reuse aus Phase 4) fuehrt durch die erste Pflicht („Heute machen wir gemeinsam die DGUV V1 Unterweisung").
Was schief gehen koennte: Drip-Logik liefert 5 zufaellige Pflichten statt der 5 wichtigsten („Schweigepflicht" ist nicht hoechste Prio fuer Tag 1, aber „Pflegevertrag" schon — Bauer hat seit 5 Monaten Kunden ohne Vertrag, Compliance-Bombe). Atlas-Tagging muss „Tag 1 Lieferung"-Hint tragen.

**5.3 — KI-Coach erklaert „erforderlich vs. empfohlen vs. nicht-erforderlich".**
Was wird getestet: Christina klickt auf eine Pflicht „empfohlen" und fragt im Coach „muss ich das?". KI antwortet mit Atlas-Daten („Empfohlen heisst: keine rechtliche Pflicht, aber MD-Pruefung wird das positiv werten, oder es schuetzt Sie haftungsrechtlich.").
Erwartet: Antwort zitiert Atlas-Quelle, nicht KI-Halluzination. Sprache angepasst an „Pflegefachkraft, kein QM-Studium" (R10-Glossar-Hebel).
Was schief gehen koennte: KI verspricht „rechtlich erforderlich" obwohl Atlas „empfohlen" sagt (Halluzination wie R13-Anti-Halluzinations-Guard-Luecke). Oder: KI nutzt orgavision-Sprache, die Christina nicht versteht.

**5.4 — Tag 7: Status-Erinnerung „Sie haben 3 von 5 erledigt".**
Was wird getestet: Nach 7 Tagen sendet System Mail. Login zeigt Coach-Schritt „Sie haben 3 von 5 erledigt — heute kommen 10 neue. Erst die 2 alten zuende?". Wahlmoeglichkeit „weiter" oder „spaeter".
Erwartet: Drip-Logik haelt Backlog ehrlich, ueberschuettet nicht. Mail enthaelt 1 klare Aktion, nicht 10.
Was schief gehen koennte: System sendet 4-Wochen-Drip unabhaengig von Abarbeitungsstand (Christina hat nach 7 Tagen 0 erledigt, bekommt trotzdem die naechsten 10). Oder: Coach-Backdrop blockiert UI (R13-Phase-4-Lehre).

**5.5 — Tag 30: Sprint-Ende-Review.**
Was wird getestet: Nach 30 Tagen: Dashboard zeigt „Sprint abgeschlossen — 47 von 87 Pflichten bearbeitet, davon 38 erfuellt. MD-Bereitschaft: 44 %." Plus konkrete naechste Schritte und (cross-sell) Upgrade-Vorschlag „Cockpit-Abo weiter".
Erwartet: Ehrliches Zahlen-Bild. Kein Hardsell. Maus auf „MD-Bereitschaft" zeigt Berechnungsformel.
Was schief gehen koennte: 44 % wird als „fertig" verkauft (Christina geht in MD-Pruefung mit falscher Sicherheit). Oder: Sprint-Ende ist nur ein Modal mit Upgrade-Button, kein Sprint-Report → kein Wert dokumentiert.

---

## Was diese 5 Personas adversariale Linsen abdecken

| Linse | Persona | Adversariale Frage |
|---|---|---|
| Rollen-Filter-Disjunktheit | 1 (Vogt) | Sieht DSB nur DSB-Pflichten oder leakt das Atlas-Tagging? |
| Inferenz-Engine Tier/Schwellwerte | 1, 2 (Vogt, Krawczyk) | Greifen Schwellwerte (20 MA, 24 Monate) exakt — oder mit Off-by-One? |
| Multi-Mandant / Org-Switch | 1, 4 (Vogt, Eberhart) | Caching-Bleed wie R13-KI-Cache moeglich? |
| Self-Service-Token-Sicherheit | 2 (Krawczyk) | TTL, Audit, Domain-Allowlist analog R13-MD-Versand-P0? |
| Speed-Modus / Keyboard-UX | 3 (Hassel) | Tastenkonflikte, Render-Latenz, ETA-Logik? |
| Out-of-Scope-Sales-Versprechen | 3 (Hassel) | MVP-Cut konsistent mit Marketing-Versprechen? |
| Standort-/Bundesland-Inferenz | 4 (Eberhart) | PLZ-Heuristik-Mehrdeutigkeit, Traeger-vs-Standort-Pflicht? |
| RBAC / Externe Berater-Rolle | 1, 4 (Vogt, Eberhart) | Phase-5-Out-of-Scope-RBAC → leere Stelle fuer externe DSB/QMB? |
| KI-Halluzinations-Linse | 5 (Bauer) | „Empfohlen" vs. „erforderlich" Halluzination wie R13-Anti-Halluzinations-Guard? |
| Glossar / QM-Vokabular | 5 (Bauer) | R10-Hebel „Leichte Sprache + Glossar" auch im Cockpit konsistent? |

## Naechste Schritte

1. Sobald Cockpit-Frontend (Phase 5b) auf Staging: Live-Walkthrough mit allen 5 Personas (Runde 15).
2. Pro Phase-5-Issue: Cross-Modell-Code-Review mit jeweils passender Persona-Linse (Runde 14 = internes Format, kein Live-Run).
3. Profil-Fixtures (`apps/web/tests/personas/fixtures/<persona>.yaml`) erst erzeugen, wenn Inferenz-Engine deploybar — sonst sind Snapshots nicht reproduzierbar.
4. Bestehende QPR-Personas (01-Sonnenhof … 10-Klein) im `apps/web/tests/personas/README.md` als „uebernommen" markieren (Akzeptanzkriterium #282), neue Cockpit-Personas als „aktiv".
