# QM/UX-Audit — Konsolidierung (24.5.2026)

> 7 parallele Audit-Agenten über 4 Dimensionen (fachliche Korrektheit, Logik, Verständlichkeit,
> UX/A11y). Detail-Reports je Dimension in diesem Verzeichnis. Diese Datei = Gesamt-Priorisierung.
> Methodik-Lehre: Agenten gegen **Primärquelle** (amtliche PDF) erden, nicht gegen abgeleitete
> Doku — ein Audit gegen `qpr-fachgrundlagen.md` zog einen Fehlalarm nach sich (siehe K1).

## Querschnitts-Muster

Das visuelle PDF-Gate sagte „PASS" — die Inhalts-/Logik-Audits zeigen, **wo der echte Wert leckt**:
Das Produkt **sieht** prüfungsfertig aus, aber (a) die **Bewertungslogik** ist intern widersprüchlich,
(b) die **1b-Variante** hat eine falsche Struktur-Grundlage, (c) **Konzept-/SOP-Inhalte** sind teils
Leerhüllen, und (d) der **bewiesene Wert** kommt im First-Run nicht an. Genau diese Lücken erklären
die 30-€-Zahlungsbereitschafts-Differenz besser als jedes Pixel.

## KRITISCH

**K1 — 1b-QB-Struktur falsch fundiert** (`fachlich-konzepte.md`, `fachlich-spezialvorlagen.md`; gegen amtliche PDF verifiziert)
Amtliche QPR Teil 1b = **QB1/QB2/QB3** (kein QB4/QB5). Aber: `qpr-fachgrundlagen.md` + README-Seed-Kommentar behaupten „QB1/2/4/5, kein QB3" (falsch); der **aktive** Katalog `qpr_2026_teil_1b_2026_2.yaml` ist überwiegend migriert, schleppt aber **5 Streu-Items (2× QB4, 3× QB5)** mit, die es in 1b nicht geben darf. → Fachgrundlagen-Doc + Seed-Kommentar korrigieren, 5 Streu-Items bereinigen/umhängen. (Hinweis: der „erfundene QB1/2/3"-Vorwurf des Konzept-Audits war ein Fehlalarm durch die falsche Doc.)

**K2 — Score widerspricht Ampel** (`scoring-konsistenz.md`)
Score = reine Beantwortungsquote; `C`/`D` zählt als „beantwortet" → voll C/D-bewerteter QB liefert **Score 1.0 + rote Ampel** (im Test `test_overall_progress_and_worst_ampel` als Soll festgeschrieben). Score muss Qualität, nicht nur Vollständigkeit abbilden.

**K3 — Drei nicht-synchrone Ampel-Pfade** (`scoring-konsistenz.md`)
`compute_scores` (→PDF), `readiness_engine.derive` (→Maßnahmenplan) und Dashboard (`statusTone(worst)`) berechnen die Ampel getrennt → dieselbe QB zeigt je Kanal **andere Farbe**. Eine einzige Ampel-Quelle einführen.

## HOCH

| ID | Befund | Report |
|---|---|---|
| H1 | **1b-Abgrenzung verletzt:** `1b__leitlinien_nutzungsnachweis` schleppt 9 klinische DNQP-Standards + §113a ein; 1b-Risikomanagement/SOP mit Behandlungspflege-Inhalten (Dekubitus/Braden/5-R) | fachlich-konzepte/-spezial |
| H2 | **Freitext erzeugt nie eine Lücke:** `build_gaps()` setzt für `typ==freitext` hart `is_gap=False` → 12 Punkte (u.a. Gewaltschutz QB4) bieten nie eine Vorlage an | frage-loesbarkeit |
| H3 | **nz-Gate serverseitig ungeschützt:** Assessment per flächigem `entfaellt`/`tnz` künstlich grün rechenbar | scoring-konsistenz |
| H4 | **SOPs = Leerhüllen** ohne konkretes Thema (sichtbare Redaktionsmarken); nicht prüfungssicher | fachlich-konzepte (+ Vision D4) |
| H5 | **AKI-Risikoplan ohne Algorithmen/§132l-Bezug** (leere Notfalltabelle) | fachlich-spezial |
| H6 | **WCAG-Kontrast halb gefixt:** `Ampel.tsx`/`slot-labels.ts` nutzen Hartwerte (#2E8B57 4.25:1, #C6892A 2.99:1) statt der korrekten CSS-Variablen; 6 AA-Verstöße | wcag-a11y |
| H7 | **80-€-Blocker:** 24-Monate-Bindung (~1.920 €) ohne Geld-zurück + manuelle E-Mail-Buchung + kein Social Proof; kein Early Win nach QB1 | ux-conversion |

## MITTEL (Auswahl)

- **M1** Tabellen-Overflow `massnahmen_evaluierungsbogen` S.2 (1a+1b), letzte Spalte abgeschnitten (Vision D7).
- **M2** Verständlichkeit: „Inaugenscheinnahme" 28× (in `evidence_hint`, vom Glossar nicht erfasst), 27 ungeklärte §-Verweise, AKI/HKP-Jargon (Weaning/Tracheostoma/NIV) in QB3.
- **M3** 2 ungedeckte Prüfpunkte QB2.9.5/QB2.10.5 (1a) → `qualifikationsmatrix` anbinden (trivial).
- **M4** 8 verwaiste Vorlagen (u.a. `medikamentenplan`, `cirs_meldebogen`, `wunddokumentation`) ohne Prüfpunkt.
- **M5** QM-Handbuch veralteter „QPR 2019/2026"-Doppelbezug; Gewaltschutz braucht echte Gefährdungsanalyse.
- **M6** AKI-Aufnahme ohne SBT-/Beatmungs-Verlaufsprotokoll; pHKP-Fallbesprechung ohne Schweigepflichtentbindung.
- **M7** Readiness-Statusfarben <4.5:1 (Vision/deterministischer D9) — gleiche Wurzel wie H6.

## Empfohlene Reihenfolge (Wirkung × Aufwand)

1. **K1 + H1** (1b korrekt machen) — Fachgrundlagen-Doc fixen, 5 Streu-Items + DNQP/§113a aus 1b entfernen. Hoher Wert, mittlerer Aufwand. **Fundament-Korrektur, blockiert sonst alles 1b.**
2. **K2 + K3 + H3** (eine konsistente Ampel-/Score-Quelle, serverseitiges nz-Gate). Behebt mehrere Vertrauens-Bugs auf einmal.
3. **H6 + M7** (Kontrast: Ein-Datei-Fix auf `ampel-*`-Variablen). Klein, sofort.
4. **H2** (Freitext→Lücke→Vorlage) + **M3/M4** (Mapping-Lücken/verwaiste Vorlagen anbinden). Schließt Wert-Löcher.
5. **H4 + H5 + M5 + M6** (Konzept-/Spezial-Inhalte fachlich aufwerten). Größter inhaltlicher Aufwand.
6. **H7** (Pricing/Risiko-Umkehr/Early Win/Social Proof) — Conversion-Hebel, teils Produkt-/teils Marketing.

**Trennung:** Code-Fixes (K2/K3/H2/H3/H6/M1) = Dev-Teams. Inhalt/Katalog (K1/H1/H4/H5/M2–M6) = QM/Fachredaktion. Dieser Audit liefert nur Befunde.
