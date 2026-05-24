# Produktideen — die 80 €/Monat rechtfertigen

> Kreativer Optimierungs-Katalog, im Code geerdet (existiert / erweitern / neu). Stand 25.5.2026.
> Ergänzt das UX-/Conversion-Audit [ux-conversion.md](ux-conversion.md) (das die *Conversion*-Hebel
> behandelt) um **Wert-Hebel**: Was macht QPR-2026 dauerhaft 80 € wert?

## Die Kern-Erkenntnis

Der heutige Wert ist **einmalig**: Readiness-Check machen, Dokumente generieren, Mappe exportieren —
das ist eine Wochen-Arbeit, danach ist „fertig". 80 €/**Monat** (1.920 € auf 24 Monate) verlangen aber
**wiederkehrenden** Wert. Die stärksten Ideen verwandeln das Tool von einem *Vorbereitungs-Projekt* in
ein **lebendes QM-System**, in das man jeden Monat schauen *muss*. Genau das schließt die 50-€-vs-80-€-Lücke
nachhaltiger als jede Landing-Copy.

Landing-Kurzbefund (live + **visuell** per Screenshot geprüft, 25.5.):
- Über der Falte dominieren **Countdown** + ein **Dashboard-Mock mit Handlungsbedarf/Ampel** (zeigt das
  *Problem*, nicht die *Lösung* „erstellt fehlende Dokumente selbst" — die steht zu tief). Bestätigt UX-Befund C6.
- Sauberes, vertrauenswürdiges Blau-Design; Hero „Kein C. Kein D." angstgetrieben.
- **Preise-Seite:** Der 80-€-Tarif bewirbt bereits **„Versionierung & Dokumentenlenkung"** und
  **„Mitarbeiter- & Qualifikationsverwaltung"** — also genau die Bausteine B4/D3 unten. Laut Fach-/UX-Audit
  sind diese aber inhaltlich dünn → **„beworben, aber noch nicht eingelöst"**: vor neuen Features ggf. zuerst
  das Versprochene substanziell machen (B1/B4, D3). 24-Monate-Laufzeit im Kleingedruckten, **keine sichtbare
  Risiko-Umkehr/Geld-zurück** (UX-Befund C4).
→ Details + 12 Maßnahmen in [ux-conversion.md](ux-conversion.md).

---

## A — „Lebendes QM-System": der wiederkehrende Wert (höchste 80-€-Wirkung)

**A1 · Fristen- & Wiedervorlage-Cockpit** ⭐ — *erweitern* (`expiry_reminder_service.py`, `document_lifecycle.py`, `valid_until`)
Es gibt bereits Ablaufdaten + einen Reminder-Service. Daraus ein **Dashboard-Cockpit** machen: „In 30 Tagen
fällig: Hygiene-Begehung, 3 Fortbildungsnachweise, Belehrung §43 IfSG." Monatliche E-Mail (Funnel existiert).
→ **Das ist DER Monats-Grund**: ohne Tool verpasst der Dienst Fristen → Prüfungsmangel. Aufwand **M**.

**A2 · Readiness-Trend über Zeit** — *erweitern* (Assessments sind versioniert)
Statt nur „heute": eine Kurve „Ihr Vorbereitungsgrad: Jan 54 % → Mai 88 %". Zeigt Fortschritt = Grund,
monatlich reinzuschauen, und macht den Wert sichtbar (Retention). Aufwand **S–M**.

**A3 · Änderungs-/Gesetzes-Radar** ⭐ — *neu*
Wenn sich Richtlinie/Gesetz/Expertenstandard ändert (z. B. QPR-Fortschreibung, neuer DNQP-Standard),
markiert das System betroffene Dokumente/Fragen: „Ihr Hygieneplan referenziert eine überholte KRINKO-Empfehlung."
→ **Verkauft das Abo direkt: „Wir halten Sie aktuell."** Differenzierend, Aufwand **M** (kuratiert) bis **L** (automatisiert).

**A4 · Prüfungs-Countdown + Jahres-Rhythmus** — *erweitern* (Countdown ist auf der Landing)
Den 1.7.2026-Countdown in einen dauerhaften QM-Jahreszyklus überführen (jährliche Selbstbewertung,
quartalsweise Begehung, monatliche Fristen). Aufwand **S**.

## B — Dokumente: signieren, lenken, zurückfließen (deine Idee)

**B1 · E-Signatur + Freigabe-Workflow** ⭐ — *neu* (Lifecycle `entwurf→in_pruefung→freigegeben` existiert; Signatur-Baustein aus Frohzeitrakete wiederverwendbar)
Heute fehlt echtes Signieren. Leitung gibt ein Dokument digital frei (Unterschrift + Datum) → Status
`freigegeben`, im Audit-Log, mit Gültig-bis. **Dokumentenlenkung ist ein MD-Prüfkriterium** (wer hat wann
freigegeben?) — das adressiert es direkt und ist hochwertig genug für 80 €. Aufwand **M**.

**B2 · Vor-Ort-Signatur für Klienten-Dokumente** — *neu*
Leistungsvertrag, Einwilligung, Beratungsprotokoll (§37.3) auf Tablet beim Klienten unterschreiben lassen
(die Vorlagen haben heute eine leere „Unterschrift"-Zeile). Spart Papier-Rücklauf, schließt den Kreis. Aufwand **M**.

**B3 · Signierte Scans hochladen + Auto-Zuordnung** — *erweitern* (`documents.py` Upload + Batch existiert, `mappe_slots`)
Upload existiert schon. Ergänzen: hochgeladene Nachweise automatisch dem passenden Mappen-Slot/Prüfpunkt
zuordnen (Dateiname-/Typ-Erkennung ist in `guess_slot_for_filename` angelegt) → die Lückenliste schließt
sich sichtbar beim Hochladen. Aufwand **S–M**.

**B4 · Versionierung & Dokumentenlenkungs-Register** — *erweitern*
Ein zentrales Register „welches Dokument, welche Version, geprüft/freigegeben/gültig-bis" — genau das, was
der MD sehen will. Speist A1. Aufwand **M**.

## C — Spezial-Formate zum Aushängen & Mitführen (deine Idee — teils vorhanden)

**C1 · Aushang-Set erweitern** — *erweitern* (A3-„aushang"-Variante existiert für Hygiene/Notfall)
Mehr Aushänge im A3-Wandformat: Hygiene-5-Momente (existiert), **Notfallnummern, Brandschutz-/Evakuierung,
Gewaltschutz „Wohin bei Verdacht?", Reanimations-Algorithmus, Hautschutzplan.** Pflegedienste *müssen*
solche Aushänge haben — druckfertig = konkreter Wert. Aufwand **S** je Vorlage.

**C2 · Kitteltaschen-Karten (A6/A7)** — *erweitern* (Varianten-Keys `karte`/`tasche` existieren)
Laminierfertige Karten: Notfall-Eskalation, Dekubitus-/Sturz-Sofortmaßnahmen, „5-R" der Medikamentengabe,
Schmerzskala. Tägliches physisches Produkt mit Logo → Markenpräsenz + echter Nutzen. Aufwand **S–M**.

**C3 · QR-Code auf Aushängen → immer aktuelle Digitalversion** ⭐ — *neu* (QR fehlt heute)
Jeder Aushang/jede Karte trägt einen QR-Code zur stets aktuellen SOP/Version im System. Brücke Papier↔digital
und **Beweis des wiederkehrenden Werts** („der Aushang ist nie veraltet"). Verzahnt mit A3/B4. Aufwand **M**.

**C4 · Onboarding-Druckset für neue Mitarbeiter** — *erweitern*
Ein-Klick-PDF-Set (Einarbeitungskonzept + relevante SOPs + Pflichtaushänge) für jede Neueinstellung.
Wiederkehrender Anlass = wiederkehrender Wert. Aufwand **S**.

## D — Web-App-Fähigkeit erweitern (deine Idee)

**D1 · PWA: installierbar, offline, mobil** ⭐ — *neu* (kein Manifest vorhanden)
Manifest + Service-Worker → App-Icon auf dem Handy, offline-fähig. Pflegekräfte/QMB nutzen es unterwegs,
nicht nur am Büro-PC. Voraussetzung für D2. Aufwand **M**.

**D2 · Mobile Ereigniserfassung vor Ort** — *erweitern* (Ereignis-/Risikolog existiert lt. README)
Sturz/Beschwerde/Gewaltverdacht direkt beim Klienten erfassen, mit Foto → speist den Ereignislog +
löst Maßnahmen-Tracking aus. Macht das Tool zum **täglichen** Begleiter (Retention). Aufwand **M**.

**D3 · Mitarbeiter-Self-Service** — *erweitern* (Rollen `pflegekraft`, `staff_member`-Modell, Qualifikationsmatrix)
Mitarbeiter laden Fortbildungs-/Qualifikationsnachweise selbst hoch → Qualifikationsmatrix + Fristen (A1)
füllen sich automatisch. Entlastet die Leitung = spürbarer Monatswert. Aufwand **M**.

## E — Differenzierung, die Premium trägt

**E1 · MD-Fachgespräch-Simulator** ⭐ — *neu* (im Datenmodell schon vorgesehen, lt. README „⏳ später")
KI-Prüfer stellt der Leitung echte QB-Fragen und gibt Feedback („Ihre Antwort zu QB4.2 würde ein C auslösen,
weil …"). Übt das gefürchtete Fachgespräch. **Einzigartig, hoher gefühlter Wert, wiederkehrend** (vor jeder
Prüfung/Quartal). Aufwand **M–L**.

**E2 · „Prüfer kommt (über)morgen"-Modus** — *erweitern*
Ein-Klick-Notfallmodus: sofort die Top-Lücken + ein druckfertiges Mappe-/Aushang-Set + Fachgespräch-Spickzettel.
Adressiert den akuten Schmerz (vgl. Segment Wiederholungsprüfung). Aufwand **S–M**.

**E3 · Anonymer Branchen-Benchmark** — *neu*
„Ihr Vorbereitungsgrad liegt über 72 % vergleichbarer 1a-Dienste." Netzwerk-Effekt + Neugier-Pull (monatlich
nachschauen). Datenschutzkonform aggregiert. Aufwand **M** (braucht Datenbasis/kritische Masse).

---

## Priorisierte Empfehlung (80-€-Wirkung × Aufwand)

| Rang | Idee | Warum 80 €/Monat | Aufwand |
|---|---|---|---|
| 1 | **A1 Fristen-Cockpit** | Macht das Tool monatlich notwendig — der stärkste Retention-Hebel, baut auf vorhandenem Reminder-Service | M |
| 2 | **A3 Änderungs-Radar** | Verkauft das Abo wörtlich: „wir halten Sie aktuell" | M |
| 3 | **B1 E-Signatur + Lenkung** | Erfüllt ein echtes MD-Prüfkriterium, hochwertig, Signatur-Baustein wiederverwendbar | M |
| 4 | **E1 Fachgespräch-Simulator** | Einzigartig, hoher gefühlter Wert, premium-fähig | M–L |
| 5 | **C3 QR-Aushänge** + **C1 Aushang-Set** | Greifbarer Papier-Wert + Brücke „immer aktuell" | S–M |
| 6 | **D1+D2 PWA & mobile Erfassung** | Täglicher Begleiter statt Büro-Tool | M |

**Roter Faden:** Erst **A1** (sofortiger Retention-Anker, nutzt vorhandenen Code), dann **A3** und **B1**
(beide rechtfertigen das *monatliche* Zahlen inhaltlich). **E1** als Marketing-Leuchtturm. Alles unter
„lebendes QM-System statt Einmal-Projekt" zusammenfassen — das ist die ehrliche 80-€-Story.

> Hinweis: Ideen, kein Auftrag. Umsetzung = Produkt-/Dev-Entscheidung; mehrere bauen auf bereits
> vorhandenen Bausteinen auf (Reminder, Upload, Lifecycle, Varianten, Funnel).
