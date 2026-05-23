# QM-Audit Teil 1a — QB5 (Einrichtungsbezogene Qualitätsaspekte)

> Erstellt: 2026-05-23 | Autor: QM-Agent (Claude Sonnet) | Basis: `qpr_2026_teil_1a_2026_2.yaml` QB5
>
> Methodische Grundlage: 5 Prinzipien aus `docs/konzept/qm-frage-entwurf-mapping.md`  
> Vollständige Abdeckung: QB5.1 (5 Items) + QB5.2 (4 Items) + QB5.3 (6 Items) = **15 Items**

---

## 1. Item-Tabelle

> Legende Lösungsweg:  
> `BESTEHENDES_TEMPLATE:<id>` = Vorlage existiert in REGISTRY  
> `NEUES_TEMPLATE:<vorschlag>` = neue Vorlage (Spec in Abschnitt 3)  
> `MITARBEITER-LINK:<feld>` = Prüfung gegen StaffMember  
> `LEITLINIE:<standard>` = Ressource aus Leitlinien-/Expertenstandard-Bibliothek  
> `LAUFENDER-NACHWEIS` = laufender Betriebsnachweis  
> Mehrere Lösungswege möglich (kombiniert mit ` + `)

---

### QB5.1 — Internes Qualitätsmanagement und Behebung von Qualitätsdefiziten

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend + Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB5.1.1** | Werden geeignete Maßnahmen zur Identifizierung von Qualitätsdefiziten durchgeführt? | Führen Sie regelmäßige Verfahren zur Erkennung von Qualitätsproblemen durch (z. B. interne Audits, Fallbesprechungen, Kennzahlen-Auswertung)? | **Ja — schriftlich dokumentiert** → Nachweis hochladen ✓ / **Ja — im Alltag gelebte Praxis, aber noch nicht dokumentiert** → Audit-Protokoll-Vorlage erzeugen (Hinweis) / **Noch nicht eingerichtet — jetzt starten** → QM-Handbuch + Verfahrensanweisung SOP erzeugen | `BESTEHENDES_TEMPLATE:qm_handbuch` + `BESTEHENDES_TEMPLATE:verfahrensanweisung_sop` + `LAUFENDER-NACHWEIS` (Audit-Protokolle, qb5.audit_protokolle) | Binär ja/nein/t.n.z. laut YAML. Slot `qb5.qm_handbuch` + `qb5.audit_protokolle` bereits vorhanden. |
| **QB5.1.2** | Werden Expertenstandards, Leitlinien und vergleichbare Grundlagen genutzt? | Nutzen Sie anerkannte Fachgrundlagen (z. B. DNQP-Expertenstandards) in Ihrer täglichen Pflegearbeit? | **Ja — im QM-Handbuch/SOPs verankert und nachweisbar** → Nachweis hochladen ✓ / **Ja — im Alltag genutzt, aber noch nicht schriftlich belegt** → Leitlinien-Nutzungsnachweis anlegen + passende DNQP-Standards in Mappe aufnehmen / **Noch nicht systematisch — jetzt einrichten** → Leitlinien-Bibliothek öffnen + Nutzungsnachweis erzeugen | `LEITLINIE:DNQP-Expertenstandards (Dekubitus, Sturz, Schmerz, Ernährung, Kontinenz, Wundversorgung, Entlassung/Überleitung, Beziehungsgestaltung Demenz)` + `NEUES_TEMPLATE:leitlinien_nutzungsnachweis` | **Referenz-Beispiel (Prinzip 3+4).** Niemand antwortet ehrlich „Nein" — Antwortoptionen führen zur Lösung. Leitlinien-Bibliothek als Kernfeature. Detailspezifikation → Abschnitt 3. Sonderpfad → Abschnitt 4. |
| **QB5.1.3** | Werden geeignete Maßnahmen zur Behebung identifizierter Qualitätsprobleme eingeleitet? | Werden erkannte Qualitätsprobleme mit konkreten Verbesserungsmaßnahmen beantwortet? | **Ja — Maßnahmen werden schriftlich geplant und verfolgt** → Nachweis hochladen ✓ / **Ja — mündlich besprochen, aber nicht dokumentiert** → Maßnahmenevaluierungsbogen erzeugen / **Noch nicht systematisch** → QM-Handbuch (PDCA-Abschnitt) erzeugen | `BESTEHENDES_TEMPLATE:qm_handbuch` + `NEUES_TEMPLATE:massnahmen_evaluierungsbogen` + `LAUFENDER-NACHWEIS` (Audit-Protokolle) | Binär. Eng verknüpft mit QB5.1.4. Der Maßnahmenevaluierungsbogen löst BEIDE Fragen. |
| **QB5.1.4** | Werden die Maßnahmen evaluiert? | Wird regelmäßig überprüft, ob eingeleitete Verbesserungsmaßnahmen auch wirklich gewirkt haben? | **Ja — Wirkung geprüft und schriftlich festgehalten** → Nachweis hochladen ✓ / **Maßnahmen werden durchgeführt, aber Wirksamkeit noch nicht systematisch geprüft** → Maßnahmenevaluierungsbogen erzeugen (Hinweis-Status) / **Noch kein Evaluierungsverfahren vorhanden** → Bogen erzeugen + Verfahrensanweisung SOP anlegen | `NEUES_TEMPLATE:massnahmen_evaluierungsbogen` + `BESTEHENDES_TEMPLATE:verfahrensanweisung_sop` | **Referenz-Beispiel (Prinzip 2).** Neue Vorlage erforderlich — keine passende in REGISTRY. Detailspezifikation → Abschnitt 3. YAML-Kommentar vermerkt Wortlaut-Abweichung (Quelle). |
| **QB5.1.5** | Sind die Mitarbeiter in die Verfahren einbezogen? | Kennen Ihre Mitarbeitenden die QM-Verfahren und werden sie aktiv darin einbezogen (z. B. Teambesprechungen, Fallbesprechungen)? | **Ja — Einbeziehung ist dokumentiert (z. B. Protokolle, Unterschriften)** → Nachweis hochladen ✓ / **Im Alltag ja, aber kein schriftlicher Beleg** → Besprechungsprotokoll-Vorlage erzeugen / **Noch nicht geregelt** → Einarbeitungskonzept + Fortbildungsplan erzeugen | `BESTEHENDES_TEMPLATE:einarbeitungskonzept` + `BESTEHENDES_TEMPLATE:fortbildungsplan` + `LAUFENDER-NACHWEIS` (Besprechungsprotokolle — kein eigener Slot, Upload-Hinweis) | Binär. Evidenz: Fachgespräch mit Mitarbeitern + QM-Dokumente. Besprechungsprotokoll existiert noch nicht als Vorlage — niedriger Aufwand, hoher Nutzen. |

---

### QB5.2 — Hygiene

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend + Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB5.2.1** | Liegen Verfahrensanweisungen für die Basishygiene und für risikobasierte Maßnahmen vor? | Haben Sie schriftliche Hygiene-Verfahrensanweisungen, die sowohl die Basishygiene (z. B. Händedesinfektion) als auch risikoabhängige Maßnahmen (z. B. MRSA, Katheter) regeln? | **Ja — aktueller Hygieneplan und Desinfektionsplan vorhanden und freigegeben** → Nachweis hochladen ✓ / **Teilweise — Grundregeln vorhanden, risikobasierte Anweisungen fehlen noch** → Hygieneplan + Desinfektionsplan erzeugen / **Noch nicht vorhanden** → Beide Vorlagen jetzt erzeugen | `BESTEHENDES_TEMPLATE:hygieneplan` + `BESTEHENDES_TEMPLATE:desinfektionsplan` | Binär. Direkte Lösung über zwei vorhandene hochwertige Vorlagen. Slots `qb5.hygieneplan` + `qb5.desinfektionsplan`. |
| **QB5.2.2** | Sind die Inhalte konform mit den gesetzlichen Anforderungen und den KRINKO-Empfehlungen (RKI)? | Sind Ihre Hygieneunterlagen auf dem aktuellen Stand der KRINKO-Empfehlungen des Robert Koch-Instituts und entsprechen den gesetzlichen Vorgaben nach § 36 IfSG? | **Ja — Hygieneplan ist aktuell und enthält KRINKO-Bezug** → Konformitätsnachweis hochladen ✓ / **Nicht sicher — letzter Stand unklar** → Hygieneplan neu erzeugen + KRINKO-Empfehlungen als Leitlinie prüfen / **Nein — Überarbeitung notwendig** → Hygieneplan erzeugen + KRINKO-Leitlinie in Mappe übernehmen | `BESTEHENDES_TEMPLATE:hygieneplan` + `LEITLINIE:KRINKO-Empfehlungen RKI (aktuelle Fassungen: Händehygiene, Flächendesinfektion, MRSA, Aufbereitung von Medizinprodukten)` | Binär. KRINKO = fachlicher Maßstab laut YAML. Leitlinien-Bibliothek liefert konkrete RKI-Verweise/Links. |
| **QB5.2.3** | Stehen die notwendigen Hilfsmittel zur Verfügung (Desinfektionsmittel, PSA usw.)? | Stehen allen Mitarbeitenden im Einsatz ausreichend Desinfektionsmittel und persönliche Schutzausrüstung (Handschuhe, Schürzen, Masken) zur Verfügung? | **Ja — Bevorratung und Ausgabe sind geregelt und nachweisbar** → Nachweis hochladen ✓ / **Vorhanden, aber keine systematische Dokumentation der Ausgabe** → Desinfektionsplan als Materialdokumentation erzeugen / **Lücken festgestellt** → Desinfektionsplan + Checkliste Materialbedarf erzeugen | `BESTEHENDES_TEMPLATE:desinfektionsplan` + `NEUES_TEMPLATE:psa_materialliste` | Binär. Evidenz per Begehung — kein rein dokumentarischer Nachweis möglich; PSA-Materialliste als leichtgewichtige neue Vorlage (Prio: niedrig, Desinfektionsplan deckt Grundbedarf). YAML: Erläuterungstext fehlt in Quelle. |
| **QB5.2.4** | Werden die Verfahrensweisen regelmäßig überprüft? | Werden Ihre Hygienepläne und -abläufe regelmäßig (mindestens jährlich) überprüft und bei Bedarf aktualisiert? | **Ja — Überprüfungsnachweis und Revisionsdatum vorhanden** → Nachweis hochladen ✓ / **Revision erfolgt, aber kein schriftlicher Nachweis** → Hygienebegehungs-Protokoll hochladen + Revisionsdatum im Hygieneplan setzen / **Noch nicht systematisch** → Hygieneplan mit Revisionsdatum erzeugen + Begehungsprotokoll anlegen | `BESTEHENDES_TEMPLATE:hygieneplan` + `LAUFENDER-NACHWEIS` (Hygienebegehungs-/Kontrollprotokolle, qb5.hygiene_begehung) | Binär. Der `qb5.hygiene_begehung`-Slot akzeptiert Upload echte Begehungsprotokolle. Kein Generator vorhanden — niedriger Prioritätsgenerator könnte ergänzt werden. |

---

### QB5.3 — Qualifikation und Aufgabenwahrnehmung der verantwortlichen Pflegefachperson

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend + Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB5.3.1** | Verfügen die Leitungskräfte über die notwendige Qualifikation und Erfahrung (inkl. Fachbereichsleitung bei Spezialisierung)? | Erfüllt Ihre Pflegedienstleitung (und ggf. Fachbereichsleitung) die gesetzlich geforderten Qualifikations- und Erfahrungsvoraussetzungen nach § 71 Abs. 3 SGB XI? | **Ja — Qualifikation ist in den Mitarbeiterdaten hinterlegt und nachgewiesen** → System-Check liefert Bestätigung ✓ / **Qualifikation vorhanden, aber noch nicht im System hinterlegt** → Mitarbeiterprofil ergänzen + Qualifikationsnachweise hochladen / **Qualifikation unvollständig oder unklar** → Stellenbeschreibung Leitung erzeugen + Weiterbildungsplan erstellen | `MITARBEITER-LINK:functions=["leitung","stellv_leitung"], primary_qualification, weiterbildung_ue≥460, qualification_date` + `BESTEHENDES_TEMPLATE:stellenbeschreibung` + `BESTEHENDES_TEMPLATE:qualifikationsmatrix` + `BESTEHENDES_TEMPLATE:organigramm` | **Referenz-Beispiel (Prinzip 5).** Automatischer Abgleich gegen StaffMember. Prüflogik: mind. 1 aktiver Mitarbeiter mit function `leitung`, `primary_qualification` enthält anerkannten Abschluss (Gesundheits-/Krankenpfleger, Altenpfleger etc.), `weiterbildung_ue` ≥ 460 UE (§ 71 Abs. 3 SGB XI), und ≥ 2 Jahre Berufserfahrung in den letzten 8 Jahren (via `employment_date`/`qualification_date`). Detailspezifikation → Abschnitt 4. |
| **QB5.3.2** | Ist die verantwortliche Pflegefachperson sozialversicherungspflichtig beschäftigt? | Ist Ihre verantwortliche Pflegefachperson (PDL) in einem sozialversicherungspflichtigen Beschäftigungsverhältnis tätig? | **Ja — Arbeitsvertrag und SV-Nachweis vorhanden** → Nachweis hochladen ✓ / **Vorhanden, aber Unterlagen nicht in der Mappe** → Personalakte-Upload-Hinweis + Bestellungsurkunden-Slot befüllen / **Unklar** → Stellenbeschreibung erzeugen + Organigramm prüfen | `LAUFENDER-NACHWEIS` (qb5.personalakten_quali + qb5.bestellung_leitung) + `MITARBEITER-LINK:functions=["leitung"]` + `BESTEHENDES_TEMPLATE:stellenbeschreibung` | Binär. Reiner Nachweisnachweis (Arbeitsvertrag). Mitarbeiter-Link ergänzt um Hinweis, ob Leitung im Stamm hinterlegt. |
| **QB5.3.3** | Ist die Stellvertretung sozialversicherungspflichtig beschäftigt? | Ist die Stellvertretung der Pflegedienstleitung in einem sozialversicherungspflichtigen Beschäftigungsverhältnis angestellt? | **Ja — Nachweis liegt vor** → Nachweis hochladen ✓ / **Stellvertretung nicht formal geregelt** → Organigramm + Stellenbeschreibung Stellvertretung erzeugen + Vertretungsregelung hinterlegen | `MITARBEITER-LINK:functions=["stellv_leitung"]` + `LAUFENDER-NACHWEIS` (qb5.vertretungsregelung + qb5.personalakten_quali) + `BESTEHENDES_TEMPLATE:organigramm` + `BESTEHENDES_TEMPLATE:stellenbeschreibung` | Binär. System prüft automatisch: Gibt es einen aktiven StaffMember mit function `stellv_leitung`? Wenn nein → Warnung. |
| **QB5.3.4** | Steht der verantwortlichen Pflegefachperson genügend Zeit für ihre Aufgaben zur Verfügung (bezogen auf die Dienstgröße)? | Hat die Pflegedienstleitung ausreichend Arbeitszeit für ihre Leitungsaufgaben — also nicht nur für die direkte Pflege, sondern auch für Planung, Organisation und QM? | **Ja — Leitungszeit ist explizit im Dienstplan ausgewiesen** → Dienst-/Tourenplan hochladen ✓ / **Leitung übernimmt auch viele Pflegetouren — Leitungsanteil ist niedrig** → Dienstplan erzeugen und Leitungszeit dokumentieren / **Keine klare Trennung zwischen Leitungs- und Pflegearbeit** → Organigramm + Stellenbeschreibung erzeugen | `BESTEHENDES_TEMPLATE:dienst_tourenplan` + `BESTEHENDES_TEMPLATE:organigramm` + `BESTEHENDES_TEMPLATE:stellenbeschreibung` + `LAUFENDER-NACHWEIS` (qb5.dienst_tourenplan) | Binär. Keine festen Stundenobergrenzen laut YAML — Beurteilung durch Größenbeurteilung. YAML-Hinweis: Stundenangaben + Anzahl Beschäftigte/Personen im Fachgespräch. |
| **QB5.3.5** | Erfolgen Planung, Durchführung und Evaluation der Pflegeprozesse fachgerecht? | Werden die Pflegeprozesse Ihrer Klienten (Planung, Durchführung, Wirkungskontrolle) systematisch und fachgerecht gestaltet? | **Ja — Pflegeprozesse sind strukturiert und regelmäßig evaluiert** → Nachweis hochladen ✓ / **Planung vorhanden, aber Evaluation lückenhaft** → Maßnahmenevaluierungsbogen erzeugen / **Pflegeplanung noch nicht einheitlich geregelt** → Verfahrensanweisung SOP Pflegeprozess erzeugen | `NEUES_TEMPLATE:massnahmen_evaluierungsbogen` + `BESTEHENDES_TEMPLATE:verfahrensanweisung_sop` + `LEITLINIE:DNQP-Expertenstandards (alle 8 Standards — Bezug zur Pflegeprozessqualität)` | Binär. Evidenz: Beobachtungen aus personenbezogener Prüfung + Fachgespräch. Querverbindung zu QB5.1.4 (Evaluation). |
| **QB5.3.6** | Ist die Dienstplanung am Pflegebedarf und an den Qualifikationsanforderungen ausgerichtet? | Wird beim Erstellen des Dienstplans darauf geachtet, dass immer die richtigen Qualifikationen (Fachkraft/Hilfskraft) zu den richtigen Einsätzen eingeplant werden? | **Ja — qualifikationsgerechte Besetzung ist im Dienstplan erkennbar dokumentiert** → Dienst-/Tourenplan hochladen ✓ / **Im Alltag korrekt geplant, aber nicht explizit im Dienstplan vermerkt** → Dienst-/Tourenplan mit Qualifikationsspalte erzeugen / **Noch keine systematische Qualifikationsplanung** → Qualifikationsmatrix + Dienstplan erzeugen | `BESTEHENDES_TEMPLATE:dienst_tourenplan` + `BESTEHENDES_TEMPLATE:qualifikationsmatrix` + `MITARBEITER-LINK:functions (alle Rollen), primary_qualification` | Binär. Eng verknüpft mit QB5.3.1. Mitarbeiter-Link ermöglicht automatischen Check, ob genug Fachkräfte für geplante Touren vorgesehen. |

---

## 2. Doppelfragen — Aufteilung

Folgende Items enthalten latente Mehrfachaspekte (wurden aber in der Quelldatei bereits als Einzelfragen formuliert). Trotzdem bestehen strukturelle Doppellasten:

### QB5.3.1 — Qualifikation UND Erfahrung (UND Fachbereichsleitung bei Spezialisierung)

**Problem:** Die Frage enthält drei prüfbare Sachverhalte:
1. Qualifikationsnachweis (Ausbildung/Abschluss)
2. Berufserfahrung (2 von 8 Jahren)
3. Fachbereichsleitung bei AKI/pHKP-Spezialisierung (§ 132a Abs. 1 / § 132l Abs. 1 SGB V)

**Empfehlung:** Im System als eine Frage belassen (entspricht dem MD-Prüfbogen), aber die **Antwortlogik** in drei Teilprüfungen aufgliedern:

| Teilprüfung | Datenquelle |
|---|---|
| 1. Qualifikationsnachweis | `StaffMember.primary_qualification` |
| 2. Berufserfahrung ≥ 2 J. in 8 J. | `StaffMember.employment_date` / `StaffMember.qualification_date` |
| 3. Spezialisierungs-Check AKI/pHKP | Org-Stammdaten: `pruefteil`-Flag + dediziertes Feld `spezialisierung` |

Das System kann differenzierte Warnung ausgeben:  
`"Qualifikation hinterlegt ✓ — Weiterbildungsstunden fehlen (hinterlegt: 280 UE, erforderlich: 460 UE). Bitte ergänzen."`

### QB5.2.1 — Basishydgiene UND risikobasierte Maßnahmen

**Problem:** Eine Frage, zwei Dokumenttypen (allgemeiner Hygieneplan vs. risikobasierte SOP z. B. MRSA). Im Prüfbogen korrekt als eine Frage; im System aber zwei Vorlagen als Lösung.

**Empfehlung:** Im Check eine Frage, aber zwei Lösungs-Buttons:  
1. „Hygieneplan (Basis) erzeugen"  
2. „SOP Risikohygiene (z. B. MRSA) erzeugen" (via `verfahrensanweisung_sop` mit Vorausfüllung Thema = „MRSA-Management")

---

## 3. Lücken und neue Vorlagen

### 3.1 Maßnahmenevaluierungsbogen (`massnahmen_evaluierungsbogen`)

**Ist-Problem:** QB5.1.4 fragt nach der Evaluation von Maßnahmen — keine passende Vorlage in der Registry. Das QM-Handbuch hat einen PDCA-Abschnitt, aber kein operatives Formular, das den Dienst bei der laufenden Wirksamkeitsprüfung unterstützt.

| Feld | Beschreibung |
|---|---|
| **Name** | Maßnahmenevaluierungsbogen / Wirksamkeitsnachweisbogen |
| **Template-ID** | `massnahmen_evaluierungsbogen` |
| **doc_type** | `sonstiges` |
| **qb_key** | `QB5` |
| **classification** | `TEMPLATE` |
| **type_label** | `Nachweis / Maßnahmenevaluation` |
| **Normgrundlage** | QB5.1.4 QPR 2026; § 113 SGB XI (Qualitätssicherung); PDCA-Zyklus (DIN EN ISO 9001 Grundprinzip) |
| **Zweck** | Operatives Einzelformular: Je erkanntes Qualitätsproblem eine Zeile/Sektion — von der Maßnahmendefinition bis zur Wirksamkeitsprüfung. Ersetzt loses Notizbuch und macht den PDCA-Zyklus prüfbar nachvollziehbar. |

**Felder des Bogens:**

1. **Kopfblock (Lenkung):** Org-Name, Datum der Erstellung, Verantwortliche Person, Dokument-Version
2. **Maßnahmentabelle** (eine Zeile je Maßnahme):
   - Lfd. Nr.
   - Erkanntes Qualitätsproblem / Auslöser (Freitext, z. B. „Sturz-Häufung Woche 12")
   - Quelle (Audit / Beschwerdeeingang / CIRS / Fallbesprechung / Prüfergebnis)
   - Definierte Maßnahme (Freitext)
   - Verantwortliche Person (Freitext)
   - Geplantes Umsetzungsdatum
   - Tatsächliches Umsetzungsdatum
   - Evaluationsdatum (= wann wird Wirkung geprüft)
   - Ergebnis der Evaluation (Freitext: „Wirkung eingetreten" / „Wirkung nicht eingetreten — neue Maßnahme unter Nr. X")
   - Status (Offen / In Bearbeitung / Abgeschlossen / Wiedervorlage)
   - Unterschrift Leitung
3. **Fußblock:** Hinweis auf Revisionspflicht + Querverweise auf CIRS-Meldebogen und QM-Handbuch

**Slot-Empfehlung:** Neuer Slot `qb5.massnahmen_evaluation` (oder in `qb5.audit_protokolle` integrieren — fachlich eigenständiger, eigener Slot bevorzugt)

**Verknüpfte item_codes:** QB5.1.3, QB5.1.4, QB5.3.5

---

### 3.2 Leitlinien-/Expertenstandard-Nutzungsnachweis (`leitlinien_nutzungsnachweis`)

**Ist-Problem:** QB5.1.2 fragt nach der Nutzung von Expertenstandards. Es gibt keine Möglichkeit, dies zu belegen außer einem allgemeinen Verweis im QM-Handbuch. Die Leitlinien-Bibliothek (Prinzip 4 der Mapping-Konzeption) ist noch nicht implementiert. Zwei komplementäre Dinge fehlen:

1. **Leitlinien-Bibliothek:** Kuratierte Ressource-Sammlung mit Verknüpfungsfunktion „in Mappe übernehmen"
2. **Nutzungsnachweis-Dokument:** Formales Dokument, das zeigt, welche Standards wie im Dienst umgesetzt werden

#### 3.2a Leitlinien-/Nutzungsnachweis (Vorlage)

| Feld | Beschreibung |
|---|---|
| **Name** | Nachweis Nutzung von Expertenstandards und Leitlinien |
| **Template-ID** | `leitlinien_nutzungsnachweis` |
| **doc_type** | `sonstiges` |
| **qb_key** | `QB5` |
| **classification** | `HYBRID` (KI erzeugt Umsetzungsbeschreibung je Standard, Template liefert Tabellengerüst) |
| **type_label** | `Nachweis / Expertenstandards` |
| **Normgrundlage** | QB5.1.2 QPR 2026; § 113 Abs. 1a SGB XI (Expertenstandards als verbindliche Standards) |
| **Zweck** | Zeigt dem MD-Prüfer: Welche Standards kennt der Dienst, seit wann sind sie eingeführt, wie werden sie angewendet und durch welche konkreten Dokumente/Nachweise belegt. |

**Felder des Dokuments:**

1. **Kopfblock (Lenkung):** Org-Name, Datum der letzten Überprüfung, verantwortliche Person (QMB oder PDL)
2. **Tabelle je Expertenstandard** (8 DNQP-Standards + ggf. weitere):

   | Standard | Einführungsdatum | Interne Umsetzung (Freitext) | Schulung durchgeführt (Datum) | Nachweisdokument in der Mappe |
   |---|---|---|---|---|
   | DNQP Dekubitus (aktuell: 2017, Aktualisierung 2022) | | | | |
   | DNQP Sturzprophylaxe (2013, Aktualisierung 2019) | | | | |
   | DNQP Schmerzmanagement akute/prozedurale Schmerzen (2011/2020) | | | | |
   | DNQP Schmerzmanagement chronische Schmerzen (2015/2020) | | | | |
   | DNQP Ernährungsmanagement (2010/2017) | | | | |
   | DNQP Kontinenzförderung (2006/2014) | | | | |
   | DNQP Wundversorgung (2015/2019) | | | | |
   | DNQP Entlassungsmanagement (2009/2019) | | | | |
   | DNQP Beziehungsgestaltung bei Demenz (2018/2023) | | | | |

3. **KI-Abschnitt:** Kurze Beschreibung der dienstspezifischen Umsetzungsweise (aus `individuelle_prozesse`-Eingabe geformt) — optional
4. **Unterschrift PDL/QMB + Datum**

**Slot-Empfehlung:** Neuer Slot `qb5.leitlinien_nachweis`

**Verknüpfte item_codes:** QB5.1.2

#### 3.2b Leitlinien-Bibliothek (Feature-Spec, kein Template)

Die Bibliothek ist kein generiertes Dokument, sondern eine Systemfunktion. Sie stellt folgende Ressourcen bereit:

| Standard | Ressource-Typ | Lizenz-Hinweis |
|---|---|---|
| DNQP-Expertenstandards (alle 8) | Link + Zusammenfassung (DNQP-Volltext kostenpflichtig) | Verweis auf DNQP-Bestellseite; Kurzüberblick QPR-eigen |
| KRINKO-Empfehlungen (RKI) | Link zur RKI-Website (kostenlos) | CC-lizenziert, verlinkbar |
| BAuA-Gefährdungsbeurteilung Pflege | Link (kostenlos) | Verlinkbar |
| AWMF-Leitlinien (ausgewählte, z. B. chronische Wunden) | Link (kostenlos, AWMF-Register) | Verlinkbar |
| Rahmenempfehlungen § 132a SGB V (für AKI/pHKP) | Link (GKV-Spitzenverband) | Verlinkbar |

**Aktion je Ressource:** „In Mappe übernehmen" → erzeugt Eintrag im `leitlinien_nutzungsnachweis`-Dokument mit Vorausfüllung.

---

### 3.3 PSA-Materialliste / Hygienebedarfsliste (`psa_materialliste`)

**Ist-Problem:** QB5.2.3 fragt nach verfügbaren Hilfsmitteln. Kein Dokument in der Registry deckt die Bedarfsdokumentation ab.

| Feld | Beschreibung |
|---|---|
| **Name** | PSA-Checkliste / Hygienematerialbedarfsliste |
| **Template-ID** | `psa_materialliste` |
| **doc_type** | `sonstiges` |
| **qb_key** | `QB5` |
| **classification** | `TEMPLATE` |
| **type_label** | `Checkliste / PSA und Hygienematerial` |
| **Normgrundlage** | QB5.2.3 QPR 2026; § 36 IfSG; TRBA 250 (Biologische Arbeitsstoffe Gesundheitswesen) |
| **Zweck** | Checkliste zur regelmäßigen Kontrolle der Verfügbarkeit und des ordnungsgemäßen Zustands von PSA und Hygienemitteln. Zeigt dem MD: Materialbeschaffung ist geregelt, kein Ad-hoc-Betrieb. |

**Priorität:** Niedrig (Desinfektionsplan deckt grundlegenden Nachweis ab; PSA-Liste ergänzt als optionale Vertiefung).

---

### 3.4 Besprechungsprotokoll (`besprechungsprotokoll`)

**Ist-Problem:** QB5.1.5 (Mitarbeiter in QM-Verfahren einbezogen) und QB5.1.1/5.1.3 (Qualitätsmeetings) haben keinen leichtgewichtigen Protokoll-Generator. Der CIRS-Meldebogen ist zu spezifisch, Audit-Protokolle zu formal.

| Feld | Beschreibung |
|---|---|
| **Name** | Team- und Fallbesprechungsprotokoll |
| **Template-ID** | `besprechungsprotokoll` |
| **doc_type** | `sonstiges` |
| **qb_key** | `QB5` |
| **classification** | `TEMPLATE` |
| **type_label** | `Protokoll / Teambesprechung` |
| **Normgrundlage** | QB5.1.1, QB5.1.5 QPR 2026 |
| **Felder** | Datum, Besprechungstyp (Teambesprechung/Fallbesprechung/Qualitätszirkel), Teilnehmerliste mit Unterschriften, Tagesordnungspunkte, Beschlüsse/Maßnahmen mit Verantwortlichen und Terminen, nächster Besprechungstermin |
| **Priorität** | Mittel |

---

## 4. Sonderpfade

### 4a. Alle Fragen mit MITARBEITER-LINK

| item_code | Frage | Geprüfte StaffMember-Felder | Prüflogik | Warnung wenn |
|---|---|---|---|---|
| **QB5.3.1** | Qualifikation + Erfahrung Leitungskräfte | `functions` ∋ `"leitung"`, `primary_qualification`, `weiterbildung_ue`, `qualification_date`, `employment_date`, `is_active`, `deleted_at` | Mind. 1 aktiver MA mit function `leitung`; `primary_qualification` gesetzt (nicht None/leer); `weiterbildung_ue` ≥ 460 (§ 71 Abs. 3 SGB XI); Berufserfahrung ≥ 2 Jahre (ableitbar aus `employment_date` oder `qualification_date`). Zusatz bei AKI/pHKP-Diensten: `additional_qualifications` enthält Fachbereichsleitung-Qualifikation | Kein Leitung-MA hinterlegt / `weiterbildung_ue` < 460 / `primary_qualification` fehlt → rote Warnung + Link „Mitarbeiterprofil ergänzen" |
| **QB5.3.2** | Sozialversicherungspflichtige Beschäftigung PDL | `functions` ∋ `"leitung"`, `is_active` | Prüft nur, ob Leitung im Stamm vorhanden → indirekter Check; SV-Nachweis ist Dokument (kein MA-Datenfeld) | Kein Leitung-MA → Warnung „Pflegedienstleitung nicht im Mitarbeiterstamm hinterlegt — Qualifikationsnachweis-Upload erforderlich" |
| **QB5.3.3** | Sozialversicherungspflichtige Beschäftigung Stellvertretung | `functions` ∋ `"stellv_leitung"`, `is_active` | Prüft, ob mind. 1 aktiver MA mit function `stellv_leitung` vorhanden | Keine Stellvertretung hinterlegt → Warnung „Stellvertretungsregelung fehlt — bitte Stellvertretung im Mitarbeiterstamm anlegen und Vertretungsregelung hochladen" |
| **QB5.3.6** | Dienstplanung qualifikationsgerecht | `functions` (alle Rollen), `primary_qualification`, `is_active` | Ermittelt Anzahl Pflegefachkräfte vs. Pflegehilfskräfte → Verhältnis-Check gegen § 71 Abs. 1 SGB XI (im ambulanten Bereich mind. Fachkraft je Tour für SGB V-Leistungen). Warnung wenn keine aktiven Fachkräfte (function `pflegefachkraft` oder `leitung`) vorhanden | Keine Pflegefachkräfte im aktiven Stamm → kritische Warnung |

**Technischer Umsetzungsweg:** Neuer Service `app/services/staff_qualification_check.py`:

```python
def check_leitung_qualifikation(org_id: int, db: Session) -> QualifikationsCheckResult:
    """Prüft QB5.3.1 gegen den Mitarbeiterstamm.
    
    Gibt zurück: status ("ok"|"warnung"|"fehlt"), details (Liste von Warnungen),
    leitung_members (gefundene Leitungskräfte mit Qualifikationsstatus).
    """
    members = db.query(StaffMember).filter(
        StaffMember.org_id == org_id,
        StaffMember.is_active == True,
        StaffMember.deleted_at.is_(None),
    ).all()
    
    leitungen = [m for m in members if "leitung" in (m.functions or [])]
    # ... Prüflogik gegen weiterbildung_ue, primary_qualification etc.
```

---

### 4b. Alle Fragen mit LEITLINIE

| item_code | Frage | Relevante Leitlinien / Expertenstandards | Empfohlene Darstellung in QPR |
|---|---|---|---|
| **QB5.1.2** | Nutzung Expertenstandards und Leitlinien | **DNQP-Expertenstandards (alle 8, jeweils aktuelle Auflage):** (1) Dekubitusprob­phylaxe (2017/Aktualisierung 2022), (2) Entlassungsmanagement (2009/2019), (3) Schmerzmanagement akut (2011/2020), (4) Schmerzmanagement chronisch (2015/2020), (5) Sturzprophylaxe (2013/2019), (6) Kontinenzförderung (2006/2014), (7) Ernährungsmanagement (2010/2017), (8) Pflege von Menschen mit chronischen Wunden (2015/2019), (9) Beziehungsgestaltung Demenz (2018/2023) | Leitlinien-Bibliothek: je Standard ein Info-Panel mit Kurzbeschreibung, Erscheinungsjahr, Link (oder QPR-Kurzüberblick wenn kein Volltext-Lizenzrecht) + Button „In Mappe übernehmen" → befüllt `leitlinien_nutzungsnachweis` |
| **QB5.2.2** | Konformität KRINKO-Empfehlungen | **RKI/KRINKO-Empfehlungen:** Händehygiene (2016), Flächenreinigung/-desinfektion (2004/aktuell), Aufbereitung von Medizinprodukten (2012/2023), MRSA in Einrichtungen des Gesundheitswesens (2014), Schutzmaßnahmen bei Ausbrüchen (situativ) | Link direkt zur RKI-KRINKO-Seite (kostenlos); Button „Hygieneplan auf KRINKO-Aktualität prüfen" → öffnet Hygieneplan-Generator mit KRINKO-Jahrestags-Hinweis |
| **QB5.2.4** | Regelmäßige Überprüfung Hygieneabläufe | **KRINKO-Empfehlungen** (s. QB5.2.2) | Hinweis auf reguläre Revisionsfrequenz (mind. jährlich) im Hygieneplan-Template. Revisionsdatum im Dokument als Pflichtfeld. |
| **QB5.3.5** | Pflegeprozesse fachgerecht | **DNQP-Expertenstandards** (alle 8 — direkte Relevanz für die Pflegeprozessqualität), ergänzend: **Rahmenempfehlungen SGB V § 132a** (bei AKI/pHKP-Diensten) | Verknüpfung mit QB5.1.2-Bibliothek; verfahrensanweisung_sop-Generator mit Vorausfüllung des fachlich passenden Standards je Thema |

---

## Zusammenfassung

**Auditierte Items:** 15 (QB5.1: 5, QB5.2: 4, QB5.3: 6)

**Befund nach Lösungsweg:**

| Typ | Anzahl Items | Items |
|---|---|---|
| Vollständig durch bestehende Templates lösbar | 6 | QB5.1.1, QB5.1.3, QB5.2.1, QB5.2.2, QB5.3.4, QB5.3.6 |
| Bestehende Templates + neue Vorlage nötig | 4 | QB5.1.4, QB5.2.3, QB5.3.1, QB5.3.5 |
| Leitlinien-Bibliothek erforderlich | 3 | QB5.1.2, QB5.2.2, QB5.3.5 |
| Mitarbeiter-Link erforderlich | 4 | QB5.3.1, QB5.3.2, QB5.3.3, QB5.3.6 |
| Laufende Nachweise (kein Generator, Upload) | 5 | QB5.1.5, QB5.2.4, QB5.3.2, QB5.3.3, QB5.3.4 |

**Neue Vorlagen (priorisiert):**

| Prio | Template-ID | Auslösende Frage(n) | Aufwand |
|---|---|---|---|
| **Hoch** | `massnahmen_evaluierungsbogen` | QB5.1.3, QB5.1.4, QB5.3.5 | Mittel (TEMPLATE, kein KI) |
| **Hoch** | `leitlinien_nutzungsnachweis` | QB5.1.2 | Mittel (HYBRID) |
| **Mittel** | `besprechungsprotokoll` | QB5.1.1, QB5.1.5 | Gering (TEMPLATE) |
| **Niedrig** | `psa_materialliste` | QB5.2.3 | Gering (TEMPLATE) |

**Systemfunktionen (über Template-Registry hinaus):**

1. **Leitlinien-Bibliothek** (Prinzip 4): Kuratierte DNQP/KRINKO-Ressourcen mit „In Mappe übernehmen"-Funktion → Kernfeature für QB5.1.2
2. **Mitarbeiter-Qualifikations-Check-Service** (Prinzip 5): `staff_qualification_check.py` für QB5.3.1 (Weiterbildungs-UE, Berufserfahrung), QB5.3.2/5.3.3 (Funktionsbesetzung), QB5.3.6 (Fachkraftquote)
3. **Antwortoptionen-Redesign** (Prinzip 3): Alle 15 Items sind mit nicht-belastenden Dreier-Optionen (Ja/Im-Alltag-ja-aber/Noch-nicht) und zugehöriger Handlung konzipiert — kein „nacktes Nein" mehr

**Doppelfragen-Feststellungen:** 2 (QB5.3.1, QB5.2.1) — beide mit konkreten Auflösungsempfehlungen (Teilprüfungen in der Antwortlogik statt Fragen-Splitting, da MD-Prüfbogen-konform)

**Alle 15 Items haben mindestens einen Lösungsweg** — keine offenen Lücken ohne Lösung.
