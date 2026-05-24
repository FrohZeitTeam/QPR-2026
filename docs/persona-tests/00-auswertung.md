# Persona-Testlauf — Konsolidierte Auswertung (10 Testkunden)

> 10 unvoreingenommene Test-Personas haben sich am 24.5.2026 selbst registriert und
> die Live-Software (qpr.froehlichdienste.de) end-to-end bedient: Readiness-Check,
> Dokumente erzeugen + ansehen, Gesamtmappe. Einzelberichte: `01-…` bis `10-…`.

## Gesamtbild

**Durchschnittsnote ≈ 3,1 / 5.** Einhelliger Tenor: **starkes, marktdifferenzierendes
Fundament** (echte 1a/1b-Trennung, AKI- & pHKP-Spezialvorlagen, treffsichere
Lückenerkennung, saubere PDFs, schnelles Onboarding) — aber mehrere **konkrete Blocker**
verhindern aktuell die 80-€-Zahlungsbereitschaft. Bei 50 € würden die meisten sofort
kaufen; auf 80 € fehlen ihnen 3–4 Nachbesserungen.

## Befunde nach Priorität

### P0 — Blocker (von mehreren Personas unabhängig getroffen)
1. **KI-/HYBRID-Vorlagen funktionieren auf prod NICHT** (01, 02, 05, 08).
   `qm_handbuch`, `verfahrensanweisung_sop`, `risikomanagement_konzept`,
   `gewaltschutzkonzept`, `datenschutzkonzept` liefern entweder „Diese Vorlage wird
   KI-gestützt erstellt und ist derzeit nicht verfügbar" oder leere Platzhalter
   „[KI-Abschnitt nicht verfügbar]". Ursache: kein `ANTHROPIC_API_KEY` auf dem Server.
   → Genau die **wichtigsten Konzept-Dokumente** (QM-Handbuch, SOPs, Gewaltschutz)
   sind nicht erzeugbar. **Größter einzelner Vertrauens-/Wert-Killer.**

### P1 — Hoch (Wert/Conversion-entscheidend)
2. **Kein Leistungsfilter AKI/pHKP** (02, 10). 1a-Dienste ohne Intensiv-/Psychiatriepflege
   bekommen trotzdem alle 31 QB3-Fragen → Gaps von ~6 echten auf 21 aufgebläht,
   Lückenliste unbrauchbar überladen. Nötig: Eingangsfrage „Bietet Ihr Dienst
   AKI / pHKP an?" → QB3.2/QB3.3 sonst ausblenden.
3. **Dokumente sind blanke Formulare ohne Erwartungslenkung / Ausfüllhilfe** (01, 02, 09).
   Nutzer erwarten ein fertiges Dokument, bekommen ein leeres Gerüst — ohne Hinweis
   „das ist ein Gerüst, das Sie befüllen". Fehlende „letzte Meile".
4. **Sprache zu fachlich, kein Glossar im Readiness** (10, 01). ~30–35 % der Fragen für
   Nicht-Pflegefachleute (Quereinsteiger) nicht beantwortbar (Dekubitus, PEG, HKP-RL,
   AKI, pHKP, KRINKO, FEM, CIRS ohne Erklärung). help_text ist selbst in Prüfer-Sprache.
5. **Freitext-Items zeigen ihre Vorlagen nicht in Lückenliste/Mappe** (03, 08, 09).
   QB4 (1a) und QB2 (1b) sind Freitext → erzeugen keine „Score-Lücke" → die passenden
   Dokumente (Gewaltschutz, Angehörigenkommunikation) tauchen nicht automatisch auf.
6. **1b-Onboarding-Text falsch** (03). Prüfteil-1b-Beschreibung im Onboarding nennt
   „Nachtdienst/nachtbetreuende Dienste" statt Betreuungsdienste § 36 SGB XI; Feld heißt
   „Pflegedienst". → 1b-Zielgruppe fühlt sich nicht gemeint.
7. **Redaktions-Platzhalter `[?]` im Live-Katalog** (01) bei QB5.1.4 + QB5.2.3
   („[?] Wortlaut-Abweichung…", „[?] Erläuterungstext fehlt"). Unprofessionell im Produktiv-System.

### P2 — Wichtig / Feinschliff
8. **Kein Multi-Standort/Gruppen-Feature** (06) — für Gruppen ab 2 Standorten kein Kaufargument.
9. **Org-Stammdaten (IK-Nummer) fehlen → Mappe/PDFs zeigen „IK: —" / „[bitte eintragen]"** (02, 09).
   Onboarding fragt IK nicht ab; Nutzer findet das Feld später nicht.
10. **Generierte Demo-PDFs RC4-verschlüsselt + Wasserzeichen** (02) — selbst die eigene QMB
    kann den Entwurf nicht prüfen/kopieren; im Trial zu restriktiv.
11. **PDF-Artefakt**: ENTWURF-Wasserzeichen streut einzelne Buchstaben in Tabellen (09).
12. **AKI/pHKP-Vorlagen fachlich zu dünn** (04, 05): Beatmungsparameter als Freitext statt
    strukturiert, kein Weaning/SBT-Protokoll; pHKP-Krisenplan nur einstufig (Praxis: 3-stufig),
    Fallbesprechung ohne Schweigepflichtentbindungs-Feld.
13. **`risikoassessment_bogen` für 1b enthält klinische Skalen** (Braden/MNA) (03) — für
    Betreuungskräfte fachlich unzulässig; 1b braucht eine Variante ohne Pflegeskalen.
14. **„Early Win" fehlt** (07): nach QB1 kein Zwischenerfolg/Teil-Ergebnis → Abbruchrisiko bei QB2.
15. **„score 1.0 + Ampel rot" gleichzeitig** (09) — „Score" = Beantwortungsquote, nicht Qualität;
    ohne Erklärung irreführend.
16. **DOCX-Export im Trial gesperrt** (01) — Ausfüllen (z. B. Qualifikationsmatrix) nicht möglich.

## Stärken (durchgängig gelobt)
- 1a/1b sauber getrennt; AKI & pHKP als eigene Blöcke + Spezialvorlagen → **im Markt einzigartig**.
- Lückenerkennung trifft die echten Schwachstellen (6/6 bei Persona 09).
- Hygiene-/Desinfektionsplan fachlich korrekt (KRINKO/IfSG).
- Onboarding schnell, PDFs in <1 s, „Checkliste offene Punkte" in der Mappe stark.
- Readiness-Report klar und verständlich.

## Empfohlene Umsetzungsreihenfolge (Wirkung/Aufwand)
1. **P0: KI-Vorlagen reparieren** — entweder `ANTHROPIC_API_KEY` auf prod setzen (sofort, kostet KI-Tokens) ODER den KI/HYBRID-Konzepten einen vollwertigen statischen Fallback-Text geben (robust, kostenlos, immer verfügbar). **Entscheidung nötig.**
2. **P1 Quick-Wins (klar, niedriges Risiko):** 1b-Onboarding-Text (#6), Katalog-`[?]`-Platzhalter (#7), Leistungsfilter AKI/pHKP (#2), Glossar-Tooltips im Readiness (#4).
3. **P1 mittel:** Ausfüllhilfe/Erwartungslenkung an generierten Dokumenten (#3), Freitext→Vorlagen in Mappe/Lücken (#5).
4. **P2:** IK im Onboarding (#9), PDF-Wasserzeichen-Artefakt (#11), Trial-PDF weniger restriktiv (#10), AKI/pHKP-Tiefe (#12), 1b-Risikobogen (#13).
5. **Größere Vorhaben:** Multi-Standort/Gruppe (#8), Early-Win-Flow (#14).
