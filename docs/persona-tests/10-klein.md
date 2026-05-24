# Persona-Test 10 — Robert Klein, BWL-Quereinsteiger

**Persona:** Robert Klein, 38, kaufmännischer Inhaber „Klein Pflegedienst" (Pruefteil 1a, ~16 MA).  
**Durchgeführt:** 2026-05-24, Live-API https://qpr.froehlichdienste.de  
**Tester-Account:** p10.klein@qpr-test.de / Org-ID 30 / User-ID 31  

---

## Persona & Problem

Robert Klein hat einen BWL-Hintergrund, kein Pflege-Studium, keine Ausbildung in der Pflege. Er hat den Dienst von einem Vorgänger übernommen und verlässt sich bei inhaltlichen Fragen vollständig auf seine Pflegedienstleitung (PDL). Sein Ziel beim Test: Kann er die Software **allein** bedienen, ohne ständig die PDL fragen zu müssen? Oder ist jede zweite Frage ein Anruf bei der Fachkraft?

Roberts Kernproblem ist nicht die Bedienung (er ist IT-affin), sondern das **Fachvokabular**. Begriffe wie „Dekubitusprophylaxe", „Expertenstandard DNQP", „PESR-Schema", „HKP-RL Ziffer 27a", „pHKP", „AKI" oder „§ 132a Abs. 4 SGB V" sind für ihn bedeutungslos ohne Glossar.

---

## Onboarding

**Technischer Ablauf:** Reibungslos. POST /api/org/onboard mit Org-Name, Pruefteil, E-Mail, Passwort, Vor-/Nachname. Antwort sofort, Session-Cookie gesetzt. Keine E-Mail-Verifikation, kein Extra-Schritt.

**Laien-Perspektive:**
- Das Feld `pruefteil: "1a"` kennt Robert nicht intuitiv. Was bedeutet „1a"? Im Onboarding-Formular müsste stehen: *„Ambulante Pflege (Prüfteil 1a) — das ist der Regelfall für Pflegedienste wie Ihren."* Das fehlt.
- Keine Erläuterung, was der Dienst kostet, ob Testphase läuft, welche Funktionen freigeschaltet sind. Robert weiß nach dem Onboarding nicht, ob er im Trial oder im bezahlten Plan ist.
- **Positiv:** Schnell (< 5 Sekunden), keine überflüssigen Felder, kein kompliziertes Formular.

**Bewertung Onboarding:** 3/5 — Technisch gut, fachliche Kontextualisierung fehlt.

---

## Readiness-Check (Verständlichkeit)

### Gesamtstruktur

Der Katalog hat 84 Items in 21 Aspekten, aufgeteilt in QB1–QB5. Die Struktur selbst (QB = Qualitätsbereich) wird nirgendwo erklärt. Für Robert sind die QB-Kürzel zunächst bedeutungslos.

### Konkrete Begriffs-Stolpersteine

Die folgende Liste dokumentiert, **wo Robert als Laie raten oder ablehnen musste**, weil der Begriff oder die Frage ohne Pflegewissen unverständlich ist:

| Item | Fragentext (Auszug) | Begriff/Problem | Laien-Verständlichkeit |
|------|----------------------|-----------------|------------------------|
| QB1.1.1 | „Pflegerelevante Einschränkungen, Ressourcen und Fähigkeiten erfasst?" | „pflegerelevant", „Strukturmodell zur Entbürokratisierung" (nur help_text) | RATEN — klar, dass es um Aufnahme geht, aber „Strukturmodell" ist Insiderbegriff |
| QB2.1.1 | „Bezug: Expertenstandards Dekubitus-, Sturzprophylaxe" | **Dekubitusprophylaxe** (help_text) | UNVERSTÄNDLICH — kein Glossar-Link |
| QB2.1.3 | „Mobilitätsbeeinträchtigungen bei der Risikoeinschätzung berücksichtigt?" | „Sturz-/Dekubitusrisiko" | UNVERSTÄNDLICH — Dekubitus taucht erneut auf ohne Erklärung |
| QB2.4.1 | „Gefährdungs- bzw. Bedarfspotenzial beurteilt? Bezug: Begutachtungs-Richtlinie SGB XI" | **SGB XI**, **Begutachtungs-Richtlinie** | UNVERSTÄNDLICH — Robert kennt SGB XI als Begriff, aber nicht die Begutachtungs-RL |
| QB2.6.1 | „Magen-/PEG-/PEJ-Sonde, kcal/ml, s.c./i.v.-Infusion" (help_text) | **PEG**, **PEJ**, **s.c./i.v.** | VÖLLIG UNVERSTÄNDLICH — medizinische Abkürzungen ohne Erklärung |
| QB2.7.1 | „Kontinenzprofil", „suprapubischer/transurethraler Katheter", „Stoma" | **Kontinenz**, **suprapubisch**, **Stoma** | UNVERSTÄNDLICH — Robert weiß, was Inkontinenz ist, aber „Kontinenzprofil" und die Kathetertypen nicht |
| QB2.9.5 | „Beratung durch eine Pflegefachperson (mind. dreijährige Ausbildung)?" | „Pflegefachperson" vs. „Fachkraft" (Wortlaut-Abweichung im help_text!) | VERWIRREND — der help_text selbst merkt an [?], das ist kein Laien-Problem, aber ein Qualitätsproblem |
| QB3.1.1 | „HKP-RL Ziffer 6-31d, 1 Absaugen, 2 Beatmungsgerät … 27 Wundversorgung akut …" | **HKP**, **HKP-RL**, **Absaugen**, **Beatmungsgerät**, **Trachealkanüle**, **ZVK** | KOMPLETTER FACH-BLOCK — Robert hat keine Chance. Der help_text ist eine Aufzählung von 31 medizinischen Maßnahmen ohne jede Erklärung |
| QB3.2.x | „Außerklinische Intensivpflege (AKI, § 37c SGB V)", „Weaningpotenzial", „NIV-Umstellung", „Dekanülierung" | **AKI**, **Weaning**, **NIV**, **Dekanülierung** | KOMPLETT UNVERSTÄNDLICH — hochspezialisierte Intensivpflege-Terminologie |
| QB3.3.x | „Psychiatrische häusliche Krankenpflege (pHKP, HKP-RL Ziffer 27a)" | **pHKP**, **psychoedukative Maßnahmen**, **Dysphagiemanagement** | UNVERSTÄNDLICH |
| QB5.1.2 | „Expertenstandards, Leitlinien und vergleichbare Grundlagen genutzt?" | **Expertenstandards DNQP** (aus help_text) | TEILWEISE — Robert weiß ungefähr was Leitlinien sind, aber DNQP ist unbekannt |
| QB5.2.2 | „KRINKO-Empfehlungen (RKI)?" | **KRINKO**, **RKI** | TEILWEISE — RKI kennt jeder seit Corona, aber KRINKO nicht |
| QB5.3.1 | „§ 113 SGB XI; Rahmenempfehlungen § 132a Abs. 1 / § 132l Abs. 1 SGB V (bei AKI/pHKP)" | Gesetzesparagraphen | UNVERSTÄNDLICH im Detail, auch wenn Robert Gesetzestexte kennt |

**Gesamtbefund:** Von 84 Items sind ca. **25–30 Items** (30–35%) für einen Nicht-Pflegefachmann ohne Hilfe inhaltlich nicht korrekt beantwortbar. Das liegt primär an QB2 (med. Fachbegriffe in help_text), QB3 (HKP/AKI/pHKP ist 100% Fachgebiet) und Teilen von QB5.

### Hilft der help_text?

**Nein — er macht es für Laien oft schlimmer.**

Der help_text ist für **Prüfer** (MDiK-Prüfer) geschrieben, nicht für Dienstinhaber. Er enthält:
- Die ABCD-Schwellenwerte (C/D-Trigger) — nützlich für Fachkräfte, für Robert bedeutungslos
- Querverweise auf Paragraphen und Richtlinien, die er nicht kennt
- Medizinische Abkürzungen (PEG, s.c., i.v., ZVK, NIV) ohne Erklärung
- Interne Anmerkungen mit [?] (z. B. QB2.6.2, QB2.9.5, QB2.10.4, QB5.1.4) — das sind offene Redaktionsfragen, die ein echter Nutzer sieht

**Kein Glossar** vorhanden. Kein Link auf externe Erklärungen. Keine „Laien-Zusammenfassung" pro Aspekt.

### Bewertungsschema ABCD

Robert versteht nicht intuitiv, was A/B/C/D bedeutet. Die Skala wird nirgendwo im Tool erklärt. Er wählt B als „mittel" ohne zu wissen, dass A = beste Bewertung und D = gravierendes Defizit ist. Ein kurzer Hinweis wie *„A = alles erfüllt, D = kritisches Defizit"* fehlt.

---

## Dokumente (Laien-Verständlichkeit)

### Generierte Dokumente (3 Stück)

**Hygieneplan** (doc_57, 3 Seiten, 29 KB):
- Titel: `[ENTWURF] Hygieneplan` — das `[ENTWURF]`-Label ist gut, Robert weiß, dass er noch anpassen muss
- Was soll er damit tun? Die API liefert keinen Nutzungshinweis. Kein Begleittext à la „Dieses Dokument zeigen Sie dem MDK-Prüfer bei der Hygiene-Begehung"
- Technisch erfolgreich generiert, korrekte PDF-Struktur

**Aufnahme- und Stammdatenbogen** (doc_58, 4 Seiten, 34 KB):
- Für Robert das verständlichste Dokument — er weiß, wozu ein Aufnahmebogen dient
- Keine Ausfüllanleitung enthalten

**QM-Handbuch** (doc_59, 4 Seiten, 32 KB):
- Robert weiß, was ein QM-Handbuch ist (BWL-Hintergrund)
- HYBRID-Klassifikation (Template + KI) — er weiss nicht, welche Teile KI-generiert sind und welche er inhaltlich prüfen muss
- Das `extra_fields`-Feld `leitung_name` wurde per API befüllt — im UI sollte das intuitiver sein

### Template-Liste (30+ Templates)

Die Liste enthält viele für Laien unverständliche Dokumentnamen:
- `fem_dokumentation` — Robert weiß nicht, was FEM ist (= freiheitsentziehende Maßnahmen)
- `aki_aufnahmedokumentation`, `aki_risikoplan`, `phkp_aufnahmedokumentation` — hochspezialisiert, für einen Standard-Pflegedienst ohne AKI/pHKP irreführend, warum diese Felder überhaupt erscheinen
- `leitlinien_checkliste_hkp` — „HKP" unbekannt
- `cirs_meldebogen` — „CIRS" unbekannt (Critical Incident Reporting System)

**Positiv:** Beschreibungen der Templates sind verständlicher als die Frageformulierungen im Readiness-Check. Z. B. „Blanko-Hygieneplan nach § 36 IfSG mit Händehygiene, PSA und Verantwortlichkeiten" — das versteht auch ein Laie einigermaßen.

**Fehlend:** Kein Hinweis, welche Dokumente für Pruefteil 1a **verpflichtend** sind vs. optional. Robert würde alle 30 generieren, weil er nicht weiß, was der Prüfer erwartet.

---

## Mappe & PDF-Qualität

**Mappe.pdf:** 109 KB, 13 Seiten — technisch einwandfrei. Die Mappe bündelt die generierten Dokumente korrekt.

**Report.pdf** (Readiness-Report): 11,7 KB, 6 Seiten — technisch korrekt.

**Laien-Verständlichkeit der Ergebnisdarstellung:**
- Die Ampel-Logik (grün/gelb/rot) ist intuitiv — das versteht Robert sofort
- Overall-Score 1.0 / Ampel „gelb" — das ist seltsam: maximaler Score, aber nur gelb? Die Diskrepanz zwischen Score und Ampelfarbe verwirrt. Gelb sollte nicht bei Score=1.0 auftreten (oder es muss besser erklärt werden, dass der Score die Selbstauskunft, die Ampel aber die Vollständigkeit/Strukturreife bewertet)
- QB4: Score=None, Ampel=n/a — das ist korrekt (Freitext-QB), aber für Robert ohne Erklärung rätselhaft
- **Keine Handlungsempfehlung** im Report: Was soll Robert jetzt konkret tun? „3 kritische Lücken in QB2 — generieren Sie diese Dokumente zuerst" fehlt

**Mappe-Download-Endpunkt:** POST /api/documents/mappe.pdf — das `POST` für einen Download ist unkonventionell und würde im Frontend hoffentlich hinter einem Button versteckt.

---

## Zufriedenheit & Zahlungsbereitschaft

### Positives

1. **Onboarding ist schnell** — 30 Sekunden bis zur ersten Frage
2. **Ampellogik ist intuitiv** — Robert sieht sofort: grün = gut, rot = Problem
3. **Dokumenten-Generator ist das Killer-Feature** — Robert generiert Hygieneplan, Aufnahmebogen und QM-Handbuch in 2 Minuten. Das hätte seine PDL Stunden gekostet. Hier sieht er sofort den Wert.
4. **Mappe-Download** funktioniert reibungslos

### Frustrationen

1. **QB3 (HKP/AKI/pHKP)** ist für einen Standard-Pflegedienst ohne Intensivpflege eine Blackbox. Robert würde 19 Items entweder überspringen oder zufällig beantworten. Hier braucht er zwingend die PDL.
2. **Keine Kontextualisierung** für Quereinsteiger: Kein „Warum ist das wichtig?", kein „Was prüft der MDK hier konkret?", kein Glossar.
3. **help_text ist Prüfer-Sprache**, nicht Dienst-Sprache
4. **Unklar, welche Dokumente verpflichtend** sind — kein geführter Workflow
5. **Score/Ampel-Diskrepanz** bei Score=1.0 und Ampel=gelb ohne Erklärung
6. **[?]-Anmerkungen im help_text** sichtbar für Nutzer — das sind offene Redaktionsfragen, die ins Backend gehören, nicht in die Nutzeroberfläche

### Zahlungsbereitschaft

Robert würde **nicht allein** 80 €/Monat zahlen können. Sein mentales Modell: „Ich brauche die PDL für ~30% der Fragen." Das macht die Selbstnutzung fragwürdig.

**Bedingung für Zahlungsbereitschaft:** Wenn das Tool eine **„Laien-Modus"-Schicht** hätte (Glossar, Erklärvideos, vereinfachte Formulierungen für die häufigsten QB2/QB3-Begriffe) und einen geführten Workflow mit der Frage „Hat Ihr Dienst Patienten mit Beatmung/AKI?" (→ dann QB3.2 ausblenden), würde er 60–80 € als akzeptabel empfinden.

---

## Top-3-Wünsche

1. **Integriertes Glossar** für alle Fachbegriffe: Dekubitus, Expertenstandard, HKP, AKI, pHKP, CIRS, FEM, KRINKO, Kontinenzprofil, PESR-Schema usw. — erreichbar per Klick/Hover direkt in den Frageformulierungen. Ohne das ist QPR für Quereinsteiger nur mit Pflegefachkraft an der Seite bedienbar.

2. **Eingangs-Filter / Dienst-Profil**: „Bietet Ihr Dienst Intensivpflege (AKI) an? Psychiatrische häusliche Krankenpflege (pHKP)?" — wer beide verneint, sieht QB3.2 und QB3.3 gar nicht erst. Das reduziert die Komplexität für Standard-Dienste um ~15 Items und eliminiert den größten Fachsprache-Block.

3. **Priorisierte Dokumenten-Checkliste** statt flacher Template-Liste: „Für Ihren Pruefteil 1a sind folgende 8 Dokumente Pflicht — hier erzeugen Sie sie in der richtigen Reihenfolge." Aktuell sieht Robert eine unpriorisierte Liste von 30 Templates ohne Pflicht/Optional-Unterscheidung.

---

## Gesamturteil: 2,5 / 5

**Positiv:** Onboarding funktioniert, Ampel-Logik intuitiv, Dokumenten-Generator liefert sofort nutzbaren Mehrwert.  
**Negativ:** 30–35% der Readiness-Fragen sind für einen BWL-Quereinsteiger ohne Pflegewissen inhaltlich nicht beantwortbar; help_text ist in Prüfer-Sprache, nicht Dienst-Sprache; kein Glossar; keine Pflicht/Optional-Unterscheidung bei Dokumenten.  
**Fazit:** Als Alleinnutzer-Tool für Quereinsteiger noch nicht marktreif — ein kaufmännischer Inhaber ohne Pflegefachkraft würde die Software nach 20 Minuten frustriert weglegen. Mit einem Glossar und einem Eingangsfilter für den Dienst-Typ könnte QPR auch diese Zielgruppe erschließen.
