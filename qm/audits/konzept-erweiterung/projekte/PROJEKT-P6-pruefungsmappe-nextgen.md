# PROJEKT P6 — Prüfungsmappe next-gen

> Umsetzungsreife Spezifikation. Vitrine des Daten-Moats (R1/R2), mappt auf **AP7
> (Output-Redesign / die neue Mappe als Vitrine)**. Drei einzeln auslieferbare
> Teil-Projekte: **P6a** Vollständigkeits-Deckblatt · **P6b** Prüfer-Index
> Item→Beleg · **P6c** interaktive Web-Mappe / Prüftag-Viewer.
>
> Grundlage: Konzept von Teammate „mappe" (`bessere-pruefungsmappe.md`,
> Verbesserungen A/B/E + Top-3), Lead-Synthese (`_konzept.md`), Persona-Befunde
> (`docs/persona-tests/00-auswertung.md`). Heutiger Code-Stand:
> `services/pruefungsmappe_service.py`, `services/mappe_slots.py`,
> `api/mappe.py`, `api/documents.py` (`/mappe.zip`, `/mappe.pdf`),
> `models/document.py`. Frontend: `apps/web` (Next.js) mit
> `components/documents/{CoverageHeader,SlotMatrix,SlotCard}.tsx` und
> `app/(app)/dokumente/page.tsx` (zieht bereits `/api/mappe/coverage` + `/slots`).

---

## 1. Mappt auf

- **AP7 — Output-Redesign / die neue Mappe als Vitrine.** P6 macht die im Backend
  vorhandene Coverage-/Slot-/Item-Intelligenz im Ausgabekanal sichtbar.
- **Lead-Synthese (`_konzept.md`):** Mappe ist Vitrine des Moats, **kein**
  eigenständiger Schwerpunkt. „Voller Wert erst, wenn die Mappe aus R1/R2
  **lebende personenbezogene Nachweise** zieht." → P6 liefert den Ausgabekanal;
  der personenbezogene Inhaltszufluss kommt aus **P1 (R1 Daten-Engine)** und
  **P2 (R2 Fall-/Plausibilität)**.
- **Persona-Befunde adressiert:** „Mappe nicht navigierbar / kein echtes Soll-Ist"
  (P6a), Auffindbarkeit/Querverweis Item→Beleg (P6b), Navigation/Inline-Ansicht
  (P6c). IK-/Stammdaten-Platzhalter (#9) im Deckblatt sind bereits sichtbar
  gemacht — P6a baut darauf auf.

---

## 2. Ziel & Nutzen

Die Mappe vom **statischen Export** zur **prüffähigen Vitrine** entwickeln, die
beide Prüftag-Nutzer mit demselben Datenmodell bedient:

- **MD-Prüfer:** sieht auf Seite 1 die Vollständigkeit gegen den Katalog (P6a),
  springt in seiner Arbeitsweise (Item-Reihenfolge QB1.1.1 …) direkt zum
  freigegebenen Beleg (P6b), navigiert online mit Ampel/Filter/Inline-PDF (P6c).
- **Dienst unter Stress:** weiß **vor** dem Druck, was fehlt/abläuft; übergibt dem
  MD einen sauberen Handoff (PDF + Item-Index; später read-only-Link).

**Abgrenzung des Werts:** P6 erhöht den Wert der *vorhandenen* Nachweise. Den
großen Sprung („lebende personenbezogene Nachweise je Stichprobenfall") liefert P6
**nicht allein** — das hängt am Datenzufluss aus P1/P2 (siehe §3). P6 ist so
gebaut, dass es diesen Zufluss ohne Re-Design aufnimmt.

---

## 3. Abhängigkeiten

| Teil | Hängt ab von | Art der Abhängigkeit |
|---|---|---|
| **P6a** Deckblatt | **AP0/P2: Korrektheit von `compute_coverage`/`slot_status`** | **Hart.** Ein falsch-grünes Deckblatt ist schlimmer als keines (§12). Slot-Katalog, `item_codes`, Status-Logik und 1b-QB-Mapping müssen stimmen, **bevor** sie als „Garantie" auf Seite 1 gedruckt werden. |
| **P6b** Item-Index | **Korrektheit von `SlotDef.item_codes`** (vollständig, ohne Tippfehler ggü. Live-Katalog) + `doc_start_pages` | **Hart.** Ein Item→Beleg-Verweis auf die falsche Seite oder ein fehlendes Item untergräbt genau das Alleinstellungsmerkmal. Setzt Audit der `item_codes` gegen den Seed-Katalog voraus (Redaktions-`[?]`-Platzhalter QB5.1.4/QB5.2.3 aus #7 zuerst bereinigen). |
| **P6c** Web-Viewer | **P6a + P6b** (liefern Daten/Struktur), `/api/mappe/{coverage,slots}`, vorhandene Dokument-Auslieferung, **P1/P2** für vollen Wert | **Weich auf P6a/b** (baut darauf), **weich auf P1/P2** (funktioniert auch ohne, zeigt dann nur org-weite statt fallbezogene Nachweise). |

**Reihenfolge:** P6a (S) → P6b (M) → P6c (L). P6a/b liefern auch ohne P6c sofort
Wert im bestehenden PDF/ZIP-Export. P6c ist die Ausbaustufe.

**Bewusst NICHT in P6 (eigene Projekte):** Manifest/Prüf-Siegel (Hebel D) ist
bereits als `seal_service`/`api/seal.py` + `app/siegel/[code]` umgesetzt → P6
**referenziert** das Siegel im Deckblatt/Viewer, baut es nicht neu. Prüfer-Modus
mit 9-Personen-Stichprobe (Hebel F) und Fachgespräch-Begleiter (Hebel G) sind
spätere Ausbaustufen (out-of-scope, §13).

---

## 4. Datenmodell & Migrationen

**Leitlinie: P6a/P6b kommen ohne Migration aus** — alle nötigen Felder existieren
(`Document.{version,status,released_at,released_by,review_date,supersedes_id,
valid_from,valid_until,slot_key,sha256}`; `SlotDef.item_codes`; `compute_coverage`/
`compute_slots`). Das ist der Kern des „S/M-Aufwands".

**P6a — keine Migration.** Deckblatt liest `compute_coverage()` +
`compute_slots()` zur Render-Zeit.

**P6b — keine Migration.** Item→Beleg-Index wird aus `compute_slots()`
(`item_codes` + `documents`) + `doc_start_pages` zur Render-Zeit invertiert.

**P6c — eine Migration, nur für den read-only-Handoff-Link (optional, kann in
P6c-Stufe 2 verschoben werden):**

```
table mappe_share_link
  id              PK
  org_id          FK organizations  (RESTRICT)
  token_hash      str(64)  unique    # sha256(token); Klartext-Token nur einmalig ausgegeben
  pruefteil       str(4)
  qb_filter       JSON | null        # optionaler QB-Filter, analog MappeRequest
  expires_at      datetime           # zeitbegrenzt (Default 14 Tage)
  created_by_user_id FK users
  revoked_at      datetime | null
  created_at      datetime
  Index(org_id), Index(token_hash)
```

Der Viewer selbst (eingeloggt) braucht **keine** neue Tabelle — er liest die
bestehenden Endpunkte. Die Tabelle existiert nur, damit der MD **ohne Login** auf
eine zeitbegrenzte Read-only-Sicht zugreifen kann. Wenn der Handoff-Link in P6c
zunächst entfällt (nur eingeloggter Viewer), entfällt auch die Migration ganz.

---

## 5. API / Endpunkte

### P6a — keine neuen Endpunkte
Wirkt ausschließlich im Render-Pfad von `/api/documents/mappe.pdf` und
`/mappe.zip` (Deckblatt-Builder). Keine API-Änderung.

### P6b — keine neuen Endpunkte (PDF) + eine optionale CSV
- Der Item-Index ist eine zusätzliche Sektion im selben Deckblatt-/Mappen-PDF →
  keine neue Route.
- **Optional (Handoff-Paket):** `/api/documents/mappe.zip` um eine
  `item_index.csv` (Item-Code → Beleg-Titel → Startseite → Status) ergänzen.
  Additiv, keine neue Route, kein Breaking Change.

### P6c — Viewer-API (read, additiv unter `/api/mappe`)
Der eingeloggte Viewer kommt mit den **bestehenden** Endpunkten aus
(`GET /api/mappe/coverage`, `GET /api/mappe/slots`) plus der bestehenden
Dokument-Inline-Auslieferung. Neu nur für den Handoff-Link:

| Methode | Pfad | Zweck |
|---|---|---|
| `POST` | `/api/mappe/share` | Erzeugt zeitbegrenzten read-only-Token (gibt Klartext-Link 1× zurück). Auth: eingeloggt, `require_usable_org`. |
| `DELETE` | `/api/mappe/share/{id}` | Widerruft Link (`revoked_at`). |
| `GET` | `/api/mappe/share` | Listet aktive Links der Org. |
| `GET` | `/api/mappe/public/{token}/coverage` | Read-only Coverage über Token, keine Patienten-/Detaildaten. |
| `GET` | `/api/mappe/public/{token}/slots` | Read-only Slots/Item-Index über Token. |
| `GET` | `/api/mappe/public/{token}/doc/{doc_id}` | Inline-PDF eines Belegs, nur wenn `doc.org_id == link.org_id` **und** Link gültig/nicht widerrufen/nicht abgelaufen. |

**Sicherheit der public-Routen:** Token wird nur als `sha256` gespeichert; jeder
Zugriff prüft `expires_at`/`revoked_at`; Dokumentzugriff ist strikt auf die
Org des Links beschränkt (kein IDOR). Rate-Limit analog `/mappe.pdf` (5/min).
Demo-Wasserzeichen-Logik wie im Export (`_get_doc_bytes_for_mappe`).

---

## 6. Services / Kernlogik

### P6a — Coverage → Deckblatt (`_build_cover_pdf`)
Erweiterung von `_build_cover_pdf` in `pruefungsmappe_service.py`. Aufrufer
(`build_mappe_pdf_to_file`, `build_mappe_zip_to_file`, `build_mappe_zip`) reichen
bereits `db`/`org_id`/`pruefteil`/`docs` durch — `compute_coverage(pruefteil,
docs, date.today())` und `compute_slots(...)` lassen sich dort ohne neue
DB-Abfrage berechnen (gleiche `docs`-Liste).

Neuer Block **vor** dem Inhaltsverzeichnis: „**Vollständigkeit gegen den
Prüfkatalog**":
- Gesamt-Coverage groß: `slots_fulfilled / slots_required` (z. B. „37 / 41
  Pflicht-Slots erfüllt — 90 %"). Zusätzlich `draft_coverage_percent` als zweite,
  klar als „inkl. Entwürfe (nicht freigegeben)" beschriftete Zahl — niemals die
  beiden vermischen (Persona #15: „Score" ≠ Qualität).
- Tabelle je Anzeige-QB (`by_qb`): QB · Coverage-% · erfüllt/erforderlich.
- **Lückenliste prüfungskritisch:** je `leer`/`abgelaufen`-Slot eine Zeile **rot**
  („fehlt"/„abgelaufen"); `laeuft_ab` **gelb** mit `valid_until`; `entwurf`/
  `eigendokument` **orange** („vorhanden, nicht freigegeben"). Quelle:
  `compute_coverage().warnings` + `compute_slots()` (Status je Slot).
- Statt heutigem reinem „Inhaltsverzeichnis" → **Soll-Ist**: jeder Pflicht-Slot
  wird gezeigt, auch der leere (heute zeigt das TOC nur vorhandene Dokumente).

**Falsch-grün-Schutz (kritisch, §12):** Das Deckblatt formuliert eine
**Selbst-Vorbereitungs-Aussage**, keine amtliche Vollständigkeit: „Stand der
Selbstvorbereitung gegen Katalog `<version>`" — exakt analog zur bestehenden
Siegel-Sprachregelung in `app/siegel/[code]/page.tsx` („KEINE amtliche
Bewertung"). Praxisnachweise (`kind=praxisnachweis`) werden separat ausgewiesen,
weil deren „erfüllt" nur „Datei hochgeladen", nicht „inhaltlich vollständig je
Fall" bedeutet.

### P6b — Item → Beleg-Index
Neue Funktion `build_item_index(pruefteil, docs, doc_start_pages)` in
`pruefungsmappe_service.py` (oder `mappe_slots.py`):
1. `compute_slots(pruefteil, docs, today)` liefert je Slot `item_codes` +
   `documents`.
2. **Invertieren:** `item_code → [(doc, slot_title)]`. Ein Dokument kann unter
   mehreren Items erscheinen (ein Slot hat mehrere `item_codes`) — das ist korrekt
   und gewollt.
3. Sortieren nach Item-Code (natürliche QPR-Sortierung: QB1.1.1 < QB1.2.1 <
   QB1.10.1 — numerische Segment-Sortierung, **nicht** lexikografisch).
4. Render als zweite TOC-Sektion „**Nach Prüf-Item**": je Item-Code die Belege mit
   Startseite (`doc_start_pages[doc.id]` → „S. N"); Items ohne Beleg explizit als
   „— kein Beleg hinterlegt" (das ist die eigentliche Prüfer-Information).

Im ZIP zusätzlich `item_index.csv` (gleiche Datenquelle).

### P6c — Viewer-Architektur
- Backend liefert über bestehende `/coverage` + `/slots` bereits die volle
  Struktur (QB-Baum, Slot-Status, `item_codes`, zugeordnete Dokument-IDs +
  `doc_status`). Für den Item-Index im Viewer wird `build_item_index` als reine
  Funktion wiederverwendet (gleiche Logik wie P6b, anderes Rendering).
- Inline-Beleg: eingeloggt über vorhandene Dokument-Auslieferung; per Link über
  die `public`-Routen (§5).
- **Keine** serverseitige PDF-Zusammenführung für den Viewer nötig — er rendert
  Einzelbelege inline (Browser-PDF), die Zusammenführung bleibt dem Download
  vorbehalten.

---

## 7. Frontend / UI (P6c)

Bestehende Bausteine wiederverwenden: `CoverageHeader.tsx`, `SlotMatrix.tsx`,
`SlotCard.tsx`, `lib/api.ts` (`apiFetch`/`apiBlob`), die Siegel-Seite als Muster
für eine login-freie öffentliche Route.

**P6c-Stufe 1 — eingeloggte Web-Mappe** (`app/(app)/mappe/page.tsx`):
- Zwei-Spalten-Layout: links QB/Item-Baum mit Ampel (grün/gelb/rot/grau aus
  Slot-Status), rechts Inline-PDF des gewählten Belegs.
- Umschalter **„nach QB" / „nach Prüf-Item"** (P6b-Index als Baum).
- Filter: „nur Lücken", „läuft ab", Volltextsuche über Titel/Item-Code.
- Vor-Export-Warnbanner (Hebel J): zeigt `warnings.expired`/`expiring_soon` +
  nicht-freigegebene Entwürfe, bevor der Nutzer „PDF erzeugen" klickt.

**P6c-Stufe 2 — Prüftag-Modus / Handoff** (`app/siegel`-Muster, neue
`app/freigabe/[token]/page.tsx`):
- Read-only-Sicht über Share-Token, ohne Login, mit Ablaufhinweis.
- „Link für MD erzeugen"-Button in der eingeloggten Mappe (gibt Klartext-Link 1×
  aus, kopierbar, mit Ablaufdatum).

**Barrierearm/Leichte Sprache** beibehalten (Persona #4): Ampel mit Text-Label,
nicht nur Farbe; Fach-Abkürzungen mit Tooltip.

---

## 8. Wiederverwendung

| Vorhanden | Genutzt für |
|---|---|
| `mappe_slots.compute_coverage` / `compute_slots` / `slot_status` | P6a-Deckblatt, P6c-Viewer (keine neue Logik) |
| `SlotDef.item_codes` | P6b-Index (nur Invertierung) |
| `_build_cover_pdf`, `_draw_footer`, `_word_wrap`, `_expiry_warning`, `doc_start_pages` (2-Pass) | P6a/P6b-Rendering im selben PDF-Pfad |
| `_get_doc_bytes_for_mappe` (Demo-Wasserzeichen) | P6c Inline-/public-Auslieferung |
| `/api/mappe/coverage` + `/slots` | P6c-Viewer-Daten |
| `CoverageHeader/SlotMatrix/SlotCard.tsx`, `apiFetch/apiBlob` | P6c-Frontend |
| `seal_service` / `api/seal.py` / `app/siegel/[code]` | Sprachregelung + Muster für public read-only-Route (NICHT neu bauen) |
| `qm/pdf_qa` (D1–D11-Gate) | Teststrategie §10 |

---

## 9. Akzeptanzkriterien

**P6a**
- Deckblatt zeigt Gesamt-Coverage (erfüllt/erforderlich + %) und je QB die
  Coverage, gespeist aus demselben `compute_coverage`, das `/api/mappe/coverage`
  liefert (PDF-Zahl == API-Zahl, durch Test verifiziert).
- Jeder leere/abgelaufene Pflicht-Slot erscheint farbcodiert als Lücke; kein
  Pflicht-Slot fehlt auf dem Deckblatt.
- Freigegeben vs. Entwurf vs. Praxisnachweis sind sprachlich/farblich getrennt;
  Entwürfe zählen **nicht** in die grüne Garantie-Zahl.
- Aussage als „Selbstvorbereitung", nicht „amtlich vollständig".

**P6b**
- Index „nach Prüf-Item" listet alle `item_codes` des Prüfteils in QPR-Sortierung;
  jeder mit Beleg verweist auf die korrekte Startseite (== `doc_start_pages`).
- Items ohne Beleg sind als solche ausgewiesen.
- `item_index.csv` im ZIP ist deckungsgleich mit dem PDF-Index.

**P6c**
- Eingeloggte Web-Mappe zeigt QB- **und** Item-Baum mit Ampel; Inline-Beleg
  öffnet rechts; Filter „nur Lücken"/„läuft ab" funktionieren.
- Read-only-Link (falls in Scope): ohne Login zugreifbar, läuft ab, nach Ablauf/
  Widerruf 403; kein Zugriff auf fremde Org-Dokumente (IDOR-Test grün).

---

## 10. Teststrategie

**Unit (pytest, backend):**
- P6a: Deckblatt-Coverage-Zahlen == `compute_coverage`-Output für 1a und 1b
  (inkl. 1b-QB-Mapping QB4→QB2/QB5→QB3). Falsch-grün-Regression: Org mit nur
  Entwürfen → grüne Garantie-Zahl bleibt 0/niedrig, `draft`-Zahl getrennt.
- P6b: Invertierung deterministisch; QPR-Sortierung (QB1.10.1 nach QB1.2.1);
  `item_index.csv` == PDF-Index; Item ohne Beleg erscheint.
- P6c-public: Token-Ablauf/Widerruf → 403; fremde `doc_id` → 403/404 (IDOR);
  Token nur als Hash gespeichert.

**PDF-QA-Gate (PFLICHT, `qm/pdf_qa/run_qa.py`):**
- P6a/P6b ändern Mappe-Deckblatt/Checkliste → das Gate erzeugt und rendert diese
  Artefakte bereits. Vor Merge `run_qa.py` + `--finalize` (Vision-Sweep) laufen;
  Exit-Code 0 verpflichtend.
- Besonders prüfen: **D1** (Zeichenüberlappung in der neuen Coverage-Tabelle),
  **D8** (Stammdaten-Platzhalter `IK: —`), **D9** (Kontrast der Ampelfarben
  ≥ 4.5:1 — rot/gelb/grün-Lückenliste deterministisch prüfen), **D10**
  (TOC-Inkonsistenz: Item-Index-Startseiten vs. Outline). Ggf. Item-Index als
  neues Artefakt in `generate_samples.py` aufnehmen.

**E2E/Frontend (P6c):** Playwright ist im Repo vorhanden — Smoke: Mappe lädt,
Baum-Umschalter, Filter, Inline-PDF; Share-Link-Flow (erzeugen → öffnen →
widerrufen → 403).

**Manuell:** ein 1a- und ein 1b-Beispiel als Gesamt-PDF gegen einen echten
Auszug des QPR-Katalogs sichten (Item-Codes stimmen mit Live-Katalog überein).

---

## 11. Aufwand je Hebel

| Teil | Aufwand | Begründung |
|---|---|---|
| **P6a** Deckblatt | **S** | Daten (`compute_coverage`/`compute_slots`) + Renderer vorhanden; nur Verdrahtung im Cover-Builder + neuer Tabellenblock + Falsch-grün-Sprachregelung. Keine Migration, keine API. |
| **P6b** Item-Index | **M** | Invertierungs-Funktion + zweite PDF-Sektion + CSV + QPR-Sortierung + Audit der `item_codes` gegen Seed-Katalog (der Audit ist der eigentliche Aufwand, nicht das Rendering). Keine Migration. |
| **P6c** Web-Viewer | **L** | Neue Web-Seite (Baum/Inline/Filter) auf vorhandenen Komponenten; Stufe 2 (Handoff-Link) zusätzlich 1 Migration + 6 Endpunkte + public-Frontend + IDOR-Härtung. Stufe 1 ohne Migration. |

Reihenfolge wie §3: P6a → P6b → P6c (Stufe 1, dann Stufe 2).

---

## 12. Risiken

- **Falsch-grün im Deckblatt (höchstes Risiko).** Wenn `slot_status`/
  `item_codes`/das 1b-Mapping fehlerhaft sind, druckt P6a eine **garantierte
  Falschaussage** auf Seite 1 — schlimmer als das heutige TOC. **Mitigation:**
  P6a erst nach AP0/P2-Korrektheits-Audit; Garantie-Zahl zählt nur `freigegeben`/
  `laeuft_ab`, niemals Entwürfe; explizite „Selbstvorbereitung, keine amtliche
  Bewertung"-Formulierung (Siegel-Sprachregelung); Praxisnachweise getrennt
  ausgewiesen, da „hochgeladen" ≠ „je Fall inhaltlich vollständig".
- **Item-Code-Drift (P6b).** `SlotDef.item_codes` weicht vom Live-Katalog ab
  (z. B. die `[?]`-Redaktionslücken QB5.1.4/QB5.2.3 aus Persona #7) → Index
  verweist auf nicht existente/falsche Items. **Mitigation:** Audit gegen Seed
  vor P6b; Test, der `item_codes` gegen die Katalog-Quelle prüft.
- **Falsche Startseite (P6b).** Index-Seitenzahl ≠ tatsächliche Beleg-Seite, wenn
  der 2-Pass-Offset (`doc_start_pages`) und der Index auseinanderlaufen.
  **Mitigation:** Index aus demselben `doc_start_pages` speisen; D10-Check.
- **IDOR / Datenleck über Share-Link (P6c Stufe 2).** Public-Route gibt fremde
  Org-Belege oder Patientendaten preis. **Mitigation:** strikte
  `org_id`-Bindung, Token nur gehasht, Ablauf/Widerruf, kein Patient-Detail in
  der public-Sicht, Rate-Limit, IDOR-Test.
- **Wert-Erwartung vs. Realität.** P6 ohne P1/P2 zeigt nur org-weite, nicht
  fallbezogene Nachweise — die neue QPR prüft am Fall. **Mitigation:** klar als
  Vitrine kommunizieren; P6c so bauen, dass fallbezogene Slots aus P1/P2 ohne
  Re-Design andocken.

---

## 13. Out-of-scope

- **Prüfer-Modus / 9-Personen-Stichprobe (Hebel F):** fallbezogene Slot-Instanzen
  je Stichprobe sind heute nicht modelliert (Mappe ist org-weit) — eigenes
  Projekt, hängt an P2/R2.
- **Fachgespräch-Begleiter (Hebel G):** überschneidet sich mit dem geplanten
  Fachgespräch-Simulator (R5/KI) — separat, mit Team abstimmen.
- **Manifest / Prüf-Siegel (Hebel D):** bereits als `seal_service` umgesetzt — P6
  referenziert es, baut es nicht neu.
- **Eigene Voll-Pflegedokumentation** (Frontalkampf vs. Incumbents) — explizit
  NICHT (Lead-Synthese „Bewusst NICHT").
- **PDF-Navigations-Feinschliff (Hebel I)** und **Dokumentenlenkungs-Vorblatt
  (Hebel C):** wertvoll, aber eigene kleine S-Tickets; nicht Teil von P6a/b/c.
