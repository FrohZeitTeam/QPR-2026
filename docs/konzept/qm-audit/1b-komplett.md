# QM-Audit — QPR Teil 1b (QB1, QB2, QB3) — Vollständig

> Erstellt: 2026-05-23 | Grundlage: qpr_2026_teil_1b_2026_2.yaml, 5 Prinzipien (qm-frage-entwurf-mapping.md),
> document_generator.py, mappe_slots.py, doc_requirements.py, staff_member.py

---

## 1. Fragen-Audit (Tabelle)

### QB1 — Unabhängig und abhängig von vereinbarten Leistungen zu prüfende Aspekte

#### QB1.1 Aufnahmemanagement

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB1.1.1 | Ist ein strukturiertes Vorgehen bei der Informationssammlung mit anschließender Planung/Vereinbarung erkennbar? Wurden individuelle Einschränkungen, Ressourcen und Fähigkeiten erfasst? | Nutzen Sie bei einer Neuaufnahme ein strukturiertes Aufnahmeformular, das Einschränkungen, Ressourcen und Fähigkeiten der betreuten Person erfasst? | **Ja — Aufnahmebogen liegt vor und wird genutzt** → Entwurf in Mappe prüfen / freigeben. **Im Alltag ja, aber nicht schriftlich hinterlegt** → BESTEHENDES_TEMPLATE:aufnahmebogen erzeugen. **Noch nicht — jetzt einrichten** → BESTEHENDES_TEMPLATE:aufnahmebogen + BESTEHENDES_TEMPLATE:pflegeanamnese erzeugen. | BESTEHENDES_TEMPLATE:aufnahmebogen / BESTEHENDES_TEMPLATE:pflegeanamnese | **Doppelfrage** (Vorgehen + Inhalte) → in QB1.1.1a und QB1.1.1b aufgeteilt (s. Abschnitt 2). Nur relevant, wenn Neuaufnahme oder stationärer Krankenhausaufenthalt in letzten 6 Monaten. |
| QB1.1.2 | Wurden die versorgte Person bzw. An- und Zugehörige (inkl. Bevollmächtigte) zu ihrer Sichtweise bei Informationssammlung und Planung befragt? | Wurden die betreute Person und ihre Angehörigen bei der Aufnahme nach ihren Wünschen und Bedürfnissen gefragt, und sind ihre Antworten in die Betreuungsplanung eingeflossen? | **Ja — Wünsche sind schriftlich erfasst und in der Planung** → BESTEHENDES_TEMPLATE:pflegeanamnese prüfen. **Ja, aber nur mündlich — nicht dokumentiert** → BESTEHENDES_TEMPLATE:pflegeanamnese erzeugen. **Noch nicht umgesetzt** → BESTEHENDES_TEMPLATE:pflegeanamnese + BESTEHENDES_TEMPLATE:aufnahmebogen erzeugen. | BESTEHENDES_TEMPLATE:aufnahmebogen / BESTEHENDES_TEMPLATE:pflegeanamnese / LAUFENDER-NACHWEIS (Betreuungsdokumentation) | Bewertungsrelevant: einzelne fehlende Infos = B, wenn nachvollziehbar angemessen reagiert. |

#### QB1.2 Erfassung von und Reaktion auf Risiken und Gefahren

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB1.2.1 | Wurden offenkundige Risiken und Gefahren in der Betreuungssituation erkannt? | Werden offensichtliche Risiken (gesundheitlich, verhaltensbedingt oder in der häuslichen Umgebung) bei der Betreuung wahrgenommen und notiert? | **Ja — Risiken werden wahrgenommen und dokumentiert** → BESTEHENDES_TEMPLATE:risikoassessment_bogen prüfen. **Wahrgenommen, aber nicht schriftlich festgehalten** → BESTEHENDES_TEMPLATE:risikoassessment_bogen erzeugen. **Noch kein strukturiertes Vorgehen** → BESTEHENDES_TEMPLATE:risikoassessment_bogen erzeugen. | BESTEHENDES_TEMPLATE:risikoassessment_bogen / LAUFENDER-NACHWEIS (Betreuungsdokumentation) | "Offenkundig" = ohne gesonderte Assessment-Schritte wahrnehmbar. C-Bewertung, wenn Risiken nicht erkannt und nicht berücksichtigt. |
| QB1.2.2 | Wurden vorliegende Risiken und Gefahren bei der Betreuungs- bzw. Maßnahmenplanung berücksichtigt? | Werden erkannte Risiken und Gefahren in die Betreuungsplanung aufgenommen und dort als Maßnahmen beschrieben? | **Ja — Risiken sind in der Planung abgebildet** → BESTEHENDES_TEMPLATE:pflegeplanung prüfen. **Risiken bekannt, aber nicht in der Planung** → BESTEHENDES_TEMPLATE:pflegeplanung erzeugen. **Noch keine strukturierte Planung** → BESTEHENDES_TEMPLATE:pflegeplanung + BESTEHENDES_TEMPLATE:risikoassessment_bogen erzeugen. | BESTEHENDES_TEMPLATE:pflegeplanung / BESTEHENDES_TEMPLATE:risikoassessment_bogen | Querverbindung zu QB1.2.1. Planung muss nachvollziehbar auf Risiken eingehen. |
| QB1.2.3 | Wurden der Person bzw. An- und Zugehörigen Risiken/Gefahren und Vermeidungsmöglichkeiten aufgezeigt? | Werden die betreute Person und ihre Angehörigen über erkannte Risiken und Möglichkeiten zur Vorbeugung informiert und wird das dokumentiert? | **Ja — Information ist erfolgt und dokumentiert** → LAUFENDER-NACHWEIS prüfen. **Information erfolgt, aber nicht schriftlich** → NEUES_TEMPLATE:betreuungsverlaufsdokumentation erzeugen. **Noch nicht** → NEUES_TEMPLATE:betreuungsverlaufsdokumentation + BESTEHENDES_TEMPLATE:notfallplan ansehen. | LAUFENDER-NACHWEIS (Betreuungsdokumentation) / NEUES_TEMPLATE:betreuungsverlaufsdokumentation | A-Bewertung auch wenn die Person trotz Information keine Konsequenzen zieht. D-Bewertung: nicht informiert und vermeidbares Sturzereignis. Neues Template erforderlich (s. Abschnitt 3). |

#### QB1.3 Erfassung von und Reaktion auf Anzeichen einer Destabilisierung

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB1.3.1 | Wurden offenkundige Anzeichen einer Überforderung des Hilfenetzes, abnehmender Versorgungsbereitschaft oder abnehmender Selbstpflegefähigkeit erkannt? | Nehmen Ihre Betreuungskräfte im Alltag wahr, wenn Angehörige überlastet wirken oder die betreute Person deutlich mehr Unterstützung braucht als vereinbart? | **Ja — Anzeichen werden wahrgenommen und besprochen** → LAUFENDER-NACHWEIS prüfen. **Wahrgenommen, aber nur informell — kein Protokoll** → NEUES_TEMPLATE:betreuungsverlaufsdokumentation erzeugen. **Noch kein Vorgehen** → NEUES_TEMPLATE:betreuungsverlaufsdokumentation + BESTEHENDES_TEMPLATE:notfallplan ansehen. | LAUFENDER-NACHWEIS (Betreuungsdokumentation) / NEUES_TEMPLATE:betreuungsverlaufsdokumentation / BESTEHENDES_TEMPLATE:notfallplan | C-Bewertung: offenkundige Anzeichen nicht erkannt, keine Aktivitäten zur Verhinderung. D-Bewertung: keine ausreichende Versorgung mehr vorhanden. |
| QB1.3.2 | Wurde im Gespräch auf die Möglichkeit einer Destabilisierung hingewiesen und wurden Gegenmaßnahmen aufgezeigt? | Werden Angehörige und die betreute Person rechtzeitig auf drohende Überlastung hingewiesen und werden konkrete Unterstützungsangebote (z. B. Tages­pflege, Entlastungsangebote) genannt? | **Ja — Hinweis erfolgt und dokumentiert** → LAUFENDER-NACHWEIS prüfen. **Ja, aber mündlich ohne Dokumentation** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. **Noch nicht — jetzt einrichten** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. | BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll / LAUFENDER-NACHWEIS | A-Bewertung auch wenn Person/Angehörige das Angebot nicht annehmen. Beratungsaspekte zu Entlastungsangeboten §45b/§36-Ergänzungen dokumentieren. |

#### QB1.4 Unterstützung bei Alltagsgestaltung und sozialen Kontakten

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB1.4.1 | Sind die Interessen an Aktivitäten und die Gewohnheiten der Person bekannt? | Sind die Hobbys, Gewohnheiten und sozialen Interessen der betreuten Person in der Betreuungsdokumentation festgehalten? | **Ja — in der Anamnese/Dokumentation erfasst** → BESTEHENDES_TEMPLATE:pflegeanamnese prüfen. **Bekannt, aber nicht schriftlich** → BESTEHENDES_TEMPLATE:pflegeanamnese erzeugen. **Noch nicht erhoben** → BESTEHENDES_TEMPLATE:pflegeanamnese erzeugen. | BESTEHENDES_TEMPLATE:pflegeanamnese / LAUFENDER-NACHWEIS | B-Bewertung: keine/lückenhafte Doku, aber aus anderen Infos nachvollziehbar. Biographische Angaben sind Kernbestandteil der 1b-Anamnese. |
| QB1.4.2 | Wurde bei Bedarf eine individuelle Tagesstrukturierung erarbeitet und bei der Umsetzung unterstützt? | Falls die betreute Person Unterstützung bei ihrer Tagesstruktur benötigt: Ist eine individuelle Tagesstrukturierung schriftlich vereinbart und wird die Umsetzung begleitet? | **Ja — schriftlich geplant und aktiv begleitet** → NEUES_TEMPLATE:betreuungsplanung_1b prüfen. **Im Alltag ja, aber nur mündlich vereinbart** → NEUES_TEMPLATE:betreuungsplanung_1b erzeugen. **Noch nicht umgesetzt** → NEUES_TEMPLATE:betreuungsplanung_1b erzeugen. | NEUES_TEMPLATE:betreuungsplanung_1b / BESTEHENDES_TEMPLATE:pflegeplanung (als Übergangslösung) | C-Bewertung: nur mündlich oder keine Überprüfung. D-Bewertung: Planung ohne Bezug zu Bedürfnissen. Die 1a-pflegeplanung ist als Übergangslösung nutzbar, aber ein 1b-spezifisches Template (Betreuungsplanung §36) ist Produktlücke (s. Abschnitt 3). |
| QB1.4.3 | Erfolgt eine Unterstützung bei bedürfnisgerechten Beschäftigungen und bei der Pflege sozialer Kontakte? | Unterstützen Ihre Betreuungskräfte die betreute Person aktiv bei Beschäftigungen und beim Kontakt zu Familie, Freunden oder Gruppen? | **Ja — dies wird durchgeführt und dokumentiert** → LAUFENDER-NACHWEIS prüfen. **Ja, aber nicht systematisch dokumentiert** → BESTEHENDES_TEMPLATE:leistungsnachweis erzeugen. **Noch nicht als fester Bestandteil** → NEUES_TEMPLATE:betreuungsplanung_1b + BESTEHENDES_TEMPLATE:leistungsnachweis erzeugen. | LAUFENDER-NACHWEIS (Betreuungsdokumentation/Leistungsnachweis) / BESTEHENDES_TEMPLATE:leistungsnachweis / NEUES_TEMPLATE:betreuungsplanung_1b | D-Bewertung: gewünschte Aktivitäten werden mangels Unterstützung regelmäßig nicht durchgeführt. Kernleistung nach §36 SGB XI. |

---

### QB2 — Sonstige Qualitätsaspekte (personenbezogen, kein Score — Freitext/Beratungsanlass)

> **Hinweis zum Bewertungstyp:** QB2 kennt keine A/B/C/D-Skala. Antworten sind Freitexteingaben (Auffälligkeiten, Beratungsanlass). Die Formulierung der Antwortoptionen unten gibt dem Nutzer eine Struktur für den Freitext, löst aber keinen Punktwert aus.

#### QB2.1 Zusammenarbeit mit An- und Zugehörigen

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB2.1.1 | Wurden Gespräche mit An- und Zugehörigen über die Versorgungssituation geführt? | Wie gestalten Sie den regelmäßigen Austausch mit Angehörigen — gibt es feste Gesprächsanlässe oder -wege? | **Regelmäßige Gespräche, auch dokumentiert** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll prüfen. **Gespräche finden statt, aber unstrukturiert** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. **Kein geregelter Austausch** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. | BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll / LAUFENDER-NACHWEIS | Freitext; keine Defizitbewertung, sondern fachlicher Austausch. Auffälligkeiten können Beratungsanlass im Abschlussgespräch sein. |
| QB2.1.2 | Wurden feste Vereinbarungen zur gemeinsamen Gestaltung getroffen? | Gibt es schriftliche Absprachen mit Angehörigen (z. B. Aufgabenverteilung, Vorgehen bei Abwesenheit)? | **Ja — schriftliche Vereinbarungen vorhanden** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll / BESTEHENDES_TEMPLATE:leistungsvertrag prüfen. **Mündliche Absprachen, aber nicht schriftlich** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. **Noch keine Absprachen** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. | BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll / BESTEHENDES_TEMPLATE:leistungsvertrag | Freitext-Erfassung. Formale Vereinbarungen können auch Teil des Leistungsvertrages sein. |
| QB2.1.3 | Wurde auf die Wünsche der An- und Zugehörigen eingegangen? | Wie wird sichergestellt, dass Angehörige ihre Vorstellungen einbringen können, und wie gehen Sie damit um, wenn deren Wünsche nicht erfüllt werden können? | **Ja — Wünsche werden gehört und berücksichtigt, dokumentiert** → LAUFENDER-NACHWEIS prüfen. **Ja, informell — keine Dokumentation** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. **Noch kein strukturiertes Vorgehen** → BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll erzeugen. | BESTEHENDES_TEMPLATE:angehoerigen_kommunikationsprotokoll / LAUFENDER-NACHWEIS | Freitext; kein Score. Dokumentation der Begründung bei Ablehnung von Wünschen wichtig. |

#### QB2.2 Erfassung von und Reaktion auf Anzeichen von Gewalt, Vernachlässigung, Unterversorgung

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB2.2.1 | Wurden mögliche Anzeichen von Gewalt, Vernachlässigung, Missbrauch oder Unterversorgung wahrgenommen? | Haben Ihre Betreuungskräfte ein Vorgehen, um Anzeichen von Vernachlässigung oder Missbrauch zu erkennen, und wissen sie, an wen sie sich wenden? | **Ja — Vorgehen ist bekannt und geübt (Schulung, Konzept)** → BESTEHENDES_TEMPLATE:gewaltschutzkonzept prüfen. **Teilweise — kein schriftliches Konzept** → BESTEHENDES_TEMPLATE:gewaltschutzkonzept erzeugen. **Noch kein geregeltes Vorgehen** → BESTEHENDES_TEMPLATE:gewaltschutzkonzept erzeugen. | BESTEHENDES_TEMPLATE:gewaltschutzkonzept / LAUFENDER-NACHWEIS | Freitext; Fokus liegt auf gemeinsamer Beratung möglicher Handlungsstrategien, nicht auf Schuldzuweisung. |
| QB2.2.2 | Wie wurde reagiert bzw. welche Maßnahmen wurden ergriffen? | Welche konkreten Schritte haben Sie unternommen, als Anzeichen von Gewalt oder Vernachlässigung wahrgenommen wurden? | **Maßnahmen dokumentiert (Meldung, Information, Beratung)** → BESTEHENDES_TEMPLATE:meldeprotokoll_gewalt prüfen. **Maßnahmen ergriffen, aber nicht dokumentiert** → BESTEHENDES_TEMPLATE:meldeprotokoll_gewalt erzeugen. **Kein geregeltes Vorgehen** → BESTEHENDES_TEMPLATE:gewaltschutzkonzept + BESTEHENDES_TEMPLATE:meldeprotokoll_gewalt erzeugen. | BESTEHENDES_TEMPLATE:meldeprotokoll_gewalt / BESTEHENDES_TEMPLATE:gewaltschutzkonzept | Freitext; Erfassung als Beratungsanlass. Meldekette nach §47 Abs. 3 SGB XI ist Bestandteil des Gewaltschutzkonzepts. |
| QB2.2.3 | Welche Fragen oder Unsicherheiten im Umgang damit bestehen? | Welche offenen Fragen oder Unsicherheiten haben Sie im Umgang mit Gewalt- oder Vernachlässigungsverdacht — was würde Ihnen helfen? | **Kein Klärungsbedarf — Vorgehen ist klar** → Lösungsweg dokumentiert. **Einzelne Unsicherheiten bestehen** → LEITLINIE:§47-SGB-XI-Handreichung + BESTEHENDES_TEMPLATE:gewaltschutzkonzept ansehen. **Grundlegende Unsicherheit** → BESTEHENDES_TEMPLATE:gewaltschutzkonzept erzeugen + externe Beratungsstellen nennen. | BESTEHENDES_TEMPLATE:gewaltschutzkonzept / LEITLINIE:BMG-Handreichung-Gewaltschutz-ambulant / SONDERPFAD:externe-Beratungsstellen | Freitext; ggf. Aufgreifen im Abschlussgespräch. Keine umfangreiche Gewalt-Beratung durch den Prüfdienst vorgesehen. |

---

### QB3 — Einrichtungsbezogene Qualitätsaspekte (Prüfbogen B, binär ja/nein)

> **Hinweis zum Bewertungstyp:** QB3 ist binär (ja/nein; bei QB3.1 ggf. „trifft nicht zu"). Zu jedem „nein" ist eine Erläuterung verpflichtend. Kein A/B/C/D. Die Antwortoptionen unten bilden die Binär-Logik mit Handlungs­auslöser ab.

#### QB3.1 Internes Qualitätsmanagement und Behebung von Qualitätsdefiziten

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB3.1.1 | Werden geeignete Maßnahmen im Rahmen des internen QM durchgeführt, um Qualitätsdefizite zu identifizieren? | Nutzen Sie regelmäßige Verfahren (z. B. Fallbesprechungen, interne Audits, Kennzahlen), um Qualitätsprobleme frühzeitig zu erkennen? | **Ja — dokumentierte QM-Verfahren vorhanden** → BESTEHENDES_TEMPLATE:qm_handbuch prüfen. **Teilweise — einzelne Maßnahmen, aber nicht systematisch** → BESTEHENDES_TEMPLATE:qm_handbuch + BESTEHENDES_TEMPLATE:verfahrensanweisung_sop erzeugen. **Nein / trifft nicht zu** → BESTEHENDES_TEMPLATE:qm_handbuch erzeugen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:qm_handbuch / BESTEHENDES_TEMPLATE:verfahrensanweisung_sop / LAUFENDER-NACHWEIS:Audit-Protokolle | Binär; „t. n. z." möglich. Zu „nein" verpflichtende Erläuterung. Audit-Protokolle sind laufende Nachweise (Slot qb5.audit_protokolle). |
| QB3.1.2 | Werden geeignete Maßnahmen eingeleitet, um identifizierte Qualitätsprobleme zu beheben? | Wenn ein Qualitätsproblem erkannt wird — wie stellen Sie sicher, dass Abhilfemaßnahmen durchgeführt und nachverfolgt werden? | **Ja — Maßnahmen werden eingeleitet und dokumentiert** → LAUFENDER-NACHWEIS:Audit-Protokolle prüfen. **Maßnahmen werden ergriffen, aber nicht systematisch dokumentiert** → BESTEHENDES_TEMPLATE:verfahrensanweisung_sop (Thema: Qualitätsmaßnahmen) erzeugen. **Nein** → BESTEHENDES_TEMPLATE:qm_handbuch erzeugen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:qm_handbuch / LAUFENDER-NACHWEIS:Audit-Protokolle / NEUES_TEMPLATE:massnahmenplan_qm | Binär. Nachverfolgung von Maßnahmen ist PDCA-Kern. Neuer Maßnahmenplan-QM als Ergänzung sinnvoll (s. Abschnitt 3). |
| QB3.1.3 | Sind die Mitarbeiterinnen und Mitarbeiter in Verfahren zur Identifizierung von Qualitätsproblemen einbezogen? | Werden Ihre Betreuungskräfte aktiv in die Qualitätssicherung einbezogen (z. B. Fallbesprechungen, Rückmeldungen, Verbesserungsvorschläge)? | **Ja — Mitarbeitende sind einbezogen und Verfahren sind bekannt** → LAUFENDER-NACHWEIS:Protokolle Fallbesprechungen prüfen. **Einbezogen, aber Verfahren nicht allen bekannt** → BESTEHENDES_TEMPLATE:einarbeitungskonzept / BESTEHENDES_TEMPLATE:verfahrensanweisung_sop erzeugen. **Nein** → BESTEHENDES_TEMPLATE:qm_handbuch + BESTEHENDES_TEMPLATE:einarbeitungskonzept erzeugen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:qm_handbuch / BESTEHENDES_TEMPLATE:einarbeitungskonzept / LAUFENDER-NACHWEIS:Fallbesprechungsprotokolle | Binär. Prüfdienst klärt dies im Gespräch mit Mitarbeitenden (nicht aus Dokumenten allein). |
| QB3.1.4 | Werden Maßnahmen zur Qualitätssicherung evaluiert? | Überprüfen Sie regelmäßig, ob eingeleitete Qualitätsmaßnahmen tatsächlich gewirkt haben? | **Ja — systematische Wirkungsprüfung vorhanden und dokumentiert** → LAUFENDER-NACHWEIS:Audit-Protokolle prüfen. **Teilweise — keine systematische Auswertung** → NEUES_TEMPLATE:massnahmenplan_qm erzeugen. **Nein** → BESTEHENDES_TEMPLATE:qm_handbuch + NEUES_TEMPLATE:massnahmenplan_qm erzeugen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:qm_handbuch / NEUES_TEMPLATE:massnahmenplan_qm / LAUFENDER-NACHWEIS:Audit-Protokolle | Binär. Originalformulierung sprachlich unklar (mögliches OCR-Artefakt). Evaluierung = Wirksamkeitsprüfung im PDCA-Sinne. |

#### QB3.2 Hygiene

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB3.2.1 | Liegt ein für einen ambulanten Betreuungsdienst spezifischer Hygieneplan vor (Basishygiene und risikobewertungsbasierte Maßnahmen)? | Haben Sie einen Hygieneplan, der auf die Besonderheiten eines ambulanten Betreuungsdienstes zugeschnitten ist und Basis­hygiene sowie risikobewertete Maßnahmen enthält? | **Ja — Hygieneplan liegt vor, ist bekannt und wird angewendet** → BESTEHENDES_TEMPLATE:hygieneplan prüfen. **Vorhanden, aber nicht aktuell oder nicht bekannt** → BESTEHENDES_TEMPLATE:hygieneplan neu erzeugen. **Nein** → BESTEHENDES_TEMPLATE:hygieneplan erzeugen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:hygieneplan / BESTEHENDES_TEMPLATE:desinfektionsplan | Binär; kein „t. n. z.". Bekanntheit und Anwendung werden in QB3.2.4 weiter geprüft. |
| QB3.2.2 | Entsprechen die Inhalte den relevanten Aspekten der Basis- und Händehygiene gemäß KRINKO-Empfehlungen beim Robert Koch-Institut? | Sind die Inhalte Ihres Hygieneplans auf die aktuellen KRINKO-Empfehlungen des RKI ausgerichtet (insbesondere Händehygiene, Handschuhe, Schutzkleidung)? | **Ja — Inhalte sind KRINKO-konform und aktuell** → BESTEHENDES_TEMPLATE:hygieneplan prüfen. **Plan vorhanden, aber nicht aktuell geprüft** → BESTEHENDES_TEMPLATE:hygieneplan neu erzeugen + LEITLINIE:KRINKO-RKI einsehen. **Nein / nicht bekannt** → BESTEHENDES_TEMPLATE:hygieneplan erzeugen + LEITLINIE:KRINKO-RKI einsehen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:hygieneplan / LEITLINIE:KRINKO-RKI-Empfehlungen (aktuelle Fassung) | Binär. KRINKO-Leitlinie ist kostenfrei beim RKI abrufbar (kein Urheberrechtsproblem). |
| QB3.2.3 | Stehen die notwendigen Hilfsmittel zur Verfügung (Desinfektionsmittel, Handschuhe, Schutzkleidung)? | Sind für alle Betreuungskräfte jederzeit Desinfektionsmittel, Handschuhe und Schutzkleidung verfügbar und wird die Verfügbarkeit kontrolliert? | **Ja — Hilfsmittel verfügbar und Kontrolle geregelt** → LAUFENDER-NACHWEIS:Begehungsprotokoll prüfen. **Teilweise verfügbar, keine geregelte Kontrolle** → BESTEHENDES_TEMPLATE:desinfektionsplan (Verantwortlichkeiten ergänzen) erzeugen. **Nein** → BESTEHENDES_TEMPLATE:desinfektionsplan erzeugen; Erläuterung verpflichtend. | BESTEHENDES_TEMPLATE:desinfektionsplan / LAUFENDER-NACHWEIS:Hygiene-Begehungsprotokoll | Binär; im Original ohne eigenen Erläuterungstext. Prüfung per Begehung/Augenschein durch Prüfdienst. |
| QB3.2.4 | Wird die Durchführung innerbetrieblicher Verfahrensweisen regelmäßig überprüft? | Überprüfen Sie regelmäßig, ob die hygienischen Verfahren (z. B. Händedesinfektion, Schutzkleidung) in der Praxis eingehalten werden? | **Ja — regelmäßige Überprüfung dokumentiert** → LAUFENDER-NACHWEIS:Hygiene-Begehungsprotokoll prüfen. **Unregelmäßig oder ohne Dokumentation** → NEUES_TEMPLATE:hygiene_begehungsprotokoll_1b erzeugen. **Nein** → NEUES_TEMPLATE:hygiene_begehungsprotokoll_1b erzeugen; Erläuterung verpflichtend. | LAUFENDER-NACHWEIS (Hygiene-Begehungsprotokolle) / NEUES_TEMPLATE:hygiene_begehungsprotokoll_1b | Binär. Slot qb5.hygiene_begehung existiert, aber kein Generator-Template dafür. Neues Template empfohlen (s. Abschnitt 3). |

#### QB3.3 Qualifikation und Aufgabenwahrnehmung durch die verantwortliche Fachkraft

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (nicht-belastend, mit Handlung) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| QB3.3.1 | Verfügen die verantwortliche Fachkraft und die Stellvertretung über die notwendige Qualifikation und Erfahrung? | Erfüllen die verantwortliche Fachkraft und ihre Stellvertretung die Qualifikations­anforderungen (Grundqualifikation + Weiterbildung) nach §113 SGB XI? | **Ja — Qualifikationsnachweise liegen vor und sind hinterlegt** → MITARBEITER-LINK:Funktionen-leitung/stellv_leitung prüfen. **Qualifikation vorhanden, Nachweis fehlt** → MITARBEITER-LINK:Mitarbeiterstamm ergänzen + LAUFENDER-NACHWEIS:Qualifikationsnachweis hochladen. **Nein / unklar** → MITARBEITER-LINK aufrufen + BESTEHENDES_TEMPLATE:qualifikationsmatrix erzeugen; Erläuterung verpflichtend. | MITARBEITER-LINK (functions: leitung, stellv_leitung / weiterbildung_ue / primary_qualification) / BESTEHENDES_TEMPLATE:qualifikationsmatrix | **SONDERPFAD: Mitarbeiter-Qualifikations-Check.** Anforderung: §113 SGB XI (aktuelle Fassung). Stundenumfang (gesamt/Betreuung) ist Zusatz­information. |
| QB3.3.2 | Steht die verantwortliche Fachkraft in einem sozialversicherungspflichtigen Beschäftigungsverhältnis? | Ist die verantwortliche Fachkraft bei Ihrem Dienst sozialversicherungspflichtig beschäftigt? | **Ja — Nachweis liegt vor** → LAUFENDER-NACHWEIS:Arbeitsvertrag/SV-Nachweis prüfen. **Nein oder unklar** → LAUFENDER-NACHWEIS hochladen; Erläuterung verpflichtend. | MITARBEITER-LINK (functions: leitung) / LAUFENDER-NACHWEIS:Arbeitsvertrag | Binär. Nachweis des SV-Verhältnisses über Personalakte. MITARBEITER-LINK für Quick-Check, ob Funktion „leitung" belegt ist. |
| QB3.3.3 | Steht die stellvertretende Fachkraft in einem sozialversicherungspflichtigen Beschäftigungsverhältnis? | Ist die Stellvertretung der verantwortlichen Fachkraft bei Ihrem Dienst sozialversicherungspflichtig beschäftigt? | **Ja — Nachweis liegt vor** → LAUFENDER-NACHWEIS:Arbeitsvertrag/SV-Nachweis prüfen. **Nein oder unklar** → LAUFENDER-NACHWEIS hochladen; Erläuterung verpflichtend. | MITARBEITER-LINK (functions: stellv_leitung) / LAUFENDER-NACHWEIS:Arbeitsvertrag | Binär. Analog QB3.3.2. MITARBEITER-LINK prüft, ob stellv_leitung im Stamm hinterlegt. |
| QB3.3.4 | Verfügt die verantwortliche Fachkraft über genügend Zeit für ihre Aufgaben? | Hat die verantwortliche Fachkraft angesichts der Größe und des Einzugsgebiets Ihres Dienstes ausreichend Zeit für ihre Leitungsaufgaben? | **Ja — Stundenumfang ist angemessen und dokumentiert** → MITARBEITER-LINK / BESTEHENDES_TEMPLATE:stellenbeschreibung prüfen. **Eingeschränkt — Belastung spürbar** → BESTEHENDES_TEMPLATE:stellenbeschreibung (Leitungsanteil dokumentieren) erzeugen. **Nein** → BESTEHENDES_TEMPLATE:organigramm + BESTEHENDES_TEMPLATE:stellenbeschreibung erzeugen; Erläuterung verpflichtend. | MITARBEITER-LINK (weiterbildung_ue / Stundenangaben) / BESTEHENDES_TEMPLATE:stellenbeschreibung / BESTEHENDES_TEMPLATE:organigramm | Binär. Keine festen Größenordnungen vorgeschrieben; Bewertung im Kontext von Dienstgröße und Einzugsgebiet. |
| QB3.3.5 | Sorgt die verantwortliche Fachkraft im Rahmen ihrer Möglichkeiten für fachgerechte Planung, Durchführung und Evaluation der Betreuungsmaßnahmen? | Stellt die verantwortliche Fachkraft sicher, dass Betreuungsmaßnahmen fachgerecht geplant, durchgeführt und regelmäßig überprüft werden? | **Ja — systematisches Vorgehen erkennbar und dokumentiert** → LAUFENDER-NACHWEIS aus QB1-Beobachtungen heranziehen. **Teilweise — Planung und Durchführung, aber keine Evaluation** → NEUES_TEMPLATE:betreuungsplanung_1b erzeugen. **Nein** → NEUES_TEMPLATE:betreuungsplanung_1b + BESTEHENDES_TEMPLATE:qm_handbuch erzeugen; Erläuterung verpflichtend. | LAUFENDER-NACHWEIS (Querverbindung QB1) / NEUES_TEMPLATE:betreuungsplanung_1b / BESTEHENDES_TEMPLATE:qm_handbuch | Binär. Querverbindung zur personenbezogenen Prüfung (QB1-Beobachtungen können herangezogen werden). Tabellen- und Erläuterungsfassung weichen ab (Tabelle: sprachlich kürzer). |

---

## 2. Doppelfragen mit Aufteilung

### QB1.1.1 → Aufteilen in QB1.1.1a und QB1.1.1b

**Ist-Frage:** „Ist ein strukturiertes Vorgehen bei der Informationssammlung mit anschließender Planung/Vereinbarung erkennbar? Wurden individuelle Einschränkungen, Ressourcen und Fähigkeiten erfasst?"

Diese Frage kombiniert zwei prüfbare Sachverhalte:

**QB1.1.1a (neu):** Gibt es ein strukturiertes Vorgehen für die Informationssammlung bei Neuaufnahme (Aufnahmeprozess, Formular, Ablauf)?
- Lösungsweg: BESTEHENDES_TEMPLATE:aufnahmebogen

**QB1.1.1b (neu):** Wurden dabei die individuellen Einschränkungen, Ressourcen und Fähigkeiten der Person tatsächlich erfasst?
- Lösungsweg: BESTEHENDES_TEMPLATE:pflegeanamnese / LAUFENDER-NACHWEIS (Betreuungsdokumentation)

**Begründung der Trennung:** Ein Dienst kann ein gutes Formular haben (1a = erfüllt), aber im Einzelfall lückenhafte Angaben (1b = C). Beide Sachverhalte müssen unabhängig bewertet werden.

---

## 3. Lücken — neue Vorlagen (Spezifikation)

### 3.1 NEUES_TEMPLATE: `betreuungsverlaufsdokumentation`

- **Name:** Betreuungsverlaufsdokumentation
- **Zweck:** Strukturierte, persönlich-bezogene Verlaufsdokumentation von Betreuungsbesuchen nach §36 SGB XI. Ersetzt die „Pflege-/Verlaufsdokumentation" (die in 1a auf medizinische Aspekte ausgerichtet ist) durch eine betreuungsspezifische Variante.
- **§36-Bezug:** §36 Abs. 1 SGB XI (Betreuungsleistungen ambulant), §113 SGB XI
- **Felder:**
  - Datum und Uhrzeit des Betreuungsbesuchs
  - Betreuungskraft (Name/Handzeichen)
  - Stimmung und Wohlbefinden der Person (Skala + Freitext)
  - Durchgeführte Aktivitäten (aus Betreuungsplan)
  - Soziale Kontakte unterstützt (ja/nein + wen)
  - Besondere Wahrnehmungen (Risiken, Destabilisierungsanzeichen, Veränderungen)
  - Information an Angehörige/Leitung (wann, was)
  - Handzeichen Abschluss
- **item_codes:** QB1.2.3, QB1.3.1, QB1.3.2, QB1.4.3
- **Klassifikation:** TEMPLATE (Blanko-Formular)
- **qb_key:** QB1 (intern), Anzeige 1b-QB1
- **Slot-Vorschlag:** Neuer Slot `qb1.betreuungsverlauf` (kind: praxisnachweis, required_for: ("1b",))

---

### 3.2 NEUES_TEMPLATE: `betreuungsplanung_1b`

- **Name:** Betreuungsplanung (§36 SGB XI)
- **Zweck:** Individuelle Betreuungsplanung für ambulante Betreuungsdienste. Die bestehende `pflegeplanung` (PESR-Schema) ist auf Pflege nach SGB XI §36/§37 ausgerichtet; für 1b fehlt eine dedizierte Vorlage mit Betreuungs-Fachsprache und §36-Bezug (keine Pflegediagnosen, stattdessen Alltagskompetenzen, Tagesstruktur, soziale Teilhabe).
- **§36-Bezug:** §36 SGB XI, §53b SGB XI (Betreuungskräfte), §113 SGB XI
- **Felder:**
  - Stammdaten betreute Person / Erstelldatum
  - Lebenssituation und Biographie (Kurzfassung aus Anamnese)
  - Alltagskompetenzen und Ressourcen (was kann die Person selbst)
  - Betreuungsziele (kurzfristig/mittelfristig, formuliert mit der Person)
  - Geplante Betreuungsmaßnahmen (Aktivitäten, soziale Kontakte, Tagesstruktur)
  - Vereinbarte Häufigkeit/Rhythmus
  - Beteiligte Personen (Angehörige, andere Dienste)
  - Evaluation (Datum, Ergebnis, Anpassung)
  - Unterschrift betreute Person / gesetzliche Vertretung
- **item_codes:** QB1.4.2, QB1.4.3, QB3.3.5
- **Klassifikation:** TEMPLATE
- **qb_key:** QB2 (intern, da vereinbarte Leistungen), Anzeige 1b-QB1
- **Slot-Vorschlag:** Neuer Slot `qb1b.betreuungsplanung` (kind: praxisnachweis, required_for: ("1b",), expiry_relevant: True) — ergänzt den bestehenden `qb2.pflegeplanung`

---

### 3.3 NEUES_TEMPLATE: `qualifizierungsnachweis_betreuungskraft`

- **Name:** Qualifizierungsnachweis Betreuungskraft §53b SGB XI
- **Zweck:** Nachweis der abgeschlossenen Qualifizierung als Betreuungskraft nach §53b SGB XI (173 UE gemäß §53b-RL 2022, Stand 01.01.2022), ausgestellt vom Dienst auf Basis der Bildungsträger-Zertifikate. Dient als Deckblatt/Zusammenfassung für die Personalakte.
- **§53b-Bezug:** §53b SGB XI, §53b-RL (Richtlinie nach §53b Abs. 3 SGB XI, 2022)
- **Felder:**
  - Name, Geburtsdatum Mitarbeiter:in
  - Dienstname und IK-Nummer
  - Bezeichnung Qualifizierungskurs (Bildungsträger, Datum, UE-Stunden: Grundkurs + Aufbaukurs)
  - Gesamtstunden UE (mindestens 173 UE)
  - Datum Abschlusszeugnis (beiliegend)
  - Praktikumsnachweise (empfohlen: 2 × 40 h)
  - Bestätigung Dienstleitung (Datum, Unterschrift)
- **item_codes:** QB3.3.1
- **Klassifikation:** TEMPLATE
- **qb_key:** QB5 (intern), Anzeige 1b-QB3
- **Slot-Vorschlag:** Ergänzung des bestehenden Slots `qb5.personalakten_quali` oder neuer Slot `qb3b.qualifizierung_betreuungskraft` (required_for: ("1b",))

---

### 3.4 NEUES_TEMPLATE: `massnahmenplan_qm`

- **Name:** Maßnahmenplan Qualitätssicherung / PDCA-Protokoll
- **Zweck:** Blanko-Formular zur Dokumentation von QM-Maßnahmen: Problemidentifikation, geplante Maßnahme, Verantwortliche:r, Termin, Wirksamkeits­prüfung. Schließt die Lücke zwischen QM-Handbuch (Konzept) und Audit-Protokollen (laufender Nachweis).
- **Normbasis:** §113 SGB XI, PDCA-Prinzip
- **Felder:**
  - Laufende Nummer / Datum Identifikation
  - Beschreibung des Qualitätsproblems (Quelle: Audit / Beschwerde / CIRS)
  - Bewertung Schweregrad (gering/mittel/hoch)
  - Geplante Maßnahme und Verantwortliche:r
  - Zieldatum
  - Status (offen / in Bearbeitung / abgeschlossen)
  - Datum Wirksamkeitsprüfung + Ergebnis
  - Unterschrift QMB / Leitung
- **item_codes:** QB3.1.2, QB3.1.4
- **Klassifikation:** TEMPLATE (Blanko-Formular)
- **qb_key:** QB5 (intern), Anzeige 1b-QB3
- **Slot-Vorschlag:** Ergänzung des bestehenden Slots `qb5.audit_protokolle`

---

### 3.5 NEUES_TEMPLATE: `hygiene_begehungsprotokoll_1b`

- **Name:** Hygiene-Begehungsprotokoll (ambulanter Betreuungsdienst)
- **Zweck:** Strukturiertes Blanko-Protokoll für regelmäßige Hygienebegehungen/-kontrollen in ambulanten Betreuungsdiensten (keine Pflegehilfsmaßnahmen, keine OP-Vorbereitung — auf Betreuungskontext angepasst).
- **Normbasis:** KRINKO-Empfehlungen (RKI), §36 IfSG
- **Felder:**
  - Datum, Begehende Person (Hygienebeauftragte:r / Leitung)
  - Checkliste: Desinfektionsmittel vorhanden und nicht abgelaufen?
  - Handschuhe je Mitarbeiter:in verfügbar?
  - Schutzkleidung vollständig?
  - Hygieneplan bekannt (Stichprobe Mitarbeiter:in befragt)?
  - Sonstige Beobachtungen (Freitext)
  - Festgestellte Mängel + Maßnahmen + Termin
  - Unterschrift Begehende:r und Leitung
- **item_codes:** QB3.2.4, QB3.2.3
- **Klassifikation:** TEMPLATE (Blanko-Formular)
- **qb_key:** QB5 (intern), Anzeige 1b-QB3
- **Slot-Vorschlag:** Existierender Slot `qb5.hygiene_begehung` erhält Generator-Template-ID `hygiene_begehungsprotokoll_1b`

---

## 4. Sonderpfade

### 4.1 Mitarbeiter-Qualifikations-Check — Relevante Fragen

| item_code | Anforderung | StaffMember-Felder |
|---|---|---|
| QB3.3.1 | Verantwortliche Fachkraft: §113 SGB XI — Grundqualifikation + Weiterbildung | functions=[leitung], primary_qualification, weiterbildung_ue |
| QB3.3.1 | Stellvertretung: analog §113 SGB XI | functions=[stellv_leitung], primary_qualification, weiterbildung_ue |
| QB3.3.2 | SV-pflichtiges Beschäftigungsverhältnis Leitung | functions=[leitung] — Vorhandensein prüfen |
| QB3.3.3 | SV-pflichtiges Beschäftigungsverhältnis Stellvertretung | functions=[stellv_leitung] — Vorhandensein prüfen |
| QB3.3.4 | Ausreichende Zeitressourcen der Leitung | functions=[leitung], weiterbildung_ue (als Proxy für Vollzeit/Teilzeit) |

**Logik-Skizze (Mitarbeiter-Qualifikations-Check für QB3.3.1):**
1. Suche alle StaffMember mit `"leitung" in functions` und `deleted_at is None` und `is_active = True`
2. Falls keine → Status: **NICHT ERFÜLLT** — „Keine verantwortliche Fachkraft im Stamm hinterlegt"
3. Falls vorhanden: Prüfe `weiterbildung_ue ≥ 460` (§71 Abs. 3 SGB XI; 460 UE Leitungsweiterbildung) UND `primary_qualification` ist nicht leer
4. Wenn beide Felder leer: **WARNUNG** — „Qualifikation nicht vollständig hinterlegt"
5. Wenn `weiterbildung_ue < 460`: **WARNUNG** — „Weiterbildungsstunden unter dem Soll (460 UE)"
6. Wenn alles ausgefüllt und ≥ 460: **ERFÜLLT**

**Für Betreuungskräfte (§53b):**
1. Suche alle StaffMember mit `"betreuungskraft" in functions`
2. Prüfe `weiterbildung_ue ≥ 173` (§53b SGB XI, §53b-RL 2022: 173 UE)
3. Bei Abweichung: **WARNUNG** — „Betreuungskraft: UE-Stunden < 173"

---

### 4.2 Leitlinien-Sonderpfade

| item_code | Leitlinie / Expertenstandard | Typ | Hinweis |
|---|---|---|---|
| QB3.2.2 | KRINKO-Empfehlungen „Händehygiene in Einrichtungen des Gesundheitswesens" (RKI) | Kostenfrei (RKI-Website) | Direkt verlinkbar; kein Urheberrechtsproblem |
| QB3.2.2 | KRINKO-Empfehlung „Anforderungen an die Hygiene bei der medizinischen Versorgung von immunsupprimierten Patienten" (RKI) | Kostenfrei (RKI-Website) | Randrelevant für 1b |
| QB3.1.x | §113 SGB XI (Maßstäbe und Grundsätze) | Kostenfreies Bundesrecht | Über bundesrecht.juris.de abrufbar |
| QB3.3.1 | §71 Abs. 3 SGB XI (Leitungsqualifikation) | Kostenfreies Bundesrecht | Direkt verlinkbar |
| QB3.3.1 | §53b SGB XI + §53b-RL 2022 (Betreuungskräfte) | Kostenfreies Bundesrecht / GKV-Spitzenverband | Richtlinie über GKV-Spitzenverband abrufbar |

---

---

## Querschnitt-Design

---

### A) Leitlinien-/Expertenstandard-Bibliothek

#### Relevante DNQP-Expertenstandards (1b-Kontext)

Die folgenden DNQP-Expertenstandards sind urheberrechtlich geschützt (kostenpflichtiger Erwerb beim DNQP/Osnabrück). Sie dürfen nicht als Volltext in QPR-2026 eingebettet werden.

| Standard | Relevanz 1b | Urheberrecht |
|---|---|---|
| Expertenstandard Sturzprophylaxe in der Pflege (2023) | Hoch — Risikofragen QB1.2 | DNQP, kostenpflichtig |
| Expertenstandard Erhaltung und Förderung der Mobilität in der Pflege (2020) | Mittel — QB1.4 Alltagsgestaltung | DNQP, kostenpflichtig |
| Expertenstandard Beziehungsgestaltung in der Pflege von Menschen mit Demenz (2019) | Hoch — QB1.4, QB2.1 (Hauptzielgruppe 1b) | DNQP, kostenpflichtig |
| Expertenstandard Förderung der Mundgesundheit in der Pflege (2023) | Mittel — QB1.4 | DNQP, kostenpflichtig |
| Expertenstandard Ernährungsmanagement zur Sicherung und Förderung der oralen Ernährung (2017) | Mittel — QB1.2 (Unterversorgungsrisiko) | DNQP, kostenpflichtig |
| Expertenstandard Pflege von Menschen mit chronischen Wunden (2015, Aktualisierung 2023) | Gering — kein pflegerischer Fokus bei 1b | DNQP, kostenpflichtig |
| Expertenstandard Dekubitusprophylaxe in der Pflege (2017) | Gering — kein pflegerischer Fokus bei 1b | DNQP, kostenpflichtig |
| Expertenstandard Schmerzmanagement in der Pflege bei chronischen Schmerzen (2020) | Gering — kein pflegerischer Fokus bei 1b | DNQP, kostenpflichtig |

**KRINKO-Empfehlungen (RKI) — kostenfrei:**
- Händehygiene in Einrichtungen des Gesundheitswesens (Bundesgesundheitsblatt 2016)
- Anforderungen an Hygiene bei der Aufbereitung von Medizinprodukten (KRINKO/BfArM)
- Infektionsprävention im Rahmen der Pflege und Behandlung von Patienten mit übertragbaren Krankheiten (KRINKO 2015)

#### Datenmodell

```
LibraryResource {
  id: string                  // z. B. "krinko_haendehygiene_2016"
  title: string               // Anzeigename
  type: "expertenstandard" | "leitlinie" | "empfehlung" | "gesetz"
  issuer: string              // "DNQP" | "RKI/KRINKO" | "GKV-Spitzenverband" | ...
  year: int
  version: string | null
  access: "free" | "purchase_required" | "link_only"
  external_url: string | null // kostenfrei: direkter Link; kostenpflichtig: Bestellseite
  summary_html: string | null // kurze QPR-eigene Zusammenfassung (max. 500 Wörter)
  own_sop_template_id: string | null  // falls eine eigene Umsetzungs-SOP generierbar
  pruefteil_relevance: list["1a" | "1b"]
  item_codes: list[string]    // Fragen, für die diese Ressource relevant ist
}
```

#### UI-Flow

1. **Fragen-Ansicht:** Unter jeder Frage erscheint — falls `item_code` in `item_codes` einer `LibraryResource` — der Button „Leitlinie / Standard ansehen".
2. **Resource-Panel (Drawer/Modal):** Zeigt `title`, `issuer`, `year`, `access`-Badge, `summary_html`. Bei `access = free` → Button „Ansehen / Herunterladen" (öffnet `external_url` in neuem Tab). Bei `access = purchase_required` → Button „Beim DNQP bestellen" (öffnet Bestellseite) + Hinweis: „Volltext kostenpflichtig — Lizenz erwerben und Dokument selbst hochladen."
3. **Eigene Umsetzungs-SOP erzeugen:** Falls `own_sop_template_id` gesetzt, erscheint der Button „Umsetzungs-SOP erzeugen". Generiert eine `verfahrensanweisung_sop` mit dem Standard als Thema; der KI-Prompt wird mit `thema = "{standard.title}"` vorausgefüllt. Die SOP beschreibt die einrichtungseigene Umsetzung — kein Volltext-Nachdruck des Standards.
4. **In Mappe übernehmen:** Bei `access = free` und verfügbarem Download: Nutzer kann das heruntergeladene Dokument direkt über „Eigenes Dokument hochladen" in den passenden Slot der Mappe legen. Bei kostenpflichtigen Standards: Hochladen des erworbenen Exemplars in den Slot `qb5.verfahrensanweisung_sop` oder als Zusatzdokument.
5. **Rechtehinweis:** Persistent sichtbarer Hinweis im Panel: „DNQP-Expertenstandards sind urheberrechtlich geschützt. QPR-2026 zeigt nur eine kurze fachliche Zusammenfassung. Den vollständigen Standard bitte beim DNQP erwerben."

#### Urheberrechts-Compliance-Regeln

- DNQP-Standards: Nur `summary_html` (eigene redaktionelle Kurzfassung, max. 500 Wörter, keine wörtlichen Zitate) + Link zur DNQP-Bestellseite. Niemals Volltext.
- KRINKO-Empfehlungen (RKI): Volltext ist kostenfrei beim RKI verfügbar — Deep-Link zulässig; zusätzlich eigene Kurzfassung optional.
- Bundesgesetze (SGB XI, BGB): Kostenfrei über bundesrecht.juris.de verlinkbar.

---

### B) Mitarbeiter-Qualifikations-Check

#### Service-Design

```python
# Pseudocode — Service: qualification_check_service.py

@dataclass
class QualCheckRequirement:
    item_code: str
    functions_required: list[str]    # z. B. ["leitung"]
    min_weiterbildung_ue: int | None  # z. B. 460 für §71 Leitung, 173 für §53b
    qualification_keyword: str | None # z. B. "Pflegefachkraft" (Teilstring-Match)
    norm: str                         # "§71 Abs. 3 SGB XI"
    description: str                  # Anzeige-Text

@dataclass
class QualCheckResult:
    item_code: str
    status: Literal["erfüllt", "warnung", "nicht_erfüllt"]
    matching_members: list[dict]      # name, qualification, weiterbildung_ue
    missing_reason: str | None        # Anzeige, wenn nicht erfüllt
    norm: str

def check_qualification(
    org_id: int,
    requirement: QualCheckRequirement,
    db: Session,
) -> QualCheckResult:
    members = (
        db.query(StaffMember)
        .filter(
            StaffMember.org_id == org_id,
            StaffMember.is_active == True,
            StaffMember.deleted_at == None,
        )
        .all()
    )
    # Mitglieder mit erforderlicher Funktion
    candidates = [
        m for m in members
        if any(fn in (m.functions or []) for fn in requirement.functions_required)
    ]
    if not candidates:
        return QualCheckResult(
            item_code=requirement.item_code,
            status="nicht_erfüllt",
            matching_members=[],
            missing_reason=(
                f"Keine Person mit Funktion "
                f"{', '.join(requirement.functions_required)} im Mitarbeiterstamm."
            ),
            norm=requirement.norm,
        )
    warnings = []
    for c in candidates:
        if requirement.min_weiterbildung_ue is not None:
            ue = c.weiterbildung_ue or 0
            if ue < requirement.min_weiterbildung_ue:
                warnings.append(
                    f"{c.full_name}: {ue} UE (Soll: {requirement.min_weiterbildung_ue} UE)"
                )
        if requirement.qualification_keyword and (
            not c.primary_qualification
            or requirement.qualification_keyword.lower()
            not in c.primary_qualification.lower()
        ):
            warnings.append(f"{c.full_name}: Qualifikation nicht eingetragen oder abweichend")
    if warnings:
        return QualCheckResult(
            status="warnung",
            matching_members=[...],
            missing_reason=" | ".join(warnings),
            ...
        )
    return QualCheckResult(status="erfüllt", ...)
```

#### Anforderungs-Katalog (1b-spezifisch)

| Anforderung | functions_required | min_ue | norm |
|---|---|---|---|
| Leitungsqualifikation verantw. Fachkraft | [leitung] | 460 | §71 Abs. 3 SGB XI |
| Leitungsqualifikation Stellvertretung | [stellv_leitung] | 460 | §71 Abs. 3 SGB XI |
| Betreuungskraft Qualifizierung | [betreuungskraft] | 173 | §53b SGB XI, §53b-RL 2022 |
| Hygienebeauftragte:r benannt | [hygiene_beauftragter] | — | §36 IfSG / KRINKO |
| QMB benannt | [qmb] | — | §113 SGB XI |

#### UI-Anzeige an der Frage

An QB3.3.1 (und ggf. QB3.3.2–3.3.3) erscheint eine Inline-Box:

```
┌─────────────────────────────────────────────────────┐
│  Qualifikations-Check (automatisch)                  │
│  ✅ Leitung: Maria Muster — 520 UE — Pflegefachkraft │
│  ⚠️  Stellvertretung: Hans Müller — 200 UE — OK      │
│     → Qualifikation nicht im Stamm hinterlegt        │
│  [Mitarbeiterstamm öffnen]  [Qualifikationsmatrix]   │
└─────────────────────────────────────────────────────┘
```

- Status-Ampel: grün (erfüllt) / gelb (warnung — Daten fehlen oder UE zu gering) / rot (nicht_erfüllt — keine Person mit der Funktion)
- Button „Mitarbeiterstamm öffnen" → navigiert zu `/konto/mitarbeiter?filter=leitung`
- Button „Qualifikationsmatrix erzeugen" → ruft BESTEHENDES_TEMPLATE:qualifikationsmatrix auf

---

### C) Antwort-Reframing-Muster

Die folgenden 6 wiederverwendbaren Antwort-Templates gelten quer für alle Bewertungstypen (ABCD, binär, freitext). Sie sind in der Frontend-Komponente als Enum/Konstante definiert.

#### Muster 1: ABCD — Volle Erfüllung mit Nachweis

```
label: "Ja — schriftlich dokumentiert und in der Praxis umgesetzt"
score_mapping: "A"  // höchste ABCD-Bewertung
action_type: "check_document"
action_label: "Nachweis in der Mappe prüfen"
action_hint: "Dokument ist vorhanden — bitte Freigabe und Aktualität bestätigen."
color: "green"
```

#### Muster 2: ABCD — Praxis ja, Dokumentation fehlt

```
label: "Im Alltag ja — aber (noch) nicht schriftlich hinterlegt"
score_mapping: "B"  // oder C je nach Kontext
action_type: "generate_document"
action_label: "Entwurf jetzt erzeugen"
action_hint: "Wir erstellen einen Entwurf — bitte einrichtungsspezifisch ergänzen."
color: "yellow"
```

#### Muster 3: ABCD — Noch nicht eingerichtet, jetzt starten

```
label: "Noch nicht umgesetzt — jetzt einrichten"
score_mapping: "C"  // oder D je nach Schwere
action_type: "generate_document"
action_label: "Vorlage erzeugen und Lücke schließen"
action_hint: "Dieser Schritt zählt positiv, wenn bis zur Prüfung ein freigegebenes Dokument vorliegt."
color: "orange"
```

#### Muster 4: Binär — Ja mit Nachweis

```
label: "Ja — Nachweis liegt vor"
score_mapping: "ja"
action_type: "check_document"
action_label: "Nachweis prüfen / hochladen"
color: "green"
```

#### Muster 5: Binär — Nein mit Erläuterung und Handlung

```
label: "Nein — [Erläuterung eintragen]"
score_mapping: "nein"
action_type: "generate_document_or_upload"
action_label: "Vorlage erzeugen oder Nachweis hochladen"
action_hint: "Erläuterung ist Pflicht. Wir helfen, die Lücke bis zur Prüfung zu schließen."
requires_explanation: true
color: "red"
```

#### Muster 6: Freitext — Beratungsanlass (QB2-spezifisch)

```
label: "Freitext: Auffälligkeiten / Beratungsanlass erfassen"
score_mapping: null  // kein Score
action_type: "free_text_input"
action_label: "Notiz speichern"
action_hint: "Kein roter Stempel — diese Angabe dient dem fachlichen Austausch im Abschlussgespräch."
placeholder: "Ggf. Beratungsthema oder Beobachtung kurz beschreiben …"
color: "blue"
```

**Implementierungshinweis:** Jede Antwort-Option im Seed-YAML trägt zusätzlich `action_type` und `suggested_template_keys[]` (analog zu `resolution_type` aus dem Datenmodell in qm-frage-entwurf-mapping.md). Das Frontend zeigt nach der Auswahl automatisch den passenden Button.

---

### D) Logo-Fallback (PDF-Layout)

#### Ist-Zustand (zu implementieren)

In den generierten PDFs (WeasyPrint über `render_pdf()`) wird das Organisations-Logo noch nicht eingebunden. Die Jinja2-Basis-Vorlage (`_base.html.j2`) und das Basis-CSS (`base.css`) müssen folgendes Verhalten umsetzen:

#### Implementierungs-Spec

**1. Datenmodell-Erweiterung (Organization):**
```python
# organizations-Tabelle: neues Feld
logo_storage_key: str | None  # Pfad im Blob-Storage (analoges Schema zu Document.storage_key)
```

**2. Kontext-Erweiterung (`_build_context` in document_generator.py):**
```python
# In org_ctx hinzufügen:
"logo_url": _resolve_logo_url(org),  # Data-URL (base64) für WeasyPrint-Inline-Embedding

def _resolve_logo_url(org) -> str | None:
    """Gibt base64-Data-URL des Logos zurück, wenn vorhanden; sonst None."""
    if getattr(org, "logo_storage_key", None):
        try:
            data = document_storage.read(org.logo_storage_key)  # bytes
            mime = "image/png"  # oder aus Dateinamen ableiten
            import base64
            return f"data:{mime};base64,{base64.b64encode(data).decode()}"
        except Exception:
            pass
    return None
```

**3. `_base.html.j2` — Logo-Block:**
```html
<div class="doc-header__logo">
  {% if org.logo_url %}
    <img src="{{ org.logo_url }}" alt="{{ org.name }}" class="doc-header__logo-img">
  {% else %}
    {# Fallback: QPR-2026-Wortmarke als SVG-Inline #}
    <div class="doc-header__logo-wordmark">
      <span class="wm-qpr">QPR</span><span class="wm-year">2026</span>
    </div>
  {% endif %}
</div>
```

**4. `base.css` — Logo-Klassen:**
```css
.doc-header__logo {
  display: flex;
  align-items: center;
  height: 40px;          /* Maximalhöhe im Header */
}

.doc-header__logo-img {
  max-height: 40px;
  max-width: 160px;
  object-fit: contain;
}

/* Fallback: QPR-2026-Wortmarke */
.doc-header__logo-wordmark {
  font-family: Arial, sans-serif;
  font-weight: 700;
  line-height: 1;
}
.wm-qpr {
  font-size: 18px;
  color: #1a3a5c;       /* QPR-Dunkelblau */
  letter-spacing: 1px;
}
.wm-year {
  font-size: 12px;
  color: #4a7ab5;       /* QPR-Hellblau */
  margin-left: 2px;
  vertical-align: middle;
}
```

**5. Invariante:** Ein leerer `<div>`-Platzhalter (kein Logo, kein Fallback-Text) darf nie entstehen. Die `{% if %}/{% else %}` -Logik in `_base.html.j2` stellt sicher, dass immer entweder das Kunden-Logo oder die QPR-2026-Wortmarke gerendert wird.

**6. Upload-Flow (UI):** Im Konto-Stammdaten-Bereich (analog zum CSV-Import aus Phase 4): Upload-Feld „Dienstlogo (PNG/JPEG, max. 2 MB)"; beim Speichern wird das Bild in `document_storage` abgelegt, der `logo_storage_key` in der Organization-Tabelle gesetzt. Sofortvorschau des generierten Headers empfohlen.

---

## Zusammenfassung

**Fragen auditiert:** 20 (QB1: 9, QB2: 6, QB3: 5 Prüfbogen B inkl. QB3.3 mit 5 Items → insgesamt alle item_codes)

**Alle Fragen haben jetzt einen Lösungsweg** (Prinzip 2 — lückenlose Lösbarkeit erfüllt).

**Doppelfragen:** 1 identifiziert und aufgeteilt (QB1.1.1 → QB1.1.1a/b).

**Neue Vorlagen spezifiziert (5):**
1. `betreuungsverlaufsdokumentation` — Verlaufsdoku für Betreuungsbesuche (QB1.2.3, QB1.3.x, QB1.4.3)
2. `betreuungsplanung_1b` — Betreuungsplanung §36 SGB XI (QB1.4.2, QB1.4.3, QB3.3.5)
3. `qualifizierungsnachweis_betreuungskraft` — §53b-Nachweis 173 UE (QB3.3.1)
4. `massnahmenplan_qm` — PDCA-Maßnahmenprotokoll (QB3.1.2, QB3.1.4)
5. `hygiene_begehungsprotokoll_1b` — Hygiene-Begehungsprotokoll 1b (QB3.2.3, QB3.2.4)

**Sonderpfade:**
- **Mitarbeiter-Qualifikations-Check:** QB3.3.1–3.3.4 (functions: leitung, stellv_leitung, betreuungskraft)
- **Leitlinien:** KRINKO/RKI kostenfrei verlinkbar (QB3.2.2); DNQP-Standards kostenpflichtig — nur Zusammenfassung + Bestelllink + Umsetzungs-SOP-Generator

**Querschnitt-Design:**
- Leitlinien-Bibliothek: Datenmodell, UI-Flow und Urheberrechts-Compliance vollständig spezifiziert
- Mitarbeiter-Qualifikations-Check: Service-Design (Pseudocode) + UI-Ampel-Anzeige
- Antwort-Reframing: 6 wiederverwendbare Muster für ABCD / binär / freitext — alle lösungsorientiert
- Logo-Fallback: Vollständige Implementierungs-Spec für `_build_context`, `_base.html.j2`, `base.css`
