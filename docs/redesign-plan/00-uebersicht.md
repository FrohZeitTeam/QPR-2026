# QPR-2026 — Großprojekt „Intelligentes vernetztes QM-System": Planungs-Rahmen

> Gemeinsamer Rahmen für die Fleet-Planung. Jeder Planungs-Agent liest dieses Dokument
> ZUERST und schreibt sein Ergebnis in seine eigene Datei in `docs/redesign-plan/`.
> Vision & Architektur: `docs/qpr-readiness-redesign-konzept.md`.

## Ziel
Umbau des Readiness-Checks **vom Selbst-Audit (A/B/C/D-Selbstbenotung) zum intelligenten,
vernetzten Bestandsaufnahme-System**: objektive, faktenbasierte, **fragenspezifische**
Fragen → das System leitet Bereitschaft ab (kein Selbst-Benoten), löst Dokumente/Prozesse
aus und vernetzt alles (Stammdaten ↔ Mitarbeiter ↔ Antworten ↔ Dokumente ↔ Ereignisse ↔ Mappe).
Kernsatz: **„Realität einmal erfassen → das System baut & pflegt die prüfungsfertige QM-Welt."**

## Verbindliche Design-Regeln (für JEDE Frage)
1. **Objektiv/faktenbasiert** — gefragt wird, *was getan wird*, nicht *wie gut*. Keine Frage
   verlangt eine Selbst-Note.
2. **Keine „Versager"-Option** — jede Antwortoption ist eine neutrale Tatsachenaussage. Die
   „Lücke" berechnet das System und rahmt sie als Chance + konkrete Hilfe.
3. **Fragenspezifische Optionen** — auf die konkrete Frage zugeschnitten, nicht generisch
   A/B/C/D / ja-nein.
4. **Jede Option trägt:** `signal` ∈ {stark, teil, offen, n.z.} (für die Bereitschaft) +
   `aktionen[]` ∈ {`dokument:<template_id>`, `prozess:<kurzhinweis>`, `nachweis:<was>`}.
5. **Vernetzung benennen** — woher kann die Antwort automatisch kommen (Stammdaten,
   Mitarbeiter, Ereignislog, bereits erzeugtes Dokument)? Welche anderen Fragen
   beantwortet/sperrt sie (Frage↔Frage-Inferenz, Leistungs-Relevanz)?
6. **Fachlich korrekt** — an der echten QPR-2026-/MD-Prüfsystematik validiert (Experten-Check).

## Grundlagen (von den Agenten zu lesen)
- `docs/qpr-readiness-redesign-konzept.md` — Vision, Architektur, Phasen.
- `docs/persona-tests/_wissensbasis.md` → Abschnitt **„Redesign-Input: Fragen-/Antwort-Design"**
  (konkrete, von Testern belegte Item-Neuformulierungen — als Startpunkt nutzen).
- `docs/qpr-fachgrundlagen.md` — bisherige QPR-Fachrecherche.
- `apps/backend/seed/checklists/qpr_2026_teil_1a.yaml` + `_1b.yaml` — die AMTLICHEN Items je QB
  (item_code, text, help_text, evidence_hint, bewertungstyp) = Ausgangsmaterial.
- `apps/backend/app/services/item_template_map.py` — welche Dokument-Vorlagen je Item bereits
  existieren (zum Verknüpfen der Aktionen) + `document_generator.py` REGISTRY.

## Fleet & Zuständigkeiten (disjunkte Dateien!)
| Agent | Datei | Auftrag |
|---|---|---|
| Architektur | `01-architektur.md` | Datenmodell (intake-Frage/Option/Signal/Aktion), Profil-Speicher, Regel-/Ableitungs-Engine, API, Frontend-Rendering, Alembic-Migration, Rückwärtskompatibilität, Bau-Reihenfolge |
| QB1 | `qb1.md` | QB1 (1a+1b: Allgemeine & risikobezogene Aspekte) — je Item objektive Frage(n) + Optionen+Signal+Aktion + Vernetzung |
| QB2 | `qb2.md` | QB2 (1a: individuell vereinbarte Leistungen / 1b: Betreuungsleistungen) |
| QB3 | `qb3.md` | QB3 (NUR 1a: ärztlich verordnete Maßnahmen / Behandlungspflege, inkl. AKI/pHKP) |
| QB4 | `qb4.md` | QB4 (1a+1b: weitere personenbezogene Aspekte) |
| QB5 | `qb5.md` | QB5 (1a+1b: organisatorische/einrichtungsbezogene Aspekte — QM & Hygiene) |

## Ausgabeformat je QB-Datei
Pro amtlichem Item eine Einheit:
```
### <item_code> — <Kurztitel>
- Amtlich heute: "<Originalfrage>" (bewertungstyp)
- NEU – objektive Frage(n): "<…>"
- Optionen (fragenspezifisch):
   • <Option A> → signal: stark · aktion: nachweis:<…>
   • <Option B> → signal: teil  · aktion: dokument:<template_id>
   • <Option C> → signal: offen · aktion: dokument:<template_id> + prozess:<…>
   • <Option n.z.> → signal: n.z. (wann?)
- Vernetzung: auto-befüllbar aus <…>; beantwortet/sperrt <…>; Leistungs-Relevanz <…>
- Fachlicher Check: <Quelle/Prüfaspekt; Caveats; offene Fragen für Experten-Review>
- Fehlende Vorlage? <neue Template-Idee, falls keine passende existiert>
```
Am Ende jeder QB-Datei: **Zusammenfassung** (Anzahl Items, neue Vorlagen nötig, größte fachliche Risiken) + **HEART-/Mehrwert-Hypothese** (warum das den Nutzer glücklicher macht & ehrlichere Daten liefert).

## Nicht-Ziele dieser Planungsrunde
Kein Code, keine Migration, keine Produktänderung — NUR Pläne. Implementierung erst nach Synthese & Freigabe.
