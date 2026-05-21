# QPR-2026 — Dokumentvorlagen: README

Dieses Verzeichnis enthält die Basis-Vorlage für alle von QPR-2026 generierten
Pflege-QM-Dokumente. Die Vorlage ist für WeasyPrint (HTML→PDF) optimiert und
mit Jinja2 für die Variablen-Einsetzung kompatibel.

---

## Dateien

| Datei | Zweck |
|---|---|
| `basis-dokument.html` | HTML-Mastervorlage mit Beispiel-Org-Daten (Hygieneplan-Demo) |
| `basis-dokument.css` | A4-Print-Stylesheet, QPR-Design-Tokens, ENTWURF-Wasserzeichen |
| `README.md` | Diese Datei |

---

## 1. PDF-Generierung via WeasyPrint

### Installation
```bash
pip install weasyprint
# macOS: ggf. zusätzlich `brew install pango`
```

### Einzelnes Dokument
```bash
weasyprint basis-dokument.html output.pdf
```

### Aus Python heraus
```python
from weasyprint import HTML, CSS

def generate_pdf(html_content: str, output_path: str) -> None:
    HTML(string=html_content).write_pdf(
        output_path,
        stylesheets=[CSS(filename="basis-dokument.css")]
    )
```

---

## 2. Variablen-Ersetzung

### 2.1 Syntax
Alle Variablen folgen dem Schema `{{variablenname}}` — doppelte geschweifte
Klammern, lowercase, Unterstriche statt Leerzeichen.

### 2.2 Einfache String-Ersetzung (ohne Jinja2)
```python
def render_template(template_path: str, variables: dict) -> str:
    with open(template_path, "r", encoding="utf-8") as f:
        content = f.read()
    for key, value in variables.items():
        content = content.replace(f"{{{{{key}}}}}", str(value))
    return content
```

Beispiel-Aufruf:
```python
variables = {
    "dienst_name": "Pflegedienst Muster GmbH",
    "ik_nummer": "987654321",
    "dok_titel": "Hygieneplan",
    "dok_id": "HYG-001",
    "version": "v1.0",
    "erstellt_am": "22.05.2026",
    "erstellt_von": "QPR-2026 KI",
    "leitung": "Anna Beispiel",
    "geltungsbereich": "Gesamter Pflegedienst",
    "mitgeltende_unterlagen": "QMH-001, VA-005",
    # Platzhalter für manuelle Felder leer lassen:
    "geprueft_am": "—",
    "geprueft_von": "—",
    "freigegeben_am": "—",
    "freigegeben_von": "—",
    "gueltig_ab": "— (nach Freigabe einzutragen)",
    "naechste_revision": "— (spätestens 3 Jahre nach Freigabe)",
}

html = render_template("basis-dokument.html", variables)
generate_pdf(html, "HYG-001_Hygieneplan_ENTWURF.pdf")
```

### 2.3 Jinja2-Modus (empfohlen für Produktivbetrieb)
Vorlage zu `basis-dokument.html.j2` umbenennen (`.j2` = Jinja2-Konvention):

```python
from jinja2 import Environment, FileSystemLoader

env = Environment(loader=FileSystemLoader("templates/"))
template = env.get_template("basis-dokument.html.j2")

html_output = template.render(**variables)
generate_pdf(html_output, "output.pdf")
```

Jinja2 unterstützt zusätzlich Schleifen, Bedingungen und Filter, z.B.:
```html
{% if geprueft_von %}
  <td>{{ geprueft_von }}</td>
{% else %}
  <td class="doc-meta__placeholder">— (manuell auszufüllen)</td>
{% endif %}
```

---

## 3. KI-Textbausteine einhängen

QPR-2026 generiert Abschnittsinhalte per Claude API. Diese werden als
HTML-Fragmente in die Vorlage eingefügt.

### Workflow
```
1. KI generiert Abschnitt als HTML-Fragment (kein <html>/<body>-Wrapper)
2. HTML-Fragment wird in Variable gespeichert, z.B. `{{abschnitt_zweck}}`
3. Vorlage enthält: <div class="doc-content">{{abschnitt_zweck | safe}}</div>
4. Jinja2 rendert Fragment direkt als HTML (| safe = kein HTML-Escaping)
5. WeasyPrint konvertiert zu PDF
```

### Prompt-Vorlage für KI-Generierung
```
Erstelle den Abschnitt "{{abschnitt_name}}" für einen {{dok_typ}} eines ambulanten
Pflegedienstes. Antworte NUR mit gültigem HTML (keine <html>/<body>-Tags), das in
eine bestehende Vorlage eingesetzt wird. Verwende <p>, <ul>, <ol>, <table> Tags.
Schreibe in der Anrede „Sie", sachlich und prüfungstauglich für den MD.
Einrichtung: {{dienst_name}}, IK: {{ik_nummer}}, Leitung: {{leitung}}.
```

### Sicherheitshinweis
KI-generierte HTML-Fragmente vor dem Einsatz auf schädliche Tags/Skripte prüfen:
```python
import bleach
ALLOWED_TAGS = ["p", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td",
                "h3", "h4", "strong", "em", "br", "span", "div"]
safe_html = bleach.clean(ki_html, tags=ALLOWED_TAGS, strip=True)
```

---

## 4. Neue Dokumenttypen ableiten

1. `basis-dokument.html` kopieren → z.B. `qm-handbuch.html`
2. Kopf-Metadaten anpassen: `{{dok_id}}` z.B. `QMH-001`, `{{dok_titel}}` = `QM-Handbuch`
3. Abschnitte ergänzen oder entfernen (Struktur: §§ 1–8 als Basis)
4. CSS bleibt unverändert (`basis-dokument.css` referenzieren)
5. Neue Dok-ID-Kategorie in `04_design-template.md` § 2.8 registrieren

### Dok-ID-Präfixe (Kurzreferenz)
| Präfix | Dokumenttyp |
|---|---|
| `QMH` | QM-Handbuch |
| `HYG` | Hygieneplan |
| `KON` | Konzept |
| `VA` | Verfahrensanweisung |
| `STD` | Pflegestandard |
| `FORM` | Formular |
| `CL` | Checkliste |
| `SB` | Stellenbeschreibung |

---

## 5. ENTWURF-Status entfernen (nach Freigabe)

Nach Freigabe durch die Pflegedienstleitung:

1. Im HTML `<div class="entwurf-badge">` entfernen oder auskommentieren
2. In der CSS `body::before` (Wasserzeichen) entfernen oder `display:none` setzen
3. Im `@page @bottom-right` den ENTWURF-Fußnotentext entfernen
4. Metadatenblock: `geprueft_von`, `geprueft_am`, `freigegeben_von`,
   `freigegeben_am` mit realen Werten befüllen
5. PDF neu generieren → dieses PDF ist das freigegebene Originaldokument

---

## 6. Browservorschau

```bash
# In Chrome/Firefox öffnen (kein Server nötig):
open basis-dokument.html   # macOS
# Drucken mit Ctrl+P → Als PDF → A4, Hintergrundgrafiken aktivieren
```
