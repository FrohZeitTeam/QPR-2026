# Runde 16 (R16) — Experten-Audits: Marketing · Design · UX
**Datum:** 2026-06-11 · **Prod-Stand:** 98e48f7 (R15-Fixes + Host-Setup live) · **Auditoren:** 3 Experten-Agenten (kein Persona-Run — fachliche Audits mit Frameworks, Code-Verifikation und Live-Belegen)
**Berichte:** r16-1-design.md · r16-2-marketing.md · r16-3-ux.md · **Kontext:** Gleichentags lief der beschlossene Site-Rebrand (QM-Cockpit) + Landing-Redesign „Landschaft" (Mockup-Entscheid Lucas).

## Scorecards
| Audit | Gesamt | Härtester Befund |
|---|---|---|
| Marketing | 2,4/5 | 3× P0 Rechtlich: Platzhalter-Rechtstexte bei laufendem Stripe-Verkauf; Datenschutz behauptete „kein Tracking" während Plausible lädt; AGB widersprechen 24-Monats-Modell |
| Design | 2,4/5 | P0: Mappe-Seite „weißes Nichts" — CSP blockte die PDF-Vorschau für ALLE Nutzer; Editor ohne Empty-State |
| UX | (Flow-Scorecards im Report) | P0: 4 von 5 Tutorial-Einstiege tot — Wizard navigierte nie zur Flow-Route, Tour markierte sich still als „completed" |

## Fix-Status (gleicher Tag, Commit nach R16)

### P0 — alle behoben
| Befund | Quelle | Fix |
|---|---|---|
| Tutorial-Einstiege tot, „completed" ohne je ein Target | UX | Wizard navigiert zur Flow-Route (router.push) vor Tour-Start; Step-Routen werden gefahren (onNavigate); Tour pollt 3 s auf Targets statt sofort durchzuskippen; eine Tour ohne je gezeigtes Target endet als **Skip**, nie als completed. Flow-Texte dabei auf Sie-Form + echte Umlaute. |
| Live-PDF-Vorschau für alle leer (CSP `frame-src` ohne `blob:`) | Design | next.config CSP: `frame-src 'self' blob: …` + Plausible in script-/connect-src (war ebenfalls geblockt) |
| Mappe-Editor = 600 px Leere | Design | Ehrlicher Empty-State (erklärt Soll-Struktur, verlinkt Slot-Abdeckung); Vorschau-Fehlerzustand mit Retry; „PDF in neuem Tab öffnen"-Fallback |
| Marketing: Rechtstexte-P0 | Marketing | Datenschutz-Falschaussage korrigiert (Plausible wahrheitsgemäß beschrieben, Entwurfs-Banner bleibt). **AGB/AVV: NUR durch Anwalt ersetzbar — Eskalation an Lucas/Daniel, dringend vor weiterem Verkauf** |

### P1 — heute behoben
- **Mock-Branchen-Median leakte weiter** [Design + UX unabhängig]: R15-Fix deckte nur ScoreCompare — jetzt auch `HeroScore` (Bar nur bei echter Quelle) und `AtlasTopBar` (neutrale „X von Y erfüllt"-Zeile statt erfundenem „−64 PP unter Median" in Rot).
- **Fälligkeits-Chips vertauscht + Duplikate** [UX]: Wurzel = Kalender liefert je Pflicht mehrere Mahnstufen mit dem MAHN-Datum in `faellig_am`. Neuer Helper `lib/faelligkeit.ts` (echte Fälligkeit rekonstruieren + pro Pflicht dedupen + Restzeit-Chip); /cockpit/pruefung und Dashboard-Heute umgestellt.
- **Redaktions-Zustände für Endnutzer** [UX, ADR-0005]: Reifegrad-Tabs, Entwurfs-Toggle, „FREIGEGEBEN"-Badges und Slug-Codes auf Karten sind jetzt Admin-only; der „IN REVIEW"-Disclaimer bleibt für alle.
- **Dev-Sprache an der Kern-Aktion** [UX]: „User-Override speichern" → „Status speichern", „Auf Inferenz-Wert zuruecksetzen" → „Auf Empfehlung zurücksetzen".
- **Coach-Schritt 5 verwies auf nicht existenten Konto-Tab „Hilfe & Support"** [UX]: Text verweist jetzt auf Support-Mail + Tour-Neustart.
- **R15-Mobile-Overlaps an der Wurzel** [Design]: HeuteActions `flex-wrap` + `break-words` + CTA als eigene Zeile; HeroPlant-Pill in die Kopfzeile.
- **HeroPlant → Landschafts-Szene** [Design D4-1a]: Hügel-Bodenlinie, kleine Sonne, größere Pflanze — Marken-Motiv jetzt in Landing, Login (Wolken-Puffs gefixt) und Dashboard.
- **ASCII-Umlaute systematisch** [Design + UX]: vollständiger Sweep über app/ + components/ (Agent, nur sichtbare Strings — Types/API-Werte unangetastet); inkl. Auto-Pilot-Seite, Tour-Texte, Confirm-Dialoge.

### Verbleibend (priorisiertes Backlog)
1. **Rechtstexte (AGB/AVV/Datenschutz) durch Anwaltsfassungen ersetzen** — einziger echter P0-Rest, blockt seriösen Outreach [Marketing].
2. **Farbwelten vereinheitlichen** [Design D1-1]: App-Petrol #1A5276 vs. PDF-Teal #1A6B7A + zwei Ampel-Paletten → aus gemeinsamer Token-Quelle generieren (M).
3. **Emoji→SVG-Icons systemweit** [Design D1-2]: alle neuen Widgets nutzen Emoji (OS-abhängig, bricht Farbwelt) (M).
4. **Express-Flow** [UX]: „Leistungs-Settings" mit Slugs, „Inferenz starten"-CTA, >25 s toter „Inferenz läuft"-Screen (S–M).
5. **/laufend vs. Dashboard-Heute vereinheitlichen** [UX]: zwei Aggregations-Quellen → eine (today_overview als Wahrheit oder Dashboard-Heute darauf umstellen) (M).
6. **Mappen-Deckblatt-Renderkollisionen** [Design, seit R15]: ReportLab-Zeilenlayout („Aspe0k%e", „[FEHLQB1") (S).
7. **Katalog-Daten-Umlaute** [Design]: „Haendehygiene" bis in PDF-Zertifikate — Datenbestand/Katalog, nicht UI (S, Backend-Sweep).
8. **Wachstums-Szene ausrollen** [Design D4-1 Rest]: Empty-States (Readiness/Mappe/Updates) mit Saat→Blüte-Stufen (M).
9. **Auto-Pilot-Seite**: grüner Punkt trotz `letzte_ausfuehrung: null` — erster Cron-Lauf morgen 07:30 beobachten; Anzeige ehrlich machen (XS).
10. **Tutorial-Snooze-Key** fällt auf `_global` zurück, wenn Org-ID beim ersten Mount fehlt (XS).
11. **Marketing-Conversion-Ausbau** [Marketing]: Social-Proof-Ersatz (echte Zahlen statt Testimonials), /nachpruefung-Landing (Produktplan A10), Berater-Seite vs. Pilot-Konditionen harmonisieren.
12. **Stripe-Merchant-Name** „SSR Medizintechnik UG" → Fröhlich Dienste (Stripe-Dashboard, kein Code) + `customer_email` vorbefüllen.

## Regression-Matrix R15-Fixes (von UX/Design unabhängig verifiziert)
✅ Atlas-Crash-Fix · ✅ Tutorial-Snooze · ✅ Coach-Pause während Tour · ✅ Activity-Feed ehrlich · ✅ Mahn-Logik (kein Falschalarm) · ✅ Mappe-Coverage echt · ✅ deutsche Fehlertexte · ✅ /import (nginx) · ⚠️ Mock-Median nur teilweise (heute vervollständigt) · ⚠️ ASCII-Sweep unvollständig (heute systematisch) · ❌ /static-Logo: Route ok, Datei fehlt (Upload-Volume prüfen — auf der Host-Liste)

## Empfehlung
Mit diesem Commit sind alle drei P0 + die lautesten P1 gefixt; die Site spricht durchgehend QM-Cockpit mit dem beschlossenen Landschafts-Design. **Vor Daniels Outreach fehlen nur noch: echte Rechtstexte (1) und der Stripe-Merchant-Name (12).** R17 als kurzer Verifikations-Run nach Deploy: Tutorial-Einstiege je Use-Case, Mappe-Vorschau sichtbar, Median nirgends, Chips korrekt, Landing/Preise live.
