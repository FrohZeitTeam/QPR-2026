# Auftragsverarbeitungsvertrag (AVV) — ENTWURF

> ⚠️ **ENTWURF, nicht rechtsverbindlich, keine Rechtsberatung.** Vor Verwendung
> durch eine Fachanwält:in/DSB finalisieren. Platzhalter in `[…]` ausfüllen.

**zwischen**

**[Pflege-/Betreuungsdienst]**, [Anschrift] — nachfolgend **„Verantwortlicher"**
(Auftraggeber)

**und**

**[Betreiber QPR-2026 — Rechtsträger, Anschrift]** — nachfolgend
**„Auftragsverarbeiter"** (Auftragnehmer)

## § 1 Gegenstand und Dauer

(1) Gegenstand ist die Verarbeitung personenbezogener Daten durch den
Auftragsverarbeiter im Rahmen der Software-as-a-Service-Lösung „QPR-2026" zur
Vorbereitung des Verantwortlichen auf die Qualitätsprüfung des Medizinischen
Dienstes (Self-Assessment, Dokumenten-/Prüfungsmappe, Ereignis-/Risikolog).
(2) Die Dauer entspricht der Laufzeit des Hauptvertrags (Nutzungsvertrag).

## § 2 Art, Zweck, Datenarten, Betroffene (Art. 28 Abs. 3)

- **Zweck:** Bereitstellung der QPR-Vorbereitungs-Funktionen; Speicherung/Strukturierung der vom Verantwortlichen eingestellten Inhalte.
- **Art der Verarbeitung:** Erheben, Speichern, Strukturieren, Anzeigen, Generieren von Dokumenten, Löschen.
- **Datenarten:**
  - Stammdaten des Verantwortlichen und seiner Mitarbeitenden (Nutzerkonten: Name, dienstliche E-Mail, Rolle).
  - **Besondere Kategorien (Art. 9):** Gesundheits-/Sozialdaten in hochgeladenen QM-/Nachweisdokumenten sowie im Ereignislog (Stürze, Beschwerden, Gewalt/Vernachlässigung etc.). Personenbezug versorgter Personen wird im Ereignislog **pseudonymisiert** erfasst.
- **Kategorien betroffener Personen:** versorgte Personen (pseudonym), An-/Zugehörige, Mitarbeitende des Verantwortlichen.

> **Hinweis zur Datenminimierung:** Bestimmungsgemäß sind **Betriebs-, QM- und
> Nachweisdokumente** einzustellen — **keine** vollständigen Patientenakten.

## § 3 Weisungsgebundenheit (Art. 28 Abs. 3 lit. a, 29)

Der Auftragsverarbeiter verarbeitet die Daten ausschließlich auf dokumentierte
Weisung des Verantwortlichen, sofern nicht gesetzlich anders verpflichtet.
Weisungen erfolgen i. d. R. durch Nutzung der Software; Einzelweisungen in
Textform an [Kontakt].

## § 4 Vertraulichkeit (Art. 28 Abs. 3 lit. b, 29, 32 Abs. 4)

Zur Verschwiegenheit verpflichtete und (soweit einschlägig) auf § 203 StGB /
Sozialgeheimnis (§ 35 SGB I) hingewiesene Personen.

## § 5 Technisch-organisatorische Maßnahmen (Art. 32)

Es gelten die in **[TOMs.md](TOMs.md)** beschriebenen Maßnahmen als Anlage 1.
Der Auftragsverarbeiter darf sie weiterentwickeln, sofern das Schutzniveau nicht
unterschritten wird.

## § 6 Unter-Auftragsverarbeiter (Art. 28 Abs. 2, 4)

(1) Der Verantwortliche stimmt dem Einsatz folgender Unter-Auftragsverarbeiter zu:

| Dienstleister | Leistung | Standort |
|---|---|---|
| Hetzner Online GmbH | Hosting/Infrastruktur | Deutschland (EU) |
| Google Ireland Ltd. | Transaktions-E-Mail (Workspace/SMTP) | EU/USA (SCC) |
| Anthropic | KI-Dokumentgenerierung (optional, nur bei Aktivierung) | USA (SCC) |

(2) Weitere/wechselnde Unter-Auftragsverarbeiter werden mit angemessener Frist
mitgeteilt; Widerspruchsrecht aus wichtigem Grund.
(3) Der Auftragsverarbeiter schließt mit jedem Unter-Auftragsverarbeiter
gleichwertige Verpflichtungen; bei Drittlandtransfer gelten EU-Standardvertrags-
klauseln + ergänzende Maßnahmen.

## § 7 Unterstützung des Verantwortlichen (Art. 28 Abs. 3 lit. e, f)

Unterstützung bei Betroffenenrechten (Auskunft/Berichtigung/Löschung/Portabilität),
bei Datenschutz-Folgenabschätzung und Meldepflichten (Art. 33/34) — u. a. durch
Export- und Löschfunktionen der Software (Art. 15/20: Org-Export; Art. 17:
Org-Löschung mit physischer Datenlöschung).

## § 8 Meldung von Datenschutzverletzungen (Art. 33)

Unverzügliche Information des Verantwortlichen bei Verletzungen des Schutzes
personenbezogener Daten, mit den zur Meldung nötigen Angaben.

## § 9 Löschung/Rückgabe nach Auftragsende (Art. 28 Abs. 3 lit. g)

Nach Vertragsende werden die Daten nach Wahl des Verantwortlichen
zurückgegeben oder gelöscht (Org-Lösch-Workflow), inkl. Backups nach Ablauf der
Backup-Rotation, soweit keine gesetzlichen Aufbewahrungspflichten entgegenstehen.

## § 10 Nachweise und Kontrollen (Art. 28 Abs. 3 lit. h)

Der Auftragsverarbeiter stellt die zum Nachweis erforderlichen Informationen
bereit und ermöglicht Überprüfungen (z. B. durch aktuelle TOM-Dokumentation,
Zertifikate der Unter-Auftragsverarbeiter).

---

**Anlagen:** Anlage 1 — TOMs ([TOMs.md](TOMs.md)) · Anlage 2 — Liste der
Unter-Auftragsverarbeiter (§ 6).

**Ort/Datum/Unterschriften** Verantwortlicher / Auftragsverarbeiter.
