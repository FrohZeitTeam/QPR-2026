# ADR 0005 — Atlas-Reifegrad-Workflow

**Status:** akzeptiert
**Datum:** 2026-06-01
**Vorgaenger:** ADR 0001 (Pivot), ADR 0004 (Onboarding-Inferenz)
**Betroffene Module:** `apps/backend/atlas/pflichten/_schema.json`,
`apps/backend/app/atlas/loader.py`, `apps/backend/app/api/cockpit_atlas.py`,
`apps/backend/app/api/cockpit_chat.py`, `apps/backend/app/api/atlas_admin.py`,
`apps/backend/scripts/atlas_reife_set_default.py`,
`apps/backend/scripts/validate_atlas_schema.py`.

## Kontext

Der Compliance-Atlas (Stand 2026-06-01: 221 Pflicht-YAMLs, 14 Aliase)
ist zu 80 % KI-recherchiert. Jede Pflicht traegt zwar eine Quellen-URL und
einen Bearbeiter-Eintrag in `historie`, aber kein einziger Eintrag wurde
bisher juristisch verifiziert. Wenn diese Pflichten ungefiltert im
Live-Cockpit erscheinen, haftet Famora gegenueber Kunden fuer falsche
Rechtsangaben — typischer Fall: KI halluziniert eine Frist oder einen
Bussgeldrahmen, der MD-Pruefer sieht den Eintrag im Cockpit, vertraut
darauf, scheitert in der QPR und macht Schadensersatz geltend.

Gleichzeitig wollen wir den Atlas **kontinuierlich wachsen lassen**: neue
KI-Recherchen sollen sofort in den Pool wandern duerfen, ohne Releases
zu blockieren. Wir brauchen also eine Trennung zwischen
**Forschungs-Atlas** (alles, was R&D bauen kann) und **Produkt-Atlas**
(was Kunden sehen duerfen).

## Entscheidung

Wir fuehren ein verpflichtendes Feld `status.atlas_reife` auf jeder
Pflicht-YAML ein. Erlaubte Werte:

| Wert            | Bedeutung                                                    | Sichtbarkeit                          |
|-----------------|--------------------------------------------------------------|---------------------------------------|
| `entwurf`       | KI-recherchiert, juristisch **UNGEPRUEFT**.                  | Nur Admin/R&D-Endpoints.              |
| `review`        | In juristischer Pruefung. Inhalte koennen noch falsch sein. | Cockpit **mit Disclaimer**.           |
| `freigegeben`   | Juristisch geprueft + freigegeben.                           | Regulaer im Cockpit.                  |

`entwurf` ist der **Default fuer alle neuen Pflichten**. Eine Pflicht wird
von einem Jurist (oder einer dokumentierten Pruefkette) auf `review`
gehoben, sobald die Pruefung angesetzt ist, und auf `freigegeben`, sobald
die Pruefung abgeschlossen ist.

### Live-Filter im Loader

`AtlasRepository.master_pflichten` liefert **standardmaessig** nur
Pflichten mit `atlas_reife in {review, freigegeben}`. Damit ist
sichergestellt, dass alle Live-Endpoints (Cockpit, Cockpit-Chat,
Auto-Pilot, Generator, Score-Berechnung, Mahn-Kalender) automatisch
gefiltert sind — wir muessen den Filter NICHT in jedem Endpoint manuell
anwenden, was unweigerlich zu Vergessen-Lecks fuehrt.

Wer Entwuerfe sehen muss (R&D-Dashboard, Admin-Tabelle, Migrations-
Scripte, Tests), ruft `AtlasRepository.get_all_including_entwurf()`.

### Settings-Override

`settings.atlas_reife_filter` steuert den Repo-Mode:

- `live` (Default): Filter aktiv.
- `all`: Filter aus — **ausschliesslich** fuer Dev/CI/R&D-Sandbox.

Der Mode wird beim Boot von `load_atlas()` aus den Settings gezogen und
auf `repo.reife_filter_mode` gesetzt. Tests koennen `load_atlas(strict=...,
reife_filter_mode='all')` direkt aufrufen.

### Schema-Aenderung

`status.atlas_reife` ist **required** und enum-beschraenkt auf die drei
Werte oben (das vorherige `ueberarbeitung` ist entfallen — fuer Re-Reviews
nutzen wir Status-Downgrade `freigegeben` -> `review`). Defaults werden
nicht von JSON-Schema gesetzt; die Pflicht muss den Wert tragen.

### Migration

`apps/backend/scripts/atlas_reife_set_default.py` setzt `entwurf` auf
jeder YAML ohne Feld. Eine kuratierte Liste von 30 P0-Pflichten (Workshop
Tier-A + Tier-B-Sicherungs-Tracks; Quelle: `scope/workshop-p0-top30.md`)
wird auf `review` gehoben, damit das Live-Cockpit bei Launch nicht leer
ist. Diese 30 sind im Cockpit mit Disclaimer sichtbar bis ein Jurist auf
`freigegeben` setzt.

### CI-Hard-Gate

`validate_atlas_schema.py` zaehlt zusaetzlich die Reife-Verteilung und
gibt sie als Annotation aus. Ein Reife-Wert ausserhalb des Enums fuehrt
zum CI-Fehlschlag (Schema-Verstoss).

### R&D-Dashboard

Neuer Endpoint `GET /api/admin/atlas/reife-stats` (require_admin) liefert
`{"entwurf": N, "review": M, "freigegeben": K, "gesamt": T, "live_sichtbar": M+K}`.
`GET /api/admin/atlas/pflichten` listet alle Master-Pflichten inkl.
Entwuerfen, sortiert nach Reifegrad — Reviewer sehen offene Punkte oben.

## Konsequenzen

**Positiv:**
- Famora kann den Forschungs-Atlas beliebig erweitern, ohne Haftungsrisiko.
- Reviewer haben eine klare Pipeline (entwurf -> review -> freigegeben).
- Cockpit zeigt nur Pflichten an, fuer die wir uns rechtfertigen koennen.

**Negativ:**
- Erstauslieferung des Live-Cockpits ist auf ~30 Pflichten beschraenkt.
  Erwartung: Reviewer-Kapazitaet ist der Engpass, nicht KI-Crawler.
- Inferenz-Engine (N2) operiert nur auf live-gefilterten Pflichten —
  Status-Vorschlaege fuer entwurf-Pflichten erscheinen erst nach Review.
  Korrekt so: wir wollen Kunden keine Status-Vorschlaege auf ungeprueftem
  Material ausliefern.

**Folgemassnahmen:**
- Review-Backlog priorisieren nach Workshop Tier-A (siehe `scope/workshop-p0-top30.md`).
- Disclaimer-Text fuer `review`-Pflichten im Cockpit-UI definieren (Web-Team).
- Audit-Trail fuer Reifegrad-Wechsel (entwurf -> review -> freigegeben)
  ueberlegen — Vorschlag: zusaetzlicher `historie`-Eintrag mit
  `quelle_geaendert=true`, sobald `atlas_reife` veraendert wird.
