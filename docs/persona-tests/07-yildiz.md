# Persona-Test 07 — Murat Yıldız, „Yıldız Pflege" (Prüfteil 1a)

**Datum:** 2026-05-24  
**Tester-Rolle:** Inhaber + Pflegedienstleiter in Personalunion, 14 Mitarbeiter, Teil 1a  
**Test-E-Mail:** p07b.yildiz@qpr-test.de  
**Assessment-ID:** 16 (public_token: fe8d2149…)  
**Methode:** Live-API https://qpr.froehlichdienste.de, curl, Cookies

---

## Persona & Problem

Murat Yıldız, 44, führt „Yıldız Pflege" (Teil 1a, ~14 MA) alleine als Inhaber UND PDL. Kein Büro-Assistent, kein QM-Beauftragter. Prüfung rückt näher, er hat Angst etwas zu übersehen — aber keine Zeit für Bürokratie-Tools.  
Sein einziger Gedanke: **„Wo stehe ich, was fehlt mir, und kann ich das schnell beheben?"**  
Er googelt, landet auf qpr.froehlichdienste.de, gibt der Sache 15 Minuten. Wenn es nicht sofort klickt, ist er weg.

**Frustrationstemperatur beim Einstieg:** Mittel-hoch. Er kennt Tools, die Versprechen machen und dann 47 Formulare zeigen. Er ist vorgewarnt skeptisch.

---

## Onboarding (Reibung)

### Was passiert

Der Onboarding-Flow ist **2-stufig** (Schritt 1: Organisation, Schritt 2: Konto). API-Response-Zeit: **1,5 Sekunden** für die Registrierung (inkl. Cookie-Setzen). Gut.

### Felder

Stufe 1: `org_name`, `pruefteil` (Radio 1a/1b) — **2 Felder, 1 Klick Weiter**. Sehr gut.  
Stufe 2: `first_name`, `last_name`, `email`, `password` — 4 Standardfelder. Akzeptabel.

**Gesamtfelder: 6.** Das ist verkraftbar.

### Was fehlt / stört

- Der Prüfteil-Erklärungstext ist zu lang und zu technisch: „Nur Aktenbegutachtung ohne direkte Befragung (z. B. bei ausschließlich nachtbetreuenden Diensten…)" — Murat liest das nicht. Er klickt 1a und hofft das Richtige gewählt zu haben.
- **Kein Hinweis, was nach der Registrierung passiert.** „Weiter" führt ins Dunkel. Murat denkt: „Kommt jetzt eine E-Mail? Eine Bestätigungsseite? Weiß ich nicht."
- Session-Token läuft nach **15 Minuten** ab (900 Sekunden, JWT `Max-Age: 900`). Wer kurz telefoniert oder unterbrochen wird, ist rausgeworfen. Für einen Dienst­leiter, der ständig unterbrochen wird, ist das ein **erhebliches Risiko**.

### Abbruch-Risiko hier: NIEDRIG
Die 2-Stufen-Form ist sauber genug. Er würde durchkommen.

---

## Readiness-Check (Geduld/Tempo)

### Katalogumfang

84 Items, aufgeteilt in 5 Qualitätsbereiche (QB1–QB5), 21 Aspekte:
- QB1: 9 Items
- QB2: 35 Items ← **Murat sieht diese Zahl und erschrickt**
- QB3: 19 Items
- QB4: 6 Items (freitext)
- QB5: 15 Items

**Gesamtlast: 84 Fragen.** Für einen Zeitarmen ohne Vorerfahrung sind das gefühlt 2 Stunden.

### Wie schnell kommt der erste „Aha"-Moment?

Positiv: Schon nach Beantwortung von **11 Items** (nur QB1 vollständig) zeigt die API:
- `overall_ampel: "rot"` — sofortiges Signal
- QB1 komplett mit Ampel `rot`, QB2–QB5 noch offen
- Lücken-Endpoint liefert sofort priorisierte Handlungsfelder

Das ist ein echter Stärken­punkt: **Das System wartet nicht auf Vollständigkeit.**  
Murat könnte QB1 (9 Fragen) in 5 Minuten durchklicken und sofort ein rotes Dashboard sehen.

### Wo würde Murat aufhören wollen?

Nach QB1 (9 Fragen), wenn er sieht: „QB2 hat noch 35 offene Fragen." Er denkt: „Das wird nie fertig." Ohne visuellen Fortschritts­balken oder Belohnung zwischendurch droht **Abbruch bei QB2, Frage 5–8.**

### Kritische Beobachtung

- `GET /api/readiness/assessments/{id}/progress` → 404. Es gibt **keinen dedizierten Progress-Endpoint**. Der Fortschritt steckt im Assessment-Response (`total_answered: 11 / 84`) — aber ob das im Frontend angezeigt wird, ist von hier nicht prüfbar.
- Fragen-Texte sind sehr lang und bürokratisch: „Wurden vorliegende Risiken und Gefahren bei der Maßnahmenplanung berücksichtigt?" — das ist MD-Sprache, kein Klartext. Murat versteht es, aber er muss nachdenken. Das kostet Zeit.
- **Kein Filtermodus:** Es gibt einen `auftragsabhaengig`-Flag auf Katalog-Ebene, aber ob auftragsabhängige Items automatisch übersprungen werden, wenn Murat keine bestimmten Leistungen anbietet, ist unklar. Fehlende Filterung = zu viele für ihn irrelevante Fragen.

### Abbruch-Risiko hier: HOCH (QB2, Anfang)

---

## Erster nützlicher Output

### Gaps-Report

Response-Zeit: **~110ms**. Sofort. Inhalt klar strukturiert nach QB mit `item_code`, `text`, `status`, `aspect_title`. Das ist maschinenlesbar gut, aber als Rohdaten-JSON für Murat nutzlos ohne Frontend.

### Readiness-Report PDF

- Größe: **20 KB, 9 Seiten**, PDF 1.4
- Generierungs-Zeit: **~150ms** — blitzschnell
- Inhalt: Nicht lesbar ohne pdftotext (verschlüsselt/komprimiert), aber 9 Seiten klingt nach einem echten Dokument

### Dokument-Generierung (Pflegeplanung)

- Template-Suche: **~80ms**, 1 Treffer für QB1.2.2/QB1 → `pflegeplanung`
- Insgesamt **49 Templates** verfügbar — das ist ein starkes Angebot
- Generierung: **~790ms** → 37 KB, `[ENTWURF] Pflege-/Betreuungsplanung`, 4 Seiten PDF
- Status: `entwurf`, `is_released: false` — korrekt

**Kritische Beobachtung:** Das generierende Template für Item QB1.2.2 (`Wurden vorliegende Risiken… berücksichtigt?`) liefert eine `pflegeplanung` mit `qb_key: QB2`. Das ist **nicht direkt passend** zur Lücke in QB1. Murat würde stutzen: „Ich habe eine Lücke in QB1 — warum bekomme ich ein QB2-Dokument?" Die Template-zu-Lücken-Zuordnung ist noch nicht präzise genug.

### Renderzeit Dokument

- `GET /api/documents/37/render` → **~740ms**, 34 KB, 4 Seiten PDF 1.7. Gut.

### Fazit: 15-Minuten-Ziel

| Schritt | Zeit (realistisch) |
|---|---|
| Registrierung lesen + ausfüllen | 2 min |
| QB1 (9 Fragen) beantworten | 4–5 min |
| Gap-Ergebnis ansehen | 1 min |
| 1 Dokument generieren + downloaden | 2 min |
| **Total** | **~10 min** |

**Das 15-Minuten-Ziel ist erreichbar — aber nur, wenn Murat nach QB1 stoppt und nicht alle 84 Fragen beantwortet.** Der Flow selbst ist schnell genug. Das Problem ist: Gibt es einen klaren CTA „Hör hier auf, du siehst schon dein erstes Ergebnis"?

---

## Mappe & PDF-Qualität

### Mappe-PDF

- `POST /api/documents/mappe.pdf` → **~780ms**, 37 KB, 6 Seiten, PDF 1.7
- Sehr gute Response-Zeit, das kombinierte Dokument wird schnell zusammengebaut

### Gesamt-Bewertung der PDF-Qualität

Positiv:
- Alle PDFs werden in unter 1 Sekunde generiert
- Vernünftige Seitenanzahl (4–9 Seiten)
- Korrekte MIME-Types und HTTP-200-Responses überall

Einschränkungen:
- PDF-Inhalt nicht textbasiert prüfbar (PS/komprimiert) — unklar ob Firmenname „Yıldız Pflege" korrekt mit Sonderzeichen enthalten ist
- Dokument-Titel lautet `[ENTWURF]` — für einen Nutzer, der das sofort verwenden will, ist das verwirrend ohne Erklärung, was „Entwurf" bedeutet und wie man es „freigibt"
- `is_released: false` — kein Hinweis im Flow, was der nächste Schritt wäre

---

## Abbruch-Risiko-Stellen

| # | Stelle | Risiko | Erklärung |
|---|---|---|---|
| 1 | **QB2-Start (nach 9 Fragen)** | SEHR HOCH | 35 weitere Fragen sichtbar, kein Zwischenergebnis-Anreiz |
| 2 | **Session-Timeout (15 min)** | HOCH | Murat wird unterbrochen, kommt zurück, ist ausgeloggt, verliert Geduld |
| 3 | **Entwurf-Status unklar** | MITTEL | PDF generiert, aber `[ENTWURF]` ohne nächsten Schritt → „Was jetzt?" |
| 4 | **Template-Mismatch** | MITTEL | QB1-Lücke → QB2-Dokument empfohlen → Verwirrung |
| 5 | **Keine Erklärung der Ampel-Werte** | NIEDRIG | `overall_score: 0.131` im JSON, aber ohne Kontext-Erklärung im UI |

---

## Zufriedenheit & Zahlungsbereitschaft

### Murats innerer Monolog nach 15 Minuten:

> „Okay, ich hab mich eingetragen, 9 Fragen beantwortet, es sagt mir 'rot' und zeigt mir 2 konkrete Baustellen. Ich hab auch sofort ein PDF gekriegt. Das ist mehr als ich erwartet hab."

**Aber:** Er versteht nicht, was als nächstes zu tun ist. Er sieht ein Entwurfs-Dokument, einen Score von 0,131, und weiß nicht, ob er 73 weitere Fragen beantworten muss oder ob er fertig ist.

### Zahlungsbereitschaft für 80 €/Monat?

**Mit dem aktuellen Stand: 30–40%.**

Bedingung: Er müsste nach QB1 eine klare Meldung sehen wie „Du hast QB1 fertig — hier sind deine 2 Lücken, hier ist dein Dokument — willst du Premium für alle 5 Bereiche?" Dann vielleicht 60%.

Ohne das: Er denkt, er muss erst alle 84 Fragen beantworten um irgendetwas Nützliches zu bekommen. Das macht er nicht. Er schließt den Tab.

### Für ein Einmal-Zahlung (z. B. 149 €)?

Eher ja, wenn er **einmalig** ein komplettes Paket bekommt. Monatlich 80 € fühlt sich für einen Kleinstdienst zu teuer an ohne klaren ROI-Beleg.

---

## Top-3-Wünsche

1. **„Zeig mir nach QB1 sofort ein Mini-Ergebnis mit einem konkreten Dokument"** — die Frustrationsgrenze liegt bei ~10 Fragen, danach braucht Murat eine Belohnung. Ein Zwischen-Dashboard nach jedem QB wäre der entscheidende Motivationshebel.

2. **„Verlänger die Session auf mindestens 60 Minuten"** — 15 Minuten Token-Laufzeit ist für einen Pflegedienstleiter, der alle 5 Minuten unterbrochen wird, unpraktisch bis unzumutbar. Refresh-Token ist vorhanden (30-Tage-Cookie), aber nur wenn der Browser aktiv bleibt.

3. **„Sag mir klar: 'Das ist dein Dokument, drucke es aus, du bist fertig'"** — der Entwurfs-Workflow mit `is_released: false` und fehlendem nächsten Schritt erzeugt Unsicherheit. Murat will keine Workflow-Software lernen. Er will: Fertig → Drucken → Abheften.

---

## Gesamturteil

**3 / 5**

Der technische Kern ist solide und schnell — 84 Items, 49 Templates, sofortige PDF-Generierung, saubere API. Das ist ein echtes Produkt, kein Prototyp. Die Onboarding-Reibung ist akzeptabel gering.

Die große Schwäche: **Murat bekommt keinen klaren Zwischenerfolg nach dem ersten Qualitätsbereich.** Er sieht sofort, dass 73 Fragen noch offen sind, und das wirkt wie ein Berg ohne Gipfelkreuz. Der Flow setzt voraus, dass der Nutzer geduldig ist — Murat ist es nicht.

Zweite Schwäche: **Session-Timeout** nach 15 Minuten ist für den Pflegealltag schlicht zu kurz.

Dritte Schwäche: Die **Template-Empfehlung passt nicht präzise zur Lücke** (QB1-Lücke bekommt QB2-Dokument).

---

## Kernfazit (3 Sätze)

QPR-2026 liefert technisch schnellen Mehrwert — Report-PDF in 150ms, Dokument in unter 1 Sekunde, sauberes 2-Stufen-Onboarding — das ist ein marktfähiges Fundament. Der kritische Bruch liegt bei QB2: 35 offene Fragen ohne sichtbaren Zwischenerfolg nach QB1 treiben einen zeitarmen Nutzer wie Murat zum Tab-Schließen, bevor er das erste nützliche Dokument in Händen hält. Der 15-Minuten-Wert ist erreichbar, aber nur mit einem gezielten „Early-Win"-Prompt nach dem ersten abgeschlossenen Qualitätsbereich — das fehlt noch.
