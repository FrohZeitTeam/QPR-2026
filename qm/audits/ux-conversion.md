# UX-/Conversion-Audit — QPR-2026

> Frage: Warum erreicht QPR-2026 die **80-€-Zahlungsbereitschaft** (noch) nicht durchgängig,
> obwohl bei 50 € die meisten sofort kaufen würden?
> Scope: Customer Journey Landing → First-Run → „Aha"-Moment.
> Read-only-Analyse, Stand 2026-05-24. Bezieht den Persona-Testlauf (`docs/persona-tests/00-auswertung.md`) ein.

## Kernthese

Die **Marketing-Seite verkauft ein A-Produkt, die App liefert (noch) ein B-Produkt** — der
Bruch passiert nach dem Klick auf „Kostenlos starten". Die Landing verspricht
„fehlende Dokumente auf Knopfdruck", „prüffertige ZIP-Mappe", „in einem Arbeitstag" und ein
„Aha-Erlebnis". Die App liefert aber:
1. einen **80-Fragen-Marathon ohne Zwischen-Ergebnis** (kein Early Win → Befund #14),
2. **leere Dokument-Gerüste statt fertiger Dokumente** (Befund #3), z. T. **gar keine** (KI-Vorlagen, Befund #1),
3. **keine echte Risiko-Umkehr** für den 80-€-Kauf (24-Monate-Bindung, Buchung nur per E-Mail).

Die 30 € Differenz zwischen „würde sofort kaufen" (50 €) und „aktueller Preis" (80 €) sind kein
Preisproblem, sondern eine **bewiesene-Wert-Lücke**: Der Nutzer erlebt die 80-€-Funktionen
(Generierung, Mappe) im Trial nicht überzeugend genug, um die Differenz zu rechtfertigen.

---

## Priorisierte Maßnahmen (Wirkung × Aufwand)

Legende Aufwand: S = klein (Copy/Config), M = mittel (Komponente/Flow), L = groß (Backend/Feature).

### 🔴 P0 — Höchste Wirkung, blockiert die 80 € direkt

**C1 · Early Win nach QB1 fehlt — Time-to-Value zu lang (Wirkung: hoch · Aufwand: M)**
- Befund: Der Readiness-Wizard (`apps/web/.../bestandsaufnahme/page.tsx`) zeigt zwar live einen
  `MassnahmenPlan` und einen Fortschrittsring, aber **kein verdichtetes Teil-Ergebnis nach dem ersten
  abgeschlossenen Qualitätsbereich**. Der Nutzer muss durch viele Fragen (Persona: ~80, durch fehlenden
  AKI/pHKP-Filter aufgebläht, Befund #2), bevor sich ein „Aha" einstellt. Der Landing-Versprechen
  „in 15 Minuten wissen Sie, wo Sie stehen" (Hero/CTABlock) wird nicht eingelöst.
- Fundstelle: `apps/web/app/(app)/readiness/[id]/bestandsaufnahme/page.tsx` (kein QB-Abschluss-Feedback);
  `apps/web/components/readiness/MassnahmenPlan.tsx` (Auswertung läuft mit, ist aber Seitenleiste, kein Moment).
- Verbesserung: Nach Abschluss des ersten QB ein **explizites Zwischen-Ergebnis** einblenden
  („QB1 fertig — 1 Stärke erkannt, 2 Lücken, 1 Dokument für Sie bereit"), mit Direkt-CTA „Erstes Dokument
  jetzt erstellen". Das erzeugt den frühen Wert-Beweis, der die 80 € trägt.

**C2 · KI-/Hybrid-Vorlagen liefern auf prod nichts (Wirkung: hoch · Aufwand: S–M)**
- Befund: `GapTemplateActions`/`generate` ruft `/api/generator/generate` — bei fehlendem
  `ANTHROPIC_API_KEY` kommt 503 / „[KI-Abschnitt nicht verfügbar]" (Befund #1). Betroffen sind genau die
  hochwertigen Konzept-Dokumente (QM-Handbuch, SOPs, Gewaltschutz), die den 80-€-Wert beweisen müssten.
  Der Code kommentiert das selbst: „KI-Vorlagen (classification 'KI') können bei fehlendem API-Key 503 liefern."
- Fundstelle: `apps/web/components/readiness/GapTemplateActions.tsx` (Z. 9–14, Z. 172–191).
- Verbesserung: Entweder API-Key auf prod setzen ODER statischer Volltext-Fallback. **Kein Trial-Nutzer darf
  auf eine generierte Lücke klicken und Leere/Fehler sehen** — das ist der direkteste Vertrauenskiller.

**C3 · „Knopfdruck-Dokument" = leeres Gerüst, ohne Erwartungslenkung vorab (Wirkung: hoch · Aufwand: M)**
- Befund: Marketing verspricht „generiert, anpassbar, sofort einsatzbereit" (`FeatureGrid.astro` Modul 4),
  „fehlende Dokumente inklusive". Die App liefert ein Gerüst, das der Disclaimer korrekt einordnet
  („Vorstrukturiertes Gerüst — bitte mit Ihren konkreten Angaben befüllen"). Die **Erwartung wird erst
  NACH dem Klick korrigiert** (`GapTemplateActions.tsx` Z. 282–284), nicht vorher → Enttäuschung
  statt geführter „letzter Meile" (Befund #3).
- Fundstelle: Erwartung gesetzt in `apps/marketing/src/components/FeatureGrid.astro` (Z. 164–185);
  Realität in `apps/web/components/readiness/GapTemplateActions.tsx` (Z. 269–284).
- Verbesserung: (a) Landing-Copy ehrlicher framen („prüffertiges Gerüst mit Ihren Stammdaten — Sie ergänzen
  nur die individuellen Stellen"), (b) im Dokument selbst Ausfüll-Marker/Platzhalter-Highlights + kurze
  Inline-Hilfe, damit der Wert greifbar wird.

**C4 · Keine echte Risiko-Umkehr für den 80-€-Kauf (Wirkung: hoch · Aufwand: S–M)**
- Befund: Onboarding nennt „14 Tage kostenlos testen, danach 80 €/Monat, **Mindestlaufzeit 24 Monate**"
  (`onboarding/page.tsx` Z. 239–247). 24 Monate Bindung = **1.920 € Commitment** ist der eigentliche
  psychologische Blocker, nicht die 80 €/Monat. Es gibt keine Geld-zurück-Garantie; die Buchung läuft
  zudem nur per E-Mail an `info@froehlichdienste.de` (Preise-FAQ Z. 41) — ein **manueller Medienbruch**,
  der Conversion im selbstbedienten Flow abreißen lässt.
- Fundstelle: `apps/web/app/(auth)/onboarding/page.tsx` (Z. 239–247);
  `apps/marketing/src/pages/preise.astro` (Z. 41, FAQ „24 Monate", „sprechen Sie uns an").
- Verbesserung: (a) Monatlich kündbar oder zumindest 12 Monate als Default-Option anbieten; (b) explizite
  Risiko-Umkehr („Geld-zurück in den ersten 30 Tagen" oder „jederzeit kündbar im ersten Monat"); (c)
  Self-Service-Buchung statt E-Mail. Die 24-Monate-Bindung allein erklärt einen großen Teil der
  50-€-vs-80-€-Lücke.

---

### 🟠 P1 — Hohe Wirkung, mittlere Hürde

**C5 · Trust-Signale sind generisch/leer — kein sozialer Beweis (Wirkung: hoch · Aufwand: M)**
- Befund: Der Trust-Block (`TrustBlock.astro`) verzichtet bewusst auf erfundene Kundenzahlen (gut),
  bietet aber **null sozialen Beweis**: keine Testimonials, keine Referenz-Logos, keine Fallzahl, keine
  Gründer-/Fachautoren-Vorstellung. Das Copy-Konzept hatte Testimonial-Plätze (`02_copy-konversion.md`
  Sektion 5) — in der Umsetzung fehlen sie ganz. Bei 1.920-€-Commitment ist fehlender Beweis ein
  ernster Conversion-Killer.
- Fundstelle: `apps/marketing/src/components/TrustBlock.astro` (Z. 103–192, nur Fakten-Kacheln + Badges).
- Verbesserung: 1–2 echte Pilot-Testimonials (ggf. aus den Persona-Tests anonymisiert/mit Einwilligung),
  Gründer-Foto + „entwickelt von Pflegefachleuten / Fröhlich Dienste", Verweis auf konkrete Richtlinien-Quelle.
  Mindestens: „Beta/Pilot — Sie gestalten mit" ehrlich kommunizieren statt Lücke lassen.

**C6 · Wertklarheit Hero: USP versteckt sich hinter Angst (Wirkung: mittel-hoch · Aufwand: S)**
- Befund: Die H1 „Kein C. Kein D. Keine bösen Überraschungen." (`Hero.astro` Z. 76–89) ist
  schmerz-/angstgetrieben und für die Zielgruppe treffend — aber der **eigentliche, einzigartige Wert
  (Dokumente generieren, fertige Mappe)** kommt erst in der Subline und ist nicht in <10 s erfassbar.
  Der einzige differenzierende USP („das macht kein anderes Tool") steht erst in Sektion 3
  (`FeatureGrid` Modul 4). Über der Falte dominiert ein Countdown + ein Dashboard-Mock, der ein
  C-Ergebnis zeigt (Angst), aber nicht die Lösung.
- Fundstelle: `apps/marketing/src/components/Hero.astro` (Z. 38–97).
- Verbesserung: USP in die Hero ziehen — z. B. Badge/Subline-Hervorhebung „Der einzige Readiness-Check,
  der fehlende Dokumente selbst erstellt." Den Dashboard-Mock optional um eine „Dokument erstellt ✓"-Notif
  ergänzen (Lösung sichtbar, nicht nur Problem).

**C7 · „Demo ansehen" ist keine Demo (Wirkung: mittel · Aufwand: S–M)**
- Befund: Hero-Sekundär-CTA „Demo ansehen" (`Hero.astro` Z. 108–111) verlinkt auf `/so-funktionierts` —
  eine **Text-/Feature-Seite**, kein Video, kein interaktiver Walkthrough, kein Screenshot-Flow. Wer nicht
  sofort registrieren will (die vorsichtigen 80-€-Käufer), bekommt keinen risikoarmen Produkteinblick.
  Im finalen CTA ist „Demo" sogar nur ein `mailto:` (`CTABlock.astro` Z. 98–101).
- Fundstelle: `apps/marketing/src/components/Hero.astro` (Z. 108), `CTABlock.astro` (Z. 96–102).
- Verbesserung: Echte Produkt-Screenshots/kurzes Loom-Video oder einen No-Login-Klickdummy des
  Readiness-Checks. Mindestens annotierte Screenshots der Mappe + eines generierten Dokuments
  (zeigt den 80-€-Wert vor der Registrierung).

**C8 · Wert-Erlebnis im Trial zu restriktiv (Wirkung: mittel-hoch · Aufwand: M)**
- Befund: Laut Persona-Tests sind generierte Trial-PDFs RC4-verschlüsselt + Wasserzeichen (Befund #10),
  DOCX-/Word-Export im Trial gesperrt (Befund #16) — obwohl Word-Export prominent als 80-€-Feature
  beworben wird (`PriceTable.astro` Z. 26). Der Nutzer soll für eine Funktion zahlen, die er im Trial
  nicht ausprobieren darf → er kann den Wert nicht erleben.
- Fundstelle: beworben in `apps/marketing/src/components/PriceTable.astro` (Z. 24–31);
  Restriktion laut `docs/persona-tests/00-auswertung.md` (Befund #10, #16).
- Verbesserung: Im Trial **mindestens ein** Dokument vollwertig (ohne RC4, mit Word-Export) erlebbar machen.
  „Wert zeigen, dann monetarisieren" statt umgekehrt.

---

### 🟡 P2 — Feinschliff / Reibung reduzieren

**C9 · Onboarding-Reibung: Konto-Zwang vor erstem Ergebnis (Wirkung: mittel · Aufwand: M)**
- Befund: Landing/Copy verspricht mehrfach „kostenlos starten, **kein Konto erforderlich**, keine
  Kreditkarte" (`Hero`, `CTABlock` Z. 92–93, Copy-Konzept Sektion 5). Real verlangt `/onboarding` sofort
  Org-Name, Prüfteil, Name, E-Mail, **Passwort (min. 10 Zeichen)** und die AGB-/24-Monate-Zustimmung,
  bevor irgendein Ergebnis sichtbar ist (`onboarding/page.tsx`). Das ist ein **Erwartungsbruch** und eine
  Abbruchstelle direkt am Anfang.
- Fundstelle: `apps/web/app/(auth)/onboarding/page.tsx` (gesamter Flow, Z. 120–263);
  Versprechen in `apps/marketing/src/components/Hero.astro`/`CTABlock.astro`.
- Verbesserung: Entweder die Copy korrigieren (Konto IST nötig) ODER einen echten No-Login-Schnellcheck
  liefern (Copy-Konzept Sektion „Lead-Magnet" sah genau das vor: Top-5-Lücken ohne Registrierung,
  Vollzugang danach).

**C10 · 1b-Zielgruppe + Fachsprache schrecken Quereinsteiger ab (Wirkung: mittel · Aufwand: S–M)**
- Befund: Persona-Tests #4, #6, #10: ~30–35 % der Readiness-Fragen für Nicht-Pflegefachleute nicht
  beantwortbar (Fachvokabular ohne Glossar im Wizard), 1b-Onboarding-Text teils falsch (Befund #6),
  Redaktions-Platzhalter `[?]` live im Katalog (Befund #7). Der `IntakeBlock` hat zwar `InfoTooltip`-Hooks
  und einen „Amtlicher Prüftext"-Toggle, aber die Tooltips sind selbst in Prüfer-Sprache.
  Wer Fragen nicht versteht, bricht ab → kein Ergebnis → kein Kauf.
- Fundstelle: `apps/web/components/readiness/IntakeBlock.tsx` (Z. 280–283 `help_text`/Tooltip);
  inhaltlich `docs/persona-tests/00-auswertung.md` (Befund #4, #6, #7).
- Verbesserung: Laien-Glossar-Tooltips (Dekubitus, PEG, FEM, CIRS …), `[?]`-Platzhalter raus,
  1b-Onboarding-Text korrigieren. Niedrigschwellige Sprache = mehr abgeschlossene Checks = mehr Käufe.

**C11 · „Score 1.0 + Ampel rot" / Score-Begriff irreführend (Wirkung: niedrig-mittel · Aufwand: S)**
- Befund: Dashboard nennt die Quote „Bearbeitungsstand … keine Qualitätsnote" (`dashboard/page.tsx`
  Z. 404–409) — die Korrektur ist da, aber Persona #9 fand „Score 1.0 + Ampel rot" gleichzeitig verwirrend
  (Befund #15). Wo „Score" und „Ampel" nebeneinander stehen, droht Fehlinterpretation des Vorbereitungsstands.
- Fundstelle: `apps/web/app/(app)/dashboard/page.tsx` (Z. 388–457).
- Verbesserung: Begriff „Score" konsequent durch „Bearbeitungsstand"/„Fortschritt" ersetzen; nie
  „1.0/100 %" neben einer roten Ampel ohne erklärenden Satz zeigen.

**C12 · Org-Stammdaten (IK) optional → Mappe zeigt Platzhalter (Wirkung: niedrig · Aufwand: S)**
- Befund: IK-Nummer im Onboarding ist optional (`onboarding/page.tsx` Z. 133–142); wird sie übersprungen,
  zeigen PDFs/Mappe „IK: —" (Befund #9) — was die generierten Dokumente unfertiger wirken lässt und damit
  indirekt den Wert mindert.
- Fundstelle: `apps/web/app/(auth)/onboarding/page.tsx` (Z. 133–142).
- Verbesserung: Sanfter Nachfass im Dashboard/vor Mappe-Export („Für prüffertige Dokumente fehlt noch
  Ihre IK-Nummer — jetzt ergänzen"), klar auffindbares Stammdaten-Feld in `/konto`.

---

## Zusammenfassung der 80-€-Lücke

| Hebel | Was die 80 € heute blockiert | Schnellster Fix |
|---|---|---|
| Wert beweisen | Early Win fehlt, KI-Doks leer, Doks sind Gerüste | C1, C2, C3 |
| Risiko umkehren | 24-Monate-Bindung, keine Garantie, E-Mail-Buchung | C4 |
| Vertrauen | Keine Testimonials/Referenzen/Gründer | C5 |
| Erwartung sauber setzen | Landing übertreibt vs. Trial-Realität | C3, C7, C8, C9 |

**Empfehlung:** Zuerst C2 (sofort, Vertrauenskiller) + C1 + C4 angehen — sie adressieren direkt die
„bei 50 € sofort, bei 80 € nicht"-Lücke (Wert-Beweis + Bindungs-Risiko). C5/C7 danach für den
finalen Vertrauens-Push.
