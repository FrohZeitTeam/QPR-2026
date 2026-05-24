# QB2 — Individuell vereinbarte (Betreuungs-)Leistungen: Redesign-Plan

> Planungs-Agent „QB2". Bereich: **QPR-2026 QB2** — Teil **1a** „Individuell vereinbarte
> Leistungen" (pflegefachlich) und Teil **1b** „Individuell vereinbarte Betreuungsleistungen"
> (§ 36 SGB XI / § 45a SGB XI, betreuungsorientiert). Rahmen & Ausgabeformat:
> `docs/redesign-plan/00-uebersicht.md`. Architektur: `01-architektur.md` (parallel).
> **NUR Plan, kein Code.**

---

## 0. Leitbefund für QB2: warum QB2 der Schlüsselfall der Leistungs-Relevanz ist

Die Web-Recherche an der amtlichen QPR-2026-Systematik bestätigt zwei Dinge, die das gesamte
QB2-Redesign tragen:

1. **QB2 ist die „Leistungskette".** Geprüft wird nicht „erfüllt ja/nein", sondern die
   zusammenhängende Kette **Bedarf → Planung → Durchführung → Wirksamkeit → Nachsteuerung**.
   („Ist regelmäßige Mobilisation vereinbart, müssen nicht nur die Durchführung, sondern auch
   deren Wirkung überprüft und dokumentiert sein." — qm-praxis-pflege.de.) → Jedes QB2-Item
   ist also Teil eines kleinen **Regelkreises**, nicht ein isolierter Faktencheck. Das spiegelt
   sich im Redesign so, dass die objektiven Fragen die **Stelle in der Kette** abfragen
   („Erfassen Sie den Bedarf?" / „Steht es im Plan?" / „Zeichnen Sie die Durchführung ab?" /
   „Werten Sie die Wirkung aus?").

2. **QB2 prüft NUR tatsächlich vereinbarte Leistungen.** Wörtlich: *„Die Richtlinie prüft nur
   tatsächlich vereinbarte Leistungen im Portfolio des Dienstes. Leistungen, die ein Dienst
   nicht anbietet, werden nicht in die Stichprobe aufgenommen und somit nicht negativ
   bewertet."* (media4care/qm-praxis-pflege, s. Quellen). → Das ist die **amtliche fachliche
   Grundlage** für die Leistungs-Relevanz-Vernetzung: Was der Dienst nicht anbietet, ist nicht
   „Lücke", sondern **schlicht nicht prüfgegenständlich** → Signal `n.z.`, kein Score-Abzug,
   keine Schein-Lücke. Genau das fordert der Inhaber-Auftrag.

**Konsequenz fürs Modell:** QB2 braucht — anders als QB1 (gilt immer) und QB5
(einrichtungsbezogen, gilt immer) — eine **vorgeschaltete Relevanz-Schicht**: ein
**Leistungsprofil** des Dienstes (welche QB2-Leistungsfelder werden überhaupt erbracht?), das
ganze Aspekte automatisch auf `n.z.` schaltet, bevor überhaupt eine Frage gestellt wird. Das
ist die direkte Erweiterung der bereits existierenden Keimzelle (`offers_aki` / `offers_phkp`
in `organization.py`, gefiltert in `checklist_repository.filter_tree_for_org`) — heute nur
für 2 QB3-Aspekte, künftig für die QB2-Leistungsfelder.

---

## 1. Leistungs-Relevanz-Vernetzung (zentral für QB2) — Konzept

> Dies ist der vom Auftrag besonders geforderte Teil. Er gilt **übergreifend** für alle
> QB2-Items und wird darum hier einmal zentral beschrieben; in den Item-Einheiten unten wird
> pro Item nur noch das konkrete Relevanz-Flag benannt.

### 1.1 Das Leistungsprofil (neue Org-Fakten)

Ein einmal erfasstes **Leistungsprofil** (Org-Stammdaten-Ebene, „facts" i. S. v. Konzept
§6a) steuert die QB2-Relevanz. Vorgeschlagene Leistungs-Flags (boolean; Architektur-Agent
entscheidet über Datentyp — empfohlen: ein `service_flags`-Set statt vieler Einzelspalten,
abwärtskompatibel zu `offers_aki`/`offers_phkp`):

**1a (Pflegedienst) — Leistungsfelder ≈ QB2-Aspekte:**
| Flag | schaltet relevant | Default |
|---|---|---|
| `svc_mobilitaet` | QB2.1 Mobilität/Bewegungsförderung | an (Kernleistung) |
| `svc_koerperpflege` | QB2.2 Körperpflege/Hygiene | an (Kernleistung) |
| `svc_ernaehrung` | QB2.3 Ernährung/Flüssigkeit | an |
| `svc_kontinenz` | QB2.4 Ausscheidung/Kontinenz | an |
| `svc_psychosozial` | QB2.5 Kommunikation/Aktivierung/Angehörigenberatung | an |
| `svc_haeusl_umgebung` | QB2.6 Häusliche Umgebung/Sicherheit | an |

**1b (Betreuungsdienst) — Leistungsfelder ≈ QB2-Aspekte:**
| Flag | schaltet relevant | Default |
|---|---|---|
| `svc_tagesstruktur` | QB2.1 Tagesstrukturierung/Alltagsgestaltung | an (Kernauftrag) |
| `svc_soziale_teilhabe` | QB2.2 Soziale Teilhabe/Kommunikation | an (Kernauftrag) |
| `svc_kognitive_foerderung` | QB2.3 Kognitive Förderung/Orientierung | an |
| `svc_hauswirtschaft` | QB2.4 Haushaltsführung/Alltagsunterstützung | an |
| `svc_psychosoz_begleitung` | QB2.5 Psychosoziales Wohlbefinden/Begleitung | an |

Hinweis: Für 1b sind faktisch alle Felder „Kernauftrag" — die Relevanz-Schicht wirkt dort
weniger als An/Aus-Filter, mehr als **Einzel-Item-n.z.** (z. B. „außerhäusliche Ausflüge"
QB2.2.3 bietet nicht jeder an). Für 1a ist der Aspekt-Filter dagegen scharf (viele Dienste
machen z. B. keine Mundpflege als Einzelleistung, kein Kontinenztraining etc.).

### 1.2 Drei Granularitätsstufen der Relevanz

QB2 braucht — anders als die binäre QB3-Keimzelle — **drei** Relevanz-Ebenen:

1. **Aspekt-Ebene** (grob): Leistungsfeld nicht angeboten → ganzer Aspekt `n.z.`
   (z. B. Dienst macht keine Ernährungsleistungen → QB2.3 komplett aus, wie heute AKI/pHKP).
2. **Item-Ebene** (fein): Leistungsfeld angeboten, aber eine **einzelne Maßnahme** nicht
   (z. B. Körperpflege ja, aber Mundpflege QB2.2.4 nicht vereinbart → nur dieses Item `n.z.`).
   Hier ist die Quelle **nicht** das grobe Profil-Flag, sondern eine **Frage-im-Item**
   („Ist X bei Ihren Klient:innen Teil der vereinbarten Leistungen?") mit Option „nicht
   vereinbart → n.z.".
3. **Fall-Ebene** (dynamisch): selbst bei angebotener Leistung ist sie nicht bei jeder Person
   relevant (z. B. Kontinenz nur bei betroffenen Personen). Das **muss das Modell aushalten,
   aber NICHT als Org-Lücke werten** — entspricht amtlich der „differenzierten
   Stichprobenauswahl". Im Tool gelöst über die neutrale Option **„trifft auf einen Teil der
   Klient:innen zu / fallweise"** (Signal `stark`, kein Abzug) — die objektive Frage fragt
   *ob ein Vorgehen existiert*, nicht *ob jede Person es bekommt*.

### 1.3 Wo das Leistungsprofil herkommt (Auto-Befüllung)

- **Konto/Onboarding-Toggle:** Der Dienst kreuzt sein Leistungsspektrum einmal an (es gibt
  bereits ein Freitext-`leistungsspektrum` und `offers_aki/offers_phkp` — die Toggles ersetzen
  bzw. strukturieren das). Offene Frage aus `_wissensbasis.md`: „Wizard-Selektion vs.
  automatische Konto-Toggle-Übernahme" → Empfehlung: **strukturierte Toggles im Konto**, die
  QB2 steuern; Freitext bleibt für Doku-Köpfe.
- **Inferenz aus Verträgen/Dokumenten:** Liegt ein `leistungsvertrag` / `pflegeplanung` mit
  vereinbarten Leistungspositionen vor, lassen sich Leistungsfelder vorschlagen (Konzept §6a:
  „Dokument → belegt"-Rückkopplung). Nicht MVP-kritisch, aber als Ausbaustufe vorzusehen.
- **Frage↔Frage-Inferenz:** s. unten §1.4.

### 1.4 Frage↔Frage-Inferenz innerhalb QB2 (und nach QB1/QB3)

- **QB1 → QB2 (Assessment speist Durchführung):** QB1.2 erfasst Risiken (Sturz, Dekubitus,
  Mangelernährung, Schmerz). Eine dort dokumentierte Risikobejahung **macht das passende
  QB2-Maßnahmen-Item relevant und liefert den „Bedarf"-Teil der Kette** (z. B. QB1.2.2
  Dekubitusrisiko bejaht → QB2.2.3 Hautinspektion ist „begründet relevant"; QB1.2.3
  Mangelernährungsrisiko → QB2.3 Ernährungsmaßnahmen). Umgekehrt: ist in QB1 kein Risiko
  dokumentiert, bleibt die QB2-Maßnahme angebotsabhängig, aber ohne Druck.
- **QB2 ↔ QB3 (1a, Abgrenzung Grundpflege vs. Behandlungspflege — fachlich heikel!):** s.
  ausführlich §3. Kurz: QB2 = vertraglich/SGB-XI-Leistungen (Grundpflege, Betreuung); QB3 =
  ärztlich verordnete Behandlungspflege (SGB V). Dieselbe Tätigkeit (z. B. „Eincremen") kann
  je nach Rechtsgrund in QB2 **oder** QB3 fallen. Das Modell muss verhindern, dass eine
  Maßnahme **doppelt** als Lücke zählt, und die richtige Zuordnung über eine Inferenzfrage
  steuern.
- **Innerhalb QB2 (Kette):** Antwort „kein schriftlicher Plan" auf das Planungs-Item eines
  Aspekts (z. B. QB2.1.2) **sperrt** die Wirksamkeits-/Nachsteuerungs-Aussage nicht, senkt
  aber deren erreichbares Signal (man kann nichts evaluieren, was nicht geplant ist) — die
  Ableitungs-Engine (01-architektur) modelliert das als Abhängigkeit, nicht als harte Sperre.

### 1.5 Anzeige der `n.z.`-Aspekte (Ehrlichkeit + Sichtbarkeit)

Wichtig fürs Vertrauen: `n.z.` darf **nicht unsichtbar verschwinden** (sonst „wo ist mein
Aspekt hin?"). Empfehlung (analog `filter_hinweis` in `catalog.py`): ausgeblendete/`n.z.`
Aspekte als zusammenklappbaren Hinweis zeigen — *„QB2.3 Ernährung ist ausgeblendet, weil Sie
diese Leistung laut Profil nicht anbieten. [Bieten Sie das doch an? → einblenden]"*. So bleibt
das System **ehrlich** (keine versteckte Score-Schönung) und **korrigierbar**.

---

## 2. Ausgabeformat-Einheiten — Teil 1a (Pflegedienst, pflegefachlich)

> Quelle Items: `apps/backend/seed/checklists/qpr_2026_teil_1a.yaml` (QB2, Aspekte
> QB2.1–QB2.6). Amtl. bewertungstyp ist im YAML nicht je Item gesetzt → in der Praxis ABCD
> (Ergebnisqualität); QB2.5.3 (Angehörige) tendenziell beratungsnah/Freitext. Template-IDs aus
> `item_template_map.py` (`_MAP_1A`) + `document_generator.REGISTRY`.
> **Vor jedem Aspekt gilt das Aspekt-Relevanz-Flag aus §1.1.**

### QB2.1 — Mobilität & Bewegungsförderung  *(Relevanz-Flag: `svc_mobilitaet`)*

#### QB2.1.1 — Mobilität einschätzen & dokumentieren
- Amtlich heute: „Wird die Mobilität der versorgten Person regelmäßig eingeschätzt und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie halten Sie die Mobilität/Transferfähigkeit Ihrer Klient:innen fest?"
- Optionen (fragenspezifisch):
   • Mit standardisiertem Mobilitäts-Assessment (z. B. Tinetti, Timed-up-and-go, Mobilitätsskala) → signal: stark · aktion: nachweis:Assessment-Bogen in Mappe
   • Strukturiert im Anamnese-/Stammbogen, ohne eigenes Skalen-Instrument → signal: teil · aktion: dokument:risikoassessment_bogen + dokument:pflegeanamnese
   • Formlos im Pflegebericht notiert → signal: offen · aktion: dokument:risikoassessment_bogen + prozess:Mobilität bei Aufnahme & bei Veränderung einschätzen
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:risikoassessment_bogen + Kurzanleitung
- Folgefrage: „In welchen Abständen wiederholen Sie die Einschätzung?" [bei Veränderung · feste Intervalle · anlasslos · nicht festgelegt]
- Vernetzung: auto-befüllbar aus QB1.1.1 (Aufnahme) & QB1.2.1 (Sturzrisiko — Sturzrisiko bejaht ⇒ Bedarf belegt); speist „Bedarf" der Kette für QB2.1.2; **Leistungs-Relevanz:** nur wenn `svc_mobilitaet`; sonst Aspekt `n.z.`
- Fachlicher Check: Mobilität ist Kern der QPR-Ergebnisqualität (Verbindung Bedarf→Planung). Validiertes Instrument nicht zwingend vorgeschrieben, aber „nachvollziehbar bewertet" gefordert. Caveat: Tinetti/TUG sind Sturz-fokussiert — Experten-Review, ob als Mobilitäts-Assessment ausreichend.
- Fehlende Vorlage? Eigenständiger **Mobilitäts-/Transfer-Assessmentbogen** fehlt (heute nur Sammel-`risikoassessment_bogen`). Idee: `mobilitaets_assessment` (Transferstufen, Hilfsmittel, Gehstrecke).

#### QB2.1.2 — Mobilitätsfördernde Maßnahmen durchführen
- Amtlich heute: „Werden Maßnahmen zur Erhaltung und Förderung der Mobilität durchgeführt?" (ABCD)
- NEU – objektive Frage: „Wie sind Bewegungs-/Mobilisationsmaßnahmen geplant und nachgewiesen?"
- Optionen:
   • Im Pflegeplan festgelegt **und** je Einsatz im Leistungsnachweis abgezeichnet → signal: stark · aktion: nachweis:Leistungsnachweis + Pflegeplan in Mappe
   • Im Pflegeplan festgelegt, Durchführung aber nicht regelmäßig abgezeichnet → signal: teil · aktion: dokument:leistungsnachweis + prozess:Mobilisation pro Einsatz abzeichnen
   • Wird gemacht, aber nicht im Plan festgehalten → signal: teil · aktion: dokument:pflegeplanung
   • Noch nicht systematisch → signal: offen · aktion: dokument:pflegeplanung + dokument:leistungsnachweis
- Vernetzung: „Bedarf" aus QB2.1.1/QB1.2.1; **Wirksamkeit** wird in Folgefrage geprüft (s. u.); auto-„belegt", wenn `leistungsnachweis`-Dokument existiert (Konzept: Dokument→belegt); Leistungs-Relevanz `svc_mobilitaet`
- Folgefrage (Wirksamkeit, QPR-Kette!): „Wird der Effekt der Mobilisation überprüft (z. B. Gehstrecke, Transferfähigkeit)?" [ja, dokumentiert → stark · gelegentlich → teil · nein → offen]
- Fachlicher Check: Amtliche Kette verlangt ausdrücklich **Wirksamkeit** (Bsp. Mobilisation aus der Quelle). Reine Durchführung ohne Wirkungs-Doku = B/C-Risiko. Bestätigt durch qm-praxis-pflege.
- Fehlende Vorlage? Passt (`pflegeplanung` + `leistungsnachweis`). Optional **Bewegungs-/Mobilisationsprotokoll** mit Wirkungsspalte.

#### QB2.1.3 — Mobilitäts-Hilfsmittel sachgerecht einsetzen & warten
- Amtlich heute: „Werden Hilfsmittel zur Mobilitätsunterstützung sachgerecht eingesetzt und gewartet?" (ABCD)
- NEU – objektive Frage: „Wie stellen Sie den korrekten und sicheren Zustand von Mobilitätshilfsmitteln (Rollator, Lifter, Pflegebett) sicher?"
- Optionen:
   • Hilfsmittel sind erfasst, Funktion wird bei Einsätzen geprüft, Mängel werden gemeldet/dokumentiert → signal: stark · aktion: nachweis:Hilfsmittelverzeichnis + Sichtprüfungsvermerk
   • Hilfsmittel werden genutzt, Zustandsprüfung aber nicht dokumentiert → signal: teil · aktion: dokument:beratungsprotokoll_risiken (Hinweis/Mängelmeldung) + prozess:Sichtprüfung in Tourenroutine
   • Es gibt keine systematische Erfassung der Hilfsmittel → signal: offen · aktion: dokument:risikoassessment_bogen + prozess:Hilfsmittelverzeichnis je Person anlegen
   • Keine Mobilitätshilfsmittel im Einsatz → signal: n.z. (bei Klient:innen-Kreis ohne solche Hilfsmittel)
- Vernetzung: „Inaugenscheinnahme" der MD-Prüfung betrifft genau das (Zustand vor Ort); Hinweis-/Mängeldoku = `beratungsprotokoll_risiken`; Leistungs-Relevanz `svc_mobilitaet`; n.z. fallweise zulässig (§1.2 Fall-Ebene)
- Fachlicher Check: Wartung von Hilfsmitteln ist in der ambulanten Pflege oft **nicht Aufgabe des Dienstes** (Sanitätshaus/Verordnung) — der Dienst schuldet eher *Sichtprüfung + Mängelmeldung*. Caveat: amtl. Formulierung „gewartet" könnte überdehnt sein → Experten-Review der Verantwortungsabgrenzung; Option-Texte daher auf „prüfen/melden" statt „warten" abgestellt.
- Fehlende Vorlage? **Hilfsmittel-/Sichtprüfungsverzeichnis** fehlt (kein passendes Template). Idee: `hilfsmittel_verzeichnis` (Gerät, Eigentümer, letzte Sichtprüfung, Mangel/Meldung).

### QB2.2 — Körperpflege & persönliche Hygiene  *(Relevanz-Flag: `svc_koerperpflege`)*

#### QB2.2.1 — Körperpflegeleistungen bedarfs-/vereinbarungsgerecht erbringen
- Amtlich heute: „Werden Körperpflegeleistungen entsprechend den vereinbarten Leistungen und dem individuellen Bedarf erbracht?" (ABCD)
- NEU – objektive Frage: „Wie weisen Sie nach, dass die vereinbarte Körperpflege auch tatsächlich erbracht wurde?"
- Optionen:
   • Tägliche Abzeichnung im Leistungsnachweis, abgestimmt mit Pflegeplan/Vertrag → signal: stark · aktion: nachweis:Leistungsnachweis in Mappe
   • Leistungsnachweis vorhanden, aber lückenhaft/nicht deckungsgleich mit dem Plan → signal: teil · aktion: dokument:leistungsnachweis + prozess:Leistungen täglich abzeichnen
   • Durchführung erfolgt, ist aber nur im Fließtext-Bericht erkennbar → signal: teil · aktion: dokument:pflegeplanung (Maßnahmen konkretisieren)
   • Noch kein strukturierter Nachweis → signal: offen · aktion: dokument:leistungsnachweis + dokument:pflegeanamnese
- Vernetzung: deckungsgleich mit `leistungsvertrag` (vereinbarte Leistungen) & `pflegeplanung`; **dies ist der prototypische „Durchführung"-Anker** der QB2-Kette; auto-„belegt" via Leistungsnachweis-Dokument; Leistungs-Relevanz `svc_koerperpflege` (Kernleistung, selten n.z.)
- Fachlicher Check: Direkt aus `_wissensbasis.md` (Nowak): „Körperpflege durchgeführt? ja/nein" → besser „Wie vollständig sind die Einsätze dokumentiert?" (Nachweis-Anker statt Selbstvorwurf). Amtl. zentral: Abgleich Vereinbarung↔Doku.
- Fehlende Vorlage? Passt (`leistungsnachweis`, `pflegeplanung`, `pflegeanamnese`).

#### QB2.2.2 — Wünsche zu Körperpflege & Intimsphäre respektieren
- Amtlich heute: „Werden die Wünsche der versorgten Person bezüglich Körperpflege und Intimsphäre respektiert?" (ABCD)
- NEU – objektive Frage: „Wo sind die persönlichen Wünsche zu Körperpflege/Intimsphäre festgehalten (z. B. Geschlecht der Pflegekraft, Tageszeit, Rituale)?"
- Optionen:
   • In Anamnese/Biographiebogen dokumentiert und im Pflegeplan berücksichtigt → signal: stark · aktion: nachweis:Anamnese/Biographie in Mappe
   • In der Anamnese erfasst, aber nicht in konkrete Maßnahmen übersetzt → signal: teil · aktion: dokument:pflegeplanung
   • Wird mündlich beachtet, aber nicht dokumentiert → signal: offen · aktion: dokument:pflegeanamnese + prozess:Präferenzen bei Aufnahme erheben
   • Noch nicht systematisch erhoben → signal: offen · aktion: dokument:pflegeanamnese
- Vernetzung: auto-befüllbar aus QB1.1.3 (Wünsche/Präferenzen) — **Frage↔Frage: ist QB1.1.3 stark, ist dieses Item weitgehend belegt**; Leistungs-Relevanz `svc_koerperpflege`
- Fachlicher Check: Personenzentrierung ist QPR-2026-Kernneuerung (Erleben der Person). Inaugenscheinnahme/Fachgespräch greifen das auf. Solide.
- Fehlende Vorlage? Passt (`pflegeanamnese`, `pflegeplanung`).

#### QB2.2.3 — Hautzustand inspizieren & auffällige Befunde dokumentieren
- Amtlich heute: „Wird der Hautzustand … regelmäßig inspiziert und auffällige Befunde dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie dokumentieren Sie Hautbeobachtungen, besonders an druckgefährdeten Stellen?"
- Optionen:
   • Mit Hautbeobachtungs-/Verlaufsbogen, Auffälligkeiten datiert dokumentiert → signal: stark · aktion: nachweis:Hautbefund-Verlaufsbogen in Mappe
   • Auffälligkeiten werden im Bericht notiert, ohne strukturierten Verlauf → signal: teil · aktion: dokument:hautbefund_verlaufsbogen
   • Inspektion erfolgt, wird aber nur bei Wunden dokumentiert → signal: teil · aktion: dokument:hautbefund_verlaufsbogen + prozess:Hautinspektion bei jedem Pflegeeinsatz
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:hautbefund_verlaufsbogen + Kurzanleitung
- Vernetzung: **Frage↔Frage QB1.2.2 (Dekubitusrisiko) → wenn bejaht, ist dieses Item begründet relevant** (Bedarf belegt); Abgrenzung zu QB3.2 (Wundversorgung): bei vorliegender Wunde + ärztlicher Verordnung wechselt der Fall nach QB3 (→ `wunddokumentation`), unterhalb Wundschwelle bleibt es QB2 (`hautbefund_verlaufsbogen`); Leistungs-Relevanz `svc_koerperpflege`
- Fachlicher Check: Saubere Schwellen-Logik (Hautbefund vs. Wunde) ist fachlich korrekt und vermeidet Doppelzählung QB2/QB3. `hautbefund_verlaufsbogen` ist genau für „unterhalb der Wundschwelle" angelegt — passt. Experten-Review: ab wann „Wunde".
- Fehlende Vorlage? Passt (`hautbefund_verlaufsbogen`).

#### QB2.2.4 — Mundpflege (insb. Prothesen / eingeschränkte Selbstfähigkeit)
- Amtlich heute: „Wird die Mundpflege, insbesondere bei Zahnprothesen und … eingeschränkter Selbstfähigkeit, durchgeführt?" (ABCD)
- NEU – objektive Frage: „Ist Mundpflege als eigene Maßnahme geplant und nachgewiesen — bei den Klient:innen, die sie benötigen?"
- Optionen:
   • Als eigene Position im Pflegeplan und im Leistungsnachweis abgezeichnet → signal: stark · aktion: nachweis:Pflegeplan + Leistungsnachweis
   • Wird durchgeführt, aber nicht als eigene Maßnahme ausgewiesen → signal: teil · aktion: dokument:pflegeplanung (Mundpflege als Einzelmaßnahme aufnehmen)
   • Erfolgt nur anlassbezogen, ohne Plan → signal: offen · aktion: dokument:pflegeplanung + dokument:leistungsnachweis
   • Mundpflege ist bei unseren Klient:innen nicht Teil der vereinbarten Leistungen → signal: n.z. (Item-Ebene, §1.2)
- Vernetzung: **Item-Ebene-Relevanz** (auch wenn `svc_koerperpflege` an ist, kann Mundpflege fallweise n.z. sein) — Frage-im-Item statt Profil-Flag; Leistungs-Relevanz `svc_koerperpflege`
- Fachlicher Check: Mundpflege ist klassischer „vergessener" Einzelnachweis (häufiger MD-Kritikpunkt) → eigenständige Ausweisung fachlich geboten. Solide.
- Fehlende Vorlage? Passt (`pflegeplanung`, `leistungsnachweis`). Optional Mundpflege-Modul im Leistungsnachweis.

### QB2.3 — Ernährung & Flüssigkeitsversorgung  *(Relevanz-Flag: `svc_ernaehrung`)*

#### QB2.3.1 — Ernährungs-/Flüssigkeitsmaßnahmen umsetzen
- Amtlich heute: „Werden Maßnahmen zur Sicherstellung einer ausreichenden Ernährung und Flüssigkeitsversorgung umgesetzt?" (ABCD)
- NEU – objektive Frage: „Wie sind Ess-/Trinkhilfen oder Ernährungsmaßnahmen geplant und nachgewiesen?"
- Optionen:
   • Im Pflegeplan festgelegt und im Leistungsnachweis/Trinkprotokoll dokumentiert → signal: stark · aktion: nachweis:Plan + Trink-/Ernährungsprotokoll
   • Geplant, aber Durchführung lückenhaft dokumentiert → signal: teil · aktion: dokument:pflegeplanung + prozess:Trink-/Essmenge je Einsatz erfassen
   • Wird gemacht, aber nicht dokumentiert → signal: teil · aktion: dokument:leistungsnachweis
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:pflegeplanung + Kurzanleitung
- Vernetzung: **Frage↔Frage QB1.2.3 (Mangelernährungs-/Dehydrationsrisiko) → bejaht ⇒ Bedarf belegt, Item begründet relevant**; Leistungs-Relevanz `svc_ernaehrung`
- Fachlicher Check: DNQP-Expertenstandard „Ernährungsmanagement" einschlägig. Amtl. Kette: Bedarf (Screening QB1) → Maßnahme (QB2.3.1) → Wirkung (QB2.3.2). Solide.
- Fehlende Vorlage? **Trink-/Ernährungsprotokoll** fehlt als eigenständiges Blanko (heute nur `pflegeplanung`/`leistungsnachweis`). Idee: `ernaehrung_trinkprotokoll` (Soll/Ist-Mengen, Gewicht).

#### QB2.3.2 — Veränderungen erkennen & Konsequenzen einleiten
- Amtlich heute: „Werden Veränderungen des Ernährungs- oder Hydrationszustands dokumentiert und Konsequenzen eingeleitet?" (ABCD)
- NEU – objektive Frage: „Was passiert bei Gewichtsverlust oder Trinkverweigerung?"
- Optionen:
   • Gewichts-/Trinkverlauf wird geführt, bei Abweichung Arzt/Angehörige informiert und dokumentiert → signal: stark · aktion: nachweis:Verlaufsdoku + Kommunikationsnachweis
   • Veränderungen werden bemerkt und gemeldet, aber unstrukturiert dokumentiert → signal: teil · aktion: dokument:beratungsprotokoll_risiken + dokument:angehoerigen_kommunikationsprotokoll
   • Wird beobachtet, Reaktion aber nicht nachvollziehbar → signal: offen · aktion: dokument:pflegeplanung + prozess:Eskalation bei Gewichtsverlust festlegen
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:beratungsprotokoll_risiken
- Vernetzung: **Wirksamkeits-/Nachsteuerungs-Glied** der Kette; teilt Reaktions-/Eskalationslogik mit QB1.3 (Reaktion auf Destabilisierung) — Frage↔Frage: QB1.3.2/QB1.3.3 vorhanden ⇒ Vorgehen belegt; Kommunikation an Arzt grenzt an QB3.7 (1a) bzw. an Pflegedienst/Arzt (1b); Leistungs-Relevanz `svc_ernaehrung`
- Fachlicher Check: Zentrale „Nachsteuerung". Caveat: Gewichtskontrolle ist in der ambulanten Pflege oft nicht durchführbar (keine Waage, Person lehnt ab) → Option-Texte erlauben „beobachten/melden" statt erzwungener Messung; Beratungs-/Hinweisprotokoll sichert die Bewertung auch bei abgelehnter Empfehlung. Experten-Review.
- Fehlende Vorlage? Passt (`beratungsprotokoll_risiken`, `angehoerigen_kommunikationsprotokoll`); s. a. Trinkprotokoll-Idee bei QB2.3.1.

#### QB2.3.3 — Besondere Kostformen / diätetische Anforderungen
- Amtlich heute: „Werden besondere Kostformen oder diätetische Anforderungen berücksichtigt?" (ABCD)
- NEU – objektive Frage: „Wo sind erforderliche Kostformen (z. B. passiert, Diabetes-Kost, Allergien) festgehalten?"
- Optionen:
   • Kostform mit ärztl. Verordnung/Begründung im Plan dokumentiert und an Beteiligte kommuniziert → signal: stark · aktion: nachweis:Verordnung + Plan in Mappe
   • Im Plan vermerkt, ohne Verordnungs-/Begründungsbeleg → signal: teil · aktion: dokument:pflegeplanung
   • Wird beachtet, aber nicht dokumentiert → signal: offen · aktion: dokument:pflegeanamnese + prozess:Kostform bei Aufnahme erfassen
   • Keine besonderen Kostformen bei unseren Klient:innen → signal: n.z. (Item-Ebene)
- Vernetzung: ggf. ärztliche Verordnung → Schnittstelle zu QB3 (1a); auto aus Anamnese (QB1.1); Leistungs-Relevanz `svc_ernaehrung`; n.z. fallweise zulässig
- Fachlicher Check: Verordnungspflicht v. a. bei klinischer Diät; „normale" Vorlieben (vegetarisch) sind keine Verordnung — Option-Texte differenzieren. Solide.
- Fehlende Vorlage? Kein eigenes „Kostformblatt"; `pflegeplanung`/`pflegeanamnese` tragbar. Optional Feld im Anamnesebogen.

### QB2.4 — Ausscheidung & Kontinenz  *(Relevanz-Flag: `svc_kontinenz`)*

#### QB2.4.1 — Kontinenzsituation einschätzen & dokumentieren
- Amtlich heute: „Wird die Kontinenzsituation … eingeschätzt und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie erfassen Sie die Kontinenzsituation Ihrer Klient:innen?"
- Optionen:
   • Mit strukturiertem Kontinenz-Assessment, Art/Ausmaß dokumentiert → signal: stark · aktion: nachweis:Kontinenzassessment in Mappe
   • Im Anamnese-/Pflegeplan beschrieben, ohne eigenes Instrument → signal: teil · aktion: dokument:pflegeanamnese + dokument:pflegeplanung
   • Nur als Hilfsmittelbedarf vermerkt, ohne Einschätzung → signal: offen · aktion: dokument:pflegeplanung + prozess:Kontinenzprofil bei Aufnahme erheben
   • Kontinenz ist bei unseren Klient:innen kein Versorgungsthema → signal: n.z. (Fall-/Item-Ebene)
- Vernetzung: auto aus QB1.1 (Anamnese); Bedarf der Kette für QB2.4.2/4.3; Leistungs-Relevanz `svc_kontinenz`; **fallweise n.z. typisch** (nicht jede Person betroffen — §1.2 Fall-Ebene, KEIN Org-Abzug)
- Fachlicher Check: DNQP „Kontinenzförderung" einschlägig. Solide.
- Fehlende Vorlage? **Kontinenzassessment/-profil** fehlt als Blanko. Idee: `kontinenz_profil` (Kontinenztyp, Auslöser, Hilfsmittel, Trainingsziel).

#### QB2.4.2 — Geeignete Kontinenzhilfsmittel einsetzen
- Amtlich heute: „Werden individuell geeignete Kontinenzhilfsmittel eingesetzt?" (ABCD)
- NEU – objektive Frage: „Wie ist die Auswahl/Anpassung der Kontinenzhilfsmittel an den Bedarf dokumentiert?"
- Optionen:
   • Hilfsmittel nach dokumentiertem Bedarf ausgewählt, Anpassung bei Veränderung vermerkt → signal: stark · aktion: nachweis:Pflegeplan + Hilfsmitteldoku
   • Hilfsmittel im Einsatz, Bedarfsbegründung aber nicht dokumentiert → signal: teil · aktion: dokument:pflegeplanung
   • Standardversorgung ohne individuelle Anpassung → signal: offen · aktion: dokument:pflegeplanung + prozess:Hilfsmittel an Bedarf anpassen
   • Keine Kontinenzhilfsmittel im Einsatz → signal: n.z.
- Vernetzung: knüpft an QB2.4.1 (Profil); ärztl. Verordnung/Sanitätshaus = externe Schnittstelle; Leistungs-Relevanz `svc_kontinenz`
- Fachlicher Check: Auswahl/Verordnung oft Arzt/Sanitätshaus — Dienst schuldet bedarfsgerechten Einsatz + Rückmeldung. Caveat wie QB2.1.3 (Verantwortungsabgrenzung). Experten-Review.
- Fehlende Vorlage? `pflegeplanung` tragbar; s. `kontinenz_profil`-Idee.

#### QB2.4.3 — Kontinenzförderung (Blasentraining, Toilettenplan)
- Amtlich heute: „Werden Maßnahmen zur Kontinenzförderung (z. B. Blasentraining, Toilettenplan) durchgeführt?" (ABCD)
- NEU – objektive Frage: „Wird dort, wo Kontinenzerhalt möglich ist, aktiv gefördert (Toilettentraining/-plan)?"
- Optionen:
   • Toiletten-/Trainingsplan vorhanden und im Verlauf dokumentiert → signal: stark · aktion: nachweis:Toiletten-/Trainingsplan in Mappe
   • Förderung erfolgt, ohne strukturierten Plan → signal: teil · aktion: dokument:pflegeplanung + prozess:Toilettenplan einführen
   • Nur kompensierende Versorgung, keine Förderung → signal: offen · aktion: dokument:beratungsprotokoll_risiken (Potenzial dokumentieren) + dokument:pflegeplanung
   • Kontinenzförderung bei unseren Klient:innen nicht indiziert → signal: n.z.
- Vernetzung: Frage↔Frage QB2.4.1 (Profil zeigt Förderpotenzial); Leistungs-Relevanz `svc_kontinenz`; n.z. wenn dauerhaft inkontinent/palliativ
- Fachlicher Check: „Wo möglich" ist amtl. richtig relativiert (nicht bei jeder Person sinnvoll) — Option n.z. fachlich korrekt. Solide.
- Fehlende Vorlage? **Toiletten-/Kontinenztrainingsplan** fehlt. Idee: `kontinenz_trainingsplan` (Intervalle, Toilettenzeiten, Erfolg).

### QB2.5 — Kommunikation, psychosoziales Wohlbefinden & Aktivierung  *(Relevanz-Flag: `svc_psychosozial`)*

#### QB2.5.1 — Kommunikative Fähigkeiten/Einschränkungen erfassen
- Amtlich heute: „Werden kommunikative Fähigkeiten und Einschränkungen … erfasst und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wo sind Kommunikationsformen, -hilfen und Einschränkungen (Hören, Sehen, Sprache, Demenz) festgehalten?"
- Optionen:
   • In Anamnese/Pflegeplan dokumentiert inkl. genutzter Hilfsmittel (Hörgerät, Bildkarten) → signal: stark · aktion: nachweis:Anamnese in Mappe
   • In der Anamnese vermerkt, ohne Bezug zu Maßnahmen → signal: teil · aktion: dokument:pflegeplanung
   • Wird mündlich beachtet, nicht dokumentiert → signal: offen · aktion: dokument:pflegeanamnese
   • Noch nicht systematisch erhoben → signal: offen · aktion: dokument:pflegeanamnese
- Vernetzung: auto aus QB1.1.1/QB1.1.3; Leistungs-Relevanz `svc_psychosozial`
- Fachlicher Check: Grundlage personenzentrierter Versorgung. Solide.
- Fehlende Vorlage? `pflegeanamnese` tragbar; optional Kommunikationsmodul im Anamnesebogen.

#### QB2.5.2 — Psychosoziale Aktivierung & soziale Kontakte
- Amtlich heute: „Werden Maßnahmen zur psychosozialen Aktivierung und zur Förderung sozialer Kontakte angeboten?" (ABCD)
- NEU – objektive Frage: „Welche Aktivierungs-/Beschäftigungsangebote sind vereinbart und nachgewiesen?"
- Optionen:
   • Individuell abgestimmte Angebote im Plan, Durchführung im Leistungsnachweis dokumentiert → signal: stark · aktion: nachweis:Plan + Leistungsnachweis
   • Angebote erfolgen, ohne individuelle Abstimmung/Doku → signal: teil · aktion: dokument:pflegeplanung + dokument:leistungsnachweis
   • Nur sporadisch, nicht geplant → signal: offen · aktion: dokument:pflegeplanung
   • Psychosoziale Aktivierung ist nicht Teil der vereinbarten Leistungen → signal: n.z. (Item-Ebene — bei reinem Grundpflege-Auftrag)
- Vernetzung: **starke 1a↔1b-Brücke** — inhaltlich identisch mit 1b QB2.1/QB2.3 (dort Kernauftrag); Leistungs-Relevanz `svc_psychosozial`; n.z. wenn Dienst nur körperbezogene Pflege erbringt
- Fachlicher Check: In 1a (Pflegedienst) ist Aktivierung „individuell vereinbarte Leistung" und tatsächlich oft nicht beauftragt → n.z. fachlich korrekt (genau der Leistungs-Relevanz-Fall). Solide.
- Fehlende Vorlage? `pflegeplanung`/`leistungsnachweis` tragbar; ein **Aktivierungs-/Beschäftigungsnachweis** wäre passgenauer (s. 1b unten — gemeinsame Vorlage-Idee).

#### QB2.5.3 — Angehörige/Bezugspersonen beraten & einbeziehen
- Amtlich heute: „Werden Angehörige und Bezugspersonen in die Beratung und Versorgung einbezogen?" (beratungsnah; eher Freitext)
- NEU – objektive Frage: „Wie dokumentieren Sie Beratung und Einbeziehung von Angehörigen?" (Informations-Frage; Inhalt = Information, kein erzwungenes Erfüllt-Signal)
- Optionen (Struktur-Häkchen, die Vorlagen auslösen):
   • Beratungsgespräche werden protokolliert (Anlass, Inhalt, Ergebnis) → signal: stark · aktion: nachweis:Beratungsprotokoll in Mappe
   • Kontakt erfolgt regelmäßig, wird aber nicht strukturiert dokumentiert → signal: teil · aktion: dokument:angehoerigen_kommunikationsprotokoll
   • Anleitung Angehöriger zu Pflegehandlungen findet statt → signal: stark · aktion: dokument:anleitungsplan_angehoerige
   • Es gibt (noch) keine Angehörigen/Bezugspersonen oder keinen Beratungsbedarf → signal: n.z.
- Vernetzung: **starke Überschneidung mit QB4.1 (Zusammenarbeit Angehörige) und 1b QB2.5.3/QB4.1** — Architektur-Agent muss Doppelzählung verhindern (eine Beratungs-Doku belegt mehrere Items); Leistungs-Relevanz `svc_psychosozial`; n.z. bei alleinlebend ohne Bezugsperson
- Fachlicher Check: Mapping `_MAP_1A` führt hier irrtümlich `hautbefund_verlaufsbogen` (QB2.5.3) — das ist ein **Mapping-Bug** (Hautbefund gehört zu QB2.2.3). Korrekt: `angehoerigen_kommunikationsprotokoll` + `anleitungsplan_angehoerige`. → in Implementierung korrigieren.
- Fehlende Vorlage? Passt (`angehoerigen_kommunikationsprotokoll`, `anleitungsplan_angehoerige`).

### QB2.6 — Häusliche Umgebung & Sicherheit  *(Relevanz-Flag: `svc_haeusl_umgebung`)*

#### QB2.6.1 — Sicherheitsrisiken im Wohnumfeld erkennen & kommunizieren
- Amtlich heute: „Werden Sicherheitsrisiken im häuslichen Umfeld (Stolperfallen, Beleuchtung) identifiziert und kommuniziert?" (ABCD)
- NEU – objektive Frage: „Wie halten Sie erkannte Gefahrenquellen in der Wohnung fest und sprechen sie an?"
- Optionen:
   • Strukturierte Wohnraum-Einschätzung mit dokumentierten Hinweisen an Person/Angehörige → signal: stark · aktion: nachweis:Begehungs-/Hinweisprotokoll in Mappe
   • Gefahren werden bemerkt und angesprochen, aber nicht dokumentiert → signal: teil · aktion: dokument:beratungsprotokoll_risiken + prozess:Hinweise schriftlich festhalten
   • Wird informell beachtet → signal: offen · aktion: dokument:beratungsprotokoll_risiken
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:risikoassessment_bogen (Umfeld-Teil) + Kurzanleitung
- Vernetzung: **Frage↔Frage QB1.2.1 (Sturzrisiko) → Wohnumfeld-Hinweis Teil der Sturzprophylaxe**; Beratungs-/Hinweisprotokoll sichert Bewertung auch bei abgelehnter Umsetzung (Mieter/Eigentümer); Leistungs-Relevanz `svc_haeusl_umgebung`
- Fachlicher Check: In der Häuslichkeit kann der Dienst nur **beraten/hinweisen**, nicht umbauen — `beratungsprotokoll_risiken` ist genau dafür gedacht (sichert Bewertung bei Ablehnung). Fachlich stark. Solide.
- Fehlende Vorlage? `beratungsprotokoll_risiken` tragbar; ein **Wohnraum-Begehungsprotokoll** (Checkliste Stolperfallen/Licht/Bad) wäre passgenauer. Idee: `wohnraum_begehung`.

#### QB2.6.2 — Empfehlungen zu Wohnraumanpassung/Hilfsmitteln geben
- Amtlich heute: „Werden Empfehlungen zur Wohnraumanpassung oder zu Hilfsmitteln gegeben und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie dokumentieren Sie Empfehlungen zu Anpassungen/Hilfsmitteln (Haltegriffe, Rampe, Pflegebett)?"
- Optionen:
   • Empfehlungen schriftlich dokumentiert inkl. Rückmeldung/Umsetzungsstand → signal: stark · aktion: nachweis:Empfehlungs-/Beratungsdoku in Mappe
   • Empfehlungen werden ausgesprochen, aber nicht dokumentiert → signal: teil · aktion: dokument:beratungsprotokoll_risiken
   • Nur auf Nachfrage, ohne System → signal: offen · aktion: dokument:beratungsprotokoll_risiken + prozess:Beratung zu § 40 SGB XI/Wohnumfeldverbesserung
   • Kein Anpassungs-/Hilfsmittelbedarf bei unseren Klient:innen → signal: n.z.
- Vernetzung: knüpft an QB2.6.1 und QB2.1.3 (Hilfsmittel); Bezug § 40 SGB XI (Wohnumfeldverbessernde Maßnahmen); Leistungs-Relevanz `svc_haeusl_umgebung`
- Fachlicher Check: Beratung zu Wohnumfeldverbesserung (§ 40 SGB XI, Zuschüsse) ist legitimer Beratungsinhalt — fachlich sinnvoll, Doku sichert Bewertung. Solide.
- Fehlende Vorlage? `beratungsprotokoll_risiken` tragbar; s. `wohnraum_begehung`.

#### QB2.6.3 — Sichere Lagerung/Zugänglichkeit von Hilfsmitteln & Material
- Amtlich heute: „Ist sichergestellt, dass Hilfsmittel und Pflegematerialien im Haushalt sicher gelagert und zugänglich sind?" (ABCD)
- NEU – objektive Frage: „Wie stellen Sie sicher, dass Pflegematerial/Hilfsmittel sicher und zugänglich gelagert sind (z. B. Desinfektionsmittel außer Reichweite bei Demenz)?"
- Optionen:
   • Lagerung ist bei Einsätzen Teil der Sichtprüfung, Auffälligkeiten werden dokumentiert → signal: stark · aktion: nachweis:Sichtprüfungsvermerk/Hygieneprotokoll in Mappe
   • Wird beachtet, aber nicht dokumentiert → signal: teil · aktion: dokument:beratungsprotokoll_risiken + prozess:Lagerung in Tourenroutine prüfen
   • Kein festes Vorgehen → signal: offen · aktion: dokument:beratungsprotokoll_risiken
   • Kein einrichtungseigenes Material/Hilfsmittel im Haushalt → signal: n.z.
- Vernetzung: **Schnittstelle QB3.1.4 (1a, sichere Medikamentenaufbewahrung)** und QB5.4 (Hygiene/Lagerung) — Material vs. Medikamente trennen; Leistungs-Relevanz `svc_haeusl_umgebung`
- Fachlicher Check: Medikamenten-Aufbewahrung gehört nach QB3 (1a), Pflegematerial/Desinfektion nach QB2/QB5 — Abgrenzung sauber halten (keine Doppelzählung). Solide.
- Fehlende Vorlage? `beratungsprotokoll_risiken` tragbar; Sichtprüfung könnte Teil von `wohnraum_begehung`/Hygieneprotokoll sein.

---

## 3. SONDERFALL 1a: QB2 ↔ QB3-Abgrenzung (Grundpflege vs. Behandlungspflege)

> Eigener Abschnitt, weil dies der **fachlich heikelste** Vernetzungsfall in QB2/1a ist und der
> Auftrag „1a vs. 1b unterscheiden" + Leistungs-Relevanz hier zusammenlaufen. (QB3 selbst
> bearbeitet der QB3-Agent — hier nur die QB2-Seite der Grenze.)

- **Rechtsgrund-Logik:** QB2 = im Leistungsvertrag vereinbarte Leistungen nach **SGB XI**
  (Grundpflege/Pflegesachleistung § 36, Betreuung). QB3 = ärztlich verordnete Behandlungspflege
  nach **SGB V** (HKP § 37). Identische Verrichtung kann je Rechtsgrund in QB2 ODER QB3 fallen.
- **Ambivalente Maßnahmen:** Eincremen (Hautpflege QB2 vs. ärztl. verordnete Salbe QB3),
  Kompressionsstrümpfe an-/ausziehen (oft QB3 verordnet), Medikamentengabe (immer QB3),
  Hautinspektion (QB2.2.3) vs. Wundversorgung (QB3.2). 
- **Modell-Regel (Vorschlag):** Eine **Inferenzfrage auf Org-Ebene** — „Erbringen Sie ärztlich
  verordnete Behandlungspflege (HKP)?" (es existiert bereits `offers_aki`/`offers_phkp`; ein
  generelles `offers_hkp`-Flag ergänzen). Ist HKP **nicht** angeboten → QB3 komplett `n.z.`,
  und ambivalente Verrichtungen werden **eindeutig QB2** zugeordnet. Ist HKP angeboten →
  ambivalente Maßnahme wird über den Rechtsgrund (Verordnung ja/nein) der richtigen QB
  zugewiesen; das Modell darf sie **nicht in beiden** als Lücke zählen.
- **Anti-Doppelzählung:** Architektur-Agent: ein Fakt „Maßnahme X durchgeführt + dokumentiert"
  belegt genau **ein** Item; bei Rechtsgrund-Ambivalenz entscheidet das HKP-Flag/die
  Verordnungsfrage, welches.
- **Fachlicher Check / Caveat:** Die genaue QPR-Zuordnung ambivalenter Verrichtungen ist
  **Experten-Review-pflichtig** — die amtliche QPR 1a listet QB3-Maßnahmen explizit; die
  QB2-Seite muss spiegelbildlich „verordnungsfrei" bleiben. Quelle bestätigt: QB3 1a umfasst
  außerdem AKI/pHKP (bereits als Flags gefiltert).

---

## 4. Ausgabeformat-Einheiten — Teil 1b (Betreuungsdienst, § 36/§ 45a SGB XI)

> Quelle Items: `qpr_2026_teil_1b.yaml` (QB2 „Individuell vereinbarte **Betreuungs**leistungen",
> Aspekte QB2.1–QB2.5). **Wichtig:** die `_MAP_1B`-Tabelle in `item_template_map.py` ist hier
> **inhaltlich falsch verdrahtet** — sie mappt 1b-QB2 auf Gewaltschutz/Angehörigen-Themen
> (offenkundig aus einer älteren QB-Struktur), passt NICHT zu den tatsächlichen 1b-QB2-Items
> (Tagesstruktur, Teilhabe, Kognition, Hauswirtschaft, Wohlbefinden). → **Mapping-Korrektur
> nötig**; unten die fachlich richtigen Vorlagen-Vorschläge. 1b kennt **kein QB3** (keine
> Behandlungspflege) — die QB2↔QB3-Abgrenzung aus §3 entfällt; stattdessen ist die zentrale
> Schnittstelle die **Kommunikation an Pflegedienst/Arzt** (Betreuungsdienst beobachtet, meldet,
> pflegt/behandelt aber nicht).

### QB2.1 — Tagesstrukturierung & Alltagsgestaltung  *(Relevanz-Flag: `svc_tagesstruktur`, Kernauftrag)*

#### QB2.1.1 — Individuelle Tagesstruktur planen & umsetzen
- Amtlich heute: „Wird für jede betreute Person eine individuelle Tagesstruktur geplant und umgesetzt?" (ABCD)
- NEU – objektive Frage: „Wie ist die individuelle Tagesstruktur (abgestimmt auf Biographie/Interessen) festgehalten und nachgewiesen?"
- Optionen:
   • Individueller Tagesplan im Betreuungsplan, Umsetzung im Betreuungsverlauf dokumentiert → signal: stark · aktion: nachweis:Betreuungsplan + Betreuungsverlauf in Mappe
   • Tagesstruktur grob geplant, Umsetzung lückenhaft dokumentiert → signal: teil · aktion: dokument:betreuungsplanung_1b + dokument:betreuungsverlaufsdokumentation
   • Betreuung erfolgt nach Routine, ohne individuellen Plan → signal: offen · aktion: dokument:betreuungsplanung_1b + prozess:Tagesstruktur je Person aus Biographie ableiten
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:betreuungsplanung_1b + Kurzanleitung
- Vernetzung: auto aus QB1.1.3 (Gewohnheiten/Schlaf-Wach, vgl. QB2.1.3) & QB1.4.2 (Betreuungsziele); **Betreuungsplan ist das 1b-Pendant zur 1a-Pflegeplanung** und Drehscheibe der 1b-Kette; Leistungs-Relevanz `svc_tagesstruktur` (Kernauftrag, praktisch immer relevant)
- Fachlicher Check: § 45a SGB XI nennt ausdrücklich „Tagesstrukturierung". Web-Recherche bestätigt 1b-Fokus „Gestaltung des Alltagslebens". `betreuungsplanung_1b` + `betreuungsverlaufsdokumentation` existieren bereits passend. Stark.
- Fehlende Vorlage? Passt. Optional **Tagesstrukturplan** als eigene Variante des Betreuungsplans.

#### QB2.1.2 — Regelmäßige, abwechslungsreiche Beschäftigungsangebote
- Amtlich heute: „Werden regelmäßige und abwechslungsreiche Beschäftigungsangebote durchgeführt und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie werden die durchgeführten Beschäftigungsangebote nachgewiesen?"
- Optionen:
   • Aktivitäten je Einsatz im Betreuungsverlauf/Wochenplan dokumentiert → signal: stark · aktion: nachweis:Betreuungsverlauf/Aktivitätenprotokoll in Mappe
   • Angebote erfolgen, Doku lückenhaft → signal: teil · aktion: dokument:betreuungsverlaufsdokumentation + prozess:Aktivität je Einsatz festhalten
   • Angebote unregelmäßig, nicht geplant → signal: offen · aktion: dokument:betreuungsplanung_1b
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:betreuungsverlaufsdokumentation
- Vernetzung: Durchführungs-/Nachweis-Glied; auto-„belegt" via Betreuungsverlauf-Dokument; Leistungs-Relevanz `svc_tagesstruktur`
- Fachlicher Check: „Abwechslungsreich" + „regelmäßig" = Ergebnisqualität der Teilhabe. `betreuungsverlaufsdokumentation` passt; reine Mappings (`_MAP_1B` zeigt hier Gewaltschutz) sind falsch. Solide.
- Fehlende Vorlage? `betreuungsverlaufsdokumentation` tragbar; ein **Aktivitäten-/Beschäftigungsnachweis** (Wochenplan mit Angebotsarten) wäre passgenauer — **gemeinsame Vorlage-Idee mit 1a QB2.5.2**: `aktivierungsnachweis`.

#### QB2.1.3 — Gewohnheiten & Schlaf-Wach-Rhythmus berücksichtigen
- Amtlich heute: „Werden Gewohnheiten und Schlaf-Wach-Rhythmus … berücksichtigt?" (ABCD)
- NEU – objektive Frage: „Wo sind individuelle Tagesrhythmen/Gewohnheiten dokumentiert und in die Betreuung übernommen?"
- Optionen:
   • In Biographie/Betreuungsanamnese erfasst und im Tagesplan berücksichtigt → signal: stark · aktion: nachweis:Biographiebogen in Mappe
   • Erfasst, aber nicht in den Plan übersetzt → signal: teil · aktion: dokument:betreuungsplanung_1b
   • Wird mündlich beachtet, nicht dokumentiert → signal: offen · aktion: dokument:pflegeanamnese (Biographie)
   • Noch nicht erhoben → signal: offen · aktion: dokument:pflegeanamnese
- Vernetzung: **stark mit QB1.1.3 gekoppelt** (gleiche Biographie-/Gewohnheitsdaten — Frage↔Frage: QB1.1.3 stark ⇒ dieses Item belegt); Leistungs-Relevanz `svc_tagesstruktur`
- Fachlicher Check: Biographiearbeit ist 1b-Kern. Hinweis: kein eigener 1b-Biographiebogen in REGISTRY — `pflegeanamnese` wird genutzt (Titel „Pflege-/Betreuungsanamnese" deckt 1b ab). Solide.
- Fehlende Vorlage? `pflegeanamnese`/`betreuungsplanung_1b` tragbar; optional eigener **Biographiebogen** (1a+1b gemeinsam).

#### QB2.1.4 — Aktivierende Begleitung bei hauswirtschaftlichen Aufgaben
- Amtlich heute: „Werden betreute Personen bei hauswirtschaftlichen Alltagsaufgaben aktivierend begleitet?" (ABCD)
- NEU – objektive Frage: „Wie wird die aktivierende (nicht ersetzende) Begleitung im Haushalt dokumentiert?"
- Optionen:
   • Aktivierender Ansatz im Betreuungsplan beschrieben und im Verlauf belegt → signal: stark · aktion: nachweis:Betreuungsplan + Verlauf in Mappe
   • Begleitung erfolgt aktivierend, ohne Doku des Ansatzes → signal: teil · aktion: dokument:betreuungsplanung_1b + prozess:aktivierende statt übernehmende Begleitung festlegen
   • Aufgaben werden überwiegend für die Person erledigt (nicht aktivierend) → signal: offen · aktion: dokument:betreuungsplanung_1b + Kurzanleitung Aktivierung
   • Aktivierende Hauswirtschaft nicht Teil der Vereinbarung → signal: n.z. (Item-Ebene)
- Vernetzung: **Brücke zu QB2.4 (Haushaltsführung)** — Architektur: dieselbe hauswirtschaftliche Leistung, hier unter Aktivierungs-Aspekt; Doppelzählung mit QB2.4.1 vermeiden; Leistungs-Relevanz `svc_tagesstruktur`/`svc_hauswirtschaft`
- Fachlicher Check: „Aktivierend vs. ersetzend" ist QPR-1b-Kernunterscheidung (Förderung statt Übernahme). Fachlich wichtig. Solide.
- Fehlende Vorlage? `betreuungsplanung_1b` tragbar.

### QB2.2 — Soziale Teilhabe & Kommunikation  *(Relevanz-Flag: `svc_soziale_teilhabe`, Kernauftrag)*

#### QB2.2.1 — Förderung sozialer Kontakte & gesellschaftlicher Teilhabe
- Amtlich heute: „Werden Maßnahmen zur Förderung sozialer Kontakte und gesellschaftlicher Teilhabe angeboten?" (ABCD)
- NEU – objektive Frage: „Welche Maßnahmen zur sozialen Teilhabe sind vereinbart und nachgewiesen?"
- Optionen:
   • Im Betreuungsplan verankert, Durchführung im Verlauf dokumentiert → signal: stark · aktion: nachweis:Betreuungsplan + Verlauf in Mappe
   • Maßnahmen erfolgen, Doku lückenhaft → signal: teil · aktion: dokument:betreuungsverlaufsdokumentation
   • Nur sporadisch, nicht geplant → signal: offen · aktion: dokument:betreuungsplanung_1b
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:betreuungsplanung_1b + Kurzanleitung
- Vernetzung: auto aus QB1.2.3 (1b: Risiko sozialer Isolation → Bedarf belegt!); **Frage↔Frage: soziale Isolation in QB1 bejaht ⇒ dieses Item begründet relevant + dringend**; Leistungs-Relevanz `svc_soziale_teilhabe`
- Fachlicher Check: Soziale Teilhabe = ausdrücklicher 1b-Schwerpunkt (§ 45a; Web-Recherche: „Förderung sozialer Teilhabe besonders relevant für Betreuungsdienste"). `_MAP_1B` zeigt fälschlich `gewaltschutzkonzept` → korrigieren auf Betreuungsplan/-verlauf. Stark.
- Fehlende Vorlage? `betreuungsverlaufsdokumentation`/`betreuungsplanung_1b` tragbar.

#### QB2.2.2 — Kommunikative Fähigkeiten erfassen & berücksichtigen
- Amtlich heute: „Werden kommunikative Fähigkeiten und Einschränkungen … erfasst und berücksichtigt?" (ABCD)
- NEU – objektive Frage: „Wo sind Kommunikationsformen, -hilfen und Einschränkungen festgehalten und in die Betreuung übernommen?"
- Optionen:
   • In Betreuungsanamnese erfasst und im Plan berücksichtigt → signal: stark · aktion: nachweis:Anamnese in Mappe
   • Erfasst, ohne Maßnahmenbezug → signal: teil · aktion: dokument:betreuungsplanung_1b
   • Mündlich beachtet, nicht dokumentiert → signal: offen · aktion: dokument:pflegeanamnese
   • Noch nicht erhoben → signal: offen · aktion: dokument:pflegeanamnese
- Vernetzung: **direktes 1b-Pendant zu 1a QB2.5.1** (gleiche Logik); auto aus QB1.1; Leistungs-Relevanz `svc_soziale_teilhabe`
- Fachlicher Check: Solide. Mapping-Korrektur (war Meldeprotokoll/Gewaltschutz).
- Fehlende Vorlage? `pflegeanamnese`/`betreuungsplanung_1b` tragbar.

#### QB2.2.3 — Außerhäusliche Aktivitäten (Spaziergänge/Ausflüge/Gruppen)
- Amtlich heute: „Werden Spaziergänge, Ausflüge oder Gruppenangebote außer Haus ermöglicht und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Werden außerhäusliche Aktivitäten angeboten — und wie dokumentiert?"
- Optionen:
   • Regelmäßige Außenaktivitäten im Plan, Durchführung im Verlauf belegt → signal: stark · aktion: nachweis:Betreuungsverlauf/Ausflugsbericht in Mappe
   • Werden gemacht, Doku lückenhaft → signal: teil · aktion: dokument:betreuungsverlaufsdokumentation
   • Nur auf ausdrücklichen Wunsch, nicht systematisch → signal: offen · aktion: dokument:betreuungsplanung_1b
   • Außerhäusliche Aktivitäten sind nicht Teil der vereinbarten Leistungen → signal: n.z. (Item-Ebene — typischer Fall!)
- Vernetzung: **klassischer Item-Ebenen-n.z.-Fall** (nicht jeder Betreuungsvertrag umfasst Ausflüge; Mobilität/Einwilligung Voraussetzung) — Frage-im-Item, KEIN Org-Abzug; Leistungs-Relevanz `svc_soziale_teilhabe`
- Fachlicher Check: Außenaktivitäten setzen Mobilität + ggf. Begleitperson-Verhältnis voraus → n.z. fachlich häufig korrekt. Solide.
- Fehlende Vorlage? `betreuungsverlaufsdokumentation` tragbar; s. `aktivierungsnachweis`-Idee.

### QB2.3 — Kognitive Förderung & Orientierungshilfe  *(Relevanz-Flag: `svc_kognitive_foerderung`)*

#### QB2.3.1 — Kognitive Fähigkeiten einschätzen & dokumentieren
- Amtlich heute: „Werden kognitive Fähigkeiten … regelmäßig eingeschätzt und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie schätzen Sie die kognitiven Ressourcen Ihrer Klient:innen ein und halten Veränderungen fest?"
- Optionen:
   • Strukturierte Einschätzung (z. B. Beobachtungsbogen), Verlauf dokumentiert → signal: stark · aktion: nachweis:Kognitionseinschätzung in Mappe
   • In Anamnese/Plan beschrieben, ohne Verlauf → signal: teil · aktion: dokument:betreuungsplanung_1b
   • Wird beobachtet, nicht dokumentiert → signal: offen · aktion: dokument:pflegeanamnese + prozess:kognitive Ressourcen bei Aufnahme einschätzen
   • Kognitive Förderung nicht Teil des Auftrags (z. B. rein hauswirtschaftliche Betreuung) → signal: n.z.
- Vernetzung: Bedarf der Kette für QB2.3.2/3.3; **Achtung Kompetenzgrenze:** Betreuungskraft (§ 53b) macht **keine medizinische Diagnostik** — nur alltagsnahe Beobachtung; bei Verschlechterung → QB2.3.4 (Meldung); Leistungs-Relevanz `svc_kognitive_foerderung`
- Fachlicher Check: Wichtiger Caveat — keine MMST/Diagnostik durch Betreuungskräfte; Option-Texte auf „alltagsnahe Beobachtung" abgestellt. Experten-Review der Formulierung. Solide mit Caveat.
- Fehlende Vorlage? Kein 1b-Kognitions-Beobachtungsbogen; `betreuungsplanung_1b`/`pflegeanamnese` tragbar. Idee: `kognition_beobachtungsbogen` (alltagsnah, niederschwellig).

#### QB2.3.2 — Kognitiv aktivierende Angebote durchführen
- Amtlich heute: „Werden kognitiv aktivierende Angebote (Gedächtnisübungen, Vorlesen, Gespräche) durchgeführt?" (ABCD)
- NEU – objektive Frage: „Welche kognitiv aktivierenden Angebote sind geplant und nachgewiesen — passend zum Fähigkeitsniveau?"
- Optionen:
   • Angebote im Plan, Durchführung im Verlauf dokumentiert, am Niveau orientiert → signal: stark · aktion: nachweis:Aktivierungsplan + Verlauf in Mappe
   • Werden durchgeführt, Doku lückenhaft → signal: teil · aktion: dokument:betreuungsverlaufsdokumentation
   • Sporadisch, ohne Abstimmung aufs Niveau → signal: offen · aktion: dokument:betreuungsplanung_1b
   • Kognitive Aktivierung nicht Teil der Vereinbarung → signal: n.z.
- Vernetzung: Frage↔Frage QB2.3.1 (Niveau steuert Angebot); Leistungs-Relevanz `svc_kognitive_foerderung`
- Fachlicher Check: „Dem Fähigkeitsniveau entsprechend" = Überforderungsvermeidung, fachlich korrekt. Solide.
- Fehlende Vorlage? `betreuungsverlaufsdokumentation` tragbar; s. `aktivierungsnachweis`-Idee.

#### QB2.3.3 — Orientierungshilfen gezielt einsetzen
- Amtlich heute: „Werden Orientierungshilfen (zeitlich, räumlich, personell) gezielt eingesetzt?" (ABCD)
- NEU – objektive Frage: „Welche Orientierungshilfen setzen Sie ein (Kalender, Beschriftung, Tagesablauf-Hinweise) und wo ist das festgehalten?"
- Optionen:
   • Orientierungshilfen im Betreuungsplan beschrieben und umgesetzt → signal: stark · aktion: nachweis:Betreuungsplan in Mappe
   • Werden eingesetzt, nicht dokumentiert → signal: teil · aktion: dokument:betreuungsplanung_1b
   • Nur unsystematisch → signal: offen · aktion: dokument:betreuungsplanung_1b + Kurzanleitung Orientierungshilfen
   • Bei unseren Klient:innen ohne kognitive Einschränkung nicht erforderlich → signal: n.z.
- Vernetzung: knüpft an QB2.3.1 (kognitive Einschränkung als Bedarf); Leistungs-Relevanz `svc_kognitive_foerderung`; n.z. fallweise
- Fachlicher Check: Realitätsorientierung/Milieugestaltung ist anerkannter Demenz-Ansatz. Solide.
- Fehlende Vorlage? `betreuungsplanung_1b` tragbar.

#### QB2.3.4 — Verwirrtheit/kognitive Verschlechterung dokumentieren & kommunizieren
- Amtlich heute: „Werden Anzeichen von Verwirrtheit oder kognitiver Verschlechterung dokumentiert und kommuniziert?" (ABCD)
- NEU – objektive Frage: „Was passiert, wenn Sie eine kognitive Verschlechterung oder akute Verwirrtheit bemerken?"
- Optionen:
   • Beobachtung wird dokumentiert und an Angehörige/Pflegedienst/Arzt gemeldet → signal: stark · aktion: nachweis:Verlauf + Kommunikationsnachweis in Mappe
   • Wird bemerkt und mündlich gemeldet, aber nicht dokumentiert → signal: teil · aktion: dokument:angehoerigen_kommunikationsprotokoll + prozess:Meldeweg festlegen
   • Wird beobachtet, ohne klaren Meldeweg → signal: offen · aktion: dokument:betreuungsverlaufsdokumentation + prozess:Eskalations-/Meldeweg an Pflegedienst/Arzt
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:angehoerigen_kommunikationsprotokoll
- Vernetzung: **Wirksamkeits-/Nachsteuerungs-Glied + zentrale 1b-Schnittstelle** (Betreuungsdienst meldet, behandelt nicht); teilt Logik mit QB1.3.2/QB1.3.3 (1b: Veränderungen kommunizieren) — Frage↔Frage; **dies ist die 1b-Entsprechung der 1a-QB3.7-Arztkommunikation**, aber als Meldepflicht, nicht Behandlung; Leistungs-Relevanz `svc_kognitive_foerderung`
- Fachlicher Check: Akute Verwirrtheit (Delir) kann somatischen Notfall anzeigen → Meldepflicht an Pflegedienst/Arzt fachlich essenziell. Caveat: Abgrenzung Demenz-Progredienz vs. akutes Delir gehört in Schulung (QB5). Solide.
- Fehlende Vorlage? `angehoerigen_kommunikationsprotokoll` tragbar; ein **Melde-/Übergabeprotokoll an Pflegedienst/Arzt** (1b-spezifisch) wäre passgenauer. Idee: `meldung_pflegedienst_arzt_1b`.

### QB2.4 — Haushaltsführung & Alltagsunterstützung  *(Relevanz-Flag: `svc_hauswirtschaft`)*

#### QB2.4.1 — Hauswirtschaftliche Leistungen vertragsgemäß erbringen
- Amtlich heute: „Werden hauswirtschaftliche Leistungen entsprechend dem Betreuungsvertrag erbracht und dokumentiert?" (ABCD)
- NEU – objektive Frage: „Wie weisen Sie nach, dass die vereinbarten hauswirtschaftlichen Leistungen erbracht wurden?"
- Optionen:
   • Im Leistungsnachweis je Einsatz abgezeichnet, deckungsgleich mit Vertrag/Plan → signal: stark · aktion: nachweis:Leistungsnachweis + Vertrag in Mappe
   • Nachweis vorhanden, aber lückenhaft/nicht vertragsdeckend → signal: teil · aktion: dokument:leistungsnachweis + prozess:Leistungen je Einsatz abzeichnen
   • Erbringung nur im Fließtext erkennbar → signal: teil · aktion: dokument:betreuungsplanung_1b
   • Noch kein strukturierter Nachweis → signal: offen · aktion: dokument:leistungsnachweis + nachweis:Leistungsvertrag
- Vernetzung: **1b-Pendant zu 1a QB2.2.1** (Durchführungs-Anker, Abgleich Vertrag↔Doku); deckungsgleich mit `leistungsvertrag`; auto-„belegt" via Leistungsnachweis; Leistungs-Relevanz `svc_hauswirtschaft`
- Fachlicher Check: Abgleich Vereinbarung↔Doku zentral. `_MAP_1B` zeigt hier fälschlich `gewaltschutzkonzept` → korrigieren auf `leistungsnachweis`/`leistungsvertrag`. Solide.
- Fehlende Vorlage? `leistungsnachweis`/`leistungsvertrag` tragbar.

#### QB2.4.2 — Ernährung/Flüssigkeit im Rahmen der Betreuung sicherstellen
- Amtlich heute: „Wird die Ernährungsversorgung und ausreichende Flüssigkeitszufuhr im Rahmen der Betreuung sichergestellt?" (ABCD)
- NEU – objektive Frage: „Wie achten Sie auf Essen/Trinken und was tun Sie bei Auffälligkeiten?" (Betreuungsdienst: beobachten & melden, nicht pflegen)
- Optionen:
   • Mahlzeiten-/Trinkbegleitung dokumentiert, bei Auffälligkeit Meldung an Pflegedienst/Angehörige → signal: stark · aktion: nachweis:Verlauf + Kommunikationsnachweis in Mappe
   • Wird beachtet, Auffälligkeiten mündlich gemeldet, nicht dokumentiert → signal: teil · aktion: dokument:betreuungsverlaufsdokumentation + dokument:angehoerigen_kommunikationsprotokoll
   • Wird beobachtet, ohne Meldeweg → signal: offen · aktion: prozess:Meldeweg bei Mangelernährung/Dehydration festlegen
   • Mahlzeitenbegleitung nicht Teil der Vereinbarung → signal: n.z.
- Vernetzung: **starke 1a↔1b-Brücke zu 1a QB2.3**, aber 1b-Rolle = aufmerksam machen/melden (keine pflegerische Maßnahme); auto aus QB1.2.2 (1b: Dehydrations-/Ernährungsrisiko); Leistungs-Relevanz `svc_hauswirtschaft`
- Fachlicher Check: Klare Rollengrenze (Betreuung beobachtet/meldet) ist fachlich korrekt und schützt vor Kompetenzüberschreitung. Solide.
- Fehlende Vorlage? `betreuungsverlaufsdokumentation`/`angehoerigen_kommunikationsprotokoll` tragbar; s. `meldung_pflegedienst_arzt_1b`.

#### QB2.4.3 — Ordnung/Sicherheit im Wohnumfeld beachten & reagieren
- Amtlich heute: „Wird auf Ordnung und Sicherheit im häuslichen Umfeld geachtet und bei Risiken reagiert?" (ABCD)
- NEU – objektive Frage: „Wie halten Sie erkannte Sicherheitsrisiken fest und an wen melden Sie?"
- Optionen:
   • Risiken werden dokumentiert und an Angehörige/Pflegedienst kommuniziert → signal: stark · aktion: nachweis:Hinweis-/Kommunikationsnachweis in Mappe
   • Werden bemerkt, mündlich angesprochen, nicht dokumentiert → signal: teil · aktion: dokument:beratungsprotokoll_risiken + dokument:angehoerigen_kommunikationsprotokoll
   • Informell beachtet → signal: offen · aktion: dokument:beratungsprotokoll_risiken
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:beratungsprotokoll_risiken
- Vernetzung: **1b-Pendant zu 1a QB2.6.1**; Frage↔Frage QB1.2.1 (1b Sturzrisiko); Leistungs-Relevanz `svc_hauswirtschaft`
- Fachlicher Check: Betreuungsdienst beobachtet/meldet (keine Wohnraumumbauten). Solide.
- Fehlende Vorlage? `beratungsprotokoll_risiken`/`angehoerigen_kommunikationsprotokoll` tragbar.

### QB2.5 — Psychosoziales Wohlbefinden & Begleitung  *(Relevanz-Flag: `svc_psychosoz_begleitung`)*

#### QB2.5.1 — Maßnahmen zum psychosozialen Wohlbefinden planen & durchführen
- Amtlich heute: „Werden Maßnahmen zur Förderung des psychosozialen Wohlbefindens geplant und durchgeführt?" (ABCD)
- NEU – objektive Frage: „Welche individuell formulierten Wohlbefindens-Ziele/-Maßnahmen sind im Betreuungsplan verankert und nachgewiesen?"
- Optionen:
   • Wohlbefindens-Ziele im Plan, Maßnahmen im Verlauf dokumentiert → signal: stark · aktion: nachweis:Betreuungsplan + Verlauf in Mappe
   • Maßnahmen erfolgen, ohne formulierte Ziele → signal: teil · aktion: dokument:betreuungsplanung_1b
   • Nur allgemeine Zuwendung, nicht geplant → signal: offen · aktion: dokument:betreuungsplanung_1b + Kurzanleitung
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:betreuungsverlaufsdokumentation
- Vernetzung: auto aus QB1.4.2 (Betreuungsziele); überlappt mit QB2.1/QB2.2 (Architektur: Ziel-Maßnahme nicht doppelt zählen); Leistungs-Relevanz `svc_psychosoz_begleitung`
- Fachlicher Check: Wohlbefinden = explizites § 45a-Ziel. Solide.
- Fehlende Vorlage? `betreuungsplanung_1b` tragbar.

#### QB2.5.2 — Auf Traurigkeit/Rückzug/Angst angemessen reagieren
- Amtlich heute: „Wird auf Anzeichen von Traurigkeit, Rückzug oder Angst angemessen reagiert?" (ABCD)
- NEU – objektive Frage: „Was tun Sie, wenn Sie psychische Auffälligkeiten (Rückzug, Angst, Niedergeschlagenheit) bemerken?"
- Optionen:
   • Beobachtung dokumentiert und an Bezugspersonen/Pflegedienst kommuniziert → signal: stark · aktion: nachweis:Verlauf + Kommunikationsnachweis in Mappe
   • Wird bemerkt und reagiert, aber nicht dokumentiert → signal: teil · aktion: dokument:betreuungsverlaufsdokumentation + dokument:angehoerigen_kommunikationsprotokoll
   • Wird beobachtet, ohne klares Vorgehen → signal: offen · aktion: prozess:Reaktions-/Meldeweg bei psychischer Auffälligkeit festlegen
   • Noch kein festes Vorgehen → signal: offen · aktion: dokument:betreuungsverlaufsdokumentation
- Vernetzung: **Wirksamkeits-/Reaktions-Glied**; Frage↔Frage QB1.2.3 (psychische Destabilisierung) & QB1.3 (Krisenreaktion); Leistungs-Relevanz `svc_psychosoz_begleitung`
- Fachlicher Check: Abgrenzung zu Suizidalität/akuter Krise → gehört in Krisenkonzept (QB1.3.1) + Schulung; Option-Texte halten Betreuungsrolle (melden, nicht therapieren). Solide.
- Fehlende Vorlage? `betreuungsverlaufsdokumentation`/`angehoerigen_kommunikationsprotokoll` tragbar; s. `meldung_pflegedienst_arzt_1b`.

#### QB2.5.3 — Angehörige einbeziehen & beratend unterstützen
- Amtlich heute: „Werden Angehörige und Bezugspersonen in die Betreuung einbezogen und beratend unterstützt?" (beratungsnah; eher Freitext)
- NEU – objektive Frage: „Wie dokumentieren Sie Einbeziehung und Beratung von Angehörigen?" (Informations-Frage)
- Optionen:
   • Beratungs-/Abstimmungsgespräche werden protokolliert → signal: stark · aktion: nachweis:Beratungsprotokoll in Mappe
   • Kontakt regelmäßig, aber unstrukturiert dokumentiert → signal: teil · aktion: dokument:angehoerigen_kommunikationsprotokoll
   • Anleitung/Beratung Angehöriger findet statt → signal: stark · aktion: dokument:anleitungsplan_angehoerige
   • Keine Angehörigen/kein Beratungsbedarf → signal: n.z.
- Vernetzung: **starke Überschneidung mit QB4.1 (1b) und 1a QB2.5.3** — eine Beratungs-Doku belegt mehrere Items (Architektur: Anti-Doppelzählung); Leistungs-Relevanz `svc_psychosoz_begleitung`; n.z. bei alleinstehend
- Fachlicher Check: Beratung Angehöriger ist Teil des Betreuungsauftrags (Entlastung pflegender Angehöriger, § 45a-Kontext). `_MAP_1B` zeigt hier `angehoerigen_kommunikationsprotokoll` (QB2.1.x) — passt inhaltlich, aber die Item-Codes sind verschoben → bei Mapping-Korrektur mitziehen. Solide.
- Fehlende Vorlage? `angehoerigen_kommunikationsprotokoll`/`anleitungsplan_angehoerige` tragbar.

---

## 5. 1a vs. 1b — die wichtigsten Unterschiede für QB2 (verdichtet)

| Dimension | QB2 / 1a (Pflegedienst) | QB2 / 1b (Betreuungsdienst) |
|---|---|---|
| Rechtsgrund | § 36 SGB XI Pflegesachleistung (körperbez. Pflege) + vereinbarte Leistungen | § 45a/§ 36 SGB XI Betreuungs-/Entlastungsleistungen |
| Inhalt | Mobilität, Körperpflege, Ernährung, Kontinenz, Psychosoziales, Wohnumfeld | Tagesstruktur, Teilhabe, Kognition, Hauswirtschaft, Wohlbefinden |
| Personal | Pflegefachkraft/Hilfskraft | Betreuungskraft § 53b (keine Pflegefachkraft nötig) |
| Drehscheiben-Dokument | `pflegeplanung` + `leistungsnachweis` | `betreuungsplanung_1b` + `betreuungsverlaufsdokumentation` |
| Rolle bei Auffälligkeiten | selbst pflegen + Arzt einbinden (Bezug QB3.7) | **beobachten + melden** an Pflegedienst/Arzt (kein QB3!) |
| QB2↔QB3-Abgrenzung | **relevant & heikel** (Grundpflege vs. HKP, §3) | **entfällt** (kein QB3) |
| Häufigster n.z.-Typ | ganze Aspekte (Dienst macht z. B. keine Aktivierung) | einzelne Items (z. B. keine Ausflüge), selten ganze Aspekte |

**Gemeinsame, prüfteilübergreifende Vorlagen-Ideen:** `aktivierungsnachweis` (1a QB2.5.2 + 1b
QB2.1.2/2.3.2), Biographiebogen (1a QB2.2.2 + 1b QB2.1.3), `meldung_pflegedienst_arzt_1b`
(1b-Meldeschnittstelle, mehrere Items).

---

## 6. Zusammenfassung

**Item-Bilanz QB2:**
- **Teil 1a:** 6 Aspekte (QB2.1–QB2.6), **19 Items** — alle ABCD-/ergebnisorientiert, QB2.5.3 beratungsnah.
- **Teil 1b:** 5 Aspekte (QB2.1–QB2.5), **17 Items** — alle ABCD-/ergebnisorientiert, QB2.5.3 beratungsnah.
- **Gesamt: 36 QB2-Items** neu als objektive Bestandsaufnahme modelliert.

**Neue Vorlagen nötig (Lücken / Verbesserung gegenüber Behelfs-Mapping):**
1. `aktivierungsnachweis` — Beschäftigungs-/Aktivierungs-Wochenplan (1a QB2.5.2, 1b QB2.1.2/2.3.2) — hohe Priorität (mehrfach genutzt, heute nur Behelf).
2. `meldung_pflegedienst_arzt_1b` — 1b-Meldeprotokoll an Pflegedienst/Arzt (1b QB2.3.4/2.4.2/2.5.2) — hohe Priorität (zentrale 1b-Schnittstelle, kein Pendant vorhanden).
3. `mobilitaets_assessment` (QB2.1.1), `ernaehrung_trinkprotokoll` (QB2.3), `kontinenz_profil` + `kontinenz_trainingsplan` (QB2.4), `wohnraum_begehung` (QB2.6), `kognition_beobachtungsbogen` (1b QB2.3.1) — mittlere Priorität (heute auf Sammel-/Behelfsvorlagen abgebildet, fachlich präzisere Eigenvorlage wünschenswert), Biographiebogen (1a+1b) — niedrig (Anamnese deckt ab).

**Größte fachliche Risiken / Experten-Review-Punkte:**
- **R1 (kritisch): QB2↔QB3-Abgrenzung 1a** (Grundpflege vs. Behandlungspflege, ambivalente Verrichtungen, Anti-Doppelzählung) — §3; braucht fachjuristische Validierung der Zuordnung + ein `offers_hkp`-Flag.
- **R2 (kritisch): Mapping-Bugs in `item_template_map.py`** — `_MAP_1B` QB2 verdrahtet die falschen Vorlagen (Gewaltschutz/Meldeprotokoll statt Betreuungsplan/-verlauf); `_MAP_1A["QB2.5.3"]` enthält `hautbefund_verlaufsbogen` statt Angehörigen-Vorlagen. Vor Rollout korrigieren.
- **R3: Verantwortungsabgrenzung bei Hilfsmitteln** (QB2.1.3/2.4.2: „warten" vs. „sichtprüfen/melden") — Option-Texte bewusst entschärft, amtl. Wortlaut prüfen.
- **R4: Kompetenzgrenzen 1b** (QB2.3.1 keine Diagnostik durch § 53b-Kräfte; QB2.4.2/2.5.2 beobachten/melden statt behandeln) — Formulierungen fachlich gegenlesen.
- **R5: Leistungsprofil-Datentyp & Default-Relevanz** — Architektur-Agent: `service_flags`-Set vs. Einzelspalten; Defaults so, dass Kernleistungen an, Spezialleistungen aus (keine Schein-Lücken, aber auch keine versteckten echten Lücken). Sichtbarkeit der n.z.-Aspekte (§1.5) zwingend.

**Abhängigkeit zum Architektur-Agenten (01-architektur.md):**
- Relevanz-Schicht muss **drei Granularitäten** unterstützen (Aspekt/Item/Fall, §1.2) — heutige `filter_tree_for_org` kann nur Aspekt-Ebene.
- QB2-Kette (Bedarf→Planung→Durchführung→Wirksamkeit→Nachsteuerung) als **Item-Abhängigkeiten** modellieren (Wirksamkeit erreichbar nur bei vorhandener Planung).
- **Anti-Doppelzählung** über QB-Grenzen (QB2↔QB3, QB2↔QB4, QB2.1.4↔QB2.4): ein Fakt belegt genau ein Item.

---

## 7. HEART-/Mehrwert-Hypothese (warum QB2 so glücklicher macht & ehrlicher wird)

- **Happiness:** Der häufigste Frust in QB2 ist *„Warum werde ich nach Beatmung/Wundversorgung/
  Ausflügen gefragt — das biete ich gar nicht an?"* Die Leistungs-Relevanz-Vernetzung lässt
  diese Fragen **gar nicht erst erscheinen** (`n.z.`, sichtbar begründet) — der Dienst sieht nur
  *seine* Realität. Das ist die spürbarste Entlastung des ganzen Redesigns, weil QB2 der mit
  Abstand leistungsspezifischste QB ist.
- **Engagement:** Die Frage-im-Item „Ist X bei Ihnen vereinbart?" macht das Profil **nebenbei**
  vollständig — je mehr beantwortet, desto schärfer der Filter und desto kürzer die nächste
  Runde (wachsender Wert ohne Mehraufwand, Konzept §6a).
- **Adoption / ehrlichere Daten:** Kein „C/D = wir arbeiten mangelhaft" mehr; stattdessen „Wie
  weisen Sie die Durchführung nach?" mit Nachweis-Anker. Wer „nur im Fließtext" ankreuzt, wird
  **nicht beschämt**, sondern bekommt den passenden Blanko-Nachweis (`leistungsnachweis`/
  `betreuungsverlaufsdokumentation`) — die Lücke wird zur Ein-Klick-Aufgabe. Das senkt die
  „Ja"-Verzerrung genau dort, wo sie am teuersten ist (Durchführungs-Doku ist MD-Hauptprüffeld).
- **Task success / Retention:** Die QB2-Kette macht aus jedem „teil"-Signal eine **konkrete
  nächste Handlung** (planen → abzeichnen → Wirkung dokumentieren). Der Dienst erlebt QB2 nicht
  als Verhör, sondern als **mitwachsende Versorgungs-Dokumentation**, die am Prüftag genau das
  liefert, was der MD in der Dokumentenprüfung sucht — und der 1b-Dienst bekommt erstmals
  passgenaue Betreuungs- statt Pflege-Logik.

---

## 8. Quellen (Experten-Check, knapp)

- Medizinischer Dienst Bund — QPR Teil 1a (amtl. PDF): https://md-bund.de/fileadmin/dokumente/Publikationen/SPV/PV_Qualitaetspruefung/QPR_Teil_1a_ambulante_Pflegedienste_2025_05_19.pdf
- Medizinischer Dienst Bund — QPR Teil 1b Betreuungsdienste (PDF): https://md-bund.de/fileadmin/dokumente/Publikationen/SPV/PV_Qualitaetspruefung/QPR_Teil_1b_Ambulante_Betreuungsdienste_2021-05.pdf
- MD — Pressemeldung „Richtlinien für Qualitätsprüfungen in ambulanten Pflegediensten veröffentlicht": https://www.medizinischerdienst.de/aktuelles-presse/meldungen/artikel/richtlinien-fuer-qualitaetspruefungen-in-ambulanten-pflegediensten-veroeffentlicht
- qm-praxis-pflege.de — „Neue QPR ambulant ab 2026 im Fokus" (QB2-Kette Bedarf→…→Nachsteuerung; **nur vereinbarte Leistungen werden geprüft**): https://www.qm-praxis-pflege.de/neue-qpr-ambulant-ab-2026-im-fokus/
- media4care — „Neue QPR ambulant ab Juli 2026" (QB-Struktur, Stichprobe spiegelt reale Leistungen): https://www.media4care.de/blog/allgemeines/neue-qpr-ambulant-ab-juli-2026-was-ambulante-pflegedienste-jetzt-wissen-mussen/
- DMRZ — „Betreuungsdienste: Neue QPR des MD ab Juli 2026" (1b § 71 Abs. 1a, § 53b, Fokus Alltag/Teilhabe): https://www.dmrz.de/blog/betreuungsdienste-neue-qualitaetspruefungs-richtlinien-des-md-ab-juli-2026
- § 36 SGB XI (Pflegesachleistung, Grundlage Betreuungs-/Entlastungsleistungen): https://www.gesetze-im-internet.de/sgb_11/__36.html
- GKV-Spitzenverband — Leitfaden „Pflegerische Betreuungsmaßnahmen" (Betreuungsdienste-Projekt § 125): https://www.gkv-spitzenverband.de/media/dokumente/pflegeversicherung/forschung/projekte_betreuungsdienste_125/2020-08-10_Leitfaden_Pflegerische_Betreuungsmassnahmen_FINAL.pdf

> Caveat: Die amtlichen QPR-2026-PDFs (insb. die je-Item-Bewertungstypen und die exakte
> QB2/QB3-Zuordnung ambivalenter Verrichtungen) sind im Detail vor Implementierung gegen die
> finale MD-Fassung zu verifizieren; die hier genutzten Sekundärquellen bestätigen Systematik
> (Leistungskette) und Leistungs-Relevanz (nur vereinbarte Leistungen geprüft) übereinstimmend.
