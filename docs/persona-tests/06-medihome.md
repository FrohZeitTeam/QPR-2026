# Persona-Test 06 — Dr. Christine Bähr / MediHome Gruppe

**Testdatum:** 2026-05-24  
**Persona:** Dr. Christine Bähr, 52, Geschäftsführerin MediHome Gruppe (Teil 1a, 3 Standorte, ~120 MA)  
**Test-Account:** p06.medihome@qpr-test.de  
**Org-ID:** 25 (MediHome Gruppe)  
**Assessment-Token:** 6e3fe033dc3c40c58d8906c109ee1a40  
**Plattform:** https://qpr.froehlichdienste.de  

---

## Persona & Problem

Dr. Christine Bähr führt die MediHome Gruppe als Unternehmerin, nicht als Pflegedienstleiterin — sie denkt in Kennzahlen, Skalierung und ROI. Ihre drei ambulanten Standorte (zusammen ca. 120 Mitarbeitende) stehen alle vor der gleichen QPR-Prüfung am 1.7.2026. Ihr zentrales Problem ist Dreifach-Aufwand: Jeder Standort muss dieselben Konzepte, Checklisten und Dokumente eigenständig erarbeiten, obwohl Leitbild, Prozesse und QM-Rahmen gruppeneinheitlich sind. Hinzu kommt fehlende Übersicht: Als GF braucht sie Reporting über alle Standorte, um zu sehen, wo Handlungsbedarf ist — ohne in drei separate Tools zu wechseln.

Konkrete Erwartung an QPR-2026: Entweder **Gruppen-Tier** mit gemeinsamer Konzeptbibliothek und Standort-Übersicht, oder zumindest ein Tool, das so effizient ist, dass sich der 80€-Preis pro Standort nicht verdreifacht anfühlt.

---

## Onboarding

**HTTP-Status:** 200 — Account erstellt in unter 2 Sekunden.

```
org_id: 25, user_id: 26, role: "inhaber"
trial_ends_at: 2026-06-07 (13 Tage verbleibend)
tier: "trial" / tier_label: "Trial"
```

**Positiv:** Der Onboarding-Call ist minimal und sofort produktiv — kein E-Mail-Bestätigungs-Gate, kein Wizard, kein Pflichtfeld-Overload. Als GF schätze ich das.

**Negativ/Bedenken:**
- Es gibt exakt **einen** Account, eine Org, eine Rolle (`inhaber`). Kein Standort-Konzept, keine Struktur für eine Gruppe.
- Kein Feld für „Träger" oder „Muttergesellschaft" im Onboarding-Flow (obwohl das Org-Objekt ein `traeger_name`-Feld hat — aber es wird im Onboarding nicht abgefragt).
- Der Name „MediHome Gruppe" ist nur ein Freitextfeld — das System versteht nicht, dass das eine Gruppe mit Untereinheiten ist.

**Bewertung Onboarding (GF-Perspektive):** 3/5 — schnell und technisch solide, aber keine Gruppen-Intelligenz.

---

## Readiness-Check

**Katalog:** Version 2026.2, gültig ab 1.7.2026. 21 Prüfaspekte, **84 Items** über 5 QB.

```
QB1:  3 Aspekte, 12 Items  (ABCD)
QB2: 10 Aspekte, 37 Items  (ABCD)
QB3:  3 Aspekte, 15 Items  (ABCD/binaer)
QB4:  2 Aspekte,  5 Items  (binaer)
QB5:  3 Aspekte, 15 Items  (binaer/freitext)
```

**Durchführung:** 84 Antworten in ca. 70 Sekunden API-seitig verarbeitet. Kein 429-Fehler aufgetreten.

**Ergebnisverteilung (realistisches Szenario):**
- A: 30 | B: 22 | C: 8 | D: 3 | ja: 11 | nein: 4 | erfuellt: 4 | entfaellt: 2

**Gaps-Analyse — 15 identifizierte Lücken:**

| QB | Anzahl | Schwerwiegend (D) |
|----|--------|-------------------|
| QB1 | 1 | 0 |
| QB2 | 8 | 2 (QB2.5.3 Hautzustand, QB2.8.3 Beschäftigung/Soziales) |
| QB3 | 2 | 1 (QB3.3.5 Anleitung Angehörige) |
| QB5 | 4 | 0 (alle „nein") |

Kritische QB5-Lücken: Keine systematische Maßnahmenevaluation (QB5.1.3/5.1.4), fehlende Hilfsmittelbereitstellung (QB5.2.3), Dienstplanung nicht am Pflegebedarf ausgerichtet (QB5.3.6).

**Qualitative Bewertung des Readiness-Checks:**

Das Bewertungssystem ist inhaltlich präzise und praxisnah. Die `help_text`- und `evidence_hint`-Felder zu jedem Item geben der PDL echte Orientierung. Die Gaps-Übersicht nach QB gegliedert ist logisch.

**GF-spezifisches Problem:** Es gibt **ein** Assessment pro Org. Ich kann nicht „Assessment für Standort Mitte" vs. „Assessment für Standort Nord" führen. Alle drei Standorte meiner Gruppe haben unterschiedliche Ist-Zustände — ich kann das Tool nur für einen durchspielen, oder für jeden Standort einen separaten Account anlegen (= dreifache Kosten, null Konsolidierung).

---

## Dokumente

**Template-Bibliothek:** 49 Templates insgesamt.

```
Klassifikation: TEMPLATE (44), KI (3), HYBRID (2)
Nach QB: QB5=18, QB3=14, QB1=7, QB2=6, QB4=4
```

**Generierte Dokumente:**

| ID | Template | Typ | Größe | Seiten |
|----|----------|-----|-------|--------|
| 31 | Hautbefund- und Verlaufsbogen | TEMPLATE | 32 KB | 3 |
| 32 | Beratungs- und Hinweisprotokoll (Risiken) | TEMPLATE | 32 KB | 3 |
| 35 | QM-Handbuch (mit Leitungsdaten) | HYBRID | 35 KB | 4 |

Alle drei Dokumente wurden in 1–2 Sekunden generiert und als valide PDF-Dateien zurückgeliefert.

**Inhaltliche Bewertung:**

- Die **Template-Dokumente** sind solide Formulare, prüfungsreif formatiert, QB-codiert. Gut für die PDL vor Ort.
- Das **QM-Handbuch (HYBRID)** nimmt den Leitungsnamen und individuelle Prozessbeschreibungen auf — das ist der interessanteste Ansatz für eine Gruppe. Allerdings: Das Handbuch wird für eine Org generiert. Ich bräuchte drei leicht angepasste Versionen (Standortleiter A, B, C) — das ist manueller Aufwand, kein automatisierter Gruppen-Workflow.
- **KI-Dokumente** (Gewaltschutzkonzept, SOP-Verfahrensanweisung, Risikomanagementkonzept): Diese könnten für eine Gruppe besonders wertvoll sein, da sie sich auf Organisationsbeschreibungen stützen, die überall gleich sind. Leider kein Wiederverwendungs-/Freigabe-Mechanismus sichtbar.

**Was fehlt aus GF-Sicht:**
- Keine „Dokument freigeben als Muster für alle Standorte"-Funktion
- Keine Dokumentenversions-Historie, die ich auf Gruppen-Ebene verfolgen kann
- Alle Dokumente bleiben im `entwurf`-Status — Freigabe-Workflow (released_at) ist vorhanden in der Datenstruktur, aber unklar ob UI-seitig nutzbar

---

## Mappe & PDF-Qualität

**Mappe.pdf:** HTTP 200, **102 KB, 12 Seiten** — liefert auf einen POST-Call eine konsolidierte Dokumentenmappe aller generierten Docs plus Assessment-Kontext.

**Report.pdf:** HTTP 200, **14 KB, 7 Seiten** — Lückenanalyse-Report des Assessments.

**PDF-Qualität (technisch):** Valide PDF 1.4/1.7-Dateien, korrekte Seitenanzahlen, angemessene Dateigrößen für die Dokumentenmenge. Kein Garbage-Output, kein 500er.

**Aus GF-Perspektive zum Mappe-Konzept:**
Die Mappe ist ein solides Ergebnis für einen einzelnen Standort. Für meine Gruppe fehlt eine **„Gruppen-Mappe"** — eine konsolidierte Übersicht, die mir zeigt: Standort A: 3 kritische Gaps, Standort B: 8, Standort C: 1. Stattdessen bekomme ich bei drei separaten Accounts drei separate Mappen, die ich selbst zusammenführen müsste.

Die PDF-Ausgabequalität selbst ist professionell genug für eine Prüfungsvorbereitung. Das ist kein Spielzeug.

---

## Skalierung/Multi-Standort

Das ist der Kernpunkt meiner Bewertung, und hier ist das Urteil eindeutig:

**Das Tool ist ein Single-Org-Tool. Multi-Standort-Unterstützung existiert nicht.**

Konkrete Befunde aus dem API-Test:

1. **Keine Gruppen-/Träger-Ebene:** Das Datenmodell kennt nur `org` — kein Parent-Org, keine Standort-Unterstruktur. Mein Versuch, eine zweite Org für „Standort 2" anzulegen (p06.standort2@qpr-test.de), funktioniert technisch, erstellt aber eine völlig unabhängige Org (org_id: 31) ohne jede Verbindung zu org_id 25.

2. **Keine Rollen-/Rechteverwaltung:** Es gibt nur die Rolle `inhaber`. Kein `leitungskraft`, kein `standortleitung`, kein `readonly`. `/api/org/users` → 404, `/api/org/invite` → 404. Ich kann meinen drei Standortleitungen keinen Zugriff geben, ohne ihnen mein GF-Passwort zu geben.

3. **Kein Cross-Org-Reporting:** Kein `/api/reporting`, kein `/api/overview`, kein Dashboard über mehrere Assessments hinweg.

4. **Kein Konzept-Sharing:** Ein QM-Handbuch, das ich für Standort 1 generiert habe, kann ich nicht als „Muster" für Standort 2 einsetzen — ich muss es dort komplett neu generieren.

5. **Ein Assessment pro Org:** Ich kann kein Assessment pro Standort führen, sondern nur eines pro Org. Für eine Gruppe mit unterschiedlichen Ist-Zuständen ist das fatal.

**Kostenrechnung für die Gruppe:**

| Szenario | Kosten/Monat | Problem |
|----------|-------------|---------|
| 1 Org für alle 3 Standorte | 80€ | Keine Standort-Differenzierung möglich |
| 3 separate Orgs | 3 × 80€ = 240€/Monat | Keine Konsolidierung, kein gemeinsames Reporting |
| Zukünftiger Gruppen-Tier (Wunsch) | 150–180€ | Existiert nicht |

Bei 240€/Monat für 3 komplett voneinander isolierte Instanzen ohne eine einzige Zeile gemeinsamen Workflows — das ist für eine Gruppe **nicht akzeptabel**. Ich zahle dreifach für 0% Skaleneffekt.

---

## Zufriedenheit & Zahlungsbereitschaft

**Als einzelner Standort betrachtet:** Das Tool leistet, was es verspricht — strukturierte Prüfungsvorbereitung, solide Dokumentengenerierung, übersichtliche Gaps-Analyse. Für einen einzelnen Dienst mit 30–50 Mitarbeitenden, der von einer PDL genutzt wird, ist 80€ fair bis günstig.

**Als GF einer 3-Standort-Gruppe:** Das Tool löst mein Problem nicht. Es vervielfacht meine Kosten, ohne Gruppeneffizienz zu liefern.

**Zahlungsbereitschaft Dr. Bähr:**
- Für einen Standort, als PDL-Tool: Ja, 80€/Monat.
- Für die Gruppe ohne Multi-Standort-Feature: Nein. Höchstens 80€ gesamt, für eine Org, die alle drei Standorte grob abbildet — mit dem Nachteil fehlender Differenzierung.
- Für einen echten Gruppen-Tier (3 Standorte, Gruppen-Dashboard, Konzept-Sharing, Rollen): Ja, 150–200€/Monat wären vertretbar.

**Onboarding-Erfahrung:** 4/5 — technisch tadellos, schnell, keine Blocker.  
**Readiness-Tool:** 4/5 — inhaltlich sehr gut, strukturiert, prüfungsrelevant.  
**Dokumentengenerierung:** 4/5 — umfangreiche Bibliothek (49 Templates!), schnelle Ausgabe, solide PDF-Qualität.  
**Multi-Standort/Gruppe:** 0/5 — existiert nicht.  
**Gesamtzufriedenheit als GF einer Gruppe:** 2/5.

---

## Top-3-Wünsche

**1. Gruppen-/Träger-Ebene mit Standort-Sub-Orgs**
Ein Datenmodell `Träger → [Standort 1, Standort 2, Standort 3]` mit je eigenem Assessment, eigenem Dokumentenbestand, aber gemeinsamer Konzeptbibliothek und konsolidiertem Dashboard. Die GF sieht die Übersicht, die PDL vor Ort arbeitet in ihrem Standort-Kontext. Ohne das ist QPR-2026 für Pflegegruppen kein ernstes Angebot.

**2. Rollen-/Teamverwaltung: Inhaber, Standortleitung, Mitarbeiter**
Mindestens drei Rollen: `inhaber` (volle Kontrolle, Billing), `standortleitung` (eigenes Assessment, eigene Docs, kein Zugriff auf andere Standorte), `mitarbeiter` (readonly/Mitarbeit am Assessment). Aktuell ist der `inhaber` ein Monolith — kein sicheres Teilen möglich.

**3. Konzept-/Dokument-Sharing zwischen Standorten**
Die Möglichkeit, ein freigegebenes Dokument (z.B. QM-Handbuch-Rahmen, Gewaltschutzkonzept, Hygieneplan-Basis) als „Gruppen-Standard" zu markieren und in Standort-Assessments zu verknüpfen oder einzulesen — mit Anpassungsmöglichkeit pro Standort. Das würde den Dreifach-Aufwand auf ca. 30% reduzieren.

---

## Gesamturteil

**2,5 / 5 (als Gruppen-GF) — 4 / 5 (für einen Einzelstandort)**

Das Tool ist technisch sauber, inhaltlich fundiert und für einen einzelnen ambulanten Dienst ein echter Mehrwert. Als Unternehmerin mit drei Standorten treffe ich auf ein Single-Tenant-Tool ohne jede Gruppen-Intelligenz: Keine Standortstruktur, keine Rollen, kein Reporting-Aggregat, kein Konzept-Sharing. Drei separate Accounts à 80€ für drei vollständig isolierte Silos sind betriebswirtschaftlich nicht zu rechtfertigen — ich zahle das Dreifache ohne einen einzigen Skalenvorteil. Bevor ein Gruppen-Tier mit Standort-Ebene, konsolidiertem Dashboard und Dokumenten-Sharing verfügbar ist, ist QPR-2026 für Pflegegruppen kein Kaufargument.

---

*Test durchgeführt: 2026-05-24, API-Endpunkt: https://qpr.froehlichdienste.de*  
*84 Items beantwortet, 15 Gaps identifiziert, 4 Dokumente generiert, Mappe + Report-PDF erhalten.*
