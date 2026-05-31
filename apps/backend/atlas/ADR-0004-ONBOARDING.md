# ADR 0004 — Onboarding-Modell 2.0: Atlas-getrieben, Drip-Default, ohne Bevormundung

**Status:** Akzeptiert
**Datum:** 2026-05-31
**Entscheider:** Lucas Schmutz (Gründer)
**Kontext:** Nach Mega-Welle 221 Pflichten im Atlas → das alte „Inhaber füllt 200-Felder-Formular aus"-Onboarding skaliert nicht. Konzept-Entscheidung VOR Produkt-Code, damit Schema und Recherche-Asset die richtige Form haben.

## Kontext

Das ursprüngliche QPR-2026-Onboarding war optimiert für ~80 MD-Aspekte mit Formular-Logik. Beim Pivot zum QM-Cockpit mit 221 Pflichten kollabiert das Modell:

- 221 × 30 Sek = 110 Min reines Klicken (Realität: 3-5 h mit Dokumentenbeschaffung)
- Inhaber zahlen um sich *nicht* damit beschäftigen zu müssen — und sitzen vor Formularen
- Wettbewerber (orgavision, MediFox) machen es ähnlich schlecht; das ist Differenzierungs-Chance

Gleichzeitig liefert die Atlas-Struktur mit `geltungsbereich`, `abhaengigkeiten`, `cross_refs`, `pflicht.verantwortlich`, `pflicht.frequenz` das **Maschinenfutter** für smarteres Onboarding.

## Entscheidung

Das neue Onboarding besteht aus **5 ineinandergreifenden Schichten + 3 Hebeln**, mit zwei expliziten Grundprinzipien:

### Grundprinzip 1: Drip ist Default — Override jederzeit möglich
Standard ist ein wöchentlich gestuftes Onboarding (Tier-A → Tier-B → Spezial). ABER:
- **„Alles zeigen"-Toggle** im Settings: Power-User können jederzeit den vollen Pflichten-Backlog sehen.
- **„Express-Modus"** als prominenter Onboarding-Pfad: „Morgen Prüfung? Alles auf einmal." (kein Drip, KI-Coach priorisiert) — ohne Zusatz-Klicks erreichbar.
- **Pro-Pflicht-Pin** „immer zeigen" — User kann jede Pflicht aus dem Drip in die Top-Sicht ziehen.

### Grundprinzip 2: Inferenz ist Empfehlung, nie Entscheidung
- Auto-Status der Inferenz-Engine ist immer **erkennbar als Vorschlag** markiert („Wir vermuten, dass das für Sie irrelevant ist — stimmt das?").
- User kann jeden Auto-Status **überschreiben** ohne Begründung — auch ein nicht-erforderlich → erforderlich.
- Keine harten Gates: keine Pflicht ist „gesperrt" für den User. Volle Sichtbarkeit + voller Zugriff.

### Schicht 1 — Profil-First
30 Stammdaten-Fragen am Onboarding-Start (10-15 Min). Felder leiten sich aus den `geltungsbereich`-Filtern + operativen Dimensionen ab:

| Block | Felder |
|---|---|
| Org-Basis | Rechtsform, Beschäftigten-Bin, Patienten-Bin, Bundesland(e), Standorte-Anzahl |
| Leistungs-Mix | SGB-XI / SGB-V häusliche Krankenpflege / VP / KZP / Tagespflege / SAPV / AKI / Pflege-WG §38a |
| Betrieblich | Pflegesoftware (Name, Cloud-vs-On-Premise), BtM-Behandlung, Medizinprodukte-Eigenbestand, Dienst-Kfz, Ausbildung, Auslandskräfte |
| Bestehende Rollen | PDL / QMB / DSB / Hygiene / Sicherheitsbeauftragte / Brandschutzhelfer (Anzahl) — Name+Mail für Delegation |

### Schicht 2 — Inferenz-Engine (stille Auto-Status)
Pro Pflicht im Atlas ein neuer `inferenz`-Block mit Wenn-Dann-Regeln. Engine schreibt automatische `status_vorschlag` (nicht harter Status) basierend auf Profil-Match.

Beispiel:
```yaml
inferenz:
  - wenn:
      groesse.min_beschaeftigte: 21
    dann:
      status_vorschlag: erforderlich
      begruendung: 'Ab 21 Beschäftigten greift DGUV V1 §20 Sicherheitsbeauftragten-Pflicht'
  - wenn:
      groesse.max_beschaeftigte: 20
    dann:
      status_vorschlag: nicht-erforderlich
      begruendung: 'Pflicht greift erst ab 21 Beschäftigten — bei Wachstum nochmal prüfen'
```

Schema-Erweiterung in `pflichten/_schema.json` v0.2.0 — siehe Folge-Commit.

### Schicht 3 — Dokumenten-First-Import
User lädt zum Start seine bestehende QM-Mappe (ZIP/Word/PDF). KI parst und matched auf Atlas-Pflichten via `pflicht.nachweis.typ`-Feld + Volltext-Heuristik.

Output an User:
- „Wir haben Ihren `Hygieneplan_2024_v3.pdf` als `ifsg-hygieneplan-§36` erkannt — Status: *vorhanden, ggf. veraltet*. Update auf 2026?"
- „Ihr `Gefährdungsbeurteilung_Bewohner.docx` deckt §5 ArbSchG ab — bitte psychische-Belastungs-Sektion prüfen."

Effekt: Bestandskunden starten nicht bei 0%, sondern 40-60% Pre-Filled.

### Schicht 4 — Conversational Q&A für Lücken
Was nach Profil + Inferenz + Doku-Import unklar bleibt: KI-Dialog (Anthropic-Tool-Use mit Atlas als Function-Definition) führt durch unklare Pflichten.

Pattern:
- KI: erklärt Pflicht in Klartext
- User: antwortet frei (kein Dropdown)
- KI: leitet daraus Status + Folgemaßnahmen ab (z.B. „Dann schicke ich Stefan einen Mail-Link zum Self-Service-Upload des Brandschutzhelfer-Zertifikats")

### Schicht 5 — Tier-basiertes Drip-UI
Default-Sicht: gestuft ausgespielt.
- Tag 1: 30 Tier-A
- Woche 2: 10 Tier-B
- Monat 1+: Tier-C/Spezialfälle nach Profil

Mit obligatorischem „Alles zeigen"-Toggle (Grundprinzip 1).

### Hebel A — Branchen-Benchmark
„72% Compliance — Median Ihrer Größe in NRW: 51% — Sie sind besser als 78% vergleichbarer Dienste." Sozialer Hebel + Imposter-Syndrom-Heilmittel.

### Hebel B — Mitarbeiter-Delegation
Pflichten an Mitarbeiter delegierbar (Mail mit Self-Service-Upload). Verteilt Onboarding-Last vom Inhaber weg.

### Hebel C — Adaptive Tiefe
Pro Pflicht zwei Modi: **Quick** (5 Sek, akzeptiert Auto-Status) und **Detail** (10 Min, Schritt-für-Schritt mit Vorlagen). User entscheidet pro Pflicht — keine Einheits-Sauce.

## Implementierungs-Reihenfolge

| Phase | Inhalt | Aufwand | Dependency |
|---|---|---|---|
| N0 | Schema-Erweiterung `_schema.json` v0.2.0 um `inferenz`-Block | 0.5 d | — |
| N0.5 | Inferenz-Regeln für 30 Tier-A-Pflichten generieren (Workflow) | 1 d | N0 |
| N1 | Atlas-Filter-Engine (Code) | 1-2 W | N0 |
| N2 | Inferenz-Engine — wendet Regeln auf Profil an | 2-3 W parallel zur Atlas-Review | N0.5 |
| N3 | Conversational-UI-MVP (Anthropic-Tool-Use mit Atlas) | 3-4 W | N1, N2 |
| N4 | Dokument-Import + KI-Klassifikation | 2-3 W | N1 |
| N5 | Tier-basiertes Drip-UI + „Alles zeigen"-Toggle + Express-Modus | 1-2 W | N1 |

Realistisch Q3-Q4 2026 launch-fertig.

## Konsequenzen

### Positiv
- Onboarding-Zeit von 4 h (200 Felder) auf ~30 Min (30 Profil-Fragen + KI-Klärung der Lücken) reduziert
- Bestandskunden via Doku-Import sofort bei 40-60% Pre-Filled
- Differenziert klar gegen Wettbewerb (orgavision/MediFox bauen reine Formulare)
- „Niemand bevormundet" durch Override-Mechanismen → vermeidet die Konsumenten-Frustrations-Falle anderer SaaS-Tools

### Negativ
- Höherer Initial-Coding-Aufwand (KI-Dialog, Doku-Parser, Inferenz-Engine) gegenüber Formular-Onboarding
- Inferenz-Regeln pro Pflicht müssen gepflegt werden — Atlas-Wartungsaufwand steigt
- KI-Dialog hat Halluzinations-Risiko bei Rechtsfragen → eng an Atlas binden, klare „Aus Quelle XY"-Markierungen

### Risiken
- Wenn Doku-Parsing schlecht klassifiziert → User fühlt sich falsch verstanden → vertrauensschädigend. Mitigation: alle Auto-Klassifikationen als „Wir vermuten" markieren, einfacher Bestätigungs-Klick.
- Inferenz-Regeln können bei Stammdaten-Lücken falsch greifen. Mitigation: Status `unklar` als Default wenn Profil unvollständig.

## Folge-ADRs

- ADR 0005 — Express-Modus „Morgen-Prüfung": konkrete UX-Spezifikation
- ADR 0006 — KI-Dialog-Halluzinations-Schutz für Onboarding-Conversation

## Referenzen

- ADR 0001 — Pivot zum QM-Cockpit
- ADR 0002 — Top-30-Priorisierung (Drip-Reihenfolge)
- ADR 0003 — Schema-Erweiterung Kategorien
- `prompts/qm-research-agent.md` — Vorbild für Atlas-getriebenes KI-Prompting
