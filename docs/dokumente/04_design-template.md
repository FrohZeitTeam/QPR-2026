# QPR-2026 — Einheitliches Design-Template-Konzept für Pflege-QM-Dokumente

**Status:** Spezifikation v1.0 | Erstellt: 2026-05-22 | Autor: QPR-Produktteam

---

## 1. Recherche-Zusammenfassung: Reale Pflege-QM-Dokumente als Vorbild

### 1.1 Erkenntnisse aus Quellenanalyse

**Quelle 1 — RADUGA Pflege QM-Handbuch (haeusliche-pflege-hamburg.de)**
Praxisbeispiel eines realen ambulanten Dienstes nach DIN EN ISO 9001:2000. Kernerkenntnisse:
- Jedes Dokument trägt Unternehmensname, Freigabedatum und Revisionsnummer.
- Revisionen erfolgen spätestens alle 3 Jahre; veraltete Versionen 3 Jahre archiviert.
- Geltungsbereich wird explizit auf das gesamte Unternehmen festgelegt, Ausnahmen dokumentiert.
- Dokumentenlenkung unter eigenem Abschnitt (2.2.1) geregelt — nicht implizit.

**Quelle 2 — PQSG: Aufbau eines QM-Handbuchs ambulant (pqsg.de)**
Empfohlene Kapitelstruktur: Vorwort/Leitbild → Organisation/Organigramm → Qualitätsentwicklung → Pflegestandards → Mitgeltende Unterlagen. Hinweis: Für MD-Prüfungen muss ein Druckexemplar des QMH jederzeit bereitliegen.

**Quelle 3 — SMCT Management: ISO 9001 für ambulante Pflege (smct-management.de)**
Typisches ISO-konformes Paket: QM-Handbuch (~30 Seiten) + 26 Begleitdokumente (Checklisten, Formulare, Prozessbeschreibungen). Erstellt in Word/Excel für Editierbarkeit durch den Kunden.

**Quelle 4 — MD Bund: Qualitätsprüfungs-Richtlinien ambulante Pflege (md-bund.de)**
Ab 01.07.2026 gelten QPR Teil 1a als Prüfgrundlage. Geprüft wird Versorgungsqualität anhand umfassender Qualitätsaspekte statt Einzelkriterien. MD-Prüfer sehen Dokumentation als primäre Evidenz — klare Identifizierbarkeit (Datum, Version, Freigabe) ist prüfungsrelevant.

**Quelle 5 — IDZB: Verfahren zur Lenkung von Dokumenten (idzb.de)**
ISO-9001-konforme Verfahrensanweisung zur Dokumentenlenkung mit Metadatenblöcken: Titel, Dokumenten-ID, Version, Erstellt-/Geprüft-/Freigegeben-von-Felder, Gültig-ab-Datum, Geltungsbereich. Standardformat für Kopf- und Fußzeile vorgegeben.

**Quelle 6 — bpa Servicegesellschaft: QM-Ressourcen (bpa-servicegesellschaft.de)**
bpa bietet Qualitätshandbücher (ambulant/stationär) mit vorgefertigten Standards und Verfahrensanweisungen. Mitglieder erhalten Vorlagen inkl. Hygieneplan-Muster auf Dateiträger. Bestätigt: Branchen-Standard ist Word-basiert, anpassbar.

### 1.2 Konsolidierte Designanforderungen aus der Praxis

| Designelement | Branchenstandard / Anforderung |
|---|---|
| Seitenformat | A4 Hochformat, Randbreite 2–2,5 cm |
| Kopfzeile | Einrichtungsname + Logo + Dokumenttitel + Dokument-ID |
| Metadatenblock | Version, Erstellt/Geprüft/Freigegeben (Name + Datum), Gültig ab |
| Geltungsbereich | Explizit dokumentiert (Einrichtung / Bereich / alle MA) |
| Revisionsnummer | Format `v[Hauptversion].[Unterversion]`, z.B. `v1.0`, `v1.2` |
| Änderungshistorie | Tabelle am Ende: Version, Datum, Autor, Beschreibung |
| Mitgeltende Unterlagen | Eigener Abschnitt oder Tabelle |
| Fußzeile | Einrichtungsname, Seitenzahl „x von y", Version, Vertraulichkeit |
| ENTWURF-Kennzeichnung | Sichtbarer Hinweis + Haftungsausschluss-Fußnote |
| Typografie | Serifenlose Schrift (Arial/Helvetica), gut lesbar ab 10 pt |

---

## 2. Einheitliches Design-Template — Spezifikation

### 2.1 Seitenformat und Layout

```
Format:         DIN A4 (210 × 297 mm)
Ausrichtung:    Hochformat (Portrait)
Ränder:         oben 3,0 cm (für Kopfzeile), unten 2,5 cm (für Fußzeile),
                links 2,5 cm, rechts 2,0 cm
Schriftart:     System-Fallback-Stack: "Calibri", "Arial", "Helvetica Neue",
                sans-serif — kein externes Font-Loading nötig (Barrierearmut)
Schriftgrößen:  H1 16 pt bold | H2 13 pt bold | H3 11 pt bold | Body 10,5 pt
Zeilenabstand:  1,4 (body), 1,2 (Tabellen)
Spalten:        1-spaltig (Fließtext), Tabellen nutzen volle Breite
```

### 2.2 Farbsystem (QPR-Designsprache)

| Token | Farbe (Hex) | Verwendung |
|---|---|---|
| `--qpr-primary` | `#1A6B7A` | Petrol — Kopfzeile, H1-Balken, Trennlinien, Tabellenköpfe |
| `--qpr-primary-light` | `#E8F4F6` | Hellpetrol — Hintergrund Metadatenblock, Tabellenzebrastreifen |
| `--qpr-accent` | `#2E8B9A` | Petrol mittelhell — H2-Überschriften, Hervorhebungen |
| `--qpr-neutral-900` | `#1C1C1E` | Fast-Schwarz — Fließtext |
| `--qpr-neutral-600` | `#5C5C6B` | Grau — Fußzeile, Labels im Metadatenblock |
| `--qpr-neutral-200` | `#E5E5EA` | Hellgrau — Tabellenrahmen, Trennlinien |
| `--qpr-entwurf` | `#CC3300` | Rot — ENTWURF-Badge und Disclaimer |
| `--qpr-white` | `#FFFFFF` | Weiß — Seitenhintergrund, Texte auf Primärfarbe |

Barrierearmut: Alle Text/Hintergrund-Kombinationen erreichen WCAG 2.1 AA (Kontrastverhältnis ≥ 4,5:1).

### 2.3 Kopfzeile (Header)

Dreispaltiges Layout über volle Seitenbreite, durch Petrol-Bodenbalken (2 pt) abgetrennt:

```
┌─────────────────────────────────────────────────────────────────────┐
│  [LOGO-PLATZHALTER]  │  {{dienst_name}}                            │
│  60×40 px reserviert │  IK: {{ik_nummer}}                          │
│                      │                              │ {{dok_titel}} │
│                      │                              │ ID: {{dok_id}}│
└─────────────────────────────────────────────────────────────────────┘
████████████████████████ Petrol-Linie 2pt ████████████████████████████
```

Felder:
- `{{dienst_name}}` — Vollständiger Name des Pflegedienstes
- `{{ik_nummer}}` — Institutionskennzeichen (Format: `IK: 123456789`)
- `{{dok_titel}}` — Dokumenttitel (z.B. „QM-Handbuch", „Hygieneplan")
- `{{dok_id}}` — Dokumenten-ID (Format: `QMH-001`, `HYG-003`, `FORM-012`)
- Logo-Platzhalter: 60×40 mm, Bild-URL/Pfad als `{{logo_url}}` oder Textfallback „[Logo]"

### 2.4 Dokumenten-Metadatenblock (Dokumentenlenkung)

Direkt nach der Kopfzeile, vor dem Inhaltsverzeichnis. Hellpetrol-Hintergrund, zweispaltig:

```
┌─────────────────────────────────────────────────────────────────────┐
│ DOKUMENTENLENKUNG                                                   │
├──────────────────────────┬──────────────────────────────────────────┤
│ Dokument-Typ             │ {{dok_typ}}                              │
│ Dokument-ID              │ {{dok_id}}                               │
│ Version                  │ {{version}}                              │
│ Erstellt am              │ {{erstellt_am}}                          │
│ Erstellt von             │ {{erstellt_von}}                         │
│ Geprüft am               │ {{geprueft_am}}     (Platzhalter)        │
│ Geprüft von              │ {{geprueft_von}}    (Platzhalter)        │
│ Freigegeben am           │ {{freigegeben_am}}  (Platzhalter)        │
│ Freigegeben von          │ {{freigegeben_von}} (Platzhalter)        │
│ Gültig ab                │ {{gueltig_ab}}                           │
│ Nächste Revision         │ {{naechste_revision}}                    │
│ Geltungsbereich          │ {{geltungsbereich}}                      │
│ Mitgeltende Unterlagen   │ {{mitgeltende_unterlagen}}               │
└──────────────────────────┴──────────────────────────────────────────┘
```

Platzhalter-Konvention für KI-generierte Inhalte: Felder, die noch manuell zu prüfen/auszufüllen sind, werden mit dem Suffix `_PRUEFEN` markiert, z.B. `{{geprueft_von_PRUEFEN}}`.

### 2.5 ENTWURF-Kennzeichnung

**Badge:** Roter Balken direkt unter dem Metadatenblock, volle Breite:
```
⚠ ENTWURF – Dieses Dokument wurde KI-gestützt erstellt und ist
  fachlich, rechtlich und inhaltlich vor der Verwendung zu prüfen.
```

**CSS-Wasserzeichen** (nur sichtbar im Ausdruck, nicht bei Bildschirmansicht deaktivierbar):
```css
/* Diagonales ENTWURF-Wasserzeichen via CSS content */
.page-watermark::before {
  content: "ENTWURF";
  position: fixed;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%) rotate(-45deg);
  font-size: 80pt; color: rgba(204, 51, 0, 0.08);
  font-weight: bold; white-space: nowrap;
  pointer-events: none; z-index: 0;
}
```

**Disclaimer-Fußnote** (auf jeder Seite in der Fußzeile):
```
¹ ENTWURF: KI-generiertes Dokument. Vor Verwendung fachlich und rechtlich prüfen.
  QPR-2026 übernimmt keine Haftung für Inhalt und Vollständigkeit.
```

### 2.6 Inhaltsstruktur — Standardabschnitte

Alle Dokumente folgen dieser Grundstruktur (nicht alle Abschnitte in jedem Dokumenttyp pflichtend):

| Nr. | Abschnitt | Pflicht | Hinweis |
|---|---|---|---|
| 1 | **Zweck und Ziel** | Ja | Was regelt dieses Dokument, warum existiert es? |
| 2 | **Geltungsbereich** | Ja | Für wen gilt es, was ist ausgenommen? |
| 3 | **Verantwortlichkeiten** | Ja | Wer erstellt, prüft, führt aus, archiviert? |
| 4 | **Begriffsbestimmungen** | Nein | Nur wenn fachspezifische Begriffe definiert werden |
| 5 | **Vorgehen / Inhalt** | Ja | Hauptinhalt — bei Standards, Plänen, Konzepten |
| 6 | **Mitgeltende Dokumente** | Ja | Verweis auf zugehörige Standards, Formulare, Gesetze |
| 7 | **Anlagen** | Nein | Formulare, Checklisten, Muster als Anhang |
| 8 | **Änderungshistorie** | Ja | Tabelle: Version, Datum, Autor, Beschreibung der Änderung |

### 2.7 Fußzeile (Footer)

Dreispaltig, durch Petrol-Deckbalken (1 pt) abgetrennt, auf jeder Seite:

```
████████████████████████ Petrol-Linie 1pt ████████████████████████████
┌──────────────────────┬────────────────┬────────────────────────────┐
│ {{dienst_name}}      │ Seite X von Y  │ Vertraulich — intern       │
│ {{dok_id}} | {{ver}} │                │ ¹ ENTWURF: vor Verwendung  │
│                      │                │   fachlich/rechtl. prüfen  │
└──────────────────────┴────────────────┴────────────────────────────┘
```

### 2.8 Variablen/Platzhalter-Syntax — Vollständige Referenz

Syntax: `{{variablenname}}` — doppelte geschweifte Klammern, lowercase, Unterstriche.

#### Org-Stammdaten (aus QPR-Datenbank)

| Variable | Beschreibung | Beispiel |
|---|---|---|
| `{{dienst_name}}` | Vollständiger Firmenname | Pflegedienst Sonnenschein GmbH |
| `{{dienst_kurzname}}` | Kurzname / Handelsname | PD Sonnenschein |
| `{{ik_nummer}}` | Institutionskennzeichen | 123456789 |
| `{{adresse_strasse}}` | Straße und Hausnummer | Musterstraße 42 |
| `{{adresse_ort}}` | PLZ und Ort | 12345 Musterstadt |
| `{{telefon}}` | Telefonnummer | +49 1234 567890 |
| `{{email}}` | E-Mail-Adresse | info@pflegedienst.de |
| `{{leitung}}` | Name der Pflegedienstleitung | Maria Mustermann |
| `{{leitung_qualifikation}}` | Berufsbezeichnung Leitung | Gesundheits- und Pflegewirtin |
| `{{logo_url}}` | Pfad/URL zum Logo | /assets/logo.png |

#### Dokumenten-Metadaten

| Variable | Beschreibung | Beispiel |
|---|---|---|
| `{{dok_titel}}` | Dokumenttitel | Hygieneplan |
| `{{dok_id}}` | Eindeutige Dokumenten-ID | HYG-001 |
| `{{dok_typ}}` | Dokumenttyp | Verfahrensanweisung |
| `{{version}}` | Versionsnummer | v1.0 |
| `{{erstellt_am}}` | Erstellungsdatum | 22.05.2026 |
| `{{erstellt_von}}` | Ersteller (i.d.R. „QPR-2026 KI") | QPR-2026 KI |
| `{{geprueft_am}}` | Prüfdatum (manuell auszufüllen) | — |
| `{{geprueft_von}}` | Prüfer (manuell auszufüllen) | — |
| `{{freigegeben_am}}` | Freigabedatum (manuell) | — |
| `{{freigegeben_von}}` | Freigebende Person | — |
| `{{gueltig_ab}}` | Gültig ab Datum | 01.06.2026 |
| `{{naechste_revision}}` | Revisionsdatum | 01.06.2029 |
| `{{geltungsbereich}}` | Geltungsbereich | Gesamter Pflegedienst |
| `{{mitgeltende_unterlagen}}` | Verweis-Liste | QMH-001, FORM-003 |
| `{{datum}}` | Generierungsdatum (dynamisch) | 22.05.2026 |

#### Dok-ID-Schema

Format: `[KATEGORIE]-[NNN]`

| Kategorie | Präfix | Beispiele |
|---|---|---|
| QM-Handbuch | `QMH` | QMH-001 |
| Hygieneplan | `HYG` | HYG-001, HYG-002 |
| Konzept / Konzepte | `KON` | KON-001 |
| Verfahrensanweisung | `VA` | VA-001, VA-015 |
| Formular | `FORM` | FORM-001, FORM-042 |
| Pflegestandard | `STD` | STD-001 |
| Checkliste | `CL` | CL-001 |
| Stellenbeschreibung | `SB` | SB-001 |

---

## 3. Implementierungsempfehlung

### 3.1 Optionsvergleich

| Kriterium | (a) ReportLab | (b) HTML/CSS → WeasyPrint | (c) python-docx (DOCX) |
|---|---|---|---|
| **Vorlage wartbar** | Niedrig — Python-Code als Template, Layout-Änderungen = Code-Änderungen | Hoch — HTML/CSS klar strukturiert, Designer ohne Python-Kenntnisse anpassbar | Mittel — DOCX-Templates per docxtpl, erfordert Word-Kenntnisse |
| **KI-Textbausteine** | Mittel — String-Einsetzung in Python | Hoch — Jinja2-Templates, KI liefert HTML-Fragmente | Mittel — Jinja2 via docxtpl möglich |
| **Kundennachbearbeitung** | Keine — PDF nicht editierbar | Keine direkte — PDF nicht editierbar | Sehr hoch — DOCX in Word/LibreOffice editierbar |
| **Druckqualität / Layout-Kontrolle** | Sehr hoch — pixelgenaue Kontrolle | Hoch — @page CSS, gute A4-Kontrolle | Mittel — Word-Rendering variiert |
| **Integration ins Backend** | Einfach — bereits vorhanden | Einfach — `pip install weasyprint` | Einfach — `pip install python-docx docxtpl` |
| **Wasserzeichen / ENTWURF** | Aufwändig (Overlay) | Trivial (CSS `::before`) | Möglich (Wasserzeichen-Feature Word) |
| **Pflegeprüfungs-Tauglichkeit** | Hoch — PDF unveränderlich | Hoch — PDF unveränderlich | Mittel — DOCX veränderbar (Nachweis-Risiko) |

### 3.2 Empfehlung: Hybridansatz HTML/CSS+WeasyPrint + optionaler DOCX-Export

**Primär: HTML/CSS → WeasyPrint für alle generierten PDF-Dokumente**

Begründung:
1. **Vorlagenwartbarkeit:** HTML/CSS-Templates sind in git versionierbar, von Nicht-Entwicklern anpassbar und trennen Layout klar von Logik. ReportLab vermischt beides.
2. **KI-Integration:** Jinja2 als Template-Engine erlaubt es, KI-generierte HTML-Fragmente (Abschnitte, Sätze) direkt in die Vorlage einzubetten — kein Parsing nötig.
3. **ENTWURF-Wasserzeichen:** Per CSS `::before` und `@page` in zwei Zeilen realisierbar.
4. **Backend-Kompatibilität:** WeasyPrint läuft parallel zu ReportLab; bestehende ReportLab-PDFs bleiben unberührt. Langfristig kann ReportLab für neue Dokumenttypen abgelöst werden.

**Zusätzlich: DOCX-Export via python-docx/docxtpl (optional, Kundenwunsch)**

Für Kunden, die Dokumente vor der Freigabe nachbearbeiten wollen: DOCX-Template mit `{{variablen}}` via `docxtpl` befüllen. DOCX-Version trägt explizit den ENTWURF-Stempel und ist als „Arbeitsversion, nicht prüfungsgültig" gekennzeichnet. Das freigegebene Dokument ist immer das PDF.

**Empfohlener Tech-Stack:**
```
Vorlage:       HTML + CSS (Jinja2-Syntax für Variablen)
Engine:        WeasyPrint (Python, MIT-Lizenz)
Template-Mgmt: Jinja2 (already common in Python backends)
Optional:      docxtpl für DOCX-Export
Fonts:         System-Fonts (kein Font-Download in Prod erforderlich)
```

---

## 4. Prototyp-Referenz

Der lauffähige HTML/CSS-Prototyp befindet sich unter:

```
docs/dokumente/templates/
├── basis-dokument.html   — Vollständige Vorlage mit Beispiel-Org-Daten
├── basis-dokument.css    — A4-optimiertes Stylesheet mit Print-CSS
└── README.md             — Anleitung: Variablen-Ersetzung + KI-Integration
```

Der Prototyp ist per WeasyPrint direkt zu einem PDF rendern:
```bash
weasyprint basis-dokument.html basis-dokument.pdf
```

Oder im Browser mit `Ctrl+P → Als PDF speichern` (Chrome/Firefox, A4, keine Ränder im Druckdialog — Ränder sind im CSS definiert).
