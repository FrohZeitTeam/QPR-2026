# Conversion-Playbook Landingpage — Lead-Synthese (Team qpr-conversion)

> Erarbeitet von 4 Conversion-Ownern am 25.5.2026. Detail-Deliverables:
> [Wording/Copy](wording-copy.md) · [USP & Wettbewerb](usp-wettbewerb.md) ·
> [UX/Funnel/Formatierung](ux-funnel-formatierung.md) · [Conversion-Strategie](conversion-strategie.md).
> Baut auf [ux-conversion.md](../ux-conversion.md), [design-ci-psychologie.md](../design-ci-psychologie.md),
> [visual-konzept-v2](../visual-konzept-v2/README.md), [_use-cases-untapped.md](../../../docs/persona-tests/_use-cases-untapped.md).

## Der eine Hebel (Konvergenz aller 4 Owner)

**Beweise den Wert VOR dem Entscheidungsmoment — und nimm das Kaufrisiko raus.** Alle vier Lenses
laufen darauf zu: Die 50-€-vs-80-€-Lücke ist kein Preis-, sondern ein **bewiesener-Wert-+-Risiko-Problem**.
Heute liegt der versprochene Gratis-Check hinter der Registrierungswand, die ersten Produkt-Klicks können
ins Leere laufen (P0-KI-Blocker), und 24 Monate Bindung + E-Mail-Buchung erzeugen Kaufangst.

**Leit-USP (von Owner usp):** „Ab Juli 2026 prüft der MD **Plausibilität, nicht Vollständigkeit**.
QPR-2026 findet Ihre Lücken, **bevor es der Prüfer tut**." — alle Wettbewerber (orgavision/MediFox-DAN/
Vivendi/Vorlagenpakete/Berater) sind Doku-Sammler; wir besetzen die Plausibilitäts-Schicht.

## Priorisierte Maßnahmen (Wirkung × Aufwand)

### 🔴 P0 — blockiert Conversion direkt
| # | Maßnahme | Quelle | Typ |
|---|---|---|---|
| 1 | **No-Login-Schnellcheck** — Top-Lücken/Ampel OHNE Registrierung; Konto erst für Vollzugang („Check zuerst, Konto später") | ux #1, strategie Lead-Magnet | Dev |
| 2 | **P0-KI-Vorlagen-Blocker verifizieren/beheben** (API-Key prod ODER Volltext-Fallback) — kein erster Klick darf ins Leere laufen | usp-Eskalation | Produkt/Dev |
| 3 | **Risiko-Umkehr:** Self-Service-Checkout statt E-Mail-Buchung + 30-Tage-Geld-zurück + 24-Monate entschärfen (monatlich/12 Mon. Option) | strategie, wording, C4 | Produktentscheidung |

### 🟠 P1 — hohe Wirkung, mittlerer Aufwand
| # | Maßnahme | Quelle | Typ |
|---|---|---|---|
| 4 | **Hero neu:** USP-Zeile + ergebnis-/ruheorientierte H1 (weg von „Kein C. Kein D.") + **Gesicht/named Testimonial** + grüner „alles grün"-Payoff über der Falte | wording, usp, ux, visual-konzept-v2 | Copy+Dev |
| 5 | **TrustBlock splitten** — Problem vorne, Beweis nach hinten; löst die nach der Hero wieder ansteigende Angst-Kurve auf | ux #3, design-audit | Dev |
| 6 | **Copy-Relaunch** — Anwender- statt Prüfer-Sprache (verbindliche Übersetzungstabelle), Ergebnis- statt Feature-Framing, Leichte-Sprache-tauglich, FAQ-Einwände | wording | Copy |
| 7 | **USP-Differenzierungstabelle + Proof-Points platzieren** (vs Wettbewerber; belegbare Claims) | usp, ux | Copy+Dev |
| 8 | **Wiederholungsprüfungs-Segment als schnellster Hebel** — eigene Landing-Botschaft + Bescheid-Schatten-Prüfung (alten MD-Bericht → To-do) | strategie, usp | Copy+Dev |

### 🟡 P2 — Feinschliff / Messbarkeit
| # | Maßnahme | Quelle |
|---|---|---|
| 9 | **Formatierung 40+** — Scanbarkeit, Absatzlänge, Bullets, F-Muster, Schriftgröße, Mobile | ux |
| 10 | **Segment-Landings** schärfen (Einzeldienst / Wiederholung-akut / Träger-Verbund / Berater) — auf vorhandener Segmente-Landing + #76 aufbauen | strategie |
| 11 | **Objection-Matrix in FAQ** (11 Einwände → Konter) | strategie, wording |
| 12 | **A/B-/Funnel-Messplan instrumentieren** (T1–T3 zuerst: Hero-Varianten, No-Login-Check, Risiko-Umkehr); Funnel-Events Landing→Onboarding→Aha | strategie, ux |

## Produktentscheidungen, die Copy NICHT lösen kann (an Lucas/Daniel)
1. **24-Monate-Laufzeit** bei einer ängstlichen Zielgruppe = Conversion-Blocker → erklären / verkürzen / optional? (wording + strategie)
2. **P0-KI-Vorlagen** auf prod: API-Key setzen oder statischer Volltext-Fallback? (usp)
3. **Self-Service-Checkout** statt manueller E-Mail-Buchung. (strategie)

## Empfohlene Reihenfolge
**Zuerst P0 (1–3)** — ohne Wert-vor-Login + funktionierende erste Klicks + Risiko-Umkehr verpufft jede Copy.
**Dann P1 (4–8)** — Hero/USP/Trust/Copy als Conversion-Kern. **Dann P2** — Formatierung + messen + iterieren.
Schnellster Umsatzhebel laut Team: das **akute Wiederholungsprüfungs-Segment** (#8) — höchste Zahlungsbereitschaft.

## Trennung der Gewerke
- **Marketing/Copy:** #4 (Texte), #6, #7 (Claims), #11.
- **Dev:** #1 No-Login-Check, #4/#5 Hero/TrustBlock, #8 Schatten-Prüfung, #12 Funnel-Events.
- **Produktentscheidung:** #2 KI-Key, #3 Laufzeit/Checkout/Geld-zurück.

## Essenz
> Preis halten, aber **Wert vor dem Login zeigen, Risiko rausnehmen, in Anwender-Sprache reden und ein
> Gesicht zeigen** — und die schärfste Waffe laut nutzen: „Der MD prüft ab Juli Plausibilität, nicht
> Vollständigkeit — wir finden Ihre Lücken, bevor es der Prüfer tut." Der schnellste Euro liegt beim
> Dienst mit frischem Mangelbescheid.
