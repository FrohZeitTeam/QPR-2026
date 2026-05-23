# Sonstige Probleme — Proaktiver UX/QA-Audit

> Erstellt: 2026-05-23  
> Scope: Frontend-Seiten, Komponenten, PDF-Templates, Backend-Services — **ausschließlich neu gefundene Probleme**, die in den QB-Audits (1a-qb1-qb2, 1a-qb3-qb4, 1a-qb5, 1b-komplett) noch nicht abgedeckt sind.  
> Methode: Code-Analyse (read-only), keine Code-Änderungen.

---

## Legende

| Klasse | Bezeichnung |
|--------|-------------|
| 1 | Sackgassen-Fragen (kein Lösungsweg) |
| 2 | Selbstbelastende Antwortoptionen |
| 3 | Falsches/überbreites Mapping |
| 4 | Veraltete/falsche Anzeigen (Tarif, Platzhalter, Fakten) |
| 5 | PDF-Layout |
| 6 | UX-Brüche / tote Buttons / verwirrende Labels |
| 7 | Doppelfragen |

---

## P0 — Kritisch (Rechtliches / Faktenfehler / totes Feature)

| # | Problem | Ort (Datei:Zeile) | Klasse | Schweregrad | Vorgeschlagene Lösung |
|---|---------|-------------------|--------|-------------|----------------------|
| 1 | **Falscher Leistungsgegenstand im AVV-Platzhaltertext**: „Qualitätsprüfungs-Vorbereitung für vollstationäre Pflegeeinrichtungen" — QPR-2026 richtet sich ausschließlich an **ambulante** Pflege- und Betreuungsdienste. Ein Auftragsverarbeitungs-Vertrag, der den Gegenstand falsch benennt, ist DSGVO-rechtlich mangelhaft (Art. 28 DSGVO). | `apps/web/app/(app)/konto/page.tsx:120` | 4 | **P0** | AVV-Platzhalter korrigieren: „… für ambulante Pflege- und Betreuungsdienste" (Pflegebedürftige in der Häuslichkeit). Mittelfristig: echten AVV-Text bereitstellen und Platzhalter ersetzen. |
| 2 | **Glossar-Fehler Prüfteil 1b**: `Pruefteil1b` beschreibt fälschlich „vollstationäre Pflegeeinrichtungen / Pflegeheim" — 1b ist tatsächlich **ambulante Betreuungsdienste** (§ 36 SGB XI, Alltagsbegleitung). Der Tooltip erscheint produktweit an jeder 1b-Topbar-Anzeige. | `apps/web/lib/glossary.ts:17` | 4 | **P0** | Glossartext auf ambulante Betreuungsdienste (§ 36 SGB XI) korrigieren. |
| 3 | **Inkonsistente Trial-Dauer**: `TarifMatrix` zeigt „14 Tage kostenlos testen" (korrekt); `errors.ts` und `generator-labels.ts` sprechen dagegen von „7-Tage-Demo-Zeitraum" im Fehlermeldungstext, der Nutzern bei abgelaufenem Trial erscheint. Widerspruch erzeugt Vertrauensverlust. | `apps/web/lib/errors.ts:10` · `apps/web/lib/generator-labels.ts:54` | 4 | **P0** | Fehlertexte auf „14-Tage-Testphase" vereinheitlichen (oder auf den tatsächlich hinterlegten Wert aus der Org). |
| 4 | **Capability-Gating zeigt veraltete Tier-Namen** (`ab Pro`, `ab Basis`, `ab Integration`): `UpgradeHint` rendert `lockHint(cap)` → „ab Pro" / „ab Integration" im Badge und im mailto-Body. Da es nur EINEN Tarif gibt (Vollzugang 80 €), ist die Multi-Tier-Sprache gegenüber dem Nutzer falsch und verwirrend. Der `capabilities.ts`-Kommentar belegt, dass Basis/Pro/Integration formal noch existieren, aber niemals öffentlich beworben werden. | `apps/web/components/ui/UpgradeHint.tsx:6,68,108` · `apps/web/lib/capabilities.ts:93–103` · `apps/web/components/documents/DocRow.tsx:320,361` · `apps/web/components/documents/GeneratorPanel.tsx:265–269` | 4 | **P0** | `lockHint()` und alle UpgradeHint-Texte auf einfache Aussage umstellen: „Diese Funktion ist im Vollzugang verfügbar." + CTA → mailto. Tier-spezifische Sprache (ab Pro/Basis/Integration) aus der gesamten UI entfernen. |

---

## P1 — Wichtig (Nutzerverwirrendes UX / Produktfehler)

| # | Problem | Ort (Datei:Zeile) | Klasse | Schweregrad | Vorgeschlagene Lösung |
|---|---------|-------------------|--------|-------------|----------------------|
| 5 | **Inkonsistente Produkt-Namensgebung**: Die `BillingSection`-Card heißt „QPR-2026 — **Komplett**"; alle anderen Orte verwenden „**Vollzugang**" (TarifMatrix, Konto-Status-Feld). Zwei verschiedene Bezeichnungen für dasselbe Produkt auf derselben Seite. | `apps/web/components/billing/BillingSection.tsx:90` | 4 | P1 | Auf „QPR-2026 Vollzugang" vereinheitlichen. |
| 6 | **`TierBadge` zeigt veraltete Tier-Labels** in der App-Topbar: Für einen Nutzer mit `tier="pro"` erscheint „Pro" — eine interne Bezeichnung, die dem Kunden nie kommuniziert wurde. Da alle zahlenden Kunden `tier="pro"` erhalten (Vollzugang), sieht jeder Vollzugang-Nutzer das verwirrende Badge „Pro". | `apps/web/components/ui/TierBadge.tsx:22,55` · `apps/web/lib/capabilities.ts:116–121` | 4 | P1 | TierBadge: `tier="pro"` als „Vollzugang" anzeigen; `tier="integration"` als „Vollzugang +" oder ganz ausblenden, bis ein echter Integration-Tarif existiert. |
| 7 | **Konto-Seite „Status"-Feld prüft veraltete Tier-Werte**: `["basis", "pro", "integration"].includes(...)` — Wenn zukünftig nur `tier="vollzugang"` oder ein anderer Wert vergeben wird, zeigt das Feld „Kostenlose Diagnose" obwohl ein aktiver Vollzugang besteht. | `apps/web/app/(app)/konto/page.tsx:1199` | 4 | P1 | Prüflogik auf `isPaid`-Funktion aus `capabilities.ts` umstellen (oder Backend-Flag `subscription_active` auswerten). |
| 8 | **Capability `integration` zeigt `UpgradeHint` mit „ab Integration"-Badge** auf Stammdaten-Import — obwohl der Stammdaten-Import laut Beschreibungstext ausdrücklich eine Zusatzfunktion außerhalb des Standard-Vollzugangs ist. Das Badge und der Upgrade-CTA-Link mailen jedoch mit dem Subject „Upgrade-Anfrage" — als wäre es eine Tarifstufe. Sinnvoll wäre ein einfaches Kontakt-CTA „Zusatzmodul anfragen". | `apps/web/app/(app)/konto/page.tsx:1568–1574` · `apps/web/components/ui/UpgradeHint.tsx:21–25` | 4 | P1 | UpgradeHint-Texte für `cap="integration"` und `cap="multi_site"` auf „Zusatzmodul — Anfrage per E-Mail" umstellen; kein Tier-Badge zeigen. |
| 9 | **Freitext-StatusSelector zeigt nur „entfällt"** — QB4 (1a) und QB2 (1b) sind vom Typ `freitext`, bedeutet: der Nutzer sieht nur einen einzigen Button „entfällt" und ein Notizfeld. Es gibt keine Möglichkeit eine positive Antwort zu geben oder den Status auf „bearbeitet" zu setzen. Das erzeugt eine UX-Sackgasse: der einzige Weg aus dieser Sicht ist „entfällt", was fachlich falsch ist für Aspekte wie QB4.1.1 „Wurden Angehörige in die Pflege einbezogen?". | `apps/web/components/readiness/StatusSelector.tsx:155–169` · `apps/backend/seed/seed_checklists.py:39–40` | 6 | P1 | Freitext-Modus um Button „Bearbeitet / Notiert" (→ Status `erfuellt`) erweitern; Notizfeld bleibt zur Eingabe. Alternativ: Freitext-Felder als reine Textboxen ohne Statuswahl (Status wird automatisch auf `erfuellt` gesetzt, sobald Notiz vorhanden). |
| 10 | **GapList enthält keine `answer_id`** → `GapTemplateActions` generiert Entwürfe ohne Nachweis-Link. Der Disclaimer im Panel sagt dies offen, aber der Nutzer versteht nicht, warum der Entwurf nicht mit dem zugehörigen Prüfpunkt verknüpft ist. Erschwerend: GapTemplateActions filtert Templates nur nach `qb_key`, nicht nach `item_code` — führt zu zu vielen angezeigten Vorlagen (Klasse 3). | `apps/web/components/readiness/GapTemplateActions.tsx:340–353` | 3 & 6 | P1 | (a) Gaps-API um `answer_id` je Lücke erweitern (Backend); (b) GapTemplateActions entsprechend `item_code` filtern lassen; (c) Bis dahin: Disclaimer präziser formulieren. |
| 11 | **Slots ohne Generator-Template haben keinen Lösungsweg** in der SlotCard: „Hygienebegehungs-/Kontrollprotokolle" (qb5.hygiene_begehung), „Schulungsnachweise Gewaltprävention" (qb4.schulung_gewaltpraevention), „Audit-/Qualitätszirkel-Protokolle" (qb5.audit_protokolle), „Personalakten / Qualifikationsnachweise" (qb5.personalakten_quali), „Bestellungsurkunde verantwortliche Leitung" (qb5.bestellung_leitung), „Vertretungsregelung" (qb5.vertretungsregelung), „Aktuelle ärztliche Verordnungen" (qb3.aerztl_verordnungen) haben `generator_template_id=None`. Der SlotCard zeigt nur „Hochladen" — kein Entwurf-Button, keine Orientierung. | `apps/backend/app/services/mappe_slots.py:82,97,103,109,119,121,127` | 1 | P1 | Je Slot ohne Template: (a) kurzen Hinweis-Text ergänzen (was hochzuladen ist); (b) mittelfristig fehlende Templates bauen (lt. Umsetzungsplan: Prio Mittel). Slot `qb3.aerztl_verordnungen` ist systemnah (externe Verordnungen) → Hinweistext reicht. |
| 12 | **Demo-Begriffe inkonsistent**: `TrialBanner` zeigt „Demo-Zugang aktiv" / „Demo abgelaufen"; `TarifMatrix` zeigt „Testphase aktiv"; `GeneratorPanel` zeigt „Demo-Modus"; `dokumente/page.tsx` zeigt „Demo-Modus". Vier verschiedene Bezeichnungen für denselben Zustand. | `apps/web/components/ui/TrialBanner.tsx:53,89` · `apps/web/components/ui/TarifMatrix.tsx:70` · `apps/web/app/(app)/dokumente/page.tsx:225` | 4 | P1 | Einheitlich: „Testphase" (aktiv) / „Testphase abgelaufen" (inaktiv) in allen Komponenten. |
| 13 | **Platzhaltertext in Vereinbarungen ohne Backend-Quelle**: AVV, AGB und Datenschutzerklärung sind hardcoded im Frontend als JavaScript-Strings mit dem Hinweis `[Dieser Text ist ein Platzhalter. Die verbindliche Vereinbarung wird Ihnen vom Support bereitgestellt.]` — aber es gibt keinen erkennbaren Mechanismus, den echten Text einzuspielen. Das Modal zeigt diesen Platzhalter-Text und lässt ihn vom Nutzer akzeptieren — eine DSGVO-rechtlich problematische Situation (Akzeptanz eines nicht-verbindlichen AVV). | `apps/web/app/(app)/konto/page.tsx:116–174` | 4 | P0 → eigentlich DSGVO-Blocker | Backend-Endpoint zur Lieferung des echten Vertragstexts je `doc_type` bauen; oder vorläufig: Akzeptanz-Button sperren bis echte Texte vorliegen. |

---

## P2 — Verbesserungswürdig (UX-Feinschliff / Inkonsistenzen)

| # | Problem | Ort (Datei:Zeile) | Klasse | Schweregrad | Vorgeschlagene Lösung |
|---|---------|-------------------|--------|-------------|----------------------|
| 14 | **`dok-id` string-set doppelt definiert**: In `base.css` setzt `.dok-titel` den CSS-String `string-set: dok-id content()` (Zeile 255) UND `.dok-id` ebenfalls `string-set: dok-id content()` (Zeile 263). Das zweite `dok-id` überschreibt das erste in der @page-Fußzeile — Fußzeile zeigt die Dokument-ID, nicht den Titel. Die Fußzeile soll Titel + ID zeigen, aber der String-Inhalt ist durch den Doubleten überschrieben. | `apps/backend/app/templates/dokumente/base.css:255,263` | 5 | P2 | `.dok-titel` den String-Key `dok-titel` vergeben; @page `@bottom-left` auf `string(dienst-name) " | " string(dok-titel) " | " string(version)` umstellen. |
| 15 | **`ENTWURF`-Wasserzeichen auf freigegebenen Dokumenten** (via `base.css`): Das CSS `body::before { content: "ENTWURF" }` ist immer aktiv — auch für freigegebene Dokumente in der @page-Variante ohne Demo-Wasserzeichen. Freigegeben bedeutet: kein ENTWURF-Stempel erwünscht. | `apps/backend/app/templates/dokumente/base.css:303–319` | 5 | P2 | CSS-Wasserzeichen via Jinja2-Bedingung `{% if doc.status == 'entwurf' %}` steuern; oder `body`-Klasse `is-entwurf` setzen und CSS nur für diese Klasse ausgeben. |
| 16 | **ItemTemplateActions: Hinweis „Zuerst Status setzen"** erscheint nur wenn `answerId === null`, also bei komplett noch unbeantworteten Items. Der Text „Zuerst Status setzen, dann Entwurf erzeugen." ist zu technisch — Nutzer wissen nicht, was „Status setzen" bedeutet. | `apps/web/components/readiness/ItemTemplateActions.tsx:422–428` | 6 | P2 | Text auf „Bitte zuerst eine Antwort auswählen (Ja/Nein/…)." ändern. |
| 17 | **Konto-Tab „Abo & Tarif" enthält sowohl `TarifMatrix` als auch `BillingSection`** — zwei Komponenten, die dasselbe Thema behandeln, aber unterschiedliche Darstellungen und Bezeichnungen verwenden (Vollzugang vs. Komplett, 80 € Nettopreis-Statement in zwei verschiedenen Formulierungen). | `apps/web/app/(app)/konto/page.tsx:1550–1575` | 6 | P2 | Entweder TarifMatrix oder BillingSection als primäre Ansicht verwenden; die andere entfernen oder klar unterordnen. |
| 18 | **`CAPABILITY_TIER`-Mapping verweist auf nicht-aktive Tier-Stufen**: `CAPABILITY_TIER` bildet alle Capabilities auf `free/basis/pro/integration` ab — diese Stufen gibt es für Kunden nicht mehr. Die Tabelle wird von `lockHint()` genutzt und erzeugt im Live-System für jeden Nutzer die falschen Hinweise. | `apps/web/lib/capabilities.ts:93–103` | 4 | P2 | Zusammen mit Fix #4: `lockHint()` so vereinfachen, dass nur „Vollzugang erforderlich" zurückgegeben wird; CAPABILITY_TIER-Tabelle als internen Status beibehalten, aber nicht nach außen kommunizieren. |
| 19 | **`TarifMatrix.isPaid`-Prüfung** checkt `tier === "basis" || tier === "pro" || tier === "integration"` — falls Backend künftig `tier="vollzugang"` sendet, werden Vollzugang-Kunden als Free angezeigt. | `apps/web/components/ui/TarifMatrix.tsx:58` | 4 | P2 | Defensiven Fallback einfügen: `const isPaid = !["free", "trial"].includes(tier)` — alle anderen Tier-Werte als bezahlt behandeln. |
| 20 | **Konto-Seite `laufend/page.tsx`: keine Capability-Gating-Prüfung** — Die Seite „Laufend aktuell halten" ist für alle Nutzer zugreifbar, hat aber Verlinkungen zu Ereignislog und Dokumente, die nur bei `mappe`/`events`-Capability sinnvoll sind. Kein Gate, aber auch kein Hinweis für Free-Nutzer. | `apps/web/app/(app)/laufend/page.tsx:100–114` | 6 | P2 | Links mit kontextuellem Hinweis versehen falls Free-Nutzer; oder Links nur zeigen wenn Capability vorhanden. |
| 21 | **Readiness-Seite: „Neuen Check starten"-Button deaktiviert ohne visuellen Rollover-Hinweis auf Mobile** — Der Disabled-Button erscheint bei `hasInProgress=true` mit `disabled` und einem sehr kleinen erklärenden Text darunter. Auf Mobile ist dieser Text durch Truncation kaum lesbar. | `apps/web/app/(app)/readiness/page.tsx:200–212` | 6 | P2 | Tooltip auf dem disabled Button ergänzen; oder den Hinweistext auf volle Breite stellen (kein `max-w-[220px]`). |
| 22 | **`freitext`-Bewertungstyp: Template-Aktionen für QB4/1a und QB2/1b werden nie angezeigt** — `ItemRow.showTemplateActions` prüft `bewertungstyp !== "freitext"` und unterdrückt Template-Aktionen komplett. QB4.2.3 z.B. (Meldung Gewalt) hätte theoretisch einen `meldeprotokoll_gewalt`-Entwurf verdient. | `apps/web/components/readiness/ItemRow.tsx:143–148` | 1 | P2 | Für `freitext`-Items Template-Aktionen zulassen, falls `suggested_template_keys` oder QB-Mapping eine Vorlage liefert (insb. QB4: Meldeprotokoll, Gewaltschutzkonzept). |
| 23 | **Sidebar-Label „Mitarbeiter"** statt „Mitarbeiter & Qualifikationen" (so lautet der Page-Titel) — inkonsistente Namensgebung zwischen Navigation und Page-Header. | `apps/web/components/AppSidebar.tsx:57` | 6 | P2 | Sidebar-Label auf „Personal & Qualifikationen" oder analog zum Page-Titel anpassen. |
| 24 | **`AssessmentDetail.public_token` vs. `id` in Routing**: `readiness/page.tsx` navigiert zu `/readiness/${assessment.public_token}` (Z.174), aber `readiness/[id]/page.tsx` liest `params.id` und verwendet es als `assessmentRef` direkt für API-Aufrufe (`/api/readiness/assessments/${assessmentRef}`). Wenn der Backend-Endpunkt `id` (integer) statt `public_token` erwartet, führt die Weiterleitung zu einem 422-Fehler. | `apps/web/app/(app)/readiness/page.tsx:174` | 6 | P1 | Konsistenz klären: entweder Backend akzeptiert sowohl id als auch public_token, oder Frontend verwendet immer nur id. Zur Sicherheit im Routing-Code kommentieren. |

---

## Zusammenfassung

| Klasse | Bezeichnung | Anzahl Funde |
|--------|-------------|-------------|
| 1 | Sackgassen (kein Lösungsweg) | 3 (11, 22, 10) |
| 2 | Selbstbelastende Antworten | 0 |
| 3 | Falsches/überbreites Mapping | 2 (10, 22) |
| 4 | Veraltete/falsche Anzeigen | 11 (1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 18, 19) |
| 5 | PDF-Layout | 2 (14, 15) |
| 6 | UX-Brüche / tote Buttons / Labels | 7 (9, 16, 17, 20, 21, 23, 24) |
| 7 | Doppelfragen | 0 |
| **Gesamt** | | **24 Befunde** |

### Top-5 P0 (sofortige Priorität)

1. **#13 — AVV-Akzeptanz mit Platzhaltertext** (DSGVO-Blocker: Nutzer akzeptiert einen nicht-verbindlichen Platzhalter-AVV).
2. **#1 — Falscher Gegenstand im AVV-Text** ("vollstationäre Pflegeeinrichtungen" statt ambulante Dienste — rechtlich fehlerhaft).
3. **#2 — Glossar Prüfteil 1b falsch** (weltweit sichtbar im Tooltip: „Pflegeheim" statt ambulante Betreuungsdienste).
4. **#4 — Capability-Gating zeigt nicht-existente Tarif-Namen** ("ab Pro", "ab Integration" — verwirrt Kunden, die nur einen Tarif kennen).
5. **#3 — Trial-Dauer-Widerspruch** (7 Tage in Fehlermeldungen vs. 14 Tage in TarifMatrix — Vertrauensbruch).
