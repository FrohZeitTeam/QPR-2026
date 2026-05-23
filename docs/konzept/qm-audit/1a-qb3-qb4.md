# QM-Audit: Teil 1a — QB3 (Ärztlich verordnete Maßnahmen) + QB4 (Angehörige/Gewaltschutz)

> Erstellt: 2026-05-23 | Katalog: `qpr_2026_teil_1a_2026_2.yaml` | Version: 2026.2
>
> Grundlage: 5 Prinzipien aus `docs/konzept/qm-frage-entwurf-mapping.md`.
> QB3 = ABCD-Score je verordneter Maßnahme. QB4 = Freitext/Beratungsanlass, **kein Score**.

---

## 1. Frage-Tabelle QB3

### QB3.1 — Häusliche Krankenpflege (HKP-RL Ziffer 6–31d), je verordneter Maßnahme

> **Strukturhinweis:** Die vier Leitfragen 3.1.1–3.1.4 werden im Prüfbogen für **jede** der bis zu 31 HKP-Maßnahmen separat bewertet (Mehrfachinstanziierung). Das aktuelle Datenmodell bildet diese „je Maßnahme"-Schleife noch nicht ab — das ist eine bekannte Modell-Lücke (Katalog-Mapping.md). Die Antwortoptionen unten gelten **pro Maßnahmen-Instanz**.

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB3.1.1** | „Wurden die Maßnahmen entsprechend der ärztlichen An- bzw. Verordnung erbracht?" | **Wird [Maßnahme X] genau so durchgeführt, wie ärztlich verordnet — Technik, Häufigkeit und Dokumentation?** | **A — Ja, verordnungskonform durchgeführt und dokumentiert** → Leistungsnachweis liegt vor. / **B — Durchführung nachvollziehbar, Dokumentation lückenhaft** → Handlungsfeld Dokumentation: BESTEHENDES_TEMPLATE:`behandlungspflege_leistungsnachweis` verbessern. / **C — Wichtige Verordnungsparameter nicht eingehalten** → Sofortkontrolle: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + neues EREIGNISLOG. / **D — Maßnahme nicht oder falsch erbracht** → Unverzüglich Arzt informieren: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. | BESTEHENDES_TEMPLATE:`behandlungspflege_leistungsnachweis` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + LAUFENDER-NACHWEIS (ärztliche Verordnung/Genehmigung im Slot `qb3.aerztl_verordnungen`) | Kernfrage für alle 31 HKP-Maßnahmen; D-Trigger ist Nicht-Erbringung oder falsche Technik. Formulierung „genau so" ist klarer als „entsprechend". |
| **QB3.1.2** | „Ist eine bedarfsorientierte Kommunikation mit dem verordnenden Arzt erkennbar (z. B. bei gesundheitlichen Veränderungen, vor Ablauf der Verordnung, bei unklarer Verordnung)?" | **Wird der Arzt bei Veränderungen, unklarer Verordnung oder vor Ablauf der Verordnung informiert — und ist das nachvollziehbar dokumentiert?** | **A — Ja, Kommunikation dokumentiert und zeitgerecht** → Arzt-Kommunikationsblatt aktuell. / **B — Kommunikation fand statt, aber nicht vollständig dokumentiert** → Nachdokumentation: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. / **C — Kommunikation mit dem Arzt fehlt, obwohl nötig gewesen wäre** → Jetzt aufholen: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + NEUES_TEMPLATE:`hkp_kommunikationslog` (Spec siehe Abschnitt 3). | BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + LAUFENDER-NACHWEIS (Kommunikationseinträge in der Pflegedokumentation) | C-Trigger „fehlende Bedarfskommunikation" ist der häufigste Abzug bei HKP. Die Frage enthält eine versteckte Doppelfrage (Veränderungen + Ablauf + unklare Verordnung) — in der Verbesserung auf das Kernkriterium „zeitgerechte, belegte Kommunikation" reduziert. Aufteilen → Abschnitt 2. |
| **QB3.1.3** | „Wurden die vertraglich definierten Qualifikationsanforderungen berücksichtigt (§ 132a Abs. 4 SGB V)?" | **Ist die Pflegekraft, die [Maßnahme X] durchführt, nach § 132a Abs. 4 SGB V qualifiziert?** | **A — Ja, Qualifikation und Einsatz sind nachgewiesen** → Tourenplan und Qualifikationsnachweis stimmen überein. / **B — Qualifikation vorhanden, Tourenplanung nicht ausreichend dokumentiert** → Dienstplan anpassen: BESTEHENDES_TEMPLATE:`dienst_tourenplan`. / **C — Qualifikationsanforderung nicht erfüllt** → Einsatz prüfen, Schulung einleiten: MITARBEITER-LINK (Personalstamm → Qualifikationsfeld) + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register`. | MITARBEITER-LINK (Personalstamm → `primary_qualification` + `functions`) + BESTEHENDES_TEMPLATE:`dienst_tourenplan` + BESTEHENDES_TEMPLATE:`qualifikationsmatrix` | Qualifikationsfragen = Mitarbeiter-Sonderpfad (Prinzip 5). Automatischer Check: Tourenplan-Eintrag gegen `StaffMember.primary_qualification` und `functions` abgleichen. Norm: § 132a Abs. 4 SGB V. |
| **QB3.1.4** | „Entspricht die Durchführung der jeweiligen Maßnahme dem aktuellen Stand des Wissens?" | **Wird [Maßnahme X] nach dem anerkannten fachlichen Standard durchgeführt — z. B. korrekte Technik, Asepsis, Dokumentation?** | **A — Ja, fachgerecht und leitlinienkonform** → Kein Handlungsbedarf. / **B — Überwiegend korrekt, kleinere Abweichungen** → Maßnahme intern besprechen: BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop` (Thema: jeweilige HKP-Maßnahme). / **C/D — Fachlich relevante Lücken oder unsachgemäße Durchführung** → SOP erstellen + Schulung: BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop` + LEITLINIE:DNQP-Expertenstandard (je Maßnahme) + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register`. | LEITLINIE:DNQP-Expertenstandards (Standard-spezifisch: Wundversorgung, Schmerz, Sturzprophylaxe, Dekubitus, Ernährung) + BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop` + NEUES_TEMPLATE:`leitlinien_checkliste_hkp` (Spec Abschnitt 3) | Maßnahmenspezifische LF4 (kommt nicht bei jeder Maßnahme vor, z. B. fehlt bei 3.1.5 Blutzucker). „Stand des Wissens" = Leitlinien-Sonderpfad (Prinzip 4). D-Trigger: Weitergehende Aspekte (z. B. Asepsis bei Wundversorgung) nicht beachtet. |

---

### QB3.2 — Außerklinische Intensivpflege (AKI, § 37c SGB V)

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB3.2.1** | „Erfolgte eine sachgerechte Aufnahme bzw. Übernahme der versorgten Person?" | **Wurde die Person bei Aufnahme vollständig übergeben — mit AKI-Verordnung, Weaningpotenzial-Einschätzung und individuellem Beatmungsplan?** | **A — Ja, vollständige und dokumentierte Aufnahme/Übernahme** → Unterlagen liegen vor. / **B — Aufnahme erfolgt, aber Weaningpotenzial oder Beatmungsplan fehlt** → Jetzt ergänzen: NEUES_TEMPLATE:`aki_aufnahmedokumentation` (Spec Abschnitt 3). / **C — Wesentliche Aufnahmeinformationen fehlen** → Arzt kontaktieren und Lücken schließen: NEUES_TEMPLATE:`aki_aufnahmedokumentation` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. | NEUES_TEMPLATE:`aki_aufnahmedokumentation` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + LAUFENDER-NACHWEIS (§ 132l Abs. 5-Vertrag) | Nur relevant bei Auf-/Übernahme in den letzten 6 Monaten. Weaning-Potenzial ist bei beatmeten/trachealkanülierten Personen obligat. Bisher kein Aufnahme-Template für AKI vorhanden. |
| **QB3.2.2** | „Erfolgt eine angemessene Reaktion auf Gefährdungen einschließlich Notfallvorbereitung?" | **Sind die spezifischen AKI-Risiken (Dekubitus, Beatmungsausfall, Stromversorgung, Weaning-Erschöpfung) erfasst und Notfallmaßnahmen hinterlegt?** | **A — Ja, alle Risiken erfasst und Notfallplan aktuell** → Notfallplan liegt vor. / **B — Notfallplan vorhanden, aber AKI-spezifische Szenarien nicht vollständig** → Notfallplan ergänzen: BESTEHENDES_TEMPLATE:`notfallplan`. / **C — Gefährdungen erkannt, aber keine Reaktion** → Sofort nachholen: BESTEHENDES_TEMPLATE:`notfallplan` + NEUES_TEMPLATE:`aki_risikoplan` (Spec Abschnitt 3). | BESTEHENDES_TEMPLATE:`notfallplan` + NEUES_TEMPLATE:`aki_risikoplan` | C-Trigger: keine Reaktion auf Risiken (Dekubitus, Sturz, Weaning-Erschöpfung, Stromversorgung für Beatmungsgerät). AKI-spezifische Gefährdungsszenarien sind durch den generischen Notfallplan nur teilweise abgedeckt. |
| **QB3.2.3** | „Wird die AKI entsprechend der ärztlichen An- bzw. Verordnung erbracht?" | **Werden Therapieziele, Vitalparameter-Grenzen und das Weaningprotokoll laut Verordnung eingehalten und dokumentiert?** | **A — Ja, verordnungskonform durchgeführt und dokumentiert** → Vitalwertprotokoll und Behandlungspflege-LN aktuell. / **B — Durchführung stimmt überein, Dokumentation lückenhaft** → Nachdokumentieren: BESTEHENDES_TEMPLATE:`vitalwertprotokoll` + BESTEHENDES_TEMPLATE:`behandlungspflege_leistungsnachweis`. / **D — Therapieziele oder Weaningprotokoll nicht eingehalten** → Sofortkontakt Arzt: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. | BESTEHENDES_TEMPLATE:`vitalwertprotokoll` + BESTEHENDES_TEMPLATE:`behandlungspflege_leistungsnachweis` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` | D-Trigger explizit: Therapieziele, Vitalparameter, Weaningpotenzial nicht beachtet. Engste Verknüpfung mit QB3.2.1 (Verordnungsgrundlage). |
| **QB3.2.4** | „Erfolgt eine regelmäßige Kommunikation mit dem Arzt?" | **Wird der behandelnde Arzt regelmäßig — insbesondere bei Beatmungsveränderungen und Weaningfortschritt — informiert und ist das dokumentiert?** | **A — Ja, regelmäßige und dokumentierte Arztkommunikation** → Kommunikationsblatt führt Verlauf. / **B — Kommunikation findet statt, aber unvollständig dokumentiert** → Nachdokumentieren: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. / **C — Keine Arzt-Kommunikation** → Sofort einrichten: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + NEUES_TEMPLATE:`hkp_kommunikationslog`. | BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + NEUES_TEMPLATE:`hkp_kommunikationslog` | C-Trigger: keine Arzt-Kommunikation. AKI erfordert intensivere Kommunikation als Standard-HKP — ggf. spezifischerer Kommunikationsrhythmus nötig. |
| **QB3.2.5** | „Stimmt die Leistungserbringung mit den vertraglichen Vereinbarungen überein (§ 132l Abs. 5 SGB V)?" | **Stimmt das, was täglich getan wird, mit dem § 132l-Vertrag überein — Leistungsumfang, Qualifikation, Dokumentationspflichten?** | **A — Ja, vollständig vertragskonform** → Kein Handlungsbedarf. / **B — Vertrag vorhanden, aber Abweichungen in der Leistungserbringung** → Abklärung mit Leitung: LAUFENDER-NACHWEIS (§ 132l-Vertrag) + BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop`. / **C — Vertrag nicht vollständig umgesetzt** → Vertrag prüfen + ggf. nachverhandeln: LAUFENDER-NACHWEIS (§ 132l-Vertrag). | LAUFENDER-NACHWEIS (§ 132l Abs. 5 SGB V-Vertrag im Slot `qb3.aerztl_verordnungen`) + BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop` | Norm: § 132l Abs. 5 SGB V. Vertragsprüfung = keine generierbare Vorlage, da Originalvertrag Praxisnachweis ist. |
| **QB3.2.6** | „Entspricht die Durchführung dem aktuellen Stand des Wissens?" | **Werden Beatmungsgerät, Absaugung, Tracheostoma und Notfallmanagement nach anerkanntem Standard bedient und gepflegt?** | **A — Ja, fachgerecht nach aktuellem Standard** → Kein Handlungsbedarf. / **B — Überwiegend korrekt, einzelne Abweichungen** → Schulung einplanen: BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register` + BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop` (Thema: Beatmungspflege). / **C — Fehlende Qualifikation für AKI** → Einsatz überprüfen: MITARBEITER-LINK + LEITLINIE:DGP-Empfehlungen außerklinische Intensivpflege. | MITARBEITER-LINK (Personalstamm → AKI-Qualifikation) + BESTEHENDES_TEMPLATE:`verfahrensanweisung_sop` + LEITLINIE:DGP-Empfehlungen AKI + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register` | C-Trigger: fehlende Qualifikation (§ 132l Abs. 5-Vertrag). Bereiche: Tracheostoma, Sekret-/Dysphagiemanagement, Beatmungsgerät, Masken-NIV, Medizinprodukte-BetreibVO. D-Trigger: vermeidbare Belastungen durch unsachgemäße Gerätenutzung. |
| **QB3.2.7** | „Erfolgt eine Information und Anleitung der An- und Zugehörigen?" | **Wurden Angehörige in die Pflege und den Umgang mit dem Beatmungsgerät eingewiesen — und ist das dokumentiert?** | **A — Ja, Anleitung dokumentiert und wiederholt** → Angehörigen-Kommunikationsprotokoll führt Verlauf. / **B — Anleitung erfolgte, aber nicht vollständig dokumentiert** → Nachdokumentieren: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll`. / **C — Keine Anleitung der Angehörigen** → Jetzt einrichten: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` + NEUES_TEMPLATE:`aki_angehoerigen_schulungsnachweis` (Spec Abschnitt 3). | BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` + NEUES_TEMPLATE:`aki_angehoerigen_schulungsnachweis` | Angehörigenanleitung bei AKI ist besonders kritisch (Notfallsituation, Gerätehandhabung). Bestehende QB4-Vorlage ist generisch — spezifischer Schulungsnachweis für AKI sinnvoll. |
| **QB3.2.8** | „Sind die Maßnahmen bedarfsgerecht?" | **Passen die Intensivpflegemaßnahmen zum tatsächlichen Zustand der Person — zu Atemfunktion, Mobilität und Weaningpotenzial?** | **A — Ja, Maßnahmen entsprechen dem aktuellen Bedarf** → Maßnahmenplanung aktuell. / **B — Maßnahmen passend, aber Evaluation fehlt** → Regelmäßige Bedarfsprüfung dokumentieren: BESTEHENDES_TEMPLATE:`pflegeplanung`. / **C — Maßnahmen nicht bedarfsgerecht** → Arzt und Leitung einbeziehen: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + BESTEHENDES_TEMPLATE:`pflegeplanung`. | BESTEHENDES_TEMPLATE:`pflegeplanung` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` | Bedarfsgerechtigkeit bei AKI schließt Weaningfortschritt ein (Hinführung zu Dekanülierung/Entwöhnung). |

---

### QB3.3 — Psychiatrische häusliche Krankenpflege (pHKP, HKP-RL Ziffer 27a)

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB3.3.1** | „Erfolgte eine sachgerechte Aufnahme bzw. Übernahme der versorgten Person?" | **Wurde die Person bei pHKP-Aufnahme vollständig übergeben — mit ärztlichem Behandlungsplan, psychiatrischer Anamnese und individuellem Krisenplan?** | **A — Ja, vollständige Aufnahme/Übernahme mit Behandlungsplan** → Unterlagen vollständig. / **B — Aufnahme erfolgt, aber Behandlungsplan oder Krisenplan fehlt** → Jetzt ergänzen: NEUES_TEMPLATE:`phkp_aufnahmedokumentation` (Spec Abschnitt 3). / **C — Wesentliche Aufnahmeinformationen fehlen** → Arzt kontaktieren: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + NEUES_TEMPLATE:`phkp_aufnahmedokumentation`. | NEUES_TEMPLATE:`phkp_aufnahmedokumentation` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + LAUFENDER-NACHWEIS (pHKP-Verordnung inkl. Behandlungsplan) | Nur relevant bei Aufnahme in den letzten 6 Monaten. Besondere Anforderung: ärztlicher Behandlungsplan ist Pflichtbestandteil (HKP-RL Ziffer 27a). Kein pHKP-Aufnahmebogen vorhanden — Lücke. |
| **QB3.3.2** | „Erfolgt eine angemessene Reaktion auf Gefährdungen und Krisensituationen?" | **Gibt es einen dokumentierten Krisenplan — und wird bei Eskalation (z. B. Suizidgefahr, Fremdaggression) nachvollziehbar reagiert?** | **A — Ja, Krisenplan vorhanden und Reaktion dokumentiert** → Kein Handlungsbedarf. / **B — Krisenplan vorhanden, aber Reaktion im Ernstfall nicht dokumentiert** → Ereignisprotokoll führen: EREIGNISLOG (Kriseneintrag in der Pflegedokumentation). / **D — Keine Krisenbewältigung** → Sofort Krisenplan entwickeln: NEUES_TEMPLATE:`phkp_krisenplan` (Spec Abschnitt 3) + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. | NEUES_TEMPLATE:`phkp_krisenplan` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + EREIGNISLOG | D-Trigger: keine Krisenbewältigung. Psychiatrische Krisenplanung erfordert personenspezifische Inhalte (Frühwarnzeichen, Deeskalationsstrategien, Notfallkontakte). |
| **QB3.3.3** | „Wird die pHKP entsprechend der ärztlichen An- bzw. Verordnung erbracht?" | **Werden die pHKP-Maßnahmen so durchgeführt, wie im Behandlungsplan verordnet — und ist das dokumentiert?** | **A — Ja, plangemäß und dokumentiert** → Leistungsnachweis führt Verlauf. / **B — Durchführung plangemäß, Dokumentation unvollständig** → Nachdokumentieren: BESTEHENDES_TEMPLATE:`behandlungspflege_leistungsnachweis`. / **D — pHKP nicht verordnungsgemäß** → Arzt informieren + Plan anpassen: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt`. | BESTEHENDES_TEMPLATE:`behandlungspflege_leistungsnachweis` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + LAUFENDER-NACHWEIS (pHKP-Verordnung/Behandlungsplan) | D-Trigger: pHKP nicht verordnungsgemäß (z. B. Behandlungsplan-Ziele nicht verfolgt). |
| **QB3.3.4** | „Sind die Maßnahmen bedarfsgerecht und stärken sie Alltagsbewältigung und Pflegeakzeptanz?" | **Passen die pHKP-Maßnahmen zum aktuellen Zustand — fördern sie Alltagskompetenz, Krisenvermeidung und Behandlungsbereitschaft?** | **A — Ja, Maßnahmen bedarfsgerecht und im Verlauf überprüft** → Maßnahmenplanung aktuell. / **B — Maßnahmen passend, Evaluation fehlt** → Wirksamkeit dokumentieren: BESTEHENDES_TEMPLATE:`pflegeplanung`. / **C — Maßnahmen nicht (ausreichend) am Bedarf orientiert** → Behandlungsplan-Aktualisierung mit Arzt: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + BESTEHENDES_TEMPLATE:`pflegeplanung`. | BESTEHENDES_TEMPLATE:`pflegeplanung` + BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` | Maßnahmenarten: Aufbau Pflegebeziehung, Krisenbewältigung, Handlungsstrategien, Kommunikations-/Alltagskompetenz, psychoedukative Maßnahmen, Tagesstruktur. Bedarfsgerechtigkeit = Verlaufsbeurteilung anhand Behandlungsplan. |
| **QB3.3.5** | „Erfolgt eine Anleitung und Beratung der An- und Zugehörigen?" | **Werden Angehörige zum Umgang mit psychiatrischen Krisen und zur Unterstützung der Pflegeakzeptanz beraten — und ist das dokumentiert?** | **A — Ja, Anleitung regelmäßig und dokumentiert** → Protokoll liegt vor. / **B — Beratung findet statt, fehlt in der Dokumentation** → Nachdokumentieren: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll`. / **C — Keine Anleitung der Angehörigen** → Jetzt einrichten: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll`. | BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` | Angehörigenberatung ist bei pHKP besonders wichtig (Schutzfunktion, Frühwarnzeichen). Systematischer Einbezug des sozialen Umfelds. |
| **QB3.3.6** | „Erfolgt eine Kommunikation mit dem Arzt und ggf. mit weiteren Beteiligten?" | **Wird der verordnende Arzt und ggf. das psychiatrische Netzwerk regelmäßig einbezogen — z. B. durch Fallbesprechungen?** | **A — Ja, Kommunikation regelmäßig und dokumentiert (inkl. Fallbesprechungen)** → Protokolle vorhanden. / **B — Kommunikation erfolgt, aber Fallbesprechungen fehlen oder nicht dokumentiert** → Fallbesprechungsprotokoll einführen: NEUES_TEMPLATE:`fallbesprechungsprotokoll_phkp` (Spec Abschnitt 3). / **C — Keine Arzt-Kommunikation / keine Zusammenarbeit mit Beteiligten** → Sofort einrichten: BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + NEUES_TEMPLATE:`fallbesprechungsprotokoll_phkp`. | BESTEHENDES_TEMPLATE:`arzt_kommunikationsblatt` + NEUES_TEMPLATE:`fallbesprechungsprotokoll_phkp` | C-Trigger: keine Arzt-Kommunikation und keine Zusammenarbeit mit weiteren Beteiligten (z. B. Tagesstätten, Sozialpsychiatrischer Dienst). Fallbesprechungen mit externen Beteiligten sind bei pHKP ein eigener Qualitätsaspekt. |
| **QB3.3.7** | „Stimmt die Leistungserbringung mit dem Vertrag überein (§ 132a Abs. 4 SGB V)?" | **Wird die pHKP so erbracht, wie es der § 132a-Vertrag vorschreibt — und haben die eingesetzten Fachkräfte die geforderte psychiatrische Qualifikation?** | **A — Ja, vollständig vertragskonform und Qualifikation nachgewiesen** → Kein Handlungsbedarf. / **B — Vertrag wird eingehalten, Qualifikationsnachweis nicht vollständig hinterlegt** → Nachreichen: MITARBEITER-LINK + BESTEHENDES_TEMPLATE:`qualifikationsmatrix`. / **C — Fehlende Qualifikation für pHKP** → Einsatz überprüfen + Schulung: MITARBEITER-LINK + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register`. | MITARBEITER-LINK (Personalstamm → pHKP-Qualifikation, § 132a-Weiterbildungsnachweis) + BESTEHENDES_TEMPLATE:`qualifikationsmatrix` + LAUFENDER-NACHWEIS (§ 132a Abs. 4 SGB V-Vertrag) | C-Trigger: fehlende Qualifikation (§ 132a Abs. 4-Anforderungen). Qualifikations-Sonderpfad (Prinzip 5) + Vertragsnachweis. |

---

## 1. Frage-Tabelle QB4

> **QB4-Besonderheit:** QB4 trägt **keinen Score** (kein A/B/C/D). Prüfergebnis ist Freitext als Beratungsanlass — keine Defizitsuche, keine Bewertung. Antwortoptionen sind daher gesprächsorientiert und enden im schlimmsten Fall mit einer Beratungs- oder Unterstützungsressource, **nie mit einem roten Status-Stempel**. Das Leitbild ist: Gemeinsame Reflexion, keine Verurteilung.

### QB4.1 — Zusammenarbeit mit An- und Zugehörigen

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (beratungsorientiert, kein Score) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB4.1.1** | „Wurden Gespräche über die Pflegesituation geführt?" | **Findet regelmäßig ein fachlicher Austausch mit Angehörigen über die Pflegesituation statt?** | **Ja, regelmäßig und dokumentiert** → Protokoll vorhanden. / **Ja, aber nicht systematisch festgehalten** → Jetzt strukturieren: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll`. / **Selten oder bisher noch nicht** → Gesprächsformat einrichten: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` — dieser Bereich wird beim Prüfer als Beratungsanlass vermerkt. | BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` | Ausdrücklich KEINE Defizitsuche. Freitext-Beratungsanlass, kein Score. Formulierung bewusst ohne Vorwurf, lösungsorientiert. |
| **QB4.1.2** | „Wurden feste Vereinbarungen zur gemeinsamen Gestaltung getroffen?" | **Gibt es klare, schriftliche Absprachen mit Angehörigen darüber, wie die Pflege gemeinsam gestaltet wird?** | **Ja, schriftlich vereinbart und dokumentiert** → Protokoll vorhanden. / **Mündlich ja, aber nicht schriftlich** → Jetzt festhalten: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll`. / **Noch keine festen Vereinbarungen** → Strukturiertes Gespräch anbieten: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` — Beratungsanlass für Prüfer. | BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` | Beratungsanlass, kein Bewertungspunkt. Schriftliche Absprachen stärken Planbarkeit für beide Seiten. |
| **QB4.1.3** | „Wurde auf die Wünsche der An- und Zugehörigen eingegangen?" | **Werden Wünsche und Anregungen der Angehörigen in die Pflegegestaltung einbezogen?** | **Ja, regelmäßig und dokumentiert** → Kein Handlungsbedarf. / **Ja, im Gespräch, aber ohne Dokumentation** → Rückmeldungen festhalten: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll`. / **Bisher noch kein strukturierter Prozess** → Austauschformat entwickeln: BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` + BESTEHENDES_TEMPLATE:`beschwerdeformular` (für förmliche Wünsche). | BESTEHENDES_TEMPLATE:`angehoerigen_kommunikationsprotokoll` + BESTEHENDES_TEMPLATE:`beschwerdeformular` | Bezieht sich auf Wünsche zur Pflegegestaltung (nicht auf Qualifikation oder Verordnung). Beschwerdeformular als ergänzende Option für förmlich vorgebrachte Wünsche. |

---

### QB4.2 — Erfassung von und Reaktion auf Anzeichen von Gewalt, Vernachlässigung, Unterversorgung

> **Besonderer Gesprächscharakter:** QB4.2 ist ein Fachgespräch mit Mitarbeitenden — kein Audit gegen Dokumentation. Ziel ist die gemeinsame Reflexion von Handlungsstrategien, nicht die Feststellung von Fehlern. Alle Optionen enden in unterstützenden Ressourcen.

| item_code | Frage (Ist) | Frage (VERBESSERT) | Antwortoptionen (beratungsorientiert, kein Score) | Lösungsweg | Bemerkung |
|---|---|---|---|---|---|
| **QB4.2.1** | „Wurden mögliche Anzeichen wahrgenommen?" | **Wurden im Versorgungsalltag Anzeichen für mögliche Gewalt, Vernachlässigung oder Unterversorgung bemerkt — und spricht das Team darüber?** | **Ja, und es gab Reaktionen darauf** → Kein Handlungsbedarf; dokumentierte Reaktion vorhanden. / **Ja, aber im Team noch unsicher, wie damit umzugehen ist** → Beratung anbieten: BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` (Meldekette) + BESTEHENDES_TEMPLATE:`meldeprotokoll_gewalt`. / **Bisher nicht bewusst thematisiert** → Sensibilisierung durch Schulung: BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register` — Beratungsanlass für Prüfer. | BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` + BESTEHENDES_TEMPLATE:`meldeprotokoll_gewalt` + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register` | Freitext, kein Score. Beratungsfokus: gemeinsame Strategieentwicklung statt Bewertung. Schulungsnachweise als Lücken-Praxisnachweis (Slot `qb4.schulung_gewaltpraevention`). |
| **QB4.2.2** | „Wie wurde reagiert bzw. welche Maßnahmen wurden ergriffen?" | **Wenn Anzeichen wahrgenommen wurden: Welche Schritte hat das Team unternommen — intern und ggf. extern?** | **Maßnahmen eingeleitet und dokumentiert** → Meldeprotokoll vorhanden. / **Intern besprochen, aber nicht dokumentiert** → Nacherfassen: BESTEHENDES_TEMPLATE:`meldeprotokoll_gewalt`. / **Noch unsicher, welche Schritte richtig wären** → Meldekette im Gewaltschutzkonzept nachlesen: BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` + Beratung durch Prüfer. | BESTEHENDES_TEMPLATE:`meldeprotokoll_gewalt` + BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` | Beratungsanlass — der Prüfer informiert über externe Anlaufstellen (Polizei, Betreuungsgericht, Aufsicht). Meldepflicht § 47 Abs. 3 SGB XI. |
| **QB4.2.3** | „Welche Fragen oder Unsicherheiten im Umgang bestehen?" | **Wo fühlt sich das Team noch unsicher — bei der Wahrnehmung von Anzeichen, bei der Meldepflicht oder im Umgang mit Betroffenen?** | **Keine akuten Unsicherheiten — Team fühlt sich sicher** → Kein Handlungsbedarf. / **Unsicherheiten bei einzelnen Themen (z. B. Meldepflicht, Deeskalation)** → Gezieltes Angebot: BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` (Abschnitt Meldekette/Schulung) + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register`. / **Grundsätzliche Unsicherheiten vorhanden** → Schulung planen: BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register` + LEITLINIE:Handlungsempfehlungen Gewalt in der Pflege (BMFSFJ) — Beratungsanlass für Prüfer. | BESTEHENDES_TEMPLATE:`gewaltschutzkonzept` + BESTEHENDES_TEMPLATE:`fortbildungsnachweis_register` + LEITLINIE:BMFSFJ-Handlungsempfehlungen „Gewalt gegen ältere Menschen" | [?]-Markierung im YAML: Bezug des zusätzlichen Felds „Allgemeine Anmerkungen zur Prüfung" ist unklar (nur QB4.2 oder gesamte Prüfung). Empfehlung: als eigenes Freitext-Feld außerhalb des Item-Schemas führen. |

---

## 2. Doppelfragen — Aufteilung

| item_code | Problem | Empfohlene Aufteilung |
|---|---|---|
| **QB3.1.2** | Drei Auslöser in einer Frage: (a) gesundheitliche Veränderung, (b) Verordnungsablauf, (c) unklare Verordnung. Alle drei sind eigenständige Kommunikationsanlässe mit unterschiedlichen Zeitdrucken. | **QB3.1.2a** „Wird der Arzt bei relevanten Zustandsveränderungen informiert?" / **QB3.1.2b** „Wird die Arzkommunikation vor Verordnungsablauf sichergestellt?" / **QB3.1.2c** „Werden unklare Verordnungsparameter sofort mit dem Arzt geklärt?" — Im MVP genügt die verbesserte Einzel-Frage; Katalog-Aufsplittung für Version 2027 empfohlen. |
| **QB3.2.6** | Sieben Bereiche in einer Frage: Gesundheitsüberwachung, Tracheo-/Trachealkanülenmanagement, Sekret-/Dysphagiemanagement, Beatmungsgerät, Inhalation/Absaugung, NIV-Masken, Vitalparameter, Notfall-/Krisenmanagement, Medizinprodukte-BetreibVO. | Für den Readiness-Check: Clustern nach (a) Gerätekompetenz, (b) Pflegekompetenz, (c) Notfallkompetenz als drei Sub-Checkboxen unter QB3.2.6. Vollständige Aufsplittung in 3 eigenständige Items für Katalog-Version 2027. |
| **QB3.3.4** | Zwei Anforderungen: Bedarfsgerechtigkeit + Stärken von Alltagsbewältigung/Pflegeakzeptanz. | **QB3.3.4a** „Sind die Maßnahmen aktuell auf den Zustand der Person abgestimmt?" / **QB3.3.4b** „Werden Alltagskompetenz und Bereitschaft zur Behandlung aktiv gefördert?" |
| **QB3.3.6** | Zwei Kommunikationsziele: (a) Arzt und (b) weitere Beteiligte (Tagesstätten etc.) mit sehr unterschiedlichen Anforderungen. | **QB3.3.6a** „Wird der verordnende Arzt regelmäßig einbezogen?" / **QB3.3.6b** „Werden weitere Beteiligte (z. B. Sozialpsychiatrischer Dienst) in die Versorgung eingebunden?" |

---

## 3. Lücken / neue Vorlagen

Fragen, für die kein ausreichendes Template existiert:

### 3.1 `hkp_kommunikationslog`
- **Name:** HKP-Kommunikationsprotokoll (laufend)
- **Zweck:** Lückenlose Dokumentation aller pflege-relevanten Arzt-Kommunikationsereignisse je Person je Monat — über das einzelne Gesprächsblatt (`arzt_kommunikationsblatt`) hinaus als strukturierter Verlauf.
- **Felder:** Person/Datum/Uhrzeit | Kommunikationsanlass (Zustandsveränderung / Verordnungsablauf / Unklarheit / Sonstiges) | Gesprächspartner (Name/Funktion) | Inhalt/Ergebnis | Eingeleitete Maßnahme | Handzeichen
- **Norm:** QB3.1.2 (Bedarfskommunikation), § 132a Abs. 4 SGB V
- **QB:** QB3 | **Slot:** `qb3.arztkommunikation`
- **Typ:** TEMPLATE (Blankoformular, laufend)

### 3.2 `aki_aufnahmedokumentation`
- **Name:** AKI-Aufnahme- und Übergabedokumentation
- **Zweck:** Strukturierte Erfassung aller bei Aufnahme/Übernahme erforderlichen AKI-spezifischen Informationen inkl. ärztlicher Verordnung, Weaningpotenzial-Einschätzung, Beatmungsparameter, Notfallkontakte.
- **Felder:** Aufnahmedatum/Übernahme von | Diagnose/Beatmungsindikation | Beatmungsgerät (Hersteller/Modell/Einstellungen) | Verordnende:r Arzt/Ärztin | Weaningpotenzial (ja/nein/unklar + Begründung) | Aktuelle Therapieziele | Besonderheiten Tracheostoma/Trachealkanüle | Notrufnummern Notarzt/Klinik | Übergabebestätigung Handzeichen
- **Norm:** § 37c SGB V, § 132l Abs. 5 SGB V, AKI-RL
- **QB:** QB3 | **Slot:** neuer Slot `qb3.aki_aufnahme` (nur 1a, nur bei AKI-Versorgung)
- **Typ:** TEMPLATE

### 3.3 `aki_risikoplan`
- **Name:** AKI-Risiko- und Notfallplan (personenspezifisch)
- **Zweck:** AKI-spezifische Risiken und Notfallszenarien, die über den allgemeinen Notfallplan hinausgehen (Beatmungsausfall, Stromversorgung, Weaningkrise, Kanülen-Notfall).
- **Felder:** Person/Datum | Risikoszenario (je Typ) | Sofortmaßnahmen je Szenario | Zuständige Person (Dienst/Leitung) | Externe Notfallnummer (Intensivstation/Beatmungsambulanz) | Stromversorgungssicherung (USV/Generator) | Revisionsintervall
- **Norm:** § 37c SGB V, AKI-RL, Medizinprodukte-BetreibVO
- **QB:** QB3 | **Slot:** `qb3.aki_aufnahme` oder eigenständig `qb3.aki_notfallplan`
- **Typ:** TEMPLATE

### 3.4 `aki_angehoerigen_schulungsnachweis`
- **Name:** Schulungsnachweis Angehörige / Bezugspersonen AKI
- **Zweck:** Dokumentation der Einweisung und Schulung von Angehörigen/Bezugspersonen in die Handhabung von Beatmungsgerät, Absaugung und Notfallmaßnahmen.
- **Felder:** Person/Datum | Angehörige:r (Name/Beziehung) | Schulungsinhalt (Checkliste: Gerätebedienung, Absaugung, Notfallprotokoll, Notruf) | Schulende Pflegefachkraft (Name/Unterschrift) | Angehörige:r verstanden/Unterschrift | Wiederholungsschulung (Datum)
- **Norm:** QB3.2.7, § 37c SGB V
- **QB:** QB3 | **Slot:** `qb3.arztkommunikation` oder neuer Slot `qb3.aki_angehoerigen_schulung`
- **Typ:** TEMPLATE

### 3.5 `phkp_aufnahmedokumentation`
- **Name:** pHKP-Aufnahme- und Behandlungsplan-Dokumentation
- **Zweck:** Strukturierte Erfassung der pHKP-Aufnahme inkl. ärztlichem Behandlungsplan, psychiatrischer Anamnese, Krisenfrühwarnzeichen und individuellem Krisenplan.
- **Felder:** Aufnahmedatum | Psychiatrische Diagnose (ICD-10) | Verordnende:r Arzt/Psychiater (Kontakt) | Ärztlicher Behandlungsplan (Ziele/Maßnahmen/Dauer) | Frühwarnzeichen für Krise | Krisenplan (Schritte/Kontakte) | Einbezogene Bezugspersonen | Übergabe-Handzeichen
- **Norm:** HKP-RL Ziffer 27a, § 132a Abs. 4 SGB V
- **QB:** QB3 | **Slot:** neuer Slot `qb3.phkp_behandlungsplan`
- **Typ:** TEMPLATE

### 3.6 `phkp_krisenplan`
- **Name:** Individueller pHKP-Krisenplan
- **Zweck:** Personenspezifischer, schnell abrufbarer Krisenplan für psychiatrische Eskalationssituationen im ambulanten Einsatz.
- **Felder:** Person/Datum | Psychiatrische Diagnose | Frühwarnzeichen (Liste) | Deeskalationsstrategien (was hilft dieser Person) | Krisenauslöser (was verschlimmert es) | Notfallkontakte (Arzt/PIA/Krise 24h) | Eigenes Wunsch-/Willensdokument vermerkt | Handzeichen Pflegefachkraft + Arzt
- **Norm:** HKP-RL Ziffer 27a, QB3.3.2
- **QB:** QB3 | **Slot:** `qb3.phkp_behandlungsplan`
- **Typ:** TEMPLATE

### 3.7 `fallbesprechungsprotokoll_phkp`
- **Name:** Fallbesprechungsprotokoll pHKP / interprofessionell
- **Zweck:** Strukturierte Dokumentation interprofessioneller Fallbesprechungen bei pHKP-Versorgung (Arzt, Pflegedienst, Tagesstätte, Sozialpsychiatrischer Dienst etc.).
- **Felder:** Datum/Ort | Teilnehmer (Name/Funktion/Institution) | Person/Fallbezug | Besprochene Themen | Ergebnisse/Vereinbarungen | Zuständigkeiten + Fristen | Nächste Besprechung | Handzeichen Leitung
- **Norm:** QB3.3.6, § 132a Abs. 4 SGB V
- **QB:** QB3 | **Slot:** `qb3.arztkommunikation` oder neuer Slot `qb3.phkp_fallbesprechung`
- **Typ:** TEMPLATE

### 3.8 `leitlinien_checkliste_hkp`
- **Name:** Leitlinien-Nutzungsnachweis HKP (je Maßnahmentyp)
- **Zweck:** Nachweis, dass für relevante HKP-Maßnahmen der aktuelle DNQP-Standard oder eine Fachleitlinie als Grundlage hinterlegt und ins QM-System integriert ist.
- **Felder:** HKP-Maßnahme | Maßgebliche Leitlinie/Expertenstandard (Titel + Version + Erscheinungsjahr) | Hinterlegt im QM (ja/nein/Fundstelle) | Schulung dazu durchgeführt (ja/nein/Datum) | Gültigkeitsüberprüfung (Datum) | Handzeichen QMB
- **Norm:** QB3.1.4, DNQP-Expertenstandards, § 113 SGB XI
- **QB:** QB3 | **Slot:** neuer Slot `qb3.leitlinien_register`
- **Typ:** TEMPLATE (Blankoregister)

---

## 4. Sonderpfade

### 4a. Mitarbeiter-Link (Prinzip 5)

| item_code | Anforderung | Automatischer Check gegen Personalstamm |
|---|---|---|
| QB3.1.3 | Qualifikation nach § 132a Abs. 4 SGB V je eingesetzter Fachkraft | `StaffMember.primary_qualification` + `functions` gegen Tourenplan-Einträge; Warnung wenn Fachkraft mit unzureichender Qualifikation verordnete HKP-Maßnahme erbringt |
| QB3.2.6 | AKI-spezifische Qualifikation (Weiterbildung Intensivpflege) | `StaffMember.additional_qualifications` auf AKI-Qualifikation prüfen; Warnung wenn kein AKI-qualifizierter MA im Dienst |
| QB3.3.7 | pHKP-Qualifikation (psych. Pflegeweiterbildung § 132a Abs. 4) | `StaffMember.additional_qualifications` auf pHKP-Qualifikation prüfen; Warnung wenn kein pHKP-qualifizierter MA |

**Empfehlung Datenmodell:** Neues Feld `StaffMember.specialty_qualifications[]` mit Werten `["aki", "phkp", "palliativ"]` für die Spezialweiterbildungen, die über `primary_qualification` nicht abbildbar sind.

### 4b. Leitlinien-Bibliothek (Prinzip 4)

| item_code | Benötigte Leitlinie/Standard | Lizenzhinweis |
|---|---|---|
| QB3.1.4 (allgemein) | DNQP-Expertenstandards (alle 8: Dekubitus, Sturz, Schmerz, Kontinenz, Ernährung, Wunde, Entlassung, Demenz) | Käuflich/lizenzpflichtig → QPR-2026 kann Verweis + Zusammenfassung bieten, keinen Volltext |
| QB3.1.4 (Wundversorgung, 3.1.27/28) | DNQP Expertenstandard „Pflege von Menschen mit chronischen Wunden" (aktuelle Fassung) | s.o. |
| QB3.2.6 | DGP-Empfehlungen zur außerklinischen Beatmung / AKI-RL (§ 37c SGB V) | Frei zugänglich (Bundesanzeiger/DGP-Website); Direktlink möglich |
| QB3.3.2 / QB3.3.4 | S3-Leitlinie Nationale Versorgungsleitlinie (je Diagnose ggf. spezifisch), DGPPN-Empfehlungen | Teils frei, teils kostenpflichtig → Verweis auf AWMF-Register |
| QB4.2.3 | BMFSFJ-Handlungsempfehlungen „Gewalt gegen ältere Menschen" | Frei zugänglich; Direktlink möglich |
| QB4.2.3 | Rechtliche Hinweise zu §§ 223 ff. StGB, § 47 Abs. 3 SGB XI | Gesetzestext frei verfügbar (gesetze-im-internet.de) |

**Empfehlung Ressourcen-Bibliothek:** Kuratierte Asset-Sammlung (Link + Kurz-Erläuterung + Aktualitätsdatum). Für DNQP: Verweis auf Bestellmöglichkeit statt Volltext. Für frei zugängliche Quellen: Direktlink + „In Mappe übernehmen" als PDF-Download.

---

## Zusammenfassung

**QB3** umfasst **18 Fragen** (3.1.1–3.1.4 für HKP je Maßnahme + 8 AKI + 7 pHKP). Alle Fragen haben jetzt einen Lösungsweg.

**Bestehende Templates, die QB3 abdecken (vollständig):**
`behandlungspflege_leistungsnachweis`, `arzt_kommunikationsblatt`, `medikamentenplan`, `wunddokumentation`, `schmerzprotokoll`, `vitalwertprotokoll`, `verfahrensanweisung_sop`, `pflegeplanung`, `notfallplan`, `qualifikationsmatrix`, `fortbildungsnachweis_register`, `dienst_tourenplan`, `angehoerigen_kommunikationsprotokoll`

**Neue Templates aus QB3 (8 Spezifikationen):**
`hkp_kommunikationslog`, `aki_aufnahmedokumentation`, `aki_risikoplan`, `aki_angehoerigen_schulungsnachweis`, `phkp_aufnahmedokumentation`, `phkp_krisenplan`, `fallbesprechungsprotokoll_phkp`, `leitlinien_checkliste_hkp`

**Neue Mappe-Slots aus QB3 (Vorschlag):**
`qb3.aki_aufnahme`, `qb3.aki_notfallplan`, `qb3.aki_angehoerigen_schulung`, `qb3.phkp_behandlungsplan`, `qb3.phkp_fallbesprechung`, `qb3.leitlinien_register`

**QB4** umfasst **6 Fragen** (4.1.1–4.1.3 + 4.2.1–4.2.3). Alle haben einen Lösungsweg.

**Bestehende Templates, die QB4 abdecken (vollständig):**
`angehoerigen_kommunikationsprotokoll`, `gewaltschutzkonzept`, `meldeprotokoll_gewalt`, `fem_dokumentation`, `fortbildungsnachweis_register`, `beschwerdeformular`

**Neue Templates aus QB4:** keine — bestehende Abdeckung ist ausreichend für den Beratungscharakter von QB4.

**Doppelfragen:** 4 identifiziert (QB3.1.2, QB3.2.6, QB3.3.4, QB3.3.6) — für MVP auf verbesserte Einzel-Formulierung reduziert, vollständige Aufsplittung für Katalog-Version 2027 empfohlen.

**Mitarbeiter-Sonderpfade:** 3 Fragen (QB3.1.3, QB3.2.6, QB3.3.7) erfordern automatischen Check gegen `StaffMember`. Empfohlenes neues Feld: `specialty_qualifications[]`.

**Leitlinien-Sonderpfade:** 6 Leitlinien/Standards identifiziert — DNQP käuflich, DGP/BMFSFJ/AKI-RL frei zugänglich.

**Wichtigste Modell-Lücke (bekannt):** QB3.1.x ist für jede der 31 HKP-Maßnahmen zu instanziieren — das Datenmodell bildet diese Mehrfachinstanziierung noch nicht ab. Separate Roadmap-Aufgabe.
