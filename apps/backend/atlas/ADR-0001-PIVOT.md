# ADR 0001 — MD-QPR 2026 als Marketing-Anker, QM-Cockpit als Produkt-Substanz

**Status:** Akzeptiert
**Datum:** 2026-05-30
**Entscheider:** Lucas Schmutz (Gründer)
**Kontext-Repos:** `qm-research`, QM-Cockpit-Produkt (vormals QPR-2026)

## Kontext

Das ursprüngliche Produkt war als „QPR-2026" positioniert: ein Readiness-Checker für die MD-Qualitätsprüfung ambulanter Pflegedienste, die ab 1.7.2026 nach neuer Richtlinie greift. In Diagnose-Gesprächen mit dem Gründer wurde klar:

- MD-Readiness ist ein scharfes, datierbares **Akquise-Argument** (30-Tage-Countdown wirkt).
- Aber Kunden, die mit dem Produkt arbeiten, **enttäuscht** die Eng-Fokussierung: DGUV-Aushänge, Brandschutz, Datenschutz-Schulungen, Hygieneplan, Erste-Hilfe-Auffrischungen — alles **außerhalb der MD-QPR**, aber Pflicht für jeden Pflegedienst — fehlt.
- Wettbewerb (orgavision, MediFox) deckt das ganze QM-Spektrum ab. Wir wirken im Vergleich „nur" wie ein MD-Tool.
- Existenzieller Kunden-Schmerz: „Ich rede mit einem befreundeten Dienst und höre von Pflichten, von denen ich nichts wusste — und mein QM-Tool hat mir das nicht gesagt."

## Entscheidung

1. **Produktklasse umpositionieren** von „MD-Readiness-Tool" zu „digitales QM-Cockpit für Pflegedienste".
2. **MD-QPR-2026 bleibt prominenter Marketing-Anker** (Landing-Page, 30-Tage-Sprint-Flow, Sales-Story), aber als **Tür**, nicht als Raum.
3. **Domain-Substanz** = Compliance-Atlas dieser Repo (`qm-research`). 70–90 Pflichten quer durch Arbeitsschutz, Hygiene, Datenschutz, Brandschutz, Erste Hilfe, Personalqualifikation, Patientenrechte, Verwaltung, MD-QPR.
4. **MD-QPR-Aspekte werden im Atlas als Pflichten mit `kategorie: md-qpr` modelliert** — kein Sondermodell. Damit ist das einheitliche Datenmodell tragfähig.
5. **Keine Garantien** im Marketing — Positionierung „beste verfügbare Hilfe", nicht „wir haften für Vollständigkeit".

## Konsequenzen

### Positiv
- Wir haben ein klares Differenzierungs-Merkmal gegenüber Tools, die nur MD oder nur generisches QM können.
- Der Marketing-Anker (MD-30-Tage-Sprint) bleibt scharf — Kunde kann konkretes „Ich-muss-jetzt-was-tun" andocken.
- Die Atlas-Struktur ist erweiterbar — neue Gesetze/Pflichten kommen ohne Code-Änderungen ins Produkt.
- Compliance-Imposter-Syndrom des Kunden wird systemisch adressiert (Single-Score „91% von 87 Pflichten erfüllt").

### Negativ
- **Recherche-Aufwand vor Launch** ist substanziell (4–10 Wochen Lucas + ggf. externer QM).
- **Onboarding wird tiefer** — Kunde muss Stammdaten angeben (Rechtsform, Bundesland, Größe, Leistungs-Profil), damit `geltungsbereich`-Matching greift.
- **Preis muss steigen** (Schätzung: 150–250 €/Mt statt 80 €) — andere Käuferklasse.
- Das alte read-only-Vorlagen-Modell wird obsolet — Mappen-Editor + editierbare Vorlagen kommen als ersetzendes Modell, Greenfield ist möglich (kein Bestand).

### Risiken
- **Atlas-Lücken** sind blamabel — wenn wir 80 Pflichten haben und ein Kunde stößt auf die 81. die fehlt, ist das Vertrauensschaden. Gegenmaßnahme: Quartals-Review + ehrlicher Disclaimer „Atlas-Version 2026-Q3 — Stand: ..."
- **Auslegungs-Streit** bei Pflichten mit Spielraum (z. B. „regelmäßige" Schulung). Gegenmaßnahme: konservativ interpretieren, Spielraum im UI als Hinweis sichtbar machen, externe QM-Beratung optional anbieten.

## Verworfene Alternativen

- **„QPR-2026 mit ein paar mehr Features"** — würde den Positionierungs-Gap nicht schließen.
- **„Komplett neues Produkt parallel launchen, QPR-2026 stehenlassen"** — kein Bestand, also kein Grund für Parallelbetrieb. Sauberer Rebuild ist möglich.
- **„Garantie-Versprechen aufsprechen"** — strategisch attraktiv, aber rechtlich/versicherungstechnisch nicht ohne externes Setup machbar; Gründer hat klar Nein gesagt.

## Folge-ADRs (zu schreiben)

- ADR 0002: Schema-Versionierung und Migrationspfad
- ADR 0003: Verhältnis von DGUV-Vorschriften vs. DGUV-Regeln im Pflicht-Modell
- ADR 0004: Behandlung bundesländer-spezifischer Heim-/Pflege-Gesetze

## Referenzen

- Gründer-Briefing 2026-05-30 (Pivot-Bestätigung).
- Eingang Produkt-Diagnose: enttäuschende Anpassbarkeit + Compliance-Lücken + Imposter-Syndrom.
