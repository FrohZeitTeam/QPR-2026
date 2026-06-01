# ADR 0006 — Atlas-Template-File-Infrastructure

Status: accepted (2026-06-01)
Kontext: Atlas-Pflichten brauchen begleitende Vorlagen (Aushaenge, Hygienepläne,
Assessment-Formulare). Diese sind kein YAML-Inhalt, sondern HTML/DOCX/PDF, und
sollen kontinuierlich erweiterbar sein — ohne Backend-Deploy.

## Entscheidung

1. Templates liegen als Files im Atlas-Snapshot unter
   `apps/backend/atlas/templates/{pflicht_id}/{kind}.{ext}`.
2. Pro Pflicht-Verzeichnis eine `_meta.yaml` mit `titel`, `kind`, `format`,
   `variablen`, `last_review`, `quelle`.
3. Beim Boot scannt `app/atlas/loader.py::_load_templates_index` das
   Verzeichnis und baut `AtlasRepository.templates_by_pflicht_id`.
4. API:
   - `GET /api/cockpit/atlas/pflicht/{id}` liefert die zusaetzliche
     `templates`-Liste (`kind`, `format`, `titel`, `download_url`,
     `last_review`).
   - `GET /api/cockpit/atlas/template/{pflicht_id}/{kind}` streamt die
     Datei, Auth-Gate Inhaber/QMB.
5. Ein generischer Default-Stub liegt unter `_default/stub.html` und steht
   der UI als Fallback zur Verfuegung (`AtlasRepository.default_template`).
6. Erlaubte `kind`s: `aushang`, `sop`, `nachweis`, `formular`, `konzept`,
   `infoblatt`, `stub`. Erlaubte Formate: `html` (primaer, WeasyPrint), `pdf`,
   `docx`.

## Warum so

- **Kein DB-Schema.** Templates aendern sich oft (jaehrliches Review). Files +
  Git-Diff sind die ehrlichere Versionierungs-Wahrheit.
- **Erweiterbar ohne Deploy.** `sync_atlas.sh` zieht neue Templates aus
  `qm-research/templates/`; ein Container-Restart genuegt.
- **Tolerant.** Pflichten ohne Vorlage liefern leere Liste — kein 404, weil
  das nur Tenant-Leak waere. UI rendert "Vorlagen werden gepflegt …" und
  kann via `default_template` den Stub anbieten.

## Risiken / Followups

- `format=html` ist primaer — WeasyPrint-Rendering passiert im Generator
  (Pfad zum Generator separat, ausserhalb dieser ADR).
- Authoritative Quelle ist langfristig `qm-research/templates/`. Bis dahin
  laeuft `rsync` ohne `--delete`, damit lokale Beispiele nicht ueberschrieben
  werden.
- Variablen-Schema (`variablen`-Liste in `_meta.yaml`) ist heute nur
  Dokumentation; spaeter Hook fuer Generator-Schema-Validierung.
