# Konzept: Prüfungsmappe der nächsten Generation

> Forschungsrichtung „mappe" im Team qpr-konzept. Frage: Wie sieht die *beste
> denkbare* Prüfungsmappe aus — aus Sicht (a) des MD-Prüfers am Prüftag und
> (b) des Dienstes unter Stress? Über das statische PDF hinaus gedacht.
>
> Grundlage: heutiger Stand `pruefungsmappe_service.py` (ZIP + Gesamt-PDF mit
> Outline/Seitenzahlen/Startseiten), `mappe_slots.py` (Soll-Slot-Katalog mit
> Coverage), `doc_requirements.py` (MD-Prüfkriterien je Slot), Befunde aus
> `docs/persona-tests/00-auswertung.md`.

---

## 1. Was es heute schon gibt (Ausgangspunkt, ehrlich)

Der heutige Stand ist **besser als ein simples PDF** — wichtig für die Aufwands-
einschätzung, weil vieles darauf aufbaut statt neu gebaut zu werden:

- **ZIP-Export** mit Deckblatt + Inhaltsverzeichnis + Checkliste „offene Punkte",
  Dokumente in QB-Ordnern (`build_mappe_zip_to_file`).
- **Gesamt-PDF** (`build_mappe_pdf_to_file`) mit echten **PDF-Lesezeichen je QB +
  je Dokument**, **durchlaufenden Seitenzahlen** und **Startseiten-Angaben im TOC**
  (S. N). Der in der Auswertung genannte „kein TOC mit Seitenzahlen/Bookmarks"-
  Befund ist im PDF-Pfad teilweise bereits adressiert — die *Garantie der
  Vollständigkeit gegen den Prüfkatalog* fehlt aber noch.
- **Soll-Slot-Modell** (`mappe_slots`): pro Prüfteil ein fixer Katalog von
  Pflicht-Slots, jeder Slot mit Status (leer / entwurf / eigendokument / läuft_ab
  / abgelaufen / freigegeben), Coverage-% gesamt und je QB, Ablaufwarnungen.
- **MD-Prüfkriterien je Slot** (`doc_requirements`): abhakbare, teils mit Normbezug
  (IfSG, KRINKO, § 1831 BGB …), Flag `pn` = nur per Praxisnachweis erfüllbar.
- **Dokumentenlenkung im Datenmodell** ist da: `version`, `status`, `reviewed_by/
  at`, `released_by`, `review_date`, `supersedes_id`, `change_note`,
  `responsible_user_id`, `document_group_id`, `valid_from/until`.

**Die Lücke** ist also weniger „PDF zu primitiv", sondern dreierlei:
1. Die Mappe ist heute eine **Momentaufnahme zum Export-Zeitpunkt**, keine
   verlässliche **Vollständigkeits-Garantie gegen den Katalog** (TOC zeigt leere
   QBs, aber nicht „Slot X von Y erfüllt, diese 4 fehlen prüfungskritisch").
2. Es gibt **keinen Brückenschlag Prüffrage → Nachweis**. Der Prüfer denkt in
   Items (QB3.2.1 …); die Mappe ist nach Dokumenttyp/QB sortiert. Das `item_codes`-
   Feld je Slot existiert, wird aber in der Mappe nicht ausgespielt.
3. **Kein „Prüftag-Modus"** — nichts, was Dienst *und* Prüfer am Stresstag aktiv
   durch die 9 Stichproben-Fälle und das Fachgespräch führt.

---

## 2. Die beiden Nutzer am Prüftag

**Der MD-Prüfer** will in 1–2 Std. pro Dienst drei Methoden gleichgewichtig
abarbeiten (Dokumentenprüfung, Fachgespräch, Inaugenscheinnahme) und je Item ein
A/B/C/D vergeben. Sein Schmerz: Belege suchen, prüfen ob aktuell/freigegeben,
Querverweise selbst herstellen. Eine Mappe, die ihn pro Item direkt zum
freigegebenen Beleg führt, **spart ihm Zeit und senkt das Risiko schlechter
Bewertungen aus Auffindbarkeitsgründen**.

**Der Dienst unter Stress** hat 1–2 Tage Vorlauf, oft keine Vollzeit-QMB, und muss
9 Stichprobenfälle + organisatorische Nachweise + Fachgespräch gleichzeitig
bereitstellen. Sein Schmerz: „Habe ich alles? Ist alles aktuell? Was fragt der
Prüfer mich gleich? Wo liegt der Beleg für QB3.2.1?" — unter Adrenalin.

Die beste Mappe bedient **beide** mit *demselben* Datenmodell: einmal als
prüffertige Übergabe (Prüfer), einmal als Vorbereitungs-/Begleitwerkzeug (Dienst).

---

## 3. Verbesserungen (je: Nutzen · Aufwand · baut auf Vorhandenem auf)

### A) Vollständigkeits-Deckblatt gegen den Slot-Katalog
Statt nur „Inhaltsverzeichnis" ein **Soll-Ist-Deckblatt**: pro QB die Coverage-%,
eine Tabelle „Pflicht-Slot → Status → Beleg-Seite/–", prüfungskritische Lücken
rot, Ablauf-Warnungen gelb. Im Kern `compute_coverage()` + `compute_slots()` in den
Cover-PDF-Builder ziehen.
- **Nutzen (hoch):** Der Prüfer sieht auf Seite 1 die Vollständigkeit; der Dienst
  weiß vor dem Druck, was fehlt. Behebt Befund „Mappe nicht navigierbar/kein
  echtes Soll-Ist".
- **Aufwand: S** — Daten + Renderer existieren, nur Verdrahtung im Cover-Builder.
- Baut auf: `mappe_slots.compute_coverage/compute_slots`, `_build_cover_pdf`.

### B) Belegverknüpfung Prüffrage → Nachweis (Prüfer-Index)
Eine zusätzliche **Index-Sektion „Nach Prüf-Item"**: sortiert nach Item-Code
(QB1.1.1, QB1.2.1 …), je Item die zugeordneten Dokumente mit Startseite. Die
Zuordnung existiert bereits über `SlotDef.item_codes` → Dokumente je Slot.
- **Nutzen (hoch):** Der Prüfer arbeitet in Item-Reihenfolge und springt direkt
  zum Beleg — genau seine Arbeitsweise. Stärkstes Differenzierungsmerkmal
  gegenüber „Ordner mit PDFs".
- **Aufwand: M** — Invertierung Slot→Item, im PDF als zweite TOC-Variante; im
  digitalen Viewer als Filter.
- Baut auf: `item_codes`, `doc_start_pages`, Outline-Mechanik.

### C) Dokumentenlenkung sichtbar in der Mappe
Je Dokument im TOC und auf einem **Vorblatt** je Beleg: Version, Freigabe-Datum +
Freigeber, nächstes Revisionsdatum, „ersetzt Version N" (`supersedes_id`),
Gültigkeit. Heute zeigt das TOC nur Gültigkeit; Lenkungs-Felder im Modell werden
nicht ausgespielt.
- **Nutzen (hoch):** MD prüft Dokumentenlenkung aktiv (QB5.1). Sichtbare Version/
  Freigabe = direkter A-Beleg statt Nachfrage.
- **Aufwand: S–M** — Felder sind im Modell vorhanden, nur Rendering.
- Baut auf: `Document.version/status/released_by/review_date/supersedes_id`.

### D) Vollständigkeits-Garantie / „Prüf-Siegel" mit Hash-Manifest
Beim Export ein **Manifest** (`manifest.json` + lesbare Seite): Liste aller Belege
mit `sha256` (im Modell vorhanden!), Erstell-Zeitstempel, Coverage-Snapshot,
Versionsstand des QPR-Katalogs (`valid_from`/version aus dem Seed). Optional
QR-Code/Prüf-ID.
- **Nutzen (mittel–hoch):** Manipulationssicherer, nachvollziehbarer Stand —
  „diese Mappe entspricht Katalog 2026.2, Stand TT.MM., 37/41 Slots erfüllt".
  Schützt Dienst *und* Prüfer.
- **Aufwand: M** — Hashes existieren, Katalog-Version aus Seed lesen, Manifest +
  eine PDF-Seite.
- Baut auf: `Document.sha256`, Katalog-`version/valid_from`.

### E) Digitale, interaktive Mappe (Web-Viewer statt nur Download)
Eine **Online-Mappe** unter eigener Route: linke Spalte = QB/Item-Baum mit
Ampel-Status, rechts der Beleg (PDF-Inline). Filter „nur Lücken", „läuft ab",
„nach Item", Volltextsuche über Titel/Item. Read-only Freigabe-Link mit Ablauf
(zeitbegrenztes Token) für den MD.
- **Nutzen (hoch):** Navigierbarkeit, die ein PDF nie erreicht; behebt mehrere
  Persona-Befunde (Navigation/Auffindbarkeit) auf einmal. Differenziert stark.
- **Aufwand: L** — neue Web-Seite + Inline-Viewer; API (`/slots`,`/coverage`)
  liefert bereits die Struktur, fehlt v. a. Frontend + signierte Beleg-URLs.
- Baut auf: `GET /api/mappe/slots` + `/coverage`, vorhandene Dokument-Endpunkte.

### F) „Prüfer-Modus" / Live-Begleitung am Prüftag
Ein geführter Tagesmodus: oben die **9 Stichprobenfälle** (eingeben/auswählen),
darunter je Fall die personenbezogenen Slots (QB1–QB4) als Checkliste „liegt
griffbereit?". Daneben ein **Org-Strang** (QB5) einmalig. Live-Fortschritt,
Notiz-/Findings-Feld je Item für die Nachbereitung (C/D → Maßnahme im
Ereignis-/Risikolog).
- **Nutzen (hoch):** Genau das Werkzeug für den Stresstag; verbindet Mappe mit dem
  vorhandenen Ereignis-/Risikolog-Modul.
- **Aufwand: L** — Stichproben-Konzept (9 Personen) ist neu im Datenmodell;
  personenbezogene Slot-Instanzen je Fall sind heute nicht modelliert (Mappe ist
  org-weit, nicht fallbezogen). Bewusst als spätere Ausbaustufe.
- Baut auf: Slot-Katalog (QB-Zuordnung), Ereignislog-Modul.

### G) Fachgespräch-Begleiter in der Mappe
Pro Item mit `item_codes` ein paar **typische Prüferfragen + Stichwort-Antworten**
(„Wie reagieren Sie auf Sturzrisiko?"). Als Anhang „Fachgespräch-Vorbereitung" je
QB, druckbar und im Viewer.
- **Nutzen (mittel–hoch):** Das Fachgespräch ist 2026 *gleichrangig* zur Doku
  (Fachgrundlagen §3). Reine Doku-Vollständigkeit reicht nicht — hier liegt
  echter, unbedienter Bedarf.
- **Aufwand: M** (Inhalte) + S (Rendering). Überschneidet sich mit dem im Repo
  vorgesehenen „Fachgespräch-Simulator" → mit Team abstimmen, ob hier nur die
  *statische* Vorbereitungsseite, nicht der Simulator.
- Baut auf: `item_codes`, `doc_requirements`.

### H) Übergabe-Format an den MD (sauberer „Handoff")
Drei Übergabewege statt heute nur Download durch den Dienst:
1. **Zeitbegrenzter Read-only-Link** zur digitalen Mappe (siehe E).
2. **Strukturiertes Paket**: Gesamt-PDF + `manifest.json` + Item-Index-CSV
   (Item → Beleg → Seite), als ZIP.
3. Optional Druckoptimierung (echte Trennblätter je QB, einseitig/Lochrand).
- **Nutzen (mittel):** Anschlussfähig an die Prüfer-Realität (manche wollen
  Papier, manche Datei, manche Link).
- **Aufwand: S (Paket/CSV) – M (Link)** — Paket baut direkt auf Export, Link auf E.
- Baut auf: `build_mappe_*_to_file`, Manifest (D).

### I) Navigations-Feinschliff im bestehenden PDF
Klickbare TOC-Einträge (interne Links auf Startseite), Trennblatt-Seite je QB mit
Sprungmarke, „Zurück zum Inhaltsverzeichnis"-Link in der Fußzeile.
- **Nutzen (mittel):** Schließt die letzten Auswertungs-Befunde zum PDF (klickbar,
  nicht nur Bookmarks).
- **Aufwand: S** — pypdf/ReportLab interne Links auf vorhandene `doc_start_pages`.
- Baut auf: bestehender PDF-Merge-Pfad.

### J) Live-Aktualitäts-/Ablauf-Garantie vor Export
Export-Vorabprüfung: Wenn Slots `abgelaufen`/`läuft_ab` oder unfreigegebene
Entwürfe enthalten sind, ein **Blocker-/Bestätigungsdialog** „3 Belege abgelaufen,
2 Entwürfe nicht freigegeben — trotzdem exportieren?" + Hervorhebung im Deckblatt.
- **Nutzen (mittel–hoch):** Verhindert, dass der Dienst eine veraltete Mappe in die
  Prüfung gibt (direkter C/D-Schutz).
- **Aufwand: S** — `compute_coverage().warnings` existiert bereits.
- Baut auf: `compute_coverage` (expiring/expired), Frontend-Dialog.

---

## 4. Top 3 (höchste Wirkung pro Aufwand)

1. **A — Vollständigkeits-Deckblatt gegen den Slot-Katalog (Aufwand S).**
   Größter Sprung „PDF → echte Prüfungsmappe" bei kleinstem Aufwand: Daten
   (`compute_coverage`/`compute_slots`) und Renderer sind da, es fehlt nur die
   Verdrahtung. Liefert Prüfer wie Dienst sofort die zentrale Frage „ist die Mappe
   vollständig?" — als Garantie, nicht als Vermutung. Direkt kombinierbar mit **J**
   (Ablauf-/Entwurfs-Warnung vor Export, ebenfalls S).

2. **B — Belegverknüpfung Prüffrage → Nachweis / Prüfer-Index (Aufwand M).**
   Das stärkste Alleinstellungsmerkmal gegenüber jedem Ordner-mit-PDFs: die Mappe
   denkt in *Prüf-Items*, wie der MD. `item_codes` je Slot existiert bereits; es
   fehlt die Invertierung + ein zweiter Index. Macht die Mappe am Prüftag aktiv
   schneller benutzbar.

3. **E — Digitale, interaktive Mappe als Web-Viewer (Aufwand L).**
   Der eigentliche Schritt „über das statische PDF hinaus". Behebt mehrere
   Navigations-/Auffindbarkeits-Befunde der Persona-Tests auf einmal, ist die
   Voraussetzung für den sauberen MD-Handoff (H) und den Prüfer-Modus (F). Größerer
   Brocken, aber strategisch der differenzierende Kern — und die API-Struktur
   (`/slots`, `/coverage`) steht bereits.

**Empfohlene Reihenfolge:** A + J + I (alle S, sofortiger spürbarer Mappen-Sprung)
→ B + C + D (M, macht die Mappe „prüfungssicher") → E (L, digitale Mappe) → darauf
H, F, G als Ausbau am Prüftag.
