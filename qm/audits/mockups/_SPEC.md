# Mockup-Spec für QPR-2026 Design-Refresh

Du baust **Layout-Mockups** (statische, selbstständige HTML-Dateien) für Seiten der QPR-2026-App.
QPR-2026 = deutsches B2B-SaaS, das ambulante Pflegedienste auf die MD-Qualitätsprüfung ab 1.7.2026 vorbereitet. Zielgruppe: Pflegedienst-Inhaber & QM-Verantwortliche (oft wenig technikaffin, gestresst, Behörden-müde). Designziel: **freundlicher, weniger „Behörde", visuell entlastend** — aber seriös und vertrauenswürdig, kein Spielzeug.

## Arbeitsweise pro Seite
1. Lies die ECHTE Seite im Klon unter `/tmp/qpr-fav/<pfad>` (und ggf. die genannten Komponenten), um den realen Inhalt/Struktur zu verstehen.
2. Baue eine **selbstständige HTML-Datei** (alles inline: CSS im `<style>`, SVG-Illustrationen inline, KEINE externen Assets, keine JS-Frameworks). Reine HTML+CSS, optional minimal CSS-Animation.
3. Schreibe sie nach `/tmp/mockups/<slug>.html` (slug ist unten je Seite vorgegeben).
4. Baue NICHT die echte Logik nach — es ist ein Layout-Mockup, das den **Designvorschlag** zeigt.

## Pflicht-Konventionen (WICHTIG)
- **Warnbanner oben** (fixed/oben, gelb): „⚠︎ Layout-Mockup — Inhalte/Felder sind Platzhalter, es geht um Design & Layout." Inhalte dürfen realistisch wirken, aber dürfen niemanden glauben lassen, das sei die echte Live-Seite.
- Wo Formularfelder/echte Fachfragen vorkommen: als **Platzhalter** kennzeichnen (graue Skelett-Balken oder klar generischer Text), damit niemand denkt, das seien echte QPR-Inhalte.
- **Viewport-Breite 1280px** zugrunde legen (Desktop). Inhalt in einer zentrierten max-width-Spalte bzw. wie für die jeweilige Seite sinnvoll. Body-Hintergrund hell (#f3f4f6 oder weiß).
- Konsistente, ruhige Typo: -apple-system/Segoe UI/Roboto Stack.
- Sei konkret und „fertig aussehend" — kein Lorem-Ipsum-Wust, sondern realistische deutsche QM-Texte als Platzhalter.

## Marken-Farbtokens (verbindlich verwenden)
```
--petrol-700:#1A5276;  --petrol-900:#0E3A4F;  --petrol-050:#EBF5FB;
--cta:#2471A3;  --cta-dark:#154360;
Ampel: A/grün #1E8449 · B/gelb #B7950B · C/orange #CA6F1E · D/rot #A93226
Ink #1f2937 · Muted #6b7280 · Linien #e5e7eb
```
Logo-Motiv: petrolfarbenes abgerundetes Quadrat mit 2×2-Ampel-Kacheln (A grün / B gelb / C orange / D rot). „QM-Cockpit" als Wortmarke, „-Cockpit" in CTA-Blau; Unterzeile „für die MD-Prüfung 2026 (QPR)". (Rebrand 2026-06-11 — alte Mockups zeigen noch „QPR-2026".)

## Konsistenz-Motiv (durchziehen, wo sinnvoll)
Es gibt bereits zwei abgestimmte Mockups als Referenz — LIES SIE und übernimm den Stil:
- `/tmp/qpr-fav/qm/audits/mockups/login-landschaft.html` (Login: Split-Screen, animierte Landschaft, wachsende Pflanze)
- `/tmp/qpr-fav/qm/audits/mockups/readiness-illustrationen.html` (Readiness: rechte Spalte „Ihre Auswertung" + wachsende Pflanze als Fortschritts-Metapher)
**Wiederkehrendes Maskottchen/Motiv:** die **wachsende Pflanze** als Fortschritts-Metapher und dezente, freundliche Linien-Illustrationen/Figuren. Nutze sie wo es zum Fortschritt/Erfolg passt — nicht erzwingen.

## Output
Nur die HTML-Datei(en) schreiben. Am Ende kurz je Seite 1 Satz zurückmelden, was die Kern-Designidee ist. Keine Repo-Änderungen, kein git, kein Rendern (das macht der Orchestrator zentral).
