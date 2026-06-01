# Atlas-Templates (Issue: Template-Infrastructure)

Pro Pflicht-ID ein Unterordner mit Template-Dateien + `_meta.yaml`.

## Layout

```
templates/
  {pflicht_id}/
    _meta.yaml            # Metadaten (titel, kind, format, variablen, last_review)
    aushang.html          # ein Template pro {kind}
    konzept.html
    formular.docx
    ...
  _default/
    _meta.yaml
    stub.html             # generischer Fallback fuer Pflichten ohne eigene Vorlage
```

## Erlaubte `kind`-Werte

- `aushang` &mdash; Aushaengen am Standort (oft A3)
- `sop` &mdash; Standard Operating Procedure
- `nachweis` &mdash; Nachweis-Dokument (z.B. Schulungsteilnahme)
- `formular` &mdash; auszufuellendes Formular (z.B. Assessment)
- `konzept` &mdash; Konzept-/Plan-Dokument (z.B. Hygieneplan)
- `infoblatt` &mdash; Information fuer Klienten/Angehoerige
- `stub` &mdash; **reserviert** fuer `_default/stub.html`

## Erlaubte `format`-Werte

- `html` &mdash; primaer, mit WeasyPrint zu PDF renderbar
- `pdf` &mdash; vorgerendert
- `docx` &mdash; Word-Vorlage (z.B. fuer Heimaufsicht)

## Erweitern ohne Deploy

Templates werden beim Boot in `app.state.atlas_repo.templates_by_pflicht_id`
eingelesen (siehe `app/atlas/loader.py::load_templates_index`). Neue Templates
landen via `scripts/sync_atlas.sh` aus `qm-research/templates/` &mdash; danach
nur Container-Restart, kein Code-Deploy.
