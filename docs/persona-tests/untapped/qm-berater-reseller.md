# Segment: Externe QM-Berater / Interim-QMB (Reseller-Kanal)

> Steckbrief eines noch nicht bedachten Zielsegments für QPR-2026. Fokus: Berater,
> die viele ambulante Pflege-/Betreuungsdienste gleichzeitig prüfungsfit machen
> ("Multi-Mandanten-Kanal"). Recherchiert mit WebSearch am 2026-05-24.
> Annahmen sind als **[ANNAHME]** gekennzeichnet, Fakten mit Quelle.

## Beschreibung & Auslöser

Externe QM-Berater, Pflegeberatungen und Interim-QMB sind selbstständige Dienstleister
(Einzelpersonen oder kleine Beratungsbüros), die ambulante Pflege-/Betreuungsdienste beim
Qualitätsmanagement unterstützen — oft als **externer QM-Beauftragter auf Zeit** oder als
projektbezogener Prüfungs-Coach. Sie übernehmen typischerweise interne Audits, decken
Verbesserungspotenziale auf, pflegen QM-Handbücher/Verfahrensanweisungen und bereiten
Dienste auf die MD-Prüfung vor. Der Einsatz externer QMB in KMU ist im deutschsprachigen
Raum **etablierte Praxis** (Quelle: fmea-kontor.de, qas-company.com).

**Auslöser jetzt:** Der Paradigmenwechsel der **neuen QPR ab 1.7.2026** (Ergebnisqualität
statt Dokumentation, neues A/B/C/D-Schema, formal gleichrangiges Fachgespräch — vgl.
`docs/qpr-fachgrundlagen.md`) verunsichert die Branche flächendeckend. Genau in solchen
Regulatorik-Umbrüchen steigt die Nachfrage nach externer Beratung sprunghaft, weil
Inhaber:innen kleiner Dienste die Umstellung nicht allein bewältigen wollen/können. Der
Berater wird damit zum **Multiplikator**: Ein einziger Berater bringt eine ganze Klientel
von Diensten gleichzeitig auf den neuen Standard. Dieses Segment tauchte in den Testrunden
bereits implizit auf (Berater-Personas Roth/Sandmann, R10-2/R11-3) — aber nur als
*Einzel-Nutzer*, nie als *Kanal mit Mandanten*.

## Marktgröße/Potenzial DE (Annahmen + Quellen)

**Faktenbasis:**
- Ca. **18.000 ambulante Pflegedienste** (Teil 1a) + ca. **5.000 ambulante Betreuungsdienste**
  (Teil 1b) in DE unterliegen ab 1.7.2026 der neuen QPR (`docs/qpr-fachgrundlagen.md`,
  abgeleitet aus Destatis-Pflegestatistik).
- Externer QMB ist Standardpraxis für KMU; Tagessätze externer QM-Beauftragter liegen lt.
  Marktquellen bei **ca. 750–1.250 €/Tag** (fmea-kontor.de). Pflege-spezifische Anbieter
  (z. B. pflege-besser.de, diepflegedienstberater.de, der-qm-berater.com, beratung-pflege-qualitaet.de)
  bestätigen, dass es einen aktiven, fragmentierten Beratungsmarkt für QM in der ambulanten
  Pflege gibt.

**[ANNAHME] Marktdimensionierung (grobe Schätzung, nicht belegt):**
- Es existiert keine offizielle Zählung der QM-Berater für ambulante Pflege. **[ANNAHME]**
  Bei einem fragmentierten Markt aus Einzelberatern + kleinen Büros erscheinen **grob
  500–1.500 aktive QM-Berater/Pflegeberatungen** in DE plausibel, die regelmäßig ambulante
  Dienste betreuen (Größenordnung, nicht Punktwert).
- **[ANNAHME]** Ein typischer Berater betreut **5–25 Dienste** parallel (laufend oder
  projektweise). Das macht den Kanal hebelstark: 100 aktivierte Berater × Ø 10 Mandanten =
  **1.000 erreichte Tenants** — ohne dass QPR-2026 jeden Dienst einzeln akquirieren muss.
- **[ANNAHME] Potenzial-Rechnung Reseller-Kanal:** Würden über den Berater-Kanal nur
  3 % der 23.000 Dienste erreicht (≈ 700 Tenants) zu einem (rabattierten) Mengen-Preis von
  ~50 €/Tenant/Monat, entspricht das ~**420 T€ ARR** — zusätzlich zum Direktvertrieb und mit
  deutlich niedrigeren CAC, weil der Berater die Akquise und das Onboarding übernimmt.

**Bewertung:** Der Kanal ist kein Massenmarkt an Beratern, aber jeder Berater ist ein
**Mengen-Hebel** und ein Vertrauensanker bei vielen Diensten gleichzeitig. Der eigentliche
Wert liegt im verstärkten Zugang zu den 23.000 Diensten, nicht in der Zahl der Berater selbst.

## Jobs-to-be-done / Schmerz

1. **"Bring mehrere Mandanten gleichzeitig auf QPR-2026-Stand."** Der Berater will einen
   reproduzierbaren, standardisierten Prüf-Workflow über sein gesamtes Portfolio fahren, statt
   pro Dienst von Null zu beginnen.
2. **"Zeig mir auf einen Blick, welcher Mandant wo steht."** Sammel-Dashboard über alle
   Dienste (Ampel je Dienst, offene Lücken, Fälligkeiten) — sein zentrales Steuerungs-Tool.
3. **"Lass mich schnell zwischen Mandanten wechseln, ohne mich aus-/einzuloggen."** Heute
   müsste er pro Dienst einen separaten Account mit eigener E-Mail führen (verifiziert in
   R10-2 Roth: `/api/me/switch-org` → 404, Workaround = separate E-Mail je Mandant).
4. **"Gib mir abgabefertige Artefakte für den Kunden."** Readiness-Report, Lückenliste/
   Maßnahmenplan und Prüfungsmappe als saubere PDFs, ggf. mit seinem eigenen Logo/Briefkopf.
5. **"Skaliere meine Beratungsleistung."** Der Tagessatz (750–1.250 €) ist seine Kapazitäts-
   grenze; ein Tool, das Routinearbeit (Lückenerkennung, Vorlagenerzeugung) übernimmt, lässt
   ihn mehr Mandanten pro Woche bedienen → direkter Umsatzhebel.

**Schmerz heute:** QPR-2026 ist **Single-Org pro Login**. Ein Berater mit 10 Mandanten
braucht 10 Logins, hat keinen Gesamtüberblick, kein Mandanten-übergreifendes Reporting und
keinen kontrollierten Wechsel. Das Produkt ist für ihn aktuell **nicht effizient bedienbar**.

## Warum QPR-2026 passt

- **Inhaltlich genau sein Werkzeugkasten:** Readiness-Check über die 5 QB (A/B/C/D),
  Lückenliste, priorisierter Maßnahmenplan, Dokumentvorlagen-Generator und prüffertige
  Mappe — exakt die Artefakte, die ein QM-Berater pro Mandant ohnehin produziert.
- **Echte 1a/1b-Trennung + AKI/pHKP-Spezialfälle** sind im Markt einzigartig
  (`00-auswertung.md`) — ein fachliches Differenzierungsmerkmal, das Berater als
  Qualitätssignal gegenüber ihren Kunden nutzen können.
- **Standardisierung = Skalierung:** Der Berater kann seinen Prozess über das Tool
  vereinheitlichen statt Excel-/Word-Wildwuchs je Mandant.
- **Berater-Personas waren in Tests bereits positiv:** Roth/Sandmann fanden den
  Maßnahmenplan und die Lückenliste "berater-tauglich" (R10-2, R11-3) — die Einzelnutzung
  funktioniert, es fehlt nur die Mandanten-Ebene.
- **Timing:** Das 1.7.2026-Fenster erzeugt akuten, zeitlich begrenzten Beratungsbedarf —
  ideal, um Berater jetzt als Kanal zu gewinnen.

## Fehlende Features (v. a. Multi-Mandanten/Partner-Tier) — konkret

**Zentrales fehlendes Feature: Multi-Mandanten-Verwaltung.** Das Produkt ist strukturell
Single-Org. Belegt im Code:
- `apps/backend/app/models/user.py`: `User.org_id` ist ein **harter, nicht-nullbarer FK**
  auf genau eine Organisation (`ondelete="RESTRICT"`), Unique-Constraint `(org_id, email)`.
  Ein User = genau eine Org. Es gibt **keine** Mitgliedschafts-/Zuordnungstabelle für
  "ein Account ↔ viele Orgs".
- `apps/backend/app/models/organization.py`: `subscription_tier`, Stripe-Billing
  (`stripe_customer_id`, `stripe_subscription_id`, `commitment_until`) hängen **pro Org**.
  Kein `parent_org_id`, kein Berater-/Agentur-Konzept.
- Kein Org-Wechsel-Endpoint: `/api/me/switch-org` → 404 (R10-2 Roth verifiziert).
- Cross-Org-Abfragen liefern nur die eigene Org (`?all=true`/`?org_id=N` greifen nicht —
  R7-4-Befund zur Träger-Gruppe; dieselbe strukturelle Lücke gilt für Berater).
- Dies überschneidet sich mit dem offenen P2-Backlog-Befund **"Kein Multi-Standort/Gruppen-
  Tier"** (`_wissensbasis.md`) — Träger und Berater brauchen dieselbe Grundinfrastruktur
  (1 Account → N Tenants), nur mit anderem Beziehungstyp (Eigentümer vs. Dienstleister).

**Konkret zu bauen:**
1. **Berater-Account (Agentur-Entität)** als eigener Account-Typ über den Orgs, mit einer
   N:M-Beziehung Berater ↔ verwaltete Orgs (neue Tabelle, z. B. `advisor_org_membership`
   mit Rolle/Scope). Trennt "betreut" von "besitzt".
2. **Org-Switch** (`/api/me/switch-org` + Cookie/JWT-Scope-Wechsel) plus Mandanten-Auswahl
   im Web-Frontend (Dropdown oben). Same-Session-Wechsel ohne Re-Login.
3. **Sammel-Dashboard** über alle Mandanten: Ampel/Readiness-Score je Dienst, offene Lücken,
   Trial-/Abo-Status, Prüfungs-/Fälligkeitstermine. Read-only Aggregation über `org_id`-Set.
4. **Mandanten anlegen/einladen aus dem Berater-Konto** (Provisionierung neuer Tenants durch
   den Berater, inkl. Onboarding-Daten).
5. **Granulare Berechtigungen/Audit:** Berater-Zugriff muss im append-only Audit-Log
   nachvollziehbar sein (DSGVO/AVV — der Berater ist Auftragsverarbeiter ggü. dem Dienst).
   AVV-Kette Berater ↔ Dienst ↔ QPR-2026 sauber abbilden.
6. **White-Label-Light (optional, Stufe 2):** Berater-Logo/Briefkopf auf Report/Mappe-PDFs.
   Org-Logo-Upload existiert bereits (`organization.logo_data_url`) — als Basis nutzbar.
7. **Maßnahmenplan-PDF-Export** (`/plan.pdf` → heute 404, R10-2/R11-3 "Berater-Blocker"):
   ohne abgebbaren Plan-PDF fehlt dem Berater das wichtigste Kunden-Artefakt. Hohe Wirkung,
   relativ kleiner Aufwand — guter Quick-Win unabhängig vom Tier.
8. **Mandanten-übergreifende Vorlagen-/Stammdaten-Wiederverwendung** **[ANNAHME nice-to-have]**:
   Berater will Bausteine über Mandanten kopieren statt je Dienst neu erfassen.

## Geschäftsmodell/Pricing (Partner-Tier, White-Label, Mengenlizenz)

Heute: flacher Preis **80 € netto/Monat pro Dienst, 24 Monate Laufzeit, keine
Pro-Kopf-Abrechnung** (`apps/marketing/src/pages/preise.astro`). Für einen Berater mit 10
Mandanten wären das 10 × 80 € ohne jeden Vorteil — kein Anreiz, den Kanal zu nutzen.

Vorschläge (alle **[ANNAHME]** zu Höhe/Konditionen):
- **Partner-/Agentur-Tier:** Berater registriert sich einmal als Partner und verwaltet
  beliebig viele Mandanten unter einem Login. Eintritt z. B. ab 3–5 Mandanten.
- **Mengenlizenz / gestaffelter Mandantenpreis:** statt 80 €/Dienst z. B. **45–60 €/Dienst/
  Monat ab X Mandanten**, weiter fallend mit Volumen. Der Berater erhält die Marge als
  Rabatt (er fakturiert seinen Kunden den vollen Wert) **oder** als Wiederverkäufer-Provision.
- **Zwei Bezahl-Modelle zur Wahl:** (a) **Reseller** — Berater zahlt rabattierten Mengenpreis
  an QPR-2026, fakturiert selbst an Mandanten (höhere Marge, mehr Verantwortung); (b)
  **Empfehlung/Affiliate** — Mandant zahlt direkt, Berater erhält Provision (geringeres Risiko,
  schnellerer Start). **[ANNAHME]** Affiliate eignet sich für den schnellen Markteinstieg
  vor 1.7.2026, Reseller-Mengenlizenz für die Skalierung danach.
- **White-Label als Premium-Aufschlag** (eigenes Logo auf PDFs, ggf. eigene Subdomain) —
  eher Stufe 2, nicht launch-kritisch.
- **Flexiblere Laufzeit für Mandanten über Berater:** Die 24-Monate-Bindung passt schlecht
  zu projektbezogener Beratung (Prüfungsvorbereitung ist oft zeitlich begrenzt). **[ANNAHME]**
  Für den Berater-Kanal kürzere/flexiblere Terms erwägen, sonst wird er die Bindung nicht an
  seine Kunden weitergeben wollen.

## Umsetzungsaufwand (S/M/L)

- **Multi-Mandanten-Kern (Account-Typ, N:M-Tabelle, Org-Switch, Sammel-Dashboard, Berechtigungen):
  L.** DB-Migration (neue Tabelle + Auth-/JWT-Scope-Umbau), neue API-Endpoints, neues
  Frontend-Navigationsmodell, Audit-Integration. Greift in Auth + Datenmodell ein.
- **Mengen-/Partner-Pricing + Billing (Stripe-Umbau von per-Org auf Partner-Rechnung):
  M.** Erfordert neues Abo-Objekt auf Partner-Ebene; das heutige Stripe-Modell ist per-Org.
- **White-Label (Logo auf PDFs): S** (Org-Logo-Mechanik existiert), **eigene Subdomain: M.**
- **Maßnahmenplan-PDF (`/plan.pdf`): S–M** — bekannter Befund, eigenständig wertvoll.
- **Quick-Win-Brücke vor dem großen Umbau: S** — FAQ-Eintrag + dokumentierter
  Multi-Account-Workaround (separate E-Mail je Mandant, R10-2), um Berater übergangsweise zu
  bedienen, bis der Partner-Tier steht.

**Gesamteinschätzung: L** — der Kern ist ein strukturelles Feature (1 Account → N Tenants),
das dieselbe Infrastruktur wie der bereits offene Träger-/Gruppen-Befund braucht. Beides
sollte gemeinsam konzipiert werden (gemeinsames "Mehr-Org-Fundament", zwei Beziehungstypen).

## Risiken/Einwände

- **Kannibalisierung des Direktvertriebs:** Rabattierte Mengenlizenz darf den 80 €-Direktpreis
  nicht untergraben. Gegenmaßnahme: Mengenrabatt nur ab klarer Mandantenzahl, Reseller-Preis
  klar vom Direktpreis getrennt.
- **DSGVO/Auftragsverarbeitung:** Berater greift auf personenbezogene/sensible Pflegedaten
  fremder Dienste zu → saubere AVV-Kette und lückenloser Audit-Trail zwingend, sonst
  rechtliches Risiko. Append-only Audit-Log existiert, muss aber Berater-Zugriffe abbilden.
- **Vertriebsabhängigkeit:** Der Kanal verlagert Kundenbeziehung + Akquise auf den Berater —
  bei Berater-Abgang droht Mandantenverlust. Gegenmaßnahme: Vertragsbeziehung möglichst
  direkt zum Dienst (Affiliate-Modell mindert das).
- **Zeitfenster-Risiko:** Die Beratungsnachfrage ist stark an 1.7.2026 gekoppelt — der Kanal
  könnte nach der ersten Prüfwelle abkühlen. Wiederkehrender Wert (jährliche Prüfungen,
  Updates) muss klar kommuniziert werden.
- **Bindungs-Mismatch:** 24-Monate-Laufzeit passt schlecht zu projektbezogener Beratung
  (s. o.) — kann Berater abschrecken.
- **Build-Risiko:** L-Aufwand am Auth-/Datenmodell kurz vor dem Launch-Fenster; Priorisierung
  gegen Quick-Wins (PDF-Export, Workaround-FAQ) nötig. Vor dem Bau Berater-Interviews führen,
  um Bezahlmodell (Reseller vs. Affiliate) und Mandantenzahl-Verteilung zu validieren.

## Quellen (URLs)

- AOK Gesundheitspartner — Neue QPR-Richtlinien ab Juli 2026: https://www.aok.de/gp/news-pflege/newsdetail/neue-qualitaetspruefungs-richtlinien-fuer-ambulante-pflegedienste-ab-juli-2026
- Medizinischer Dienst Bund — Qualitätsprüfungen ambulante Pflege: https://md-bund.de/themen/pflegequalitaet/qualitaetspruefungen-ambulante-pflege.html
- FMEA Kontor — Externer QMB / Interim-QM, Tagessätze 750–1.250 €: https://www.fmea-kontor.de/news/artikel/qmb-consulting-qualitaetsmanagement-services-als-externer-qm-beauftragter-auf-zeit-wir-sind-ihr-qualitaetsmanagementbeauftragter-qmb-team-rund-um-iso-normen-standards-qualitaetsmanagement-qualitaetsplanung-qualitaetssicherung.html
- QAS Company — Externer QMB / Interim-Management: https://www.qas-company.com/leistungen/interim-management/externer-qmb
- emeurer.com — Externer vs. interner QM-Beauftragter: https://emeurer.com/externer-interner-qm-beauftragter/
- Pflege-Besser — QM-Beauftragte für Pflegeeinrichtungen (externer Dienstleister): https://pflege-besser.de/leistungen/qm-beauftragte
- Die PflegedienstProfis — Qualitätsmanagement-Beratung: https://www.diepflegedienstberater.de/qualitaetsmanagement/
- Der QM-Berater (Pflege): https://der-qm-berater.com/
- Beratung Pflege Qualität: https://www.beratung-pflege-qualitaet.de/
- orgavision — QM-Software Pflege (Wettbewerbsumfeld): https://www.orgavision.com/blog/brauche-ich-eine-qm-software-in-der-pflege
- PflegePur Navigator — White-Label-Partnermodell (Branchen-Präzedenz): https://pflegepur.com/
- Localmind — Multi-Tenant-/White-Label-Partnermodell (allg. SaaS-Präzedenz): https://www.localmind.ai/partner/
