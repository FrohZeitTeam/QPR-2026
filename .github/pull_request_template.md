<!-- QPR-2026 — Pull-Request-Vorlage -->

## Was & warum


## Anti-Muster-Check (Definition of Done, #20)
Vor dem Merge bestätigen — diese fünf Punkte SIND das Kernversprechen, nicht Kosmetik:

- [ ] **Keine leeren Hülsen** — generierte Dokumente/Ansichten liefern fertige Hilfe, keine Platzhalter ohne Inhalt.
- [ ] **Kein Prüfer-Sprech** — Klartext/einfache Sprache statt Fach-/Dev-Jargon (auch in PDFs/Labels).
- [ ] **Early Win** — Nutzen ist früh erlebbar, nicht erst nach „80 Fragen / viel Arbeit".
- [ ] **Kein Angst-Cockpit** — Darstellung ist ruhig/konstruktiv (kein Alarmrot ohne Lösung, keine Bröckel-Platzhalter).
- [ ] **Kein Gefängnis-Trial** — der Wert ist im Trial real erlebbar.

## Qualität
- [ ] Tests grün (`pytest` / `npm run build`) — die 6 vorbestehenden WeasyPrint-503-Umgebungsfehler ausgenommen.
- [ ] WCAG beachtet (Kontrast ≥ 4.5:1 für Text, Trefferflächen ≥ 44px, Fokus/SR-Semantik) wo UI berührt.
- [ ] Compliance-/Katalog-/Scoring-Inhalt geändert? → **Fachabnahme** eingeholt.
- [ ] Tenant-Isolation: org-fremde Zugriffe → 404 (keine Existenz-Preisgabe).
