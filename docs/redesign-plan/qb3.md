# QB3 (Teil 1a) — Ärztlich verordnete Maßnahmen / Behandlungspflege (inkl. AKI & pHKP)

> Planungs-Agent QB3. Rahmen + Format: `00-uebersicht.md`. Vision: `qpr-readiness-redesign-konzept.md`.
> NUR Plan, kein Code. QB3 existiert **nur in Teil 1a** (1b hat keine ärztlich verordneten Maßnahmen).

## 0. Leitgedanke für QB3 (das Besondere dieses Bereichs)

QB3 ist der **am stärksten leistungsabhängige** Qualitätsbereich. Anders als QB1/QB4/QB5 (für
jeden Dienst relevant) gilt hier: **Eine Frage ist nur dann eine Frage, wenn der Dienst die
Leistung erbringt.** Ein Dienst, der keine Insuline spritzt, darf zu „Injektionen" nicht
„offen" punkten — die Frage ist für ihn schlicht **nicht zutreffend (n.z.)** und darf weder
die Ampel verschlechtern noch eine Vorlage aufdrängen. Das ist exakt der vom Inhaber geforderte
Vernetzungsfall: **Leistungs-Relevanz steuert, welche Fragen überhaupt erscheinen.**

Damit ist QB3 die **Referenz-Implementierung für die „Leistung → Relevanz"-Inferenz** der
Ableitungs-Engine. Konkret brauchen wir dafür drei Relevanz-Ebenen:

1. **QB-Ebene (existiert bereits als Keimzelle):** `offers_aki` / `offers_phkp` (Org-Flags,
   `models/organization.py`) blenden ganze Aspekt-Blöcke ein/aus (AKI-Block, pHKP-Block).
2. **Maßnahmen-Ebene (NEU vorzuschlagen):** ein **Leistungsprofil HKP** je Dienst — welche der
   HKP-Richtlinien-Maßnahmen werden überhaupt erbracht? (Medikamentengabe, Wundversorgung,
   Injektion s.c./i.m., Infusion, Katheter, Stoma, Vitalzeichen, Blutzucker/Insulin, …). Dieses
   Profil ist die **Single Source of Truth**, aus der QB3 seine relevanten Items ableitet und
   die übrigen automatisch auf `n.z.` setzt (Frage↔Frage-Inferenz).
3. **Fall-Ebene (außerhalb dieses Readiness-Checks):** ob im Einzelfall eine gültige Verordnung
   vorliegt, prüft der MD am konkreten Patienten. Der Readiness-Check fragt deshalb nach dem
   **System/Prozess** („Wie stellen Sie sicher, dass …?"), nicht nach Einzelfällen.

**Wording-Konsequenz (wichtig gegen die „Ja"-Verzerrung):** QB3 fragt nie „Liegt eine
Verordnung vor?" (suggeriert Selbst-Belastung „nein = wir arbeiten illegal"), sondern „**Wie
stellen Sie sicher, dass jede Maßnahme verordnungsgedeckt ist?**" → faktische Prozess-Optionen.

> **Struktur-Hinweis (Divergenz Katalog ↔ Vorlagen-Map):** Der amtliche YAML-Katalog
> (`qpr_2026_teil_1a.yaml`) gliedert QB3 in **QB3.1–QB3.7** (Medikamente, Wundversorgung,
> Schmerz, Injektionen, Katheter/Stoma, Vitalzeichen, Doku/Arzt) = **24 Items**, ohne explizite
> AKI/pHKP-Items. Die Vorlagen-Map (`item_template_map.py`) nutzt dagegen eine **andere
> Nummerierung** (QB3.1.x = HKP allgemein, QB3.2.x = AKI, QB3.3.x = pHKP) mit den bereits
> gebauten AKI/pHKP-Vorlagen. **Diese Pläne sind heute nicht deckungsgleich.** Mein Plan folgt
> der amtlichen YAML-Gliederung als Items-Quelle und ergänzt **zwei neue, leistungsgegatete
> Aspekt-Blöcke QB3.8 (AKI) und QB3.9 (pHKP)** — so bleiben die existierenden AKI/pHKP-Vorlagen
> nutzbar und werden sauber an Items gekoppelt. **Offene Architektur-Entscheidung an Agent
> `01-architektur.md`:** YAML-item_codes und Map-keys vereinheitlichen (entweder YAML auf 3.8/3.9
> erweitern oder die Map auf die YAML-Codes umnummerieren). Siehe Zusammenfassung §A.

---

## QB3.1 — Medikamentenmanagement

### QB3.1.1 — Verordnungsdeckung der Medikamentengabe
- Amtlich heute: „Liegt für alle verabreichten Medikamente eine ärztliche Verordnung vor?" (binär/ABCD, suggestiv)
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass jede von Ihnen verabreichte Medikation durch eine aktuelle ärztliche Verordnung gedeckt ist?"
- Optionen (fragenspezifisch):
   • Aktueller Medikamentenplan pro Person, gegen die Arztverordnung abgeglichen → signal: stark · aktion: nachweis:Medikamentenplan + Verordnungskopie
   • Medikamentenplan vorhanden, aber Verordnungsabgleich nicht durchgängig dokumentiert → signal: teil · aktion: dokument:medikamentenplan + prozess:Abgleich Plan↔Verordnung bei jeder Änderung
   • Gabe nach mündlicher/telefonischer Anordnung, schriftliche Verordnung folgt → signal: offen · aktion: dokument:arzt_kommunikationsblatt + prozess:Telefon-Anordnung schriftlich nachfordern (binnen Frist)
   • Wir geben keine Medikamente / nur Stellen ohne Gabe → signal: n.z. (wann? Org-Leistungsprofil „Medikamentengabe" = nein)
- Vernetzung: auto-befüllbar aus Org-Leistungsprofil (Medikamentengabe ja/nein) → bei „nein" gesamter Aspekt QB3.1 = n.z.; Doku-Kopf aus Org-Stammdaten; beantwortet QB3.1.2 (gleicher Medikamentenplan) und QB3.7.3 (Verordnungsdeckung allgemein). Leistungs-Relevanz: zentral — Frage entfällt ganz ohne Medikamentengabe.
- Fachlicher Check: HKP-RL Leistungsverzeichnis Nr. 26 „Verabreichung von Medikamenten" / Nr. 7 „Richten/Stellen"; § 37 SGB V. Verordnungsvorbehalt der Behandlungspflege ist korrekt. Caveat: „Richten ohne Gabe" ist eine eigene Leistung — Profil sollte zwischen *Stellen* und *Verabreichen* trennen (Experten-Review).
- Fehlende Vorlage? Nein — `medikamentenplan` + `arzt_kommunikationsblatt` existieren.

### QB3.1.2 — Dokumentation der Gabe
- Amtlich heute: „Wird die Medikamentengabe vollständig und zeitnah dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie dokumentieren Sie die einzelne Medikamentengabe?"
- Optionen (fragenspezifisch):
   • In der Pflegesoftware mit Datum/Uhrzeit/Handzeichen pro Gabe → signal: stark · aktion: nachweis:Software-Auszug Medikamentengabe
   • Auf Papier-Medikamentenblatt mit Handzeichen → signal: stark · aktion: dokument:medikamentenplan (als Nachweisformat) + nachweis:abgezeichnetes Blatt
   • Sammeldokumentation am Tourenende / nicht pro Gabe → signal: teil · aktion: prozess:Einzelgabe-Abzeichnung statt Sammelvermerk
   • Noch kein festes Dokumentationsformat → signal: offen · aktion: dokument:medikamentenplan + Kurzanleitung
- Vernetzung: auto-befüllbar aus Org-Stammdaten (Feld `pflegesoftware` → wenn gesetzt, Option „in Software" vorbelegen); teilt Leistungs-Relevanz mit QB3.1.1; speist QB3.7.1 (Doku-Vollständigkeit Behandlungspflege gesamt).
- Fachlicher Check: Dokumentationspflicht Datum/Uhrzeit/Handzeichen ist Standard (Haftung, § 630f BGB analog). Korrekt.
- Fehlende Vorlage? Nein — `medikamentenplan`.

### QB3.1.3 — Umgang mit Nebenwirkungen / Unverträglichkeiten
- Amtlich heute: „Werden unerwünschte Arzneimittelwirkungen … dokumentiert und dem Arzt gemeldet?" (binär/ABCD)
- NEU – objektive Frage(n): „Wenn Ihrer Pflegekraft eine Arzneimittelwirkung/Unverträglichkeit auffällt — wie ist der Weg von der Beobachtung bis zur Arztmeldung geregelt?"
- Optionen (fragenspezifisch):
   • Beobachtung wird dokumentiert UND über ein festes Arztmeldeformat gemeldet → signal: stark · aktion: nachweis:Arzt-Kommunikationsblatt mit Eintrag
   • Wird im Pflegebericht notiert, Arztmeldung formlos (Telefon, ohne Vermerk) → signal: teil · aktion: dokument:hkp_kommunikationslog + prozess:Meldung im Log festhalten
   • Kein festgelegter Weg → signal: offen · aktion: dokument:arzt_kommunikationsblatt + prozess:Meldekette Pflegekraft→PFK→Arzt
   • Keine Medikamentengabe → signal: n.z.
- Vernetzung: Leistungs-Relevanz (Medikamentengabe); fachlich verwandt mit QB1.3.x (Reaktion auf Destabilisierung — QB1-Agent) und QB3.7.2 (Arzt-Kommunikation); `hkp_kommunikationslog` ist hier der laufende Nachweis.
- Fachlicher Check: Beobachtungs- und Meldepflicht der Pflegefachkraft korrekt. Caveat: keine eigenständige Therapieänderung durch Pflege — Wording „melden, nicht entscheiden" beibehalten.
- Fehlende Vorlage? Nein — `arzt_kommunikationsblatt` / `hkp_kommunikationslog`.

### QB3.1.4 — Sichere Aufbewahrung im Haushalt
- Amtlich heute: „Ist die sichere Aufbewahrung von Medikamenten im Haushalt gewährleistet?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie ist geregelt, dass Medikamente (inkl. BtM und kühlpflichtiger Präparate) im Haushalt der versorgten Person sicher und sachgerecht gelagert werden?"
- Optionen (fragenspezifisch):
   • Schriftliche Regel + Hinweis/Beratung der Person/Angehörigen ist dokumentiert → signal: stark · aktion: nachweis:Beratungsvermerk Lagerung
   • Pflegekräfte achten darauf, aber ohne dokumentierte Regel → signal: teil · aktion: dokument:verfahrensanweisung_sop (thema: Medikamenten-Aufbewahrung im Haushalt) + prozess:Lagerungs-Check in Pflegebericht
   • Bisher nicht geregelt → signal: offen · aktion: dokument:verfahrensanweisung_sop (thema: Medikamenten-Aufbewahrung) + Kurzanleitung
   • Keine Medikamentengabe → signal: n.z.
- Vernetzung: Leistungs-Relevanz (Medikamentengabe); überschneidet sich mit QB2.6.3 (sichere Lagerung Materialien — QB2-Agent) → eine Antwort kann beide vorbefüllen; bei BtM zusätzlich Bezug zur BtMVV-Doku.
- Fachlicher Check: § 37 SGB V Behandlungssicherungspflege + BtMVV (Betäubungsmittel). Caveat: ambulant trägt primär die Person/Familie die Lagerungsverantwortung — der Dienst schuldet **Beratung & Hinweis**, nicht die Lagerung selbst. Wording entsprechend („Hinweis/Beratung dokumentiert").
- Fehlende Vorlage? Spezifische **„Beratungs-/Hinweisvermerk Medikamentenlagerung"**-Vorlage wäre präziser als generische SOP — niedrige Priorität (SOP deckt es).

### QB3.1.5 — Sicherheit der Medikamentenvorbereitung
- Amtlich heute: „Wird bei der Medikamentenvorbereitung das Vier-Augen-Prinzip oder eine gleichwertige Sicherheitsmaßnahme angewendet?" (binär/ABCD)
- NEU – objektive Frage(n): „Welche Sicherheitsmaßnahme nutzen Sie beim Stellen/Richten der Medikamente, um Stellfehler zu vermeiden?"
- Optionen (fragenspezifisch):
   • Schriftliche Verfahrensanweisung (z. B. Vier-Augen-/Kontrollprinzip, 5-/6-R-Regel) + Mitarbeitende geschult → signal: stark · aktion: nachweis:VA Medikamentenmanagement + Schulungsnachweis
   • Festes Vorgehen gelebt, aber nicht verschriftlicht → signal: teil · aktion: dokument:verfahrensanweisung_sop (thema: Medikamentenstellen / 6-R-Regel)
   • Verblisterung durch Apotheke (kein eigenes Stellen) → signal: stark · aktion: nachweis:Vereinbarung Verblisterung Apotheke
   • Kein festgelegtes Sicherheitsverfahren → signal: offen · aktion: dokument:verfahrensanweisung_sop + prozess:6-R-Regel einführen
   • Keine Medikamentengabe/-stellung → signal: n.z.
- Vernetzung: Leistungs-Relevanz; `verfahrensanweisung_sop` (KI, Thema-Feld → erzeugt fachlich korrekte SOP inkl. 5-R/6-R, vgl. KI-Prompt im Generator); Schulungsnachweis verknüpft mit QB5.2 (Fortbildung — QB5-Agent) und Personalstamm.
- Fachlicher Check: Vier-Augen-Prinzip ist ambulant oft **nicht** umsetzbar (Einzeleinsatz!) — deshalb „oder gleichwertige Maßnahme" korrekt; Verblisterung als anerkannte gleichwertige Maßnahme ergänzt. Gut.
- Fehlende Vorlage? Nein — `verfahrensanweisung_sop` deckt das thematisch ab.

---

## QB3.2 — Wundversorgung und Dekubitusprophylaxe

### QB3.2.1 — Verordnungs-/befundgerechte Wundversorgung
- Amtlich heute: „Werden Wunden nach ärztlicher Verordnung und aktuellem Wundstatus versorgt?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie führen Sie die Wundversorgung durch — auf welcher Grundlage (Verordnung/Standard) und mit welcher Verlaufsdoku?"
- Optionen (fragenspezifisch):
   • Wunddokumentation je Person + ärztl. Verordnung + Versorgung nach Standard → signal: stark · aktion: nachweis:Wunddokumentation + Verordnung
   • Versorgung erfolgt, Wundstatus aber nur im Pflegebericht (kein eigenes Wundblatt) → signal: teil · aktion: dokument:wunddokumentation
   • Versorgung nach mündlicher Anweisung, ohne strukturierte Wunddoku → signal: offen · aktion: dokument:wunddokumentation + dokument:leitlinien_checkliste_hkp + prozess:Verordnung einholen
   • Keine Wundversorgung im Leistungsspektrum → signal: n.z. (Org-Leistungsprofil „Wundversorgung" = nein)
- Vernetzung: Leistungs-Relevanz (Wundversorgung ja/nein → ganzer Aspekt QB3.2 n.z.); beantwortet QB3.2.2 (gleiche Wunddoku); Bezug zu QB2.2.3 Hautinspektion (QB2-Agent: `hautbefund_verlaufsbogen` unterhalb der Wundschwelle, Wunde selbst hier).
- Fachlicher Check: HKP-RL Nr. 31 „Wundversorgung/Verbände"; DNQP-Expertenstandard „Pflege von Menschen mit chronischen Wunden". Trennung Wunde (QB3.2) vs. Hautauffälligkeit unterhalb Wundschwelle (QB2.2.3) ist sauber.
- Fehlende Vorlage? Nein — `wunddokumentation` + `leitlinien_checkliste_hkp`.

### QB3.2.2 — Wundverlaufsbeurteilung
- Amtlich heute: „Wird der Wundverlauf regelmäßig beurteilt und dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „In welcher Form halten Sie den Wundverlauf fest?"
- Optionen (fragenspezifisch):
   • Strukturierte Verlaufsdoku mit datierten Fotos/Maßangaben → signal: stark · aktion: nachweis:Wundverlauf mit Foto+Datum
   • Verlaufseinträge ja, aber unregelmäßig / ohne Maße/Foto → signal: teil · aktion: dokument:wunddokumentation + prozess:Beurteilung bei jedem Verbandwechsel
   • Nur „Verband gewechselt"-Vermerk ohne Befund → signal: offen · aktion: dokument:wunddokumentation + Kurzanleitung Wundbeurteilung
   • Keine Wundversorgung → signal: n.z.
- Vernetzung: auto-befüllbar aus QB3.2.1 (gleiche Wunddoku); Leistungs-Relevanz Wundversorgung; Fototeil ggf. an Pflegesoftware-Fakt gekoppelt.
- Fachlicher Check: Regelmäßige, kriteriengeleitete Wundbeurteilung (Größe, Tiefe, Exsudat, Wundrand) ist Standard. Fotodoku setzt Einwilligung voraus (DSGVO-Hinweis als Caveat).
- Fehlende Vorlage? Nein — `wunddokumentation`.

### QB3.2.3 — Druckentlastung bei Dekubitusrisiko
- Amtlich heute: „Werden druckentlastende Maßnahmen bei Dekubitusrisiko konsequent durchgeführt und dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie planen und belegen Sie druckentlastende Maßnahmen (z. B. Lagerung) bei Personen mit Dekubitusrisiko?"
- Optionen (fragenspezifisch):
   • Individueller Lagerungs-/Bewegungsplan + abgezeichnete Durchführung → signal: stark · aktion: nachweis:Lagerungsplan + Leistungsnachweis
   • Umlagerung erfolgt, ohne individuellen Plan/Intervall → signal: teil · aktion: dokument:behandlungspflege_leistungsnachweis + prozess:individuelles Bewegungs-/Lagerungsintervall festlegen
   • Druckentlastung situativ, nicht systematisch dokumentiert → signal: offen · aktion: prozess:Bewegungsförderungs-/Lagerungsplan + Kurzanleitung
   • Keine immobilen/dekubitusgefährdeten Personen versorgt → signal: n.z.
- Vernetzung: auto-befüllbar aus QB1.2.2 Dekubitusrisiko-Erfassung (QB1-Agent → wenn Risiko erfasst, Maßnahme hier erwartet — Frage↔Frage-Inferenz); `behandlungspflege_leistungsnachweis` als Abzeichnungsraster.
- Fachlicher Check: DNQP-Expertenstandard „Dekubitusprophylaxe"; Bewegungsförderung vor starrer Zeitlagerung (aktueller Standard) — Wording „Bewegungs-/Lagerungsplan" statt nur „2-Stunden-Lagerung". **Lücke:** ambulant ist kontinuierliche Umlagerung durch den Dienst oft gar nicht leistbar (kurze Einsätze) → Angehörigenanleitung mitdenken (Bezug QB2.9 Anleitung Angehörige).
- Fehlende Vorlage? **Ja — „Bewegungsförderungs-/Lagerungsplan" fehlt** (kein eigenes Template). Heute nur `behandlungspflege_leistungsnachweis` als Näherung. Empfehlung: neues Template `lagerungs_bewegungsplan`. Priorität mittel.

### QB3.2.4 — Eskalation bei Wundverschlechterung
- Amtlich heute: „Wird bei Wundveränderungen oder Stagnation … der behandelnde Arzt informiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wenn eine Wunde sich verschlechtert oder die Heilung stagniert — wie ist die Information an den behandelnden Arzt geregelt?"
- Optionen (fragenspezifisch):
   • Feste Eskalationsregel + dokumentierte Arztmeldung im Kommunikationslog → signal: stark · aktion: nachweis:hkp_kommunikationslog-Eintrag
   • Arzt wird informiert, Meldung aber nicht systematisch dokumentiert → signal: teil · aktion: dokument:hkp_kommunikationslog
   • Kein definierter Schwellenwert/Weg → signal: offen · aktion: dokument:arzt_kommunikationsblatt + prozess:Eskalationskriterien Wunde
   • Keine Wundversorgung → signal: n.z.
- Vernetzung: Leistungs-Relevanz Wundversorgung; teilt Arzt-Kommunikationskanal mit QB3.1.3 / QB3.7.2 (ein `hkp_kommunikationslog` je Person bedient alle).
- Fachlicher Check: Korrekt; Stagnation/Infektzeichen → ärztliche Mitbehandlung. Gut.
- Fehlende Vorlage? Nein — `hkp_kommunikationslog` / `arzt_kommunikationsblatt`.

---

## QB3.3 — Schmerzmanagement

### QB3.3.1 — Schmerzeinschätzung
- Amtlich heute: „Wird Schmerz regelmäßig und mit geeigneten Instrumenten eingeschätzt?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie erfassen Sie Schmerzen — mit welchem Instrument und in welchem Rhythmus?"
- Optionen (fragenspezifisch):
   • Validierte Skala (NRS/VRS; BESD bei kognitiver Einschränkung) regelhaft dokumentiert → signal: stark · aktion: nachweis:Schmerzprotokoll
   • Schmerz wird notiert, aber ohne standardisierte Skala → signal: teil · aktion: dokument:schmerzprotokoll
   • Nur bei akutem Anlass, nicht systematisch → signal: offen · aktion: dokument:schmerzprotokoll + prozess:Schmerz-Screening bei Aufnahme + Verlauf
   • Schmerzmanagement nicht Teil der erbrachten Leistungen → signal: n.z.
- Vernetzung: auto-befüllbar aus QB1.2.4 Schmerz-Risikoerfassung (QB1-Agent — gleiches Assessment-Instrument); BESD-Option gekoppelt an Kognitions-Fakt der Stichprobe.
- Fachlicher Check: DNQP-Expertenstandards „Schmerzmanagement (akut/chronisch)"; BESD für nicht-auskunftsfähige Personen korrekt. Hinweis: Schmerz ist teils QB1-Risiko, teils QB3-verordnete Maßnahme — Doppelung mit QB1 bewusst über Vernetzung auflösen, nicht zweimal abfragen.
- Fehlende Vorlage? Nein — `schmerzprotokoll`.

### QB3.3.2 — Umsetzung schmerzreduzierender Maßnahmen
- Amtlich heute: „Werden schmerzreduzierende Maßnahmen entsprechend Verordnung/Schmerzplan umgesetzt?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie setzen Sie die verordneten und nicht-medikamentösen schmerzreduzierenden Maßnahmen um und belegen das?"
- Optionen (fragenspezifisch):
   • Schmerzplan + dokumentierte Durchführung (medikamentös & nicht-medikamentös) → signal: stark · aktion: nachweis:Schmerzplan + Leistungsnachweis
   • Maßnahmen erfolgen, ohne hinterlegten Schmerzplan → signal: teil · aktion: dokument:schmerzprotokoll + prozess:Schmerzplan aus Verordnung ableiten
   • Nur Bedarfsmedikation ohne dokumentiertes Konzept → signal: offen · aktion: dokument:schmerzprotokoll + dokument:arzt_kommunikationsblatt
   • Schmerzmanagement n.z. → signal: n.z.
- Vernetzung: Leistungs-Relevanz; medikamentöser Teil verknüpft mit QB3.1 (Medikamentengabe); `schmerzprotokoll` trägt Maßnahme + Wirkung.
- Fachlicher Check: Kombination medikamentös + nicht-medikamentös (Lagerung, Wärme/Kälte) entspricht Standard. Gut.
- Fehlende Vorlage? Nein — `schmerzprotokoll`.

### QB3.3.3 — Wirksamkeitskontrolle & Arztmeldung
- Amtlich heute: „Wird die Wirksamkeit … dokumentiert und bei unzureichender Wirkung der Arzt informiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie kontrollieren Sie die Wirkung der Schmerzmaßnahmen und was passiert bei unzureichender Wirkung?"
- Optionen (fragenspezifisch):
   • Re-Assessment nach Gabe dokumentiert + Arztmeldung bei Unwirksamkeit geregelt → signal: stark · aktion: nachweis:Schmerzverlauf + Kommunikationslog
   • Wirkung wird beobachtet, aber nicht systematisch erneut gemessen → signal: teil · aktion: dokument:schmerzprotokoll + prozess:Re-Assessment-Intervall
   • Keine systematische Wirkungskontrolle → signal: offen · aktion: dokument:schmerzprotokoll + dokument:hkp_kommunikationslog
   • Schmerzmanagement n.z. → signal: n.z.
- Vernetzung: Leistungs-Relevanz; Arztkanal geteilt mit QB3.7.2; Schmerz-Re-Assessment knüpft an QB3.3.1-Instrument an.
- Fachlicher Check: Re-Evaluation (z. B. Schmerz vor/nach Gabe) ist Kern wirksamen Schmerzmanagements. Korrekt.
- Fehlende Vorlage? Nein.

> Hinweis Wissensbasis: Das in `_wissensbasis.md` genannte „QB3.3.4 (PDL/MA genügend Zeit)"
> bezieht sich auf die **Map-Nummerierung**, nicht auf die amtliche YAML (dort endet QB3.3 bei
> .3). Diese Leitungs-/Zeit-Frage gehört fachlich zu **QB5** (Leitung/Tourenplanung) → an
> QB5-Agent verwiesen, hier nicht doppeln.

---

## QB3.4 — Injektionen, Infusionen und weitere invasive Maßnahmen

### QB3.4.1 — Qualifikation für invasive Maßnahmen
- Amtlich heute: „Werden Injektionen und Infusionen ausschließlich von qualifiziertem Pflegefachpersonal durchgeführt?" (binär/ABCD)
- NEU – objektive Frage(n): „Wer führt bei Ihnen Injektionen/Infusionen durch und wie ist die erforderliche Qualifikation hinterlegt?"
- Optionen (fragenspezifisch):
   • Nur examinierte PFK mit hinterlegtem Qualifikationsnachweis; in Qualifikationsmatrix geführt → signal: stark · aktion: nachweis:qualifikationsmatrix
   • Nur PFK, Qualifikation aber nicht systematisch dokumentiert → signal: teil · aktion: dokument:qualifikationsmatrix
   • Zuordnung nicht klar geregelt → signal: offen · aktion: dokument:qualifikationsmatrix + prozess:Tätigkeit an Qualifikation binden (Tourenplan)
   • Keine Injektionen/Infusionen im Leistungsspektrum → signal: n.z. (Org-Leistungsprofil)
- Vernetzung: auto-befüllbar aus **Personalstamm/StaffMember** (Qualifikationen) → beantwortet QB5.2.1/QB5.3 mit; Leistungs-Relevanz Injektion/Infusion → ganzer Aspekt QB3.4 n.z.; `dienst_tourenplan` koppelt Maßnahme an qualifizierte Kraft.
- Fachlicher Check: HKP-RL Nr. 18 „Injektionen (s.c./i.m.)", Nr. 17 „Infusionen". Vorbehaltsaufgabe der Pflegefachperson — Delegation an Hilfskräfte nur sehr eingeschränkt. Korrekt. Caveat: s.c.-Injektion (z. B. Insulin) kann ärztlich an Angelernte delegiert werden — Profil/Wording differenzieren (Experten-Review).
- Fehlende Vorlage? Nein — `qualifikationsmatrix` (verknüpft Personalstamm).

### QB3.4.2 — Dokumentation von Injektion/Infusion
- Amtlich heute: „Werden Injektionen und Infusionen vollständig mit Verordnung, Substanz, Dosis und Zeitpunkt dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie dokumentieren Sie eine durchgeführte Injektion/Infusion?"
- Optionen (fragenspezifisch):
   • Vollständig (Substanz, Dosis, Zeit, Handzeichen) gegen Verordnung in Software/Blatt → signal: stark · aktion: nachweis:Behandlungspflege-Leistungsnachweis
   • Dokumentiert, aber nicht durchgängig alle Felder (z. B. Dosis fehlt) → signal: teil · aktion: dokument:behandlungspflege_leistungsnachweis + prozess:Pflichtfelder ergänzen
   • Nur „erledigt"-Vermerk → signal: offen · aktion: dokument:behandlungspflege_leistungsnachweis + Kurzanleitung
   • Injektion/Infusion n.z. → signal: n.z.
- Vernetzung: Leistungs-Relevanz; speist QB3.7.1 (Doku-Vollständigkeit gesamt); Verordnungsbezug teilt mit QB3.7.3.
- Fachlicher Check: Vollständigkeitskriterien (Substanz/Dosis/Zeit/Handzeichen) korrekt; bei Infusionen zusätzlich Laufrate/Menge (Caveat — Pflichtfelder ggf. ergänzen).
- Fehlende Vorlage? Teilweise — `behandlungspflege_leistungsnachweis` ist generisch; eine spezifische **Injektions-/Infusionsdoku** mit Substanz/Dosis/Laufrate fehlt. Priorität niedrig–mittel.

### QB3.4.3 — Beobachtung von Reaktionen / Notfallbereitschaft
- Amtlich heute: „Werden Reaktionen auf Injektionen oder Infusionen beobachtet und dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie ist die Überwachung nach Injektion/Infusion und die Reaktion auf Komplikationen (z. B. anaphylaktische Reaktion) geregelt?"
- Optionen (fragenspezifisch):
   • Beobachtung dokumentiert + Notfallplan/-ablauf bekannt → signal: stark · aktion: nachweis:Notfallplan + Verlaufseintrag
   • Beobachtung erfolgt, kein hinterlegter Notfallablauf → signal: teil · aktion: dokument:notfallplan
   • Weder systematische Beobachtung noch Notfallregel → signal: offen · aktion: dokument:notfallplan + prozess:Post-Injektions-Überwachung
   • Injektion/Infusion n.z. → signal: n.z.
- Vernetzung: Leistungs-Relevanz; `notfallplan` geteilt mit QB1.3.1 (Notfall/Eskalation — QB1-Agent) und QB3.8 (AKI-Notfall) → ein Notfallkonzept, mehrfach belegend.
- Fachlicher Check: Anaphylaxie-/Komplikationsbereitschaft korrekt; ambulant Einzelkraft → Notfallkette (Notruf 112, Arzt) statt Reanimationsteam — Wording realistisch halten.
- Fehlende Vorlage? Nein — `notfallplan`.

---

## QB3.5 — Katheter- und Stomamanagement

### QB3.5.1 — Hygienegerechte Versorgung
- Amtlich heute: „Werden Katheter und Stomata nach aktuellen Hygienestandards versorgt?" (binär/ABCD)
- NEU – objektive Frage(n): „Auf welcher fachlichen Grundlage und mit welcher Doku versorgen Sie Katheter/Stomata?"
- Optionen (fragenspezifisch):
   • Versorgung nach hinterlegtem Standard/SOP + Verlaufsdoku je Person → signal: stark · aktion: nachweis:Versorgungsprotokoll + SOP
   • Versorgung erfolgt, ohne hinterlegten Standard → signal: teil · aktion: dokument:verfahrensanweisung_sop (thema: Katheter-/Stomaversorgung, Asepsis)
   • Kein definierter Standard/keine Verlaufsdoku → signal: offen · aktion: dokument:verfahrensanweisung_sop + prozess:Standard einführen
   • Kein Katheter-/Stomamanagement im Leistungsspektrum → signal: n.z. (Org-Leistungsprofil)
- Vernetzung: Leistungs-Relevanz (Katheter/Stoma ja/nein → Aspekt QB3.5 n.z.); Hygienebezug zu QB5.4 (Hygieneplan — QB5-Agent); `verfahrensanweisung_sop` (KI, Thema-Feld).
- Fachlicher Check: HKP-RL Nr. 9 „Blasenkatheterwechsel/-versorgung", Stoma-Versorgung; aseptische Technik, KRINKO-Empfehlungen. Korrekt.
- Fehlende Vorlage? **Ja — kein katheter-/stoma-spezifisches Verlaufs-/Versorgungsprotokoll.** Heute nur generische SOP. Empfehlung: `katheter_stoma_versorgungsprotokoll`. Priorität mittel (häufige HKP-Leistung).

### QB3.5.2 — Termingerechte Wechsel
- Amtlich heute: „Werden Katheterwechsel und Stomaversorgungen termingerecht und dokumentiert durchgeführt?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass Wechselintervalle (lt. Verordnung/Standard) eingehalten und belegt werden?"
- Optionen (fragenspezifisch):
   • Wechseltermine geplant + dokumentiert (Software-Wiedervorlage/Plan) → signal: stark · aktion: nachweis:Wechselprotokoll
   • Wechsel erfolgen, Intervall-Nachverfolgung aber manuell/lückenhaft → signal: teil · aktion: dokument:behandlungspflege_leistungsnachweis + prozess:Wechsel-Wiedervorlage
   • Keine systematische Terminsteuerung → signal: offen · aktion: prozess:Wechselintervalle festlegen + dokument:behandlungspflege_leistungsnachweis
   • Katheter/Stoma n.z. → signal: n.z.
- Vernetzung: auto-befüllbar aus Pflegesoftware-Fakt (Wiedervorlage); Leistungs-Relevanz; teilt Verlaufsdoku mit QB3.5.1.
- Fachlicher Check: Wechselintervalle gem. Verordnung/Herstellerangabe (z. B. DK-Wechsel). Korrekt.
- Fehlende Vorlage? Siehe QB3.5.1 (gleiches neues Protokoll deckt beides).

### QB3.5.3 — Komplikationsmanagement
- Amtlich heute: „Werden Komplikationen (z. B. Infektionszeichen, Leckage) dokumentiert und ärztlich abgeklärt?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie ist geregelt, dass Komplikationen (Infektzeichen, Leckage, Dislokation) erkannt, dokumentiert und ärztlich abgeklärt werden?"
- Optionen (fragenspezifisch):
   • Feste Kriterien + dokumentierte Arztmeldung im Kommunikationslog → signal: stark · aktion: nachweis:hkp_kommunikationslog
   • Komplikationen werden gemeldet, Doku unsystematisch → signal: teil · aktion: dokument:hkp_kommunikationslog
   • Kein definierter Weg → signal: offen · aktion: dokument:arzt_kommunikationsblatt + prozess:Komplikationskriterien Katheter/Stoma
   • Katheter/Stoma n.z. → signal: n.z.
- Vernetzung: Leistungs-Relevanz; Arztkanal geteilt (ein `hkp_kommunikationslog`/Person für QB3.1.3, 3.2.4, 3.3.3, 3.5.3, 3.7.2).
- Fachlicher Check: Infektzeichen/Leckage → ärztliche Abklärung korrekt. Gut.
- Fehlende Vorlage? Nein (Kommunikation gedeckt; Versorgungsprotokoll s. o.).

---

## QB3.6 — Vitalzeichen und Blutzuckermessung

### QB3.6.1 — Vitalzeichenkontrolle nach Verordnung
- Amtlich heute: „Werden Vitalzeichenkontrollen entsprechend der ärztlichen Verordnung durchgeführt und dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie führen und dokumentieren Sie verordnete Vitalzeichenkontrollen und wie reagieren Sie auf Grenzwerte?"
- Optionen (fragenspezifisch):
   • Vitalwertprotokoll mit Zielbereichen/Grenzwert-Reaktion je Person → signal: stark · aktion: nachweis:vitalwertprotokoll
   • Werte werden dokumentiert, ohne hinterlegte Zielbereiche → signal: teil · aktion: dokument:vitalwertprotokoll + prozess:Grenzwerte/Reaktion festlegen
   • Nur sporadische Messung ohne Protokoll → signal: offen · aktion: dokument:vitalwertprotokoll + Kurzanleitung
   • Keine verordneten Vitalzeichenkontrollen → signal: n.z.
- Vernetzung: Leistungs-Relevanz (Vitalzeichen/RR-Kontrolle ja/nein); `vitalwertprotokoll` trägt Werte + Grenzwertreaktion; Eskalation teilt Arztkanal QB3.7.2.
- Fachlicher Check: HKP-RL Nr. 4/30 „Blutdruckmessung", Vitalzeichenkontrolle. Korrekt.
- Fehlende Vorlage? Nein — `vitalwertprotokoll`.

### QB3.6.2 — Blutzuckermessung & Insulin
- Amtlich heute: „Werden Blutzuckermessungen korrekt durchgeführt, dokumentiert und Abweichungen gemeldet?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie dokumentieren Sie BZ-Werte und das Vorgehen bei Abweichungen (inkl. Insulinschema)?"
- Optionen (fragenspezifisch):
   • BZ-Protokoll + hinterlegtes Insulinschema + Reaktionsregel bei Hypo/Hyper → signal: stark · aktion: nachweis:vitalwertprotokoll + Insulinschema
   • BZ-Werte dokumentiert, Insulinschema/Reaktion nicht hinterlegt → signal: teil · aktion: dokument:vitalwertprotokoll + dokument:arzt_kommunikationsblatt
   • Messung ohne dokumentierte Reaktionsregel → signal: offen · aktion: dokument:vitalwertprotokoll + prozess:Hypo-/Hyper-Reaktionsregel
   • Keine BZ-Messung/Insulingabe → signal: n.z.
- Vernetzung: Leistungs-Relevanz (BZ/Insulin); Insulingabe verknüpft mit QB3.1 (Medikamentengabe) und QB3.4.1 (Qualifikation s.c.); Arztkanal QB3.7.2.
- Fachlicher Check: HKP-RL Nr. 11/12 „Blutzuckermessung", „Injektion (Insulin)"; Hypo-/Hyperglykämie-Notfallregel relevant. Korrekt. Insulinschema-Feld fehlt im generischen Vitalwertprotokoll (Caveat).
- Fehlende Vorlage? Teilweise — BZ ist in `vitalwertprotokoll` enthalten, ein **Insulinschema-/BZ-Verlaufsblatt** wäre präziser. Priorität niedrig.

### QB3.6.3 — Funktionstüchtigkeit der Messgeräte
- Amtlich heute: „Sind Messgeräte … kalibriert und funktionstüchtig?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie stellen Sie sicher, dass eingesetzte Messgeräte funktionstüchtig sind (Kontrolle/Kalibrierung)?"
- Optionen (fragenspezifisch):
   • Geräte des Dienstes mit dokumentierter Kontrolle/MPBetreibV-Nachweis → signal: stark · aktion: nachweis:Gerätekontroll-Nachweis
   • Geräte der versorgten Person; Funktionsprüfung bei Nutzung, nicht dokumentiert → signal: teil · aktion: prozess:Funktionscheck-Vermerk + ggf. dokument:verfahrensanweisung_sop (thema: Medizinprodukte-Kontrolle)
   • Keine Regelung zur Gerätekontrolle → signal: offen · aktion: dokument:verfahrensanweisung_sop (thema: Medizinprodukte/Geräteprüfung)
   • Keine Messungen/keine Geräte → signal: n.z.
- Vernetzung: Leistungs-Relevanz (Vitalzeichen/BZ); Bezug zu QB5 (Medizinprodukte-/Bestandsverwaltung — QB5-Agent).
- Fachlicher Check: MPBetreibV (Medizinprodukte-Betreiberverordnung) — Caveat: ambulant gehören Geräte oft der versorgten Person → Betreiberpflichten differenzieren. Wording „Geräte des Dienstes vs. der Person" korrekt eingebaut.
- Fehlende Vorlage? **Ggf. „Medizinprodukte-/Gerätekontroll-Nachweis"** — heute nur generische SOP. Priorität niedrig.

---

## QB3.7 — Behandlungspflegedokumentation und Zusammenarbeit mit Ärzten

### QB3.7.1 — Vollständigkeit der Behandlungspflegedoku
- Amtlich heute: „Sind alle behandlungspflegerischen Maßnahmen vollständig und zeitnah dokumentiert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie belegen Sie die Durchführung der einzelnen Behandlungspflege-Maßnahmen?"
- Optionen (fragenspezifisch):
   • Leistungsnachweis je Einsatz/Maßnahme, zeitnah abgezeichnet (Software/Papier) → signal: stark · aktion: nachweis:behandlungspflege_leistungsnachweis
   • Doku vorhanden, aber nicht durchgängig pro Maßnahme/zeitnah → signal: teil · aktion: dokument:behandlungspflege_leistungsnachweis + prozess:Einzelmaßnahme zeitnah abzeichnen
   • Sammeldoku / nachträglich → signal: offen · aktion: dokument:behandlungspflege_leistungsnachweis + Kurzanleitung
   • (kein n.z. — gilt für jeden Dienst mit HKP; nur wenn gar keine HKP erbracht wird → ganzer QB3 n.z.)
- Vernetzung: **Sammelpunkt** — wird teilweise abgeleitet aus QB3.1.2/3.4.2/3.5.2 (wenn dort „stark", hier konsistent); Pflegesoftware-Fakt vorbelegt; `behandlungspflege_leistungsnachweis` ist die zentrale QB3-Nachweisvorlage.
- Fachlicher Check: Lückenlose, zeitnahe Leistungsdoku ist Abrechnungs- und Haftungsgrundlage (§ 37 SGB V, Leistungsnachweise gegenüber Kasse). Korrekt.
- Fehlende Vorlage? Nein — `behandlungspflege_leistungsnachweis`.

### QB3.7.2 — Verordnungsrelevante Beobachtungen an den Arzt
- Amtlich heute: „Werden verordnungsrelevante Beobachtungen regelmäßig an den behandelnden Arzt kommuniziert?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie ist die regelmäßige Rückmeldung pflegerischer Beobachtungen an die behandelnden Ärzt:innen organisiert?"
- Optionen (fragenspezifisch):
   • Laufendes Kommunikationslog je Person + fester Anlass/Rhythmus → signal: stark · aktion: nachweis:hkp_kommunikationslog
   • Rückmeldung erfolgt anlassbezogen, ohne strukturierten Nachweis → signal: teil · aktion: dokument:hkp_kommunikationslog
   • Kein strukturierter Kommunikationsweg → signal: offen · aktion: dokument:arzt_kommunikationsblatt + prozess:Arzt-Rückmeldeweg festlegen
   • (kein n.z. — interprofessionelle Zusammenarbeit gilt für jede HKP)
- Vernetzung: **Dachpunkt der Arzt-Kommunikation** — bündelt QB3.1.3, 3.2.4, 3.3.3, 3.5.3, 3.6.x; ein `hkp_kommunikationslog`/Person belegt alle; Bezug § 132a SGB V (Versorgungsvertrag) / Schnittstelle Vertragsarzt.
- Fachlicher Check: Interprofessionelle Zusammenarbeit ist 2026 stärker gewichtet (Fachgespräch-Logik). Korrekt.
- Fehlende Vorlage? Nein — `hkp_kommunikationslog` / `arzt_kommunikationsblatt`.

### QB3.7.3 — Aktualität der Verordnungen (Systemfrage)
- Amtlich heute: „Liegt zu jeder durchgeführten Behandlungspflegemaßnahme eine aktuelle ärztliche Verordnung vor?" (binär/ABCD)
- NEU – objektive Frage(n): „Wie stellen Sie organisatorisch sicher, dass für jede laufende Maßnahme eine gültige, nicht abgelaufene Verordnung vorliegt (Folgeverordnungs-Steuerung)?"
- Optionen (fragenspezifisch):
   • Verordnungs-Wiedervorlage/Fristenmonitor (Software) + abgelegte Verordnungen → signal: stark · aktion: nachweis:Verordnungsarchiv + Fristenliste
   • Verordnungen abgelegt, Fristen werden manuell überwacht → signal: teil · aktion: dokument:hkp_kommunikationslog + prozess:Folgeverordnungs-Wiedervorlage
   • Keine systematische Fristenüberwachung → signal: offen · aktion: prozess:Verordnungs-Fristenmonitor + dokument:arzt_kommunikationsblatt
   • (kein n.z. — gilt für jede HKP)
- Vernetzung: auto-befüllbar aus Pflegesoftware-Fakt (Fristenmonitor vorhanden?); fasst QB3.1.1 + QB3.4.2 + QB3.7.1 verordnungsseitig zusammen; **Frage↔Frage-Inferenz:** „Software mit Fristenmonitor" → diese + QB3.1.1 vorbelegen.
- Fachlicher Check: Verordnungsvorbehalt + Befristung der HKP-Verordnung (Erst-/Folgeverordnung, Genehmigung Kasse). Wording „System/Prozess statt Einzelfall" schützt vor Selbst-Belastung. Korrekt.
- Fehlende Vorlage? **Ggf. „Verordnungs-/Fristenübersicht (HKP)"** als einfache Liste — heute über Software/Kommunikationslog genähert. Priorität niedrig–mittel.

---

## QB3.8 — Außerklinische Intensivpflege (AKI) — NUR wenn `offers_aki` = true

> Ganzer Block ist **gegated durch `offers_aki`**. Ist das Flag false, erscheinen diese Items
> gar nicht (kein n.z.-Rauschen). Die Vorlagen existieren bereits (`aki_*`), waren aber bisher
> an die abweichende Map-Nummerierung gekoppelt — hier sauber an Items gebunden.
> **An Architektur-Agent:** Items im YAML als neuer Aspekt `QB3.8` ergänzen ODER bestehende
> Map-Keys (`QB3.2.x`) auf diese Codes überführen.

### QB3.8.1 — AKI-Aufnahme & Beatmungs-/Weaningprofil
- Amtlich heute: (im YAML noch nicht als eigenes Item ausgewiesen; abgeleitet aus QPR-1a-QB3 „soweit AKI erbracht")
- NEU – objektive Frage(n): „Wie dokumentieren Sie bei AKI-Versorgten die intensivpflegerische Aufnahme inkl. Beatmungsparameter und Weaning-/Dekanülierungspotenzial?"
- Optionen (fragenspezifisch):
   • Strukturierte AKI-Aufnahme + dokumentiertes Weaning-/Dekanülierungspotenzial → signal: stark · aktion: nachweis:aki_aufnahmedokumentation
   • Aufnahme dokumentiert, Potenzialerhebung nicht systematisch festgehalten → signal: teil · aktion: dokument:aki_aufnahmedokumentation + prozess:Potenzialerhebung (Muster 62A) bei jeder Verordnung
   • Keine eigene AKI-Aufnahmestruktur → signal: offen · aktion: dokument:aki_aufnahmedokumentation + Kurzanleitung
- Vernetzung: **Leistungs-Relevanz `offers_aki`** schaltet Block frei; Doku-Kopf aus Org-Stammdaten; Bezug QB3.4 (invasive Maßnahmen) und QB5.2 (Spezialqualifikation Beatmung).
- Fachlicher Check: § 37c SGB V; AKI-RL des G-BA (Erstfassung 2021-11-19). **Pflicht zur Erhebung des Beatmungsentwöhnungs-/Dekanülierungspotenzials je Verordnung; Muster 62A** (G-BA/Quelle: medizinischerdienst.de „BGA AKI"; gkv-spitzenverband.de). Ausnahme: nach 2× dokumentiert kein Potenzial → Folgeverordnung ohne erneute Erhebung. Fachlich korrekt abgebildet.
- Fehlende Vorlage? Nein — `aki_aufnahmedokumentation` (enthält Beatmungsparameter/Weaning).

### QB3.8.2 — AKI-Risiko- & Notfallmanagement
- NEU – objektive Frage(n): „Welche AKI-spezifischen Notfallszenarien (z. B. Kanülen-/Beatmungszwischenfall, Stromausfall) sind hinterlegt und wie sind Sofortmaßnahmen geregelt?"
- Optionen (fragenspezifisch):
   • Personenspezifischer AKI-Risiko-/Notfallplan + Geräte-Backup → signal: stark · aktion: nachweis:aki_risikoplan
   • Allgemeiner Notfallplan ohne AKI-Spezifika → signal: teil · aktion: dokument:aki_risikoplan
   • Kein AKI-Notfallkonzept → signal: offen · aktion: dokument:aki_risikoplan + dokument:notfallplan
- Vernetzung: `offers_aki`; `aki_risikoplan` ergänzt `notfallplan` (geteilt mit QB1.3.1/QB3.4.3); Geräte-Bezug zu QB3.6.3 (MPBetreibV).
- Fachlicher Check: Beatmungs-/Tracheostoma-Notfälle, Notstromversorgung, Ersatzkanüle — anerkannte AKI-Sicherheitsanforderungen. Korrekt.
- Fehlende Vorlage? Nein — `aki_risikoplan`.

### QB3.8.3 — AKI-Angehörigen-/Assistenzschulung
- NEU – objektive Frage(n): „Wie schulen und belegen Sie die Einweisung von Angehörigen/Assistenzkräften in Geräte und Notfallhandling?"
- Optionen (fragenspezifisch):
   • Dokumentierte Geräte-/Notfalleinweisung mit Unterschrift → signal: stark · aktion: nachweis:aki_angehoerigen_schulungsnachweis
   • Einweisung erfolgt mündlich, ohne Nachweis → signal: teil · aktion: dokument:aki_angehoerigen_schulungsnachweis
   • Keine strukturierte Einweisung → signal: offen · aktion: dokument:aki_angehoerigen_schulungsnachweis + prozess:Einweisungsstandard
- Vernetzung: `offers_aki`; Bezug QB2.9 (Anleitung Angehörige — QB2-Agent: `anleitungsplan_angehoerige`) und QB4.1 (Zusammenarbeit Angehörige).
- Fachlicher Check: Einweisung Angehöriger/Beatmungsassistenz in Geräte/Notfall ist AKI-Standard. Korrekt.
- Fehlende Vorlage? Nein — `aki_angehoerigen_schulungsnachweis`.

---

## QB3.9 — Psychiatrische häusliche Krankenpflege (pHKP) — NUR wenn `offers_phkp` = true

> Block **gegated durch `offers_phkp`**. Vorlagen existieren bereits (`phkp_*`).
> **An Architektur-Agent:** als YAML-Aspekt `QB3.9` ergänzen / Map-Keys `QB3.3.x` überführen.

### QB3.9.1 — pHKP-Aufnahme & Behandlungsplan
- NEU – objektive Frage(n): „Wie dokumentieren Sie bei pHKP-Versorgten die Aufnahme inkl. Behandlungsplan, Therapieziele und Frühwarnzeichen?"
- Optionen (fragenspezifisch):
   • Strukturierte pHKP-Aufnahme + Behandlungsplan + Frühwarnzeichen → signal: stark · aktion: nachweis:phkp_aufnahmedokumentation
   • Aufnahme dokumentiert, ohne Behandlungsplan/Frühwarnzeichen → signal: teil · aktion: dokument:phkp_aufnahmedokumentation
   • Keine pHKP-spezifische Aufnahmestruktur → signal: offen · aktion: dokument:phkp_aufnahmedokumentation + Kurzanleitung
- Vernetzung: **Leistungs-Relevanz `offers_phkp`**; Doku-Kopf aus Stammdaten; verknüpft mit QB3.9.4 (Behandlungsplanumsetzung).
- Fachlicher Check: pHKP = **Nr. 27a HKP-RL Leistungsverzeichnis**; § 37 SGB V; regelhaft indizierte Diagnosen (z. B. Demenz, Schizophrenie); **GAF-Wert** auf Verordnung anzugeben (Quelle: g-ba.de HKP-RL; kbv.de; hausaerztlichepraxis.digital). Frühwarnzeichen/Behandlungsplan korrekt.
- Fehlende Vorlage? Nein — `phkp_aufnahmedokumentation`.

### QB3.9.2 — pHKP-Krisenplan
- NEU – objektive Frage(n): „Wie ist für pHKP-Versorgte das Vorgehen in psychischen Krisen geregelt (Frühwarnzeichen, Deeskalation, Notfallkontakte)?"
- Optionen (fragenspezifisch):
   • Personenspezifischer Krisenplan (Frühwarnzeichen/Deeskalation/Kontakte) → signal: stark · aktion: nachweis:phkp_krisenplan
   • Allgemeines Vorgehen, ohne personenspezifischen Krisenplan → signal: teil · aktion: dokument:phkp_krisenplan
   • Kein Krisenplan → signal: offen · aktion: dokument:phkp_krisenplan + dokument:notfallplan
- Vernetzung: `offers_phkp`; Krisenkontakte (SpDi, Klinik, Krisendienst) ergänzen `notfallplan`; Bezug QB4 (Selbst-/Fremdgefährdung).
- Fachlicher Check: Krisenintervention, Anbindung sozialpsychiatrischer Dienst/Krisendienst — fachlich korrekt für pHKP.
- Fehlende Vorlage? Nein — `phkp_krisenplan`.

### QB3.9.3 — Compliance-/Adhärenzförderung & Medikamentenmonitoring
- NEU – objektive Frage(n): „Wie unterstützen und belegen Sie bei pHKP die Adhärenz (z. B. Medikamenteneinnahme, Tagesstruktur) und das Monitoring der Wirkung?"
- Optionen (fragenspezifisch):
   • Dokumentierte Adhärenzförderung + Wirkungs-/Verlaufsbeobachtung → signal: stark · aktion: nachweis:behandlungspflege_leistungsnachweis + Verlauf
   • Maßnahmen erfolgen, Verlauf nicht systematisch → signal: teil · aktion: dokument:behandlungspflege_leistungsnachweis + prozess:Adhärenz-Verlaufseintrag
   • Kein systematisches Monitoring → signal: offen · aktion: dokument:phkp_aufnahmedokumentation + prozess:Wirkungsmonitoring
- Vernetzung: `offers_phkp`; psychopharmaka-bezogen verknüpft mit QB3.1 (Medikamentenmanagement); Beobachtung an QB3.9.4/QB3.7.2 (Arzt).
- Fachlicher Check: Adhärenzförderung/Beobachtung der Psychopharmaka-Wirkung sind Kern der pHKP-Leistung (Nr. 27a). Korrekt.
- Fehlende Vorlage? Nein (genähert über `behandlungspflege_leistungsnachweis`); ein **pHKP-Verlaufs-/Monitoringbogen** wäre präziser. Priorität niedrig.

### QB3.9.4 — Interprofessionelle Fallbesprechung
- NEU – objektive Frage(n): „Wie ist die Abstimmung mit Arzt/sozialpsychiatrischem Dienst/weiteren Beteiligten organisiert und dokumentiert?"
- Optionen (fragenspezifisch):
   • Regelhafte Fallbesprechungen + Protokoll → signal: stark · aktion: nachweis:fallbesprechungsprotokoll_phkp
   • Abstimmung erfolgt anlassbezogen, ohne Protokoll → signal: teil · aktion: dokument:fallbesprechungsprotokoll_phkp
   • Keine strukturierte interprofessionelle Abstimmung → signal: offen · aktion: dokument:fallbesprechungsprotokoll_phkp + prozess:Fallbesprechungsrhythmus
- Vernetzung: `offers_phkp`; Arzt-Schnittstelle teilt Kanal mit QB3.7.2; Personalstamm (welche Fachkraft).
- Fachlicher Check: Interprofessionelle Zusammenarbeit (Arzt/SpDi) ist pHKP-typisch und 2026 stärker gewichtet. Korrekt.
- Fehlende Vorlage? Nein — `fallbesprechungsprotokoll_phkp`.

### QB3.9.5 — Qualifikation der pHKP-Fachkräfte
- NEU – objektive Frage(n): „Welche Zusatzqualifikation (psychiatrische Fachpflege) haben die in der pHKP eingesetzten Kräfte und wie ist sie belegt?"
- Optionen (fragenspezifisch):
   • Psychiatrische Fachpflege-Qualifikation in Qualifikationsmatrix + Nachweis → signal: stark · aktion: nachweis:qualifikationsmatrix
   • Qualifikation vorhanden, nicht systematisch dokumentiert → signal: teil · aktion: dokument:qualifikationsmatrix
   • Qualifikationsanforderung nicht geregelt → signal: offen · aktion: dokument:qualifikationsmatrix + dokument:fortbildungsnachweis_register
- Vernetzung: `offers_phkp`; auto-befüllbar aus **Personalstamm/StaffMember**; beantwortet QB5.2/QB5.3 mit; Tourenzuordnung `dienst_tourenplan`.
- Fachlicher Check: pHKP erfordert besondere Eignung/Erfahrung der Pflegekräfte (Rahmenvereinbarungen § 132a SGB V, psychiatrische Fachpflege). Korrekt; genaue Qualifikationsdefinition regional/vertraglich → Experten-Review.
- Fehlende Vorlage? Nein — `qualifikationsmatrix` / `fortbildungsnachweis_register`.

---

## Zusammenfassung

**Items:** 24 amtliche QB3-Items (1a) in QB3.1–QB3.7 neu als objektive Bestandsaufnahme
formuliert. **+ 8 neue, leistungsgegatete Items** in zwei Blöcken: QB3.8 (AKI, 3 Items via
`offers_aki`) und QB3.9 (pHKP, 5 Items via `offers_phkp`) — gestützt auf bereits existierende
`aki_*`/`phkp_*`-Vorlagen. **Gesamt 32 Items**, davon viele leistungsabhängig (n.z. via
Leistungsprofil/Org-Flags).

**A) Größtes strukturelles Risiko — Nummern-Divergenz:** YAML-Katalog (QB3.1–QB3.7) und
`item_template_map.py` (QB3.1.x/3.2.x/3.3.x) sind **nicht deckungsgleich**; die AKI/pHKP-Vorlagen
hängen heute an Map-Codes ohne YAML-Pendant. **Muss vom Architektur-Agent vereinheitlicht
werden** (Empfehlung: YAML um QB3.8/QB3.9 erweitern, Map darauf umschreiben), sonst greifen
Mapping & Gating nicht.

**B) Neue Vorlagen nötig (priorisiert):**
1. `lagerungs_bewegungsplan` (QB3.2.3) — mittel; ambulant + Angehörigenanleitung mitdenken.
2. `katheter_stoma_versorgungsprotokoll` (QB3.5.1/.2) — mittel; häufige HKP-Leistung, heute nur generische SOP.
3. Injektions-/Infusionsdoku mit Substanz/Dosis/Laufrate (QB3.4.2) — niedrig–mittel.
4. Insulinschema-/BZ-Verlaufsblatt (QB3.6.2) — niedrig.
5. Medizinprodukte-/Gerätekontroll-Nachweis (QB3.6.3) — niedrig.
6. Verordnungs-/Fristenübersicht HKP (QB3.7.3) — niedrig–mittel.
7. Beratungs-/Hinweisvermerk Medikamentenlagerung (QB3.1.4) — niedrig (SOP deckt es).
8. pHKP-Verlaufs-/Monitoringbogen (QB3.9.3) — niedrig.
(Alle übrigen Items sind durch existierende Vorlagen gedeckt.)

**C) Größte fachliche Risiken / Experten-Review:** (1) **Leistungsprofil HKP** — Granularität
(Stellen vs. Verabreichen; s.c.-Insulin-Delegation an Angelernte) muss fachlich/vertraglich
festgelegt werden, weil es die n.z.-Logik steuert. (2) **MPBetreibV ambulant** — Betreiberpflichten,
wenn Geräte der Person gehören. (3) **AKI-Potenzialerhebung (Muster 62A)** korrekt verpflichtend
abbilden inkl. 2-Jahres-Ausnahme. (4) **pHKP-Qualifikation** regional/vertraglich variabel.
(5) Schmerz erscheint in QB1 (Risiko) und QB3 (Maßnahme) — über Vernetzung, nicht Doppelabfrage lösen.

**Quellen (knapp):** G-BA HKP-RL (Leistungsverzeichnis Nr. 1–31, pHKP = Nr. 27a, Wunde Nr. 31,
Palliativ Nr. 24a ausgenommen) — g-ba.de/richtlinien/11; § 37 SGB V; G-BA AKI-RL (§ 37c SGB V,
Erstfassung 2021-11-19) + MD-Bund „BGA AKI"/Muster 62A — md-bund.de, gkv-spitzenverband.de;
QPR Teil 1a (19.05.2025, iK 01.07.2026) QB3 „HKP und – soweit erbracht – AKI/pHKP" —
md-bund.de QPR_Teil_1a; qm-praxis-pflege.de; kbv.de (pHKP/GAF-Wert).

## HEART-/Mehrwert-Hypothese

QB3 ist heute der Bereich, in dem die „Ja"-Verzerrung am gefährlichsten ist: Niemand kreuzt
„keine Verordnung" oder „mangelhaft dokumentiert" an, obwohl genau hier der MD am härtesten
prüft (Verordnungsvorbehalt, Haftung). Der Umbau bringt drei Mehrwerte:

1. **Ehrlichere Daten durch Entlastung:** Statt „Erfüllen Sie X?" fragt das System „Wie machen
   Sie das?" — Prozess-Optionen statt Schuld-Ja/Nein. Der Dienst beschreibt seine Realität
   angstfrei; das System leitet die Bereitschaft ab.
2. **Massiver Zeitgewinn durch Leistungs-Gating:** Ein reiner Grundpflege-Dienst ohne
   Injektionen/AKI/pHKP sieht **nur die für ihn zutreffenden Items** — kein Durchklicken
   irrelevanter Fragen, keine falschen roten Ampeln. Das ist der spürbarste „weniger Aufwand,
   mehr Relevanz"-Effekt im ganzen Katalog.
3. **Belohnung statt Bestrafung (Adoption/Retention):** Jede Lücke erzeugt sofort die passende,
   bereits existierende Vorlage (Wunddoku, Schmerzprotokoll, AKI-/pHKP-Pakete, Arzt-Kommunikationslog)
   und koppelt sie als Nachweis in die Mappe zurück — der Kreis „Antwort → Vorlage → belegt"
   schließt sich. Mehrere Items teilen denselben Nachweis (ein `hkp_kommunikationslog`/Person
   belegt 5+ Arzt-Items), was den wachsenden Wert pro erfasstem Fakt sichtbar macht.
