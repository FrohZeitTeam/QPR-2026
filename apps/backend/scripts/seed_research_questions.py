"""Idempotenter Seed-Loader fuer die R&D-Research-Fragen.

Legt eine kuratierte Liste von Initial-Wissensluecken an, damit das externe
R&D-Team strukturiert recherchieren kann — und NICHT auf Ein-Satz-Fragen
oberflaechlich antwortet.

Idempotenz
----------
Jede Frage hat einen festen ``slug`` als Primaerschluessel. Bei wiederholtem
Lauf wird ein vorhandener Datensatz **nicht ueberschrieben** (INSERT OR
IGNORE-Semantik): wir wollen kuratierten Inhalt nicht unbeabsichtigt
zurueckrollen, falls ein Researcher die Frage in der Admin-UI nachgeschaerft
hat. Nur **neu** hinzukommende Slugs werden eingefuegt.

Ausfuehrung
-----------
    python -m scripts.seed_research_questions

Wird zusaetzlich beim Backend-Boot (docker-entrypoint.sh, ``RUN_SEED=true``)
automatisch aufgerufen — das Skript ist absichtlich nicht-fatal:
laeuft es in eine DB-Fehlersituation, bleibt der API-Start trotzdem moeglich
(siehe Behandlung in docker-entrypoint.sh).

Inhaltliche Kuration
--------------------
Die Fragen sind bewusst SEHR AUSFUEHRLICH formuliert (300-600 Worte mit
3-7 Sub-Fragen pro Frage), inkl. konkreten Quellen-Hinweisen (mit Paragraph)
und einer Akzeptanz-Checkliste. Das verhindert oberflaechliche
Wikipedia-Recherchen und zwingt zur Auseinandersetzung mit Primaerquellen
(AWMF-Leitlinien, DNQP-Expertenstandards, MD-QPR-Richtlinie etc.).
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

# Wichtig: ueber das Models-Paket sicherstellen, dass alle Tabellen am
# Base.metadata-Registry registriert sind — sonst greift evtl. ein lazy
# Mapper-Init nicht und FKs koennen brechen.
import app.models  # noqa: F401
from app.models.research_question import ResearchQuestion


# ── Inhaltliche Initial-Fragen ──────────────────────────────────────────────
#
# WICHTIG fuer Editoren: bei jeder neuen Frage darauf achten, dass
#   * ``id`` ein stabiler kebab-case-Slug ist (matched ``[a-z0-9-]{1,120}``),
#   * ``frage`` mind. 3 Sub-Fragen enthaelt,
#   * ``erwartete_quellen`` konkrete Norm-/Paragraph-Verweise nennt,
#   * ``akzeptanzkriterien`` als Checkliste formuliert ist,
#   * ``atlas_pflicht_ids`` nur existierende Atlas-Slugs enthaelt.

INITIAL_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "schmerzassessment-dnqp",
        "titel": "Schmerzassessment nach DNQP — Skalen, Frequenz, MD-Pruefpunkte",
        "kategorie": "klinisch",
        "prioritaet": "p0",
        "frage": (
            "Das Schmerzmanagement ist einer der haeufigsten Pruefschwerpunkte "
            "des MD im QPR-Teil 1a. Aktuell fehlt uns eine klare, "
            "praxistaugliche Vorgabe, WELCHE Assessment-Instrumente in WELCHER "
            "Patientensituation einzusetzen sind, WIE OFT sie wiederholt "
            "werden muessen und WAS der MD bei der Pruefung konkret sehen "
            "will. Bitte recherchiere systematisch:\n\n"
            "1) Skalen-Auswahl: Wann ist die NRS (numerische Rating-Skala, "
            "0-10) das Mittel der Wahl, wann VRS (verbale Rating-Skala) und "
            "wann BESD (Beurteilung von Schmerzen bei Demenz)? Gibt es nach "
            "dem DNQP-Expertenstandard Schmerzmanagement bei akuten Schmerzen "
            "(2020) bzw. chronischen Schmerzen (2015 aktualisiert 2020) "
            "verbindliche Entscheidungskriterien (Kognition, Sprache, Alter, "
            "Setting)?\n\n"
            "2) Frequenz: Welche Mindestfrequenz der Re-Assessments ist "
            "fachlich begruendet (Initial-Assessment, nach Intervention, "
            "Daily-Routine, bei Veraenderung)? Unterscheidet sich das nach "
            "ambulant/stationaer/SAPV?\n\n"
            "3) MD-Pruefpunkte: Welche konkreten Pruefpunkte aus der "
            "QPR-Richtlinie 2026 (Pruefteil 1a, Qualitaetsbereich 1) "
            "adressieren Schmerz? Bitte als Liste mit Pruefpunkt-Nummer + "
            "exaktem Wortlaut.\n\n"
            "4) Dokumentations-Mindestelemente: Was MUSS pro Eintrag im "
            "Schmerz-Verlauf dokumentiert sein (Lokalisation, Qualitaet, "
            "Trigger, Skala+Wert, Nicht-medikamentoese Massnahme, Wirkung "
            "Re-Assessment, Arzt-Info)? Gibt es Mustervorlagen, die "
            "MD-konform sind?\n\n"
            "5) Schnittstelle zur Bedarfsmedikation (PRN): wie wird die "
            "Wirkungskontrolle nach DNQP korrekt dokumentiert und wie haengt "
            "das mit der BtMVV-Dokumentation zusammen?\n\n"
            "6) Edge-Cases: Patienten ohne verbale Kommunikationsfaehigkeit "
            "(Wachkoma, fortgeschrittene Demenz, beatmete AKI-Patienten) — "
            "welche Beobachtungsskalen sind hier zwingend (ZOPA, BISAD, "
            "BESD)?"
        ),
        "erwartete_quellen": (
            "- DNQP-Expertenstandard 'Schmerzmanagement in der Pflege bei "
            "akuten Schmerzen', 1. Akt. 2020\n"
            "- DNQP-Expertenstandard 'Schmerzmanagement in der Pflege bei "
            "chronischen Schmerzen', 1. Akt. 2015 / 2020\n"
            "- AWMF S3-Leitlinie Palliativmedizin (Reg.-Nr. 128/001OL), "
            "Kapitel Schmerz\n"
            "- QPR-Richtlinie ambulant 2026 (Bundesanzeiger), Pruefteil 1a, "
            "Pruefkatalog QB1\n"
            "- MDS-Grundsatzstellungnahme 'Pflege und Betreuung von Menschen "
            "mit Schmerzen' (aktuelle Fassung)\n"
            "- BESD-Manual (Basler / Schuler), DGSS-Empfehlung 2017"
        ),
        "akzeptanzkriterien": (
            "- [ ] Konkrete Frequenz-Tabelle pro Setting (ambulant/SAPV/AKI) "
            "mit Quellenangabe je Zelle\n"
            "- [ ] Liste der MD-QPR-Pruefpunkte zu Schmerz, jeweils mit "
            "Wortlaut + Pruefpunkt-Nummer\n"
            "- [ ] Mindest-Dokumentations-Elemente als Checkliste (>=8 "
            "Elemente) — exakter Wortlaut aus DNQP\n"
            "- [ ] Entscheidungs-Algorithmus 'Welche Skala wann' als "
            "Flowchart-Beschreibung\n"
            "- [ ] Liste der haeufigsten MD-Beanstandungen (mind. 5) mit "
            "Quelle (MDS-Berichte / Pruefberichte)\n"
            "- [ ] Klar getrennt: was ist gesetzliche Pflicht vs. "
            "fachlicher Standard"
        ),
        "atlas_pflicht_ids": [
            "expertenstandard-schmerzmanagement-dnqp",
            "dnqp-expertenstandard-schmerz-akut",
            "dnqp-expertenstandard-schmerz-chronisch",
        ],
    },
    {
        "id": "aki-beatmung-weaning",
        "titel": "AKI Beatmungsentwoehnung — Weaning-Algorithmen + §132l GKV-SpV",
        "kategorie": "klinisch",
        "prioritaet": "p0",
        "frage": (
            "Mit der Einfuehrung des §132l SGB V (GKV-IPReG) ist die "
            "ausserklinische Intensivpflege (AKI) inhaltlich neu reguliert. "
            "Wir benoetigen praezise Klarheit zur Pflicht-Potenzialerhebung "
            "Weaning + den fachlichen Algorithmen.\n\n"
            "1) Weaning-Potenzialerhebung: Welche konkreten Parameter MUESSEN "
            "im Rahmen der Potenzialerhebung dokumentiert sein "
            "(Spontanatmungs-Versuche/SBT-Dauer, SpO2-Trends, EtCO2, "
            "Atemzugvolumen pro kg KG, RSBI, p0.1, MIP)? Welche Frequenz "
            "(initial, woechentlich, monatlich)? Wer darf erheben "
            "(Facharzt Pneumologie / Anaesth. / Intensivmedizin)?\n\n"
            "2) GKV-SpV-Richtlinie nach §132l: Welche konkreten "
            "strukturellen, fachlichen und organisatorischen "
            "Anforderungen ergeben sich aus der GKV-SpV-Richtlinie ausser- "
            "klinische Intensivpflege? Bitte mit Paragraph-Genauigkeit "
            "(§3, §4, §5 …) und Differenzierung Wohngemeinschaft vs. "
            "Einzel-1:1 vs. stationaer.\n\n"
            "3) Personalqualifikation: Welche Mindestqualifikation muss die "
            "Pflegekraft am Bett haben (Fachweiterbildung "
            "Anaesth./Intensiv? Pflegefachkraft + 24h-Praktikum? "
            "Atmungstherapeut?). Welche Dauerschulung (Frequenz + Inhalte)?\n\n"
            "4) Schnittstelle zum behandelnden Pneumologen / "
            "Beatmungszentrum: Welche Berichts- und Befund-Pflichten? "
            "Welche Frequenz der ueberortlichen Visiten? Was muss in der "
            "Pflegedokumentation gespiegelt sein?\n\n"
            "5) Dokumentations-Algorithmus: Wie sieht eine "
            "MD-/Krankenkassen-pruefsichere Weaning-Verlaufsdokumentation "
            "aus (Beispielvorlage, Pflichtfelder)?\n\n"
            "6) Wohnform-Pruefung: Wann gilt der Patient als 'in der "
            "geeigneten Wohnform versorgt' nach §37c SGB V — welche "
            "Pruefkriterien legt die GKV an?\n\n"
            "7) Sanktionen: Was passiert bei fehlender Potenzialerhebung "
            "(Honorarkuerzung? Versorgungsausschluss? "
            "Bewilligungsentzug?)?"
        ),
        "erwartete_quellen": (
            "- AWMF S2k-Leitlinie 'Praehospitale und klinische Akut-"
            "versorgung' (sofern beatmungsrelevant)\n"
            "- AWMF S2k-Leitlinie 'Nichtinvasive und invasive Beatmung als "
            "Therapie der chronischen respiratorischen Insuffizienz' (Reg. "
            "020-008)\n"
            "- DIGAB-Empfehlungen zur ausserklinischen Intensivpflege 2017 "
            "+ Updates\n"
            "- GKV-SpV-Richtlinie ausserklinische Intensivpflege "
            "(AKI-RL) nach §132l Abs. 1 SGB V — Vollwortlaut\n"
            "- §37c, §132l SGB V\n"
            "- Bundesarbeitsgemeinschaft Beatmung (BAB) — Positions-"
            "papiere"
        ),
        "akzeptanzkriterien": (
            "- [ ] Bewertungsmatrix mit den Pflicht-Parametern (SpO2, "
            "EtCO2, SBT-Dauer …) inkl. Cutoffs aus der Leitlinie\n"
            "- [ ] §132l-AKI-RL: pro Paragraph eine Zeile mit "
            "Pflicht-Inhalt + betroffener Atlas-Pflicht\n"
            "- [ ] Personalqualifikations-Matrix (Setting x Mindest-"
            "qualifikation)\n"
            "- [ ] Frequenz-Schema fuer Weaning-Re-Assessment\n"
            "- [ ] Sanktionsliste mit Norm-Verweis (§/Vertragsklausel)\n"
            "- [ ] Beispielhafter Verlaufseintrag MD-pruefsicher (Volltext)"
        ),
        "atlas_pflicht_ids": [
            "aki-beatmungsentwoehnung-potenzialerhebung",
            "aki-wohnformpruefung",
            "digab-empfehlung-1-zu-1-aki",
            "mpbetreibv-§4-einweisung-beatmung",
        ],
    },
    {
        "id": "atlas-standard-templates",
        "titel": "Atlas-Standard-Templates — Format + Variablen fuer 221 Pflichten",
        "kategorie": "atlas-coverage",
        "prioritaet": "p0",
        "frage": (
            "Der Atlas hat heute 221 Pflichten, viele davon brauchen ein "
            "ausgebbares Dokument (Aushang, Verfahrensanweisung, "
            "Nachweisliste). Wir benoetigen ein einheitliches "
            "Template-Schema, das wir per Slot-Engine mit Org-Daten fuellen "
            "koennen.\n\n"
            "1) Format-Frage: Welches Quellformat eignet sich am besten als "
            "Single-Source-of-Truth — DOCX (Vorteil: Editor-freundlich), "
            "Tiptap-JSON (Vorteil: Web-native Editing), Markdown + Front-"
            "matter (Vorteil: Diff-bar in Git), oder ein Hybrid? Bitte "
            "Pro/Contra-Matrix mit Bewertungsachsen: Editierbarkeit durch "
            "Inhaber, PDF-Reproduzierbarkeit, Versionierbarkeit, "
            "Variablen-Substitution, Branding-Adaptierbarkeit.\n\n"
            "2) Variablen-Mindestset: Welche Variablen-Slots brauchen wir "
            "minimal, damit 80% der Pflichten generisch befuellbar sind "
            "(Orgname, Anschrift, Inhaber, QMB, PDL, Datum_Erstellung, "
            "Datum_Aushang, Geltungsbereich)? Welche zusaetzlichen je "
            "Pflichttyp (Aushang vs. Verfahrensanweisung vs. "
            "Nachweisliste)?\n\n"
            "3) Wettbewerbs-Benchmarking: Wie loesen CareDeluxe, novum, "
            "RehaSys, Vivendi, Connext (Marktfuehrer Pflege-QM) das? "
            "Screenshots oder Beschreibung der UI/Storage-Logik wo "
            "moeglich. Was ist deren Variable-Engine, was die "
            "Editor-Story?\n\n"
            "4) Drei konkrete Beispiele: Bitte je ein vollstaendiges "
            "Beispiel-Template ausarbeiten:\n"
            "   a) Aushang Brandschutzordnung (Pflichttyp: Aushang)\n"
            "   b) Verfahrensanweisung Schmerzassessment (Pflichttyp: VA)\n"
            "   c) Nachweisliste Hygiene-Begehung (Pflichttyp: "
            "Nachweisliste)\n"
            "   Jeweils mit eingezeichneten Variablen-Slots.\n\n"
            "5) Versionierungs-Story: Wie werden Template-Aenderungen "
            "geseedet vs. user-spezifische Anpassungen (Branding-Logo, "
            "geaenderter Wortlaut) verschmolzen? 3-Way-Merge? "
            "Override-Pattern?"
        ),
        "erwartete_quellen": (
            "- CareDeluxe / novum / RehaSys / Vivendi Produktdoku "
            "(oeffentlich)\n"
            "- DocuWare / M-Files Template-Engines (Best-Practice "
            "Variablen-Substitution)\n"
            "- DIN EN ISO 9001:2015 Anforderungen an dokumentierte "
            "Information (lenkung)\n"
            "- DIN ISO 9000 Kap. 7.5.3 Dokumentierte Information\n"
            "- Tiptap-JSON-Schema-Doku, docxtpl-Doku"
        ),
        "akzeptanzkriterien": (
            "- [ ] Format-Empfehlung mit Pro/Contra-Matrix (>=5 Achsen)\n"
            "- [ ] Variablen-Mindestset als JSON-Schema (formal valide)\n"
            "- [ ] 3 vollstaendige Beispiel-Templates (Aushang / VA / "
            "Nachweis)\n"
            "- [ ] Wettbewerbs-Benchmarking mind. 3 Anbieter, Tabellarisch\n"
            "- [ ] Versionierungs- + Merge-Strategie als Sequence-Diagramm "
            "beschrieben\n"
            "- [ ] Hinweis auf Lock-In-Risiken pro Format-Option"
        ),
        "atlas_pflicht_ids": [],
    },
    {
        "id": "masern-nachweis-vollstaendigkeit",
        "titel": "IfSG §20 Masern-Nachweis — Atlas-Vollstaendigkeit + Sanktionen",
        "kategorie": "atlas-coverage",
        "prioritaet": "p0",
        "frage": (
            "Aktueller Atlas hat zwar mehrere IfSG-§20-Pflichten (zB "
            "``ifsg-§20-masern-einstellung``, ``masernschutz-nachweis-"
            "pflege``), aber wir sind unsicher, ob die operative Tiefe "
            "ausreichend ist. Bitte verifiziere und ergaenze:\n\n"
            "1) Geltungsbereich: Auf welches Personal genau bezieht sich "
            "§20 Abs. 8 IfSG (Pflegekraefte, Hauswirtschaft, FSJ, "
            "Praktikanten, Honorarkraefte, ehrenamtliche Helfer)? "
            "Unterschied ambulant/stationaer?\n\n"
            "2) Nachweisformen: Welche Nachweise sind zulaessig "
            "(Impfausweis, aerztliche Bescheinigung Immunitaet/"
            "Kontraindikation, Schul-Impfausweis bei vor 2020 "
            "Geborenen)? Sind digitale Nachweise (CovPass, "
            "elektronischer Impfausweis) zulaessig — Stand 2026?\n\n"
            "3) Ausnahme 'geboren vor 1971': Was ist die rechtliche "
            "Grundlage? Gilt das auch fuer Mitarbeiter in Tagespflege "
            "/ Kindertagespflege?\n\n"
            "4) Meldung an Gesundheitsamt: Bei fehlendem Nachweis nach "
            "§20 Abs. 9 IfSG — welche Frist (unverzueglich?), in "
            "welcher Form, mit welchem Inhalt? Wer ist Meldepflichtiger "
            "(Leitung der Einrichtung)?\n\n"
            "5) Sanktionen: Bussgeldhoehe nach §73 IfSG, "
            "Beschaeftigungsverbote durch Gesundheitsamt, "
            "Konsequenzen fuer Versorgungsvertrag §72 SGB XI?\n\n"
            "6) Dokumentation: Welche konkreten Felder muss die "
            "Personalakte halten (Datum Nachweis, Art Nachweis, "
            "verantwortliche Person, Folge-Pruefdatum bei "
            "Kontraindikation)?\n\n"
            "7) Atlas-Lueckenanalyse: Welche Aspekte fehlen heute in den "
            "bestehenden Atlas-Pflichten (Vergleich mit RKI-Empfehlungen "
            "und IfSG-Volltext)? Bitte konkretes YAML-Ergaenzungs-Diff "
            "vorschlagen."
        ),
        "erwartete_quellen": (
            "- IfSG §20 Abs. 8-13, §73, §74 (Volltext aus juris)\n"
            "- RKI-Empfehlungen 'Schutzimpfungen gegen Masern' (akt. "
            "Stand)\n"
            "- BMG-FAQ Masernschutzgesetz\n"
            "- STIKO-Empfehlung Masern\n"
            "- BVerfG-Urteil 1 BvR 469/20 (Verfassungs-Pruefung "
            "Masernpflicht)\n"
            "- Hinweise der Landesgesundheitsbehoerden (mind. 3 "
            "Bundeslaender)"
        ),
        "akzeptanzkriterien": (
            "- [ ] Geltungsbereichs-Tabelle (Personengruppe x "
            "Pflicht ja/nein) mit Quellenangabe je Zelle\n"
            "- [ ] Liste zulaessiger Nachweise mit Beispielen\n"
            "- [ ] Meldeprozess als Sequence (Wer-meldet-an-Wen-Wann-"
            "Wie)\n"
            "- [ ] Sanktions-Matrix mit konkreten Bussgeld-Spannen\n"
            "- [ ] Mindest-Dokumentationsfelder als YAML-Vorschlag\n"
            "- [ ] Atlas-Diff: was muss erweitert werden, was ist "
            "redundant"
        ),
        "atlas_pflicht_ids": [
            "ifsg-§20-masern-einstellung",
            "ifsg-§20-9a-masern-nachweis-einstellung",
            "ifsg-masern-§20",
            "masernschutz-nachweis-pflege",
        ],
    },
    {
        "id": "md-qpr-aspekt-coverage",
        "titel": "MD-QPR-Pruefaspekt-Coverage — 94 Atlas-Pflichten ohne Zuordnung",
        "kategorie": "atlas-coverage",
        "prioritaet": "p1",
        "frage": (
            "Heute haben 94 Atlas-Pflichten kein ``md_qpr_aspekt``. Ohne "
            "Zuordnung kann der Cockpit-Indikator 'MD-Pruefrelevanz' nicht "
            "berechnet werden und die Pflichten erscheinen im "
            "Quartals-Pruefradar als blinde Flecken.\n\n"
            "1) Filter-Kriterium 'MD-relevant ja/nein': Welche Kriterien "
            "machen eine Pflicht MD-pruefrelevant (Bezug zu QPR-Pruefpunkt "
            "1a oder 1b, Personenbezug, Org-Ebene)? Bitte ein "
            "Entscheidungs-Flowchart entwerfen.\n\n"
            "2) Pruefkatalog-Volltext: Bitte die QPR-Richtlinie 2026 "
            "Pruefkatalog (Anlage 1, 2 zur RL) vollstaendig durchgehen und "
            "fuer jede Pflicht aus der Liste der 94 entweder:\n"
            "   a) eine ``md_qpr_aspekt``-Zuordnung mit "
            "pruefteil+pruefpunkt+wortlaut vorschlagen, ODER\n"
            "   b) begruenden warum 'nicht-md-relevant' (Norm der Pflicht "
            "ist Arbeitsschutz/Brandschutz/Datenschutz, nicht im "
            "MD-Pruefkatalog).\n\n"
            "3) Konsistenz-Pruefung: Gibt es Atlas-Pflichten, die heute "
            "einen ``md_qpr_aspekt`` haben, aber die Zuordnung falsch "
            "ist (z.B. veraltete Pruefpunkt-Nummern aus 2019er-QPR)? "
            "Bitte Diff zwischen 2019 und 2026er Pruefpunkten und "
            "betroffene Atlas-Pflichten benennen.\n\n"
            "4) Mehrfachzuordnung: Welche Atlas-Pflichten gehoeren zu "
            "MEHREREN Pruefpunkten gleichzeitig (z.B. Schmerz: QB1 "
            "1.1 + 1.2 + 1.6)? Wie modellieren wir das im YAML?\n\n"
            "5) Pruefpunkte ohne Atlas-Pflicht: Gibt es Pruefpunkte aus "
            "der QPR-RL 2026, fuer die heute KEINE Atlas-Pflicht "
            "existiert? Liste mit Pruefpunkt-Nummer."
        ),
        "erwartete_quellen": (
            "- QPR-Richtlinie ambulant 2026 (Bundesanzeiger), Anlagen 1+2 "
            "(Pruefkatalog)\n"
            "- QPR-Richtlinie ambulant 2019 (Vorgaengerfassung) — fuer "
            "Diff\n"
            "- MDS-Grundsatzstellungnahme zum QPR-Richtlinien-Update\n"
            "- GKV-SV-Beschluesse 2025 zur neuen QPR (Pressemitteilungen "
            "+ Protokolle)"
        ),
        "akzeptanzkriterien": (
            "- [ ] Liste der 94 Pflichten als Tabelle: Pflicht-ID -> "
            "Verdict (md-relevant/nicht-relevant) + Begruendung\n"
            "- [ ] Pro 'md-relevant'-Pflicht: konkreter "
            "``md_qpr_aspekt``-YAML-Block "
            "(pruefteil/pruefpunkt/wortlaut)\n"
            "- [ ] Pro 'nicht-relevant'-Pflicht: ein-Satz-Begruendung "
            "mit Norm-Verweis\n"
            "- [ ] Diff alt/neu QPR-Pruefpunkte (Sektion 'was sich "
            "geaendert hat')\n"
            "- [ ] Liste der unbedeckten Pruefpunkte (Pflichten-"
            "Backlog)"
        ),
        "atlas_pflicht_ids": [
            "qpr-mdk-pruefung-anlasslos",
            "indikatorenerhebung-stationaer-nicht",
        ],
    },
    {
        "id": "wundmanagement-expertenstandard",
        "titel": "Wundmanagement DNQP 2023 — Assessment, TIME, Reassessment",
        "kategorie": "klinisch",
        "prioritaet": "p0",
        "frage": (
            "Der DNQP-Expertenstandard 'Pflege von Menschen mit chronischen "
            "Wunden' wurde 2023 aktualisiert. Wir brauchen die operativen "
            "Konsequenzen fuer Atlas-Pflichten + MD-Pruefung.\n\n"
            "1) Assessment: Welche Wund-Assessment-Instrumente sind nach "
            "DNQP 2023 zwingend (TIME, MEASURE, MAID, Bates-Jensen "
            "Wound Assessment Tool BWAT, Wundliegen-Risiko nach Braden)? "
            "Welche Skala wann?\n\n"
            "2) Definition 'chronisch': Ab wann gilt eine Wunde als "
            "chronisch (4 Wochen ohne Heilungstendenz? 8 Wochen?) und wie "
            "loest das die DNQP-Anforderungen aus (Trigger fuer den "
            "Standard)?\n\n"
            "3) Fotodokumentation: Welche Anforderungen an die "
            "Fotodokumentation (Lichtverhaeltnisse, Referenz-Skala, "
            "Datierung, Massstab, Speicherort, DSGVO-Konformitaet "
            "Art. 9, Einwilligung)?\n\n"
            "4) Therapieplan: Welche Pflichtbestandteile hat ein "
            "Wundtherapieplan (Ziel, Massnahme, Material, Frequenz, "
            "Reassessment-Trigger, Schmerztherapie, Ernaehrung)? Welche "
            "Frequenz Reassessment (woechentlich, 14-taegig, bei "
            "Veraenderung)?\n\n"
            "5) Materialdokumentation: Welche Anforderungen an die "
            "Dokumentation der eingesetzten Wundauflagen (Hersteller, "
            "Chargen-Nr., Verbandwechsel-Datum, Begruendung Wechsel) im "
            "Rahmen der MD-Pruefung?\n\n"
            "6) Personalqualifikation: Welche Mindestqualifikation fuer "
            "Wundtherapeuten/Wundexperten ICW? Pflicht? Wer darf den "
            "Standard 'verantwortlich' umsetzen?\n\n"
            "7) Schnittstelle zur AWMF S3-Leitlinie 042-009: Wo "
            "ergaenzen sich DNQP und AWMF, wo widersprechen sie sich "
            "(z.B. Antiseptika-Empfehlung)?"
        ),
        "erwartete_quellen": (
            "- DNQP-Expertenstandard 'Pflege von Menschen mit chronischen "
            "Wunden' 2. Akt. 2023\n"
            "- AWMF S3-Leitlinie 'Lokaltherapie chronischer Wunden bei "
            "Patienten mit den Risiken peripher arterielle "
            "Verschlusskrankheit, Diabetes mellitus, chronisch venoese "
            "Insuffizienz' (Reg.-Nr. 042-009)\n"
            "- ICW e.V. — Curriculum Wundexperte\n"
            "- AWMF S3-Leitlinie Dekubitusprophylaxe und -behandlung\n"
            "- DGfW e.V. Positionspapiere"
        ),
        "akzeptanzkriterien": (
            "- [ ] Definitions-Tabelle 'chronisch' mit Quellenvergleich\n"
            "- [ ] Assessment-Skalen-Entscheidungsbaum\n"
            "- [ ] Pflichtfelder Foto-Doku als YAML-Schema (DSGVO-konform)\n"
            "- [ ] Therapieplan-Mindeststruktur (>=8 Pflicht-Elemente)\n"
            "- [ ] Reassessment-Frequenz-Matrix nach Wundstadium\n"
            "- [ ] Atlas-YAML-Vorschlag inkl. inferenz-Block (chron. > 4 "
            "Wochen -> DNQP greift)\n"
            "- [ ] Differential AWMF vs DNQP klar markiert"
        ),
        "atlas_pflicht_ids": [
            "expertenstandard-chronische-wunden-dnqp",
            "expertenstandard-wunde",
            "icw-wundexperten-zertifikat",
        ],
    },
    {
        "id": "dgss-arzneimittel-btm",
        "titel": "Arzneimittel-Stellplan + BTM — Sicherungsstufen + MD-Pruefpunkte",
        "kategorie": "regulatorisch",
        "prioritaet": "p1",
        "frage": (
            "Arzneimittel- und insbesondere Betaeubungsmittel-Handling ist "
            "ein klassischer MD-Pruefschwerpunkt mit harten Sanktionen "
            "(Strafanzeige!). Wir brauchen praezise operative Vorgaben.\n\n"
            "1) Stellplan-Anforderungen: Welche Anforderungen an "
            "Stellplaene aus der DGSS-Leitlinie 2020 'Sicheres Stellen "
            "und Richten von Arzneimitteln' (4-Augen-Prinzip, "
            "Doppelpruefung Verordnungstreue, Verfallsdatum-Pruefung, "
            "Wechselwirkungen, Stoerungs-Freiheit-Pflicht)? Wie sieht ein "
            "MD-pruefsicheres Stellplan-Formular aus?\n\n"
            "2) BTM-spezifisch: Was fordert die BtMVV §13/§14 fuer "
            "ambulante Pflege konkret (lueckenlose Verlaufs-"
            "dokumentation, Bestandsabgleich, Kontrolle des Hausarztes, "
            "Anbruch-Datierung, Vernichtung von Restmengen)?\n\n"
            "3) Aufbewahrung: Sicherungsstufen nach DGSS — wann reicht "
            "abschliessbarer Schrank, wann zertifizierter Tresor "
            "(Widerstandsgrad RC2/RC3)? Sonderregeln SAPV-Notfallvorrat "
            "§5c BtMVV.\n\n"
            "4) Stichproben-Kontrolle: Mindestfrequenz Bestandskontrolle "
            "(woechentlich? monatlich?), wer darf kontrollieren "
            "(verantwortliche Pflegefachkraft? PDL? Inhaber?), "
            "Dokumentationsanforderungen.\n\n"
            "5) Bedarfsmedikation (PRN): Wie wird die "
            "Wirkungskontrolle bei Bedarfsmedikation dokumentiert "
            "(Schnittstelle Schmerz-Reassessment)? Welche Frequenz?\n\n"
            "6) MD-Pruefung BTM: Was prueft der MD im QPR-1a konkret bei "
            "BTM-Verordnungen (Vergleich Stellplan vs Apotheke vs "
            "Hausarzt, Lueckenlosigkeit, Vernichtungsprotokoll)?\n\n"
            "7) Sanktion-Schedule: Welche Sanktion (Bussgeld, "
            "Strafanzeige BtMG, Apothekenvertrags-Kuendigung, "
            "Versorgungsvertrags-Beanstandung) bei welcher Pflicht-"
            "verletzung?"
        ),
        "erwartete_quellen": (
            "- BtMG (Betaeubungsmittelgesetz)\n"
            "- BtMVV §§5c, 13, 14, 16\n"
            "- DGSS-Leitlinie 'Sicheres Stellen und Richten von "
            "Arzneimitteln' 2020\n"
            "- ABDA-Empfehlungen Arzneimittelversorgung von "
            "Pflegeheimbewohnern\n"
            "- BfArM-Empfehlungen zum BTM-Bestandsabgleich\n"
            "- QPR-Richtlinie 2026 Pruefkatalog (BTM-bezogene Punkte)"
        ),
        "akzeptanzkriterien": (
            "- [ ] Stellplan-Mustervorlage als Tabelle (Pflichtspalten)\n"
            "- [ ] BTM-Dokumentations-Anforderungen als Checkliste\n"
            "- [ ] Sicherungsstufen-Matrix (Setting x Stufe) mit "
            "DGSS-Norm-Verweis\n"
            "- [ ] Frequenz-Matrix Stichproben\n"
            "- [ ] PRN-Wirkungskontroll-Schema\n"
            "- [ ] Sanktion-Schedule mit Norm-Verweis pro Verstoss\n"
            "- [ ] MD-Pruefpunkte als Liste (QPR 1a)"
        ),
        "atlas_pflicht_ids": [
            "arzneimittel-richten-stellen",
            "btm-dokumentation-haeuslich",
            "btm-dokumentation-laufend",
            "btmvv-aufbewahrung-dokumentation",
            "btmvv-§14-nachweisfuehrung-ambulant",
            "btmvv-§5c-sapv-notfallvorrat",
            "rolle-arzneimittel-verantwortung-btmvv",
        ],
    },
    {
        "id": "kontinenz-expertenstandard",
        "titel": "DNQP Kontinenzfoerderung 2014 — Kompetenzbereiche + Skalen",
        "kategorie": "klinisch",
        "prioritaet": "p1",
        "frage": (
            "Der DNQP-Expertenstandard 'Foerderung der Harnkontinenz in "
            "der Pflege' (Erst-Veroeff. 2007, aktualisiert 2014) ist "
            "Teil der MD-Pruefung. Wir brauchen die operative Tiefe.\n\n"
            "1) Vier Kompetenzbereiche: Welche vier "
            "Kompetenzbereiche definiert der Standard und was MUSS pro "
            "Bereich auf Pflegekraft-Ebene nachgewiesen werden "
            "(Wissen + Fertigkeit + Kommunikation)?\n\n"
            "2) Assessment-Instrumente: Welche validierten Instrumente "
            "fuer Kontinenz-Assessment (Mictionstagebuch, ICIQ-SF, "
            "PPBC, Stress-Test, Pad-Test, IIQ-7)? In welchem Setting "
            "welches Instrument?\n\n"
            "3) Kontinenzprofile: Welche Kontinenzprofile (kontinent, "
            "unabhaengig erreichte Kontinenz, abhaengig erreichte "
            "Kontinenz, unabhaengig kompensierte Inkontinenz, "
            "abhaengig kompensierte Inkontinenz, nicht kompensierte "
            "Inkontinenz) und wie wird der Pflegegrad-Bezug "
            "hergestellt?\n\n"
            "4) Therapieoptionen: Welche pflegerischen Therapieoptionen "
            "(Toilettentraining, Beckenboden-Aktivierung, "
            "Triggerpunkt-Therapie, Verhaltenstraining, "
            "Hilfsmittel-Versorgung) sind im Standard verankert?\n\n"
            "5) Bewertungsmatrix nach Pflegegrad: Bitte einen "
            "praktischen Entscheidungsbaum 'Welches Profil bei "
            "welchem Pflegegrad triggert welche Massnahme'.\n\n"
            "6) MD-Pruefpunkte zu Kontinenz: Was prueft der MD im "
            "Pruefkatalog 2026 konkret (Wortlaut + Pruefpunkt-Nr.)?\n\n"
            "7) Schnittstelle Wundmanagement: Wie haengen "
            "Kontinenz-Status und Dekubitus-/IAD-Risiko zusammen "
            "(Algorithmus)?"
        ),
        "erwartete_quellen": (
            "- DNQP-Expertenstandard 'Foerderung der Harnkontinenz in "
            "der Pflege' 1. Akt. 2014\n"
            "- AWMF S2k-Leitlinie 'Harninkontinenz bei der Frau' "
            "(Reg.-Nr. 015-091)\n"
            "- AWMF S2e-Leitlinie 'Harninkontinenz beim Mann'\n"
            "- ICS-Standardisation Document (International Continence "
            "Society)\n"
            "- QPR-Richtlinie 2026 Pruefkatalog"
        ),
        "akzeptanzkriterien": (
            "- [ ] Kompetenzbereich-Tabelle (4 Bereiche x Wissen/"
            "Fertigkeit/Kommunikation)\n"
            "- [ ] Assessment-Instrumenten-Matrix mit Setting-Bezug\n"
            "- [ ] 6 Kontinenzprofile als Entscheidungsbaum\n"
            "- [ ] Bewertungsmatrix Pflegegrad x Profil x Massnahme\n"
            "- [ ] MD-Pruefpunkte zu Kontinenz als Liste\n"
            "- [ ] IAD/Dekubitus-Schnittstelle als Algorithmus"
        ),
        "atlas_pflicht_ids": [
            "expertenstandard-kontinenz",
            "expertenstandard-kontinenzfoerderung-dnqp",
        ],
    },
    {
        "id": "vergiftungsmeldungen-giz",
        "titel": "Meldepflichten Vergiftungsleitstellen — Schnittstelle Notfallmappe",
        "kategorie": "regulatorisch",
        "prioritaet": "p1",
        "frage": (
            "Ambulante Pflege ist oft Erstkontakt bei Arzneimittel-"
            "Fehleinnahmen, Vergiftungsverdacht, Allergie-Reaktionen. "
            "Welche Melde- und Dokumentationspflichten greifen?\n\n"
            "1) Meldepflicht an GIZ: Gibt es eine RECHTLICHE Meldepflicht "
            "an Giftnotrufzentralen (GIZ) fuer Pflegedienste, oder ist es "
            "eine Empfehlung? Quellen: BfArM, GIZ-Statuten der "
            "Bundeslaender.\n\n"
            "2) BfArM-Spontanmeldung: Welche unerwuenschten "
            "Arzneimittelwirkungen (UAW) muessen nach §62 AMG dem BfArM "
            "gemeldet werden? Gilt das fuer Pflegedienste oder nur fuer "
            "behandelnde Aerzte?\n\n"
            "3) MDR-Vorfaelle (Medizinprodukte): Wann muss ein "
            "Medizinprodukte-Vorfall (Beatmungsgeraet, Pumpe) nach "
            "MPDG §66 gemeldet werden, an wen, in welcher Frist?\n\n"
            "4) Schnittstelle Sturzprotokoll: Wie werden Stuerze, die "
            "ggf. arzneimittelbedingt sind (Sedativa, "
            "Antihypertensiva), korrekt mit dem "
            "Sturz-/Beinaheunfall-Protokoll und einer ggf. UAW-Meldung "
            "verbunden?\n\n"
            "5) Notfallmappe-Inhalt: Welche Inhalte gehoeren in die "
            "Notfallmappe des Patienten (Allergien, Aktuelle "
            "Medikation, Notfall-Nrn GIZ je Bundesland, "
            "Vorerkrankungen, Versorgungs-/Vorsorgevollmacht, "
            "Patientenverfuegung)?\n\n"
            "6) Liste meldepflichtiger Ereignisse: Bitte als Katalog "
            "(Ereignis -> Empfaenger -> Frist -> Rechtsgrundlage)."
        ),
        "erwartete_quellen": (
            "- BfArM-Webseite UAW-Meldung\n"
            "- AMG §§62, 63, 64\n"
            "- MPDG §66 (Medizinprodukterecht-Durchfuehrungsgesetz)\n"
            "- GIZ-Statuten der Bundeslaender (BBGes, GBE NRW, etc.)\n"
            "- BgVV / RKI-Empfehlungen Vergiftungs-Frueherkennung\n"
            "- DNQP-Expertenstandard Sturzprophylaxe"
        ),
        "akzeptanzkriterien": (
            "- [ ] Rechts-Verdikt 'Pflicht oder Empfehlung' fuer GIZ-"
            "Meldung mit Quelle\n"
            "- [ ] UAW-Meldepflicht: wer/was/wann (Pflegedienst vs Arzt)\n"
            "- [ ] MDR-Vorfaelle: Algorithmus 'meldepflichtig ja/nein'\n"
            "- [ ] Notfallmappe-Pflichtinhalt als Liste\n"
            "- [ ] Katalog meldepflichtiger Ereignisse "
            "(Ereignis/Empfaenger/Frist/RG)"
        ),
        "atlas_pflicht_ids": [
            "mpbetreibv-§13-bestandsverzeichnis",
            "mpbetreibv-bestandsverzeichnis-§13",
            "ifsg-meldung-vorfall",
        ],
    },
    {
        "id": "datenschutz-dsfa",
        "titel": "DSGVO Art. 35 DSFA — Pflicht fuer ambulante Pflegedienste?",
        "kategorie": "regulatorisch",
        "prioritaet": "p1",
        "frage": (
            "Eine Datenschutz-Folgenabschaetzung (DSFA) ist nach Art. 35 "
            "DSGVO bei voraussichtlich hohem Risiko zwingend. Wir muessen "
            "wissen, ob ein typischer ambulanter Pflegedienst dies "
            "durchfuehren MUSS — und wenn ja, in welcher Form.\n\n"
            "1) Schwellwerte: Welche Schwellwerte definieren das 'hohe "
            "Risiko' nach Art. 35 Abs. 1 DSGVO? Insbesondere: greift "
            "die Pflicht durch die Verarbeitung von Gesundheitsdaten "
            "(Art. 9) per se, ODER zusaetzlich erst bei "
            "Umfangs-/Profiling-/Innovation-Kriterien?\n\n"
            "2) DSK-Liste: Steht 'ambulante Pflege' bzw. "
            "'Pflegedokumentation' auf der DSK-Pflicht-Liste der "
            "deutschen Aufsichtsbehoerden ('Liste von Verarbeitungs-"
            "vorgaengen, fuer die eine DSFA durchzufuehren ist')?\n\n"
            "3) Bundeslaender-Unterschiede: Gibt es zwischen den 17 "
            "Aufsichtsbehoerden divergierende Auffassungen "
            "(Bayern vs NRW vs Hamburg)?\n\n"
            "4) Mindestinhalt: Wenn Pflicht — welche Mindestinhalte "
            "(systematische Beschreibung, Pruefung Erforderlichkeit "
            "/ Verhaeltnismaessigkeit, Risiko-Analyse, "
            "Abhilfemassnahmen) inkl. Format-Empfehlung?\n\n"
            "5) Vorab-Konsultation: Wann muss die "
            "Aufsichtsbehoerde vorab konsultiert werden (Art. 36)?\n\n"
            "6) DSFA-Template: Bitte ein DSFA-Skelett fuer einen "
            "typischen ambulanten Pflegedienst entwerfen (10-15 "
            "Seiten, mit Beispielinhalten zu KI-gestuetzter "
            "Pflegedokumentation, eAU, ePA, Telematik-Infrastruktur)."
        ),
        "erwartete_quellen": (
            "- DSGVO Art. 35, 36, 9\n"
            "- DSK-Liste 'Verarbeitungstaetigkeiten, fuer die eine "
            "DSFA durchzufuehren ist' (Stand aktuell)\n"
            "- BfDI-Standarddatenschutzmodell (SDM) V3\n"
            "- Aufsichtsbehoerden-Praxishilfen mind. 3 Bundeslaender\n"
            "- ENISA-Methodology DSFA\n"
            "- Erwaegungsgrund 91 DSGVO"
        ),
        "akzeptanzkriterien": (
            "- [ ] Verdikt 'DSFA-Pflicht ja/nein' fuer typischen "
            "ambulanten Dienst mit Begruendung\n"
            "- [ ] Auflistung Schwellwerte mit DSK-Wortlaut\n"
            "- [ ] Bundeslaender-Vergleichstabelle\n"
            "- [ ] Mindestinhalte als Checkliste (>=10 Elemente)\n"
            "- [ ] Trigger-Liste 'Wann Vorab-Konsultation Art. 36'\n"
            "- [ ] DSFA-Template-Skelett (Outline + Beispielinhalte)"
        ),
        "atlas_pflicht_ids": [
            "dsgvo-dsfa-pflegedokumentation",
            "dsgvo-art9-einwilligung-gesundheitsdaten",
            "dsgvo-tom-art32",
            "dsgvo-vvt-art30",
        ],
    },
    {
        "id": "freiheitsentziehende-massnahmen-fem",
        "titel": "FEM §1906 BGB — Genehmigungspflicht + MD-Pruefpunkte 1a",
        "kategorie": "klinisch",
        "prioritaet": "p0",
        "frage": (
            "Freiheitsentziehende Massnahmen (FEM) — Bettgitter, "
            "Fixierungen, Bewegungsmelder, Tuersensoren — sind heikel "
            "haftungsrechtlich UND pruefrelevant. Wir brauchen "
            "Praezision.\n\n"
            "1) Genehmigungspflicht: Wann ist eine Genehmigung des "
            "Betreuungsgerichts nach §1906 Abs. 4 BGB i.V.m. §1906a "
            "BGB notwendig? Welche Massnahmen sind 'freiheits-"
            "entziehend' (Bettgitter dauerhaft, Fixierung, "
            "abgeschlossene Tuer) vs nicht (Stuhl-/Therapietisch, "
            "Bewegungsmelder ohne Eingriff)?\n\n"
            "2) BGH-Rechtsprechung Tuersensor: Bitte aktuellste "
            "BGH-Urteile zu Tuersensoren / GPS-Tracker zur "
            "Sturz-/Weglauf-Prophylaxe (XII ZB 35/14? XII ZB 363/19?) "
            "auswerten und ableiten ob das 'freiheits-entziehend' im "
            "Sinne des §1906 BGB ist.\n\n"
            "3) Einwilligung: Reicht die Einwilligung des Betroffenen "
            "(bei Einwilligungs-Faehigkeit) ODER ist Genehmigung "
            "Betreuungsgericht zwingend? Wie wird Einwilligungs-"
            "Faehigkeit beurteilt?\n\n"
            "4) Entscheidungsbaum: Bitte einen klaren "
            "Entscheidungsbaum 'Richterliche Genehmigung ja/nein' "
            "entwerfen (Trigger, Pruefkriterien, Doku).\n\n"
            "5) MD-Pruefung 1a: Welche Pruefpunkte adressieren FEM "
            "konkret im QPR-2026 Pruefteil 1a? Was sucht der MD in der "
            "Dokumentation?\n\n"
            "6) Dokumentations-Anforderungen: Welche Pflichtfelder "
            "(Indikation, Alternativen geprueft, Einwilligung/"
            "Genehmigung, Wirkungskontrolle, "
            "Verhaeltnismaessigkeit, Re-Evaluation)? Welche Frequenz "
            "Re-Evaluation (taeglich? schichtweise?)?\n\n"
            "7) §38 SGB XI: Wie greift die Pflicht zur "
            "Pflegeberatung bei geplanten FEM?\n\n"
            "8) Werdenfelser Weg: Welche Rolle spielt der "
            "'Werdenfelser Weg' als Best-Practice-Modell und ist er "
            "verpflichtend?"
        ),
        "erwartete_quellen": (
            "- BGB §§1906, 1906a, 1901 (Volltext)\n"
            "- §38 SGB XI\n"
            "- BGH-Urteile XII ZB 35/14, XII ZB 363/19, XII ZB 240/15 "
            "(BGH-Datenbank)\n"
            "- DNQP-Expertenstandard Sturzprophylaxe\n"
            "- Werdenfelser-Weg-Konzept (offizielle Doku)\n"
            "- QPR-Richtlinie 2026 Pruefkatalog Kapitel "
            "Patientenrechte / FEM\n"
            "- Reduce-Studie / ReduFix-Projekt"
        ),
        "akzeptanzkriterien": (
            "- [ ] Liste FEM-Massnahmen mit Genehmigungspflicht "
            "ja/nein\n"
            "- [ ] BGH-Rechtsprechung-Synopse (Tuersensor / GPS) mit "
            "AZ + Tenor\n"
            "- [ ] Entscheidungsbaum 'Richterliche Genehmigung'\n"
            "- [ ] Dokumentations-Pflichtfelder als Liste (>=8)\n"
            "- [ ] Re-Evaluations-Frequenz mit Begruendung\n"
            "- [ ] MD-Pruefpunkte 1a zu FEM als Liste\n"
            "- [ ] Werdenfelser Weg — Pflicht oder Empfehlung?"
        ),
        "atlas_pflicht_ids": [
            "freiheitsentziehende-massnahmen-fem",
        ],
    },
    {
        "id": "qpr-richtlinie-2026-diff",
        "titel": "QPR-Richtlinie 2026 vs 2019 — Diff + neue Nachweispflichten",
        "kategorie": "regulatorisch",
        "prioritaet": "p0",
        "frage": (
            "Die QPR-Richtlinie ambulant tritt zum 1.7.2026 in einer "
            "verschaerften Fassung in Kraft. Wir brauchen einen "
            "vollstaendigen Diff zur 2019er Vorgaengerfassung — "
            "denn nur dann koennen wir Atlas-Pflichten + Auto-Pilot "
            "korrekt aktualisieren.\n\n"
            "1) Volltext-Vergleich: Bitte beide Richtlinien Seite an "
            "Seite vergleichen und systematisch alle Aenderungen "
            "auflisten (eingefuegt / geaendert / entfernt) — Format: "
            "Tabelle mit Pruefpunkt-Nr 2019 -> Pruefpunkt-Nr 2026 -> "
            "Inhalts-Diff -> Bewertung 'Verschaerfung/Klarstellung/"
            "Erleichterung'.\n\n"
            "2) Neue Nachweispflichten: Welche Nachweise muss der "
            "Pflegedienst NEU vorlegen (z.B. neue "
            "Personalbemessungs-Daten, KI-Anwendungs-Verzeichnis, "
            "Hygiene-Reports)? Bitte mit Quellen-Paragraphen.\n\n"
            "3) Neue Pruefer-Rechte: Welche neuen Befugnisse hat der "
            "MD (z.B. Personenbefragung Bewohner / Angehoerige, "
            "Zugang zu IT-Systemen, Indikatoren-Abruf)?\n\n"
            "4) Bewertungslogik: Hat sich die ABCD-Bewertungslogik "
            "geaendert? Welche neuen Bewertungstypen "
            "(freitext/binaer/Plus-Minus)?\n\n"
            "5) MDS-Beschluesse 2025: Welche Beschluesse aus 2025 "
            "(GKV-SV-Pruefausschuss, MDS-Grundsatzstellungnahmen) "
            "konkretisieren die Richtlinie?\n\n"
            "6) Schnittstelle Indikatorenerhebung "
            "(stationaer ungueltig, ambulant?): Welche Indikatoren "
            "muessen ambulante Dienste 2026 NEU erfassen?\n\n"
            "7) Sanktionen / Reaktions-Rechte der Kasse: Welche neuen "
            "Reaktionen bei Mangel-Bewertung (Wiederholungspruefung "
            "verschaerft, Versorgungsvertrags-Kuendigung "
            "erleichtert)?\n\n"
            "8) Uebergangsfristen: Welche Pflichten gelten ab "
            "1.7.2026, welche mit Uebergang? Wie lange "
            "Pruefpause/Bestandsschutz?"
        ),
        "erwartete_quellen": (
            "- QPR-Richtlinie ambulant 2026 (Bundesanzeiger-Volltext "
            "+ Anlagen)\n"
            "- QPR-Richtlinie ambulant 2019 (Vorgaenger)\n"
            "- MDS-Pruefanleitung (PrA) 2026\n"
            "- GKV-Spitzenverband-Beschluesse 2025 (Pressemitteilungen "
            "+ Geschaeftsberichte)\n"
            "- SGB XI §§112, 113, 114, 114a\n"
            "- BMG-Begruendung zur QPR-Aenderung 2026"
        ),
        "akzeptanzkriterien": (
            "- [ ] Vollstaendige Diff-Tabelle 2019 vs 2026 (jeder "
            "Pruefpunkt eine Zeile)\n"
            "- [ ] Liste der NEUEN Nachweispflichten (mit Norm-"
            "Verweis)\n"
            "- [ ] Liste der NEUEN Pruefer-Rechte\n"
            "- [ ] Bewertungslogik-Diff (ABCD-Skalen-Aenderungen)\n"
            "- [ ] MDS-Beschluesse 2025 als Zeitleiste\n"
            "- [ ] Neue Indikatoren ambulant\n"
            "- [ ] Sanktions-Diff alt/neu\n"
            "- [ ] Uebergangsfristen-Tabelle (Pflicht x ab wann x "
            "Bestandsschutz)"
        ),
        "atlas_pflicht_ids": [
            "qpr-mdk-pruefung-anlasslos",
            "indikatorenerhebung-stationaer-nicht",
        ],
    },
]


def _now() -> datetime:
    return datetime.utcnow()


def seed_research_questions(db: Session) -> dict[str, int]:
    """Seedet die initial-Liste der Research-Fragen.

    Idempotent: vorhandene Slugs werden NICHT ueberschrieben (kuratierter
    Inhalt soll nicht nachtraeglich zurueckgerollt werden).

    Returns:
        Counter dict mit Schluesseln ``inserted`` und ``skipped``.
    """
    inserted = 0
    skipped = 0

    for spec in INITIAL_QUESTIONS:
        slug = spec["id"]
        existing = (
            db.query(ResearchQuestion).filter(ResearchQuestion.id == slug).one_or_none()
        )
        if existing is not None:
            skipped += 1
            continue

        atlas_ids = spec.get("atlas_pflicht_ids") or []
        atlas_json = json.dumps(atlas_ids, ensure_ascii=False) if atlas_ids else None

        question = ResearchQuestion(
            id=slug,
            titel=spec["titel"],
            kategorie=spec["kategorie"],
            frage=spec["frage"],
            erwartete_quellen=spec.get("erwartete_quellen"),
            akzeptanzkriterien=spec.get("akzeptanzkriterien"),
            atlas_pflicht_ids=atlas_json,
            prioritaet=spec.get("prioritaet", "p2"),
            status="offen",
            created_at=_now(),
            updated_at=_now(),
        )
        db.add(question)
        inserted += 1

    db.commit()
    return {"inserted": inserted, "skipped": skipped, "total": len(INITIAL_QUESTIONS)}


if __name__ == "__main__":
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        result = seed_research_questions(db)
        print(
            f"[seed_research_questions] inserted={result['inserted']} "
            f"skipped={result['skipped']} total={result['total']}"
        )
    finally:
        db.close()
