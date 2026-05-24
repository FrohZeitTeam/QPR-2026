# Testbetrieb QPR-2026 — Runde 1 / Level 1 / Fokus: Schönheit & Design

**Persona:** Claudia Berg, 46, Inhaberin Bergpflege ambulant (Teil 1a)  
**Datum:** 2026-05-24  
**Account:** tA-r1-bergpflege@qpr-test.de · org_id=32  
**Fokus:** Erster visueller Eindruck, PDF-Layout, Marken-/Vertrauenswirkung

---

## Durchlauf

1. Onboarding POST → Registrierung erfolgreich (user_id=33, role=inhaber)
2. Catalog GET → 69 Items (QB1–QB5 + freitext/binaer-Mix), kein Fehler
3. Readiness Assessment POST → ID=19; alle 69 Items beantwortet (ABCD/erfuellt/ja)
4. Generator POST `hygieneplan` → doc_id=62, 3-seitig, 29 KB
5. Render GET → `doc_hygieneplan.pdf` heruntergeladen
6. Generator POST `einarbeitungskonzept` → doc_id=67, 5-seitig, 35 KB
7. Mappe POST → `mappe.pdf`, 5 Seiten (Deckblatt + Checkliste + 3 Dok-Seiten)

Alle API-Calls: **HTTP 200**, keine 429, keine Fehler.

---

## Note Design: **2,5 / 5**

### Was funktioniert

- **Landing Page** (Astro): Modernes, aufgeräumtes Layout mit Inter-Schrift, petrol-blauem Farbsystem, konsequenten Design-Tokens. Dashboard-Mock im Hero-Bereich ist überzeugend. Trust-Badges (MD-konform, DSGVO, Hosting DE) sprechen die Zielgruppe direkt an. Countdown-Uhr erzeugt legitimen Druck.
- **Login / Onboarding** (Next.js): Petrol-Gradient als Hintergrund wirkt premium. Weiße Karte mit `rounded-xl` und `shadow-xl` entspricht modernem SaaS-Standard (Notion, Linear). Zweistufiger Onboarding-Stepper mit Radio-Karten für Prüfteil-Auswahl ist klar und vertrauenswürdig.
- **ENTWURF-Badge im Dokument**: Rote Linkslinie + Warningsymbol + klarer Handlungstext — sachlich, nicht hysterisch. Sitzt richtig als erste Inhaltseinheit.
- **Dokumentenlenkung**: Tabellarische 2-Spalten-Struktur mit Petrol-Header-Balken und dezenter Füllfarbe wirkt amtlich und strukturiert.

---

### Top-3 Designprobleme (neu, nicht in Wissensbasis)

#### 1. KRITISCH — Schriftarten-Inkonsistenz zwischen Mappe-Deckblatt und Dokumenten

**Befund (neu, belegbar):** Die Prüfungsmappe (`mappe.pdf`) verwendet **Helvetica** (built-in PDF-Schrift, kein Embed), während alle WeasyPrint-generierten Dokumente (Hygieneplan etc.) **DejaVu Sans** (subset-embedded: `XKQQSR+DejaVu-Sans`) verwenden. Das CSS-Template deklariert `"Calibri", "Arial", "Helvetica Neue", Arial` — WeasyPrint auf dem Server hat Calibri/Arial nicht und fällt auf DejaVu zurück. Ergebnis: Deckblatt und Inhaltsseiten einer einzigen Mappe haben sichtbar verschiedene Schriftbilder.

**Wirkung für Claudia Berg:** Sie legt das Dokument dem MD-Gutachter vor. Eine Mappe, in der Deckblatt und Inhalt wie aus zwei verschiedenen Programmen stammen, wirkt **unprofessionell und zusammengestückelt** — der gegenteilige Effekt des gewünschten Premium-Eindrucks.

**Verbesserung:** Entweder (a) `mappe_service.py` auf ReportLab mit DejaVu-Embed umstellen (= gleiche Schrift wie Docs), oder (b) Systemschrift `Liberation Sans` / `Noto Sans` auf dem Server installieren und CSS anpassen, oder (c) eine eingebettete Open-Source-Schrift (`Inter`, `Source Sans`) konsistent in beiden Render-Pfaden verwenden.

---

#### 2. KRITISCH — Überlagerungsartefakt im Dokument-Header: Orgname überlagert IK-Zeile

**Befund (neu, belegbar, zeichengenau):** In allen WeasyPrint-PDFs überlagern sich die 12pt-Großschrift der `.doc-header__org .dienst-name`-Klasse (`"Bergpflege ambulant"`, Petrol, y≈96) und die 8,5pt-.dienst-ik-Zeile (`"IK: —"`, grau, y≈96) an exakt derselben vertikalen Position (beide y=95.8–95.9). Die char-Analyse zeigt: `y=95.8 x=262.9 'a'` (12pt, Petrol = letzter Buchstabe „a" von „ambulant") liegt direkt neben `y=95.9 x=262.9 'I'` (8.5pt, grau = „IK:"). Textextraktion liefert **„Bergpflege aIK:m —bulant"** — die Buchstaben sind buchstäblich verwoben.

**Wirkung für Claudia Berg:** Das Dokument sieht beim Ausdrucken oder Vorlegen im schlimmsten Fall wie ein Fehldruck aus. Selbst wenn das PDF-Rendering es korrekt darstellt (zwei Zeilen), macht das Char-Interleaving deutlich, dass der Layout-Algorithmus die Abstände falsch berechnet. Bei schlechtem Drucker oder PDF-Viewer: schlechtes Bild.

**Ursache:** `.doc-header__org` ist ein `flex-column` mit `justify-content: center`. Bei kurzem Orgname (zwei Zeilen: „Bergpflege" / „ambulant") füllt der 12pt-Text die Höhe besser als bei einem einzeiligen Namen. Die IK-Zeile bekommt dadurch keinen eigenen Vertikal-Abstand. Fix: `gap: 0.25em` im `.doc-header__org` explizit setzen + `line-height` für `.dienst-name` auf `1.1` begrenzen.

---

#### 3. HOCH — Mappe-Deckblatt: visuell leer und markenlos

**Befund (neu):** Das Deckblatt der Prüfungsmappe nutzt nur 48% der Seitenhöhe (Inhalt von y=55 bis y=435, Rest weiß). Es gibt weder ein Logo-Feld noch einen farbigen Header-Balken noch eine visuelle Struktur. Der Titel „QPR-2026" ist **20pt Helvetica-Bold**, dunkelblau auf weißem Grund — kein Rechteck, kein Hintergrund, kein Markenzeichen. Das Deckblatt wurde mit ReportLab direkt programmiert (`pruefungsmappe_service.py`), während die Dok-PDFs HTML/CSS-Templates verwenden. Dadurch fehlt das petrol-Farbsystem und alle visuellen Design-Elemente komplett.

**Wirkung für Claudia Berg:** Sie sieht eine Word-97-Optik als erstes: linksbündiger Fließtext, große weiße Fläche unten, kein Bild, kein Logo, keine Farbe. Das Signal ist: „Hobby-Software". Sie vergleicht mental mit der DATEV Lohnabrechnung (klares Deckblatt) oder Notion-PDFs. **Vertrauen sinkt sofort.**

**Verbesserung:** Deckblatt-Renderer in `pruefungsmappe_service.py` um (a) einen farbigen petrol Header-Balken (volle Seitenbreite, ca. 6cm hoch) mit weißer Wortmarke, (b) einen grauen Metadaten-Block in der Seitenmitte und (c) einen petrol-farbigen Fußbereich erweitern. Alternativ: Deckblatt als HTML/WeasyPrint-Template wie alle anderen Docs.

---

### Weitere Einzelbefunde (P3-Ebene)

| Befund | Bewertung | Kategorie |
|--------|-----------|-----------|
| Urgency-Banner oben auf landing page: immer sichtbar, auch nach Login-Ablauf — wirkt aufdringlich wenn man schon Kunde ist | Störend, aber nicht kritisch | Microcopy |
| App-Login-Karte: Kein QPR-Logo als Bildmarke, nur Text `QPR-2026` als H1 — fehlende visuelle Identifikation | Mittel | Branding |
| Checkliste in Mappe: ZapfDingbats `n` als Checkbox-Glyph — korrekt technisch, aber in Textauszügen erscheinen merkwürdige Buchstaben-n | Niedrig | PDF-Tech |
| TOC-Einträge QB1–QB4: alle rot/orange mit „Noch keine Dokumente" — wenn man nur einen Bereich vorbereiten will, sieht die Mappe aus wie ein Fehler-Report | Mittel | Kommunikation |
| Dokument-Footer rechts: `"Vertraulich — intern | ¹ ENTWURF: fachlich/rechtl. prüfen"` — Fußnoten-Zeichen `¹` ohne korrespondierende Fußnote; wirkt redaktionell unfertig | Niedrig | Typografie |
| Inhalts-H1 ist weiß auf Petrol-Hintergrund (invertiert) — visuell gut, aber als Seitentrenner wuchtig bei 3-Seiten-Docs | Niedrig | Hierarchie |
| IK-Feld: „IK: —" auf Deckblatt und in Dokument-Header; der [⬜ bekannte Backlog-Eintrag](../../../_wissensbasis.md) kann hier mit neuem Beleg geschärft werden: Das IK-Fehlen ist **sichtbar in BEIDEN PDF-Pfaden** (mappe + docs), nicht nur einem | Schärfung ⬜ | |

---

### Neue Hypothesen / Ideen für Folgerunden

- **Hypothese:** Das Header-Overlap-Bug (Befund 2) tritt auch bei Org-Namen mit Sonderzeichen, Umlauten oder 3+ Wörtern auf — systematisch prüfen.
- **Idee:** Deckblatt könnte `org.logo_data_url` nutzen (bereits im Daten-Modell vorhanden) — dann hätte Claudia ihr eigenes Firmenlogo auf der Mappe. Das wäre ein starker Differenziator zu Vorlagen-Paketen.
- **Idee:** Mappe-Deckblatt mit QR-Code zum Online-Assessment → zeigt bei MD-Prüfung den aktuellen Readiness-Score live.

---

## Kernfazit

Die **Landing Page und das App-UI** (Inter-Schrift, petrol Gradient, SaaS-Card-Pattern) wirken modern und schaffen ersten Vertrauen bei Claudia Berg. Sobald sie jedoch das **erste PDF** öffnet, bricht die Design-Konsistenz abrupt: Deckblatt ohne Farbe und Struktur (Befund 3), Schriftartenmix zwischen Deckblatt und Dokumenten (Befund 1) und ein Zeichenüberlagerungs-Bug im Dokument-Header (Befund 2) signalisieren „Prototyp" statt „professionelle Software". Der Vertrauensvorsprung, den die Web-Oberfläche aufgebaut hat, wird durch die PDF-Qualität wieder verspielt — genau der Kanal, den Claudia beim MD-Prüfer einreicht.
